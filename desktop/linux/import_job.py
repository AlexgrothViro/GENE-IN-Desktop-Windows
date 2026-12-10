# SPDX-License-Identifier: GPL-3.0-or-later
"""Transactional native import. Never replaces an existing sample."""
import fcntl
import gzip
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import uuid


def committed(manifest, transaction_id):
    try:
        return json.loads(manifest.read_text()).get('transaction_id') == transaction_id
    except (OSError, ValueError, AttributeError):
        return False


def sync_file(path):
    with open(path, 'rb') as stream:
        os.fsync(stream.fileno())


def sync_directory(path):
    descriptor = os.open(path, os.O_RDONLY | os.O_DIRECTORY)
    try:
        os.fsync(descriptor)
    finally:
        os.close(descriptor)


def stage_status(stage, raw):
    try:
        transaction = json.loads((stage/'.transaction.json').read_text())
        sample, token = transaction['sample_id'], transaction['transaction_id']
        if not isinstance(sample, str) or Path(sample).name != sample or not isinstance(token, str) or not token:
            raise ValueError('Invalid transaction')
        manifest = raw / (sample+'.desktop-import.json')
        if os.path.lexists(manifest):
            # A corrupt/different manifest is ambiguous, never permission to erase.
            if manifest.is_symlink() or not committed(manifest, token):
                return 'manifest-needs-review'
            return 'committed'
        return 'uncommitted'
    except (OSError, ValueError, KeyError, TypeError):
        return 'legacy-staging-needs-review' if any(stage.glob('*.fastq.gz')) else 'empty'


def creation_lock(raw):
    locks = raw.parent/'.import-locks'
    locks.mkdir(parents=True, exist_ok=True)
    return (locks/'staging.lock').open('a')


def recover_stage(stage, raw, hidden=False):
    if stage.is_symlink() or not stage.is_dir():
        return None
    try:
        lock = (stage/'.lock').open('a')
    except FileNotFoundError:
        return None
    with lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            return None
        if hidden:
            if any(child.name != '.lock' for child in stage.iterdir()):
                return {'stage': stage.name, 'status': 'recovery-warning', 'warning': 'Temporário de preparação contém arquivos; preservado para revisão.'}
        else:
            status = stage_status(stage, raw)
            if status.endswith('needs-review'):
                return {'stage': stage.name, 'status': status}
            if status == 'uncommitted':
                for temporary in stage.glob('*.fastq.gz'):
                    target = raw / temporary.name
                    if target.is_file() and os.path.samefile(temporary, target):
                        target.unlink()
        shutil.rmtree(stage)
        return {'stage': stage.name, 'status': 'staging-recovered'}


def recover_imports(root):
    """A cleanup error is an actionable warning, never a reason to hide the panel."""
    raw = Path(root)/'data/raw'
    recovered = []
    def inspect(stage, hidden=False):
        try:
            record = recover_stage(stage, raw, hidden)
            if record:
                recovered.append(record)
        except OSError as error:
            recovered.append({'stage': stage.name, 'status': 'recovery-warning', 'warning': str(error)})
    try:
        if not raw.exists():
            return recovered
        with creation_lock(raw) as lock:
            try:
                fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError:
                pass  # A creator may be between mkdir and its stage lock/rename.
            else:
                for stage in raw.glob('.new-desktop-import-*'):
                    inspect(stage, hidden=True)
        for stage in raw.glob('.desktop-import-*'):
            inspect(stage)
    except OSError as error:
        recovered.append({'stage': 'data/raw', 'status': 'recovery-warning', 'warning': str(error)})
    return recovered


def acknowledge_import_reviews(root):
    """Report each move/failure independently, preserving ambiguous storage."""
    data = Path(root)/'data'
    raw = data/'raw'
    review = data/'import-review'
    moved, warnings = [], []
    stages = list(raw.glob('.desktop-import-*'))+list(raw.glob('.new-desktop-import-*'))
    for stage in stages:
        try:
            if stage.is_symlink() or not stage.is_dir():
                continue
            with (stage/'.lock').open('a') as lock:
                try:
                    fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
                except BlockingIOError:
                    continue
                if stage.name.startswith('.new-'):
                    if not any(child.name != '.lock' for child in stage.iterdir()):
                        continue
                elif not stage_status(stage, raw).endswith('needs-review'):
                    continue
                review.mkdir(mode=0o700, exist_ok=True)
                review.resolve().relative_to(data.resolve())
                target = review/(stage.name+'-'+uuid.uuid4().hex)
                stage.rename(target)
                # Retain the receipt even if flushing a directory fails afterwards.
                moved.append(str(target))
                sync_directory(review)
                sync_directory(raw)
        except FileNotFoundError:
            continue
        except (OSError, ValueError) as error:
            warnings.append(str(stage)+': '+str(error))
    return {'review_directories': moved, 'warnings': warnings}


class ImportRefused(ValueError):
    """Entrada recusada antes da cópia; a mensagem já é a que o usuário lê."""


def refusal_message(detail):
    """Mensagem curta em português, com o que fazer, a partir do erro da validação do FASTQ."""
    lines = [line.strip() for line in str(detail).splitlines() if line.strip()]
    text = lines[-1] if lines else 'erro sem descrição'
    text = text.removeprefix('[ERRO]').strip()
    # The validator's corrupt-file message is bilingual; the window shows the Portuguese half.
    text = re.sub(r' / File looks corrupt or unreadable \(gzip/UTF-8\)\. Re-import the complete original FASTQ\.', '', text)
    if 'FASTQ duplicado' in text:
        return ('Os arquivos R1 e R2 escolhidos têm o mesmo conteúdo (provavelmente uma cópia do mesmo arquivo). '
                'Escolha o arquivo R1 e o arquivo R2 da amostra e importe de novo.')
    if 'Confira a ordem R1/R2' in text:
        return ('R1 e R2 parecem invertidos: o arquivo escolhido como R1 contém leituras R2 (ou o contrário). '
                'Troque os dois arquivos de lugar e importe de novo.')
    return f'Arquivo recusado na conferência do FASTQ: {text} Nenhum arquivo foi copiado.'


def digest(path, decompress=False):
    value = hashlib.sha256()
    opener = gzip.open if decompress else open
    with opener(path, 'rb') as stream:
        for block in iter(lambda: stream.read(4*1024**2), b''):
            value.update(block)
    return value.hexdigest()


def destinations(raw, sample, count):
    return [raw / (f'{sample}.fastq.gz' if count == 1 else f'{sample}_R{i}.fastq.gz') for i in range(1, count+1)]


def import_sample(root, sample, sources):
    root = Path(root)
    raw = root / 'data/raw'
    raw.mkdir(parents=True, exist_ok=True)
    locks = root / 'data/.import-locks'
    locks.mkdir(parents=True, exist_ok=True)
    lock = (locks / (sample+'.lock')).open('w')
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        recover_imports(root)
        return _import_locked(root, raw, sample, sources)
    finally:
        lock.close()


def _import_locked(root, raw, sample, sources):
    targets = destinations(raw, sample, len(sources))
    # Include SE and PE variants when checking identity collisions.
    if any(os.path.lexists(raw / name) for name in (f'{sample}.fastq', f'{sample}.fq', f'{sample}.fastq.gz', f'{sample}.fq.gz', f'{sample}_R1.fastq.gz', f'{sample}_R2.fastq.gz', f'{sample}_R1.fastq', f'{sample}_R2.fastq', f'{sample}.desktop-import.json')):
        raise FileExistsError('A amostra já existe. Use outro identificador; os arquivos anteriores foram preservados.')
    sources = [Path(source).resolve(strict=True) for source in sources]
    if len(sources) == 2 and os.path.samefile(*sources):
        raise ImportRefused('R1 e R2 apontam para o mesmo arquivo. Escolha o arquivo R1 e o arquivo R2 da amostra.')
    command = [sys.executable, str(root / 'scripts/lib/input_validation.py'), 'fastq', str(sources[0])]
    if len(sources) == 2:
        command += ['--mate', str(sources[1])]
    validation = subprocess.run(command, capture_output=True, text=True, errors='replace')
    if validation.returncode != 0:
        raise ImportRefused(refusal_message(validation.stderr or validation.stdout))
    published = []
    # Recovery does not see this directory until its lock is already held.
    stage = None
    transaction_id = uuid.uuid4().hex
    stage_lock = None
    manifest = raw / (sample+'.desktop-import.json')
    durable_commit = False
    try:
        with creation_lock(raw) as creator:
            fcntl.flock(creator, fcntl.LOCK_EX)
            stage = Path(tempfile.mkdtemp(prefix='.new-desktop-import-', dir=raw))
            stage_lock = (stage/'.lock').open('w')
            fcntl.flock(stage_lock, fcntl.LOCK_EX)
            visible = raw/('.desktop-import-'+transaction_id)
            stage.rename(visible)
            stage = visible
        marker = stage/'.transaction.tmp'
        marker.write_text(json.dumps({'sample_id': sample, 'transaction_id': transaction_id}), encoding='utf8')
        sync_file(marker)
        marker.replace(stage/'.transaction.json')
        sync_directory(stage)
        sync_directory(raw)
        records = []
        for index, source in enumerate(sources):
            before = source.stat()
            target = stage / targets[index].name
            source_hash = hashlib.sha256()
            done = 0
            opener = open if source.name.lower().endswith('.gz') else lambda file, mode: gzip.open(file, mode, compresslevel=6)
            with source.open('rb') as reader, opener(target, 'wb') as writer:
                for block in iter(lambda: reader.read(4*1024**2), b''):
                    writer.write(block)
                    source_hash.update(block)
                    done += len(block)
                    print(f'R{index+1}: {done}/{before.st_size} bytes', flush=True)
            after = source.stat()
            if (before.st_size, before.st_mtime_ns) != (after.st_size, after.st_mtime_ns):
                raise ValueError('Arquivo alterado durante a importação.')
            copied_hash = digest(target, decompress=not source.name.lower().endswith('.gz'))
            if copied_hash != source_hash.hexdigest():
                raise ValueError('A cópia não passou na verificação de integridade.')
            sync_file(target)
            records.append({'source_name': source.name, 'source_sha256': source_hash.hexdigest(), 'output_sha256': digest(target), 'output': targets[index].name})
        staged_manifest = stage/'manifest.json'
        staged_manifest.write_text(json.dumps({'sample_id': sample, 'transaction_id': transaction_id, 'files': records}, indent=2), encoding='utf8')
        sync_file(staged_manifest)
        sync_directory(stage)
        for target in targets:
            # Exclusive hard-link creation never overwrites an older destination.
            os.link(stage / target.name, target)
            published.append(target)
        sync_directory(raw)
        os.link(staged_manifest, manifest)
        sync_directory(raw)
        durable_commit = True
        print('Importação concluída e verificada.', flush=True)
    except BaseException:
        if committed(manifest, transaction_id):
            if durable_commit:
                return
            raise
        for target in published:
            target.unlink(missing_ok=True)
        raise
    finally:
        try:
            if stage is not None:
                shutil.rmtree(stage)
        finally:
            if stage_lock is not None:
                stage_lock.close()


def main():
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(130))
    sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'scripts/lib'))
    from input_validation import validate_sample_id
    sources = sys.argv[3:]
    if len(sources) not in (1, 2):
        print('Escolha um ou dois arquivos FASTQ (R1, ou R1 e R2) e importe de novo.', flush=True)
        sys.exit(1)
    try:
        import_sample(sys.argv[1], validate_sample_id(sys.argv[2]), sources)
    except BlockingIOError:
        print('Esta amostra já está sendo importada. Aguarde o fim da importação em andamento.', flush=True)
        sys.exit(1)
    except (FileExistsError, ImportRefused) as error:
        # Expected refusals: the user reads this line in the setup window, never a traceback.
        print(str(error), flush=True)
        sys.exit(1)
    except FileNotFoundError as error:
        missing = next((source for source in sources if not os.path.exists(source)), error.filename)
        print(f'Arquivo não encontrado: {missing}. Confira o caminho e importe de novo.', flush=True)
        sys.exit(1)
    except ValueError as error:
        print(f'Importação recusada: {error}', flush=True)
        sys.exit(1)


if __name__ == '__main__':
    main()

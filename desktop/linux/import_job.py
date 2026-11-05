"""Transactional native import. Never replaces an existing sample."""
import fcntl
import gzip
import hashlib
import json
import os
from pathlib import Path
import shutil
import signal
import subprocess
import sys
import tempfile
import uuid


def committed(manifest, transaction_id):
    try:
        return json.loads(manifest.read_text()).get('transaction_id') == transaction_id
    except (OSError, ValueError):
        return False


def recover_imports(root):
    """Reap only unlocked staging, unlinking only outputs with the same inode."""
    raw = Path(root) / 'data/raw'
    recovered = []
    if not raw.exists():
        return recovered
    for stage in raw.glob('.desktop-import-*'):
        if stage.is_symlink() or not stage.is_dir():
            continue
        with (stage/'.lock').open('a') as lock:
            try:
                fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError:
                continue
            try:
                transaction = json.loads((stage/'.transaction.json').read_text())
                sample, token = transaction['sample_id'], transaction['transaction_id']
                if Path(sample).name != sample or not token:
                    raise ValueError('Invalid transaction')
                keep = committed(raw / (sample+'.desktop-import.json'), token)
            except (OSError, ValueError, KeyError, TypeError):
                # Legacy stages never wrote a transaction marker. Preserve every
                # published inode; quarantine only the temporary storage for review.
                if any(stage.glob('*.fastq.gz')):
                    recovered.append({'stage': stage.name, 'status': 'legacy-staging-needs-review'})
                    continue
                keep = True
            if not keep:
                for temporary in stage.glob('*.fastq.gz'):
                    target = raw / temporary.name
                    try:
                        if target.is_file() and os.path.samefile(temporary, target):
                            target.unlink()
                    except OSError:
                        pass
            shutil.rmtree(stage)
            recovered.append({'stage': stage.name, 'status': 'staging-recovered'})
    return recovered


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
    if any((raw / name).exists() for name in (f'{sample}.fastq.gz', f'{sample}_R1.fastq.gz', f'{sample}_R2.fastq.gz', f'{sample}_R1.fastq', f'{sample}_R2.fastq')):
        raise FileExistsError('A amostra já existe. Use outro identificador; os arquivos anteriores foram preservados.')
    sources = [Path(source).resolve(strict=True) for source in sources]
    if len(sources) == 2 and os.path.samefile(*sources):
        raise ValueError('R1 e R2 precisam ser arquivos diferentes.')
    command = [sys.executable, str(root / 'scripts/lib/input_validation.py'), 'fastq', str(sources[0])]
    if len(sources) == 2:
        command += ['--mate', str(sources[1])]
    subprocess.run(command, check=True)
    published = []
    stage = Path(tempfile.mkdtemp(prefix='.desktop-import-', dir=raw))
    transaction_id = uuid.uuid4().hex
    stage_lock = (stage/'.lock').open('w')
    fcntl.flock(stage_lock, fcntl.LOCK_EX)
    manifest = raw / (sample+'.desktop-import.json')
    try:
        marker = stage/'.transaction.tmp'
        marker.write_text(json.dumps({'sample_id': sample, 'transaction_id': transaction_id}), encoding='utf8')
        marker.replace(stage/'.transaction.json')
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
            records.append({'source_name': source.name, 'source_sha256': source_hash.hexdigest(), 'output_sha256': digest(target), 'output': targets[index].name})
        for target in targets:
            # Exclusive hard-link creation never overwrites an older destination.
            os.link(stage / target.name, target)
            published.append(target)
        staged_manifest = stage/'manifest.json'
        staged_manifest.write_text(json.dumps({'sample_id': sample, 'transaction_id': transaction_id, 'files': records}, indent=2), encoding='utf8')
        os.link(staged_manifest, manifest)
        print('Importação concluída e verificada.', flush=True)
    except BaseException:
        if committed(manifest, transaction_id):
            return
        for target in published:
            target.unlink(missing_ok=True)
        raise
    finally:
        shutil.rmtree(stage)
        stage_lock.close()


def main():
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(130))
    sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'scripts/lib'))
    from input_validation import validate_sample_id
    import_sample(sys.argv[1], validate_sample_id(sys.argv[2]), sys.argv[3:])


if __name__ == '__main__':
    main()

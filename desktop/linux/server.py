"""Desktop-only authenticated adapter; the upstream scientific modules are unchanged."""
import argparse
import fcntl
import hashlib
import hmac
import json
import os
from pathlib import Path
import shutil
import signal
import subprocess
import sys
import tempfile
import threading
import time
import uuid
from http.server import ThreadingHTTPServer
from urllib.parse import urlsplit, quote, parse_qs
sys.path.insert(0, str(Path(__file__).resolve().parent))
from registry import Registry
from import_job import recover_imports, acknowledge_import_reviews
from preflight import check as check_desktop_dependencies, dashboard_status

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from graded_records import annotated
from artifact_viewer import document as artifact_document
sys.path.insert(0, str(ROOT / 'scripts'))
sys.path.insert(0, str(ROOT / 'src'))
from dashboard.handler import DashboardHandler, json_response, ensure_dashboard_logging
from dashboard.server import _ensure_config_env, _windows_listener_ports
from dashboard.jobs import jobs, jobs_lock, ACTIVE_JOB_STATES, request_job_cancellation, terminate_process_group, launch_claimed_job
from dashboard.jobs import EVIDENCE_SERVICE
from dashboard.jobs import resolve_history_file
from input_validation import validate_sample_id
from dashboard.config import get_preflight_status
REGISTRY = None
RECOVERED = []


def desktop_preflight_status():
    bundle = os.environ.get('GENEIN_BUNDLE_DIR') or str(Path(sys.executable).parents[2])
    return dashboard_status(get_preflight_status(), check_desktop_dependencies(ROOT, bundle))


def results_directory(value, root=ROOT, work=None):
    """Translate the persistent bind-mount alias, preserving boundary checks."""
    work = Path(work or os.environ.get('GENEIN_WORK_ROOT', '/home/genein/work'))
    candidate = Path(value).resolve(strict=True)
    for boundary in ((root / 'results').resolve(), (work / 'results').resolve()):
        try:
            relative = candidate.relative_to(boundary)
            translated = root / 'results' / relative
            translated.resolve(strict=True).relative_to((root / 'results').resolve())
            if not translated.is_dir():
                raise ValueError('Selecione um diretório de resultados.')
            return translated
        except ValueError:
            continue
    raise ValueError('A execução precisa estar na pasta de resultados do Gene-In.')


def stream_file(handler, filepath, content_type, download=False):
    """Keep the existing route validation, stream large artifacts in bounded memory."""
    filepath = Path(filepath)
    try:
        reader = filepath.open('rb')
    except FileNotFoundError:
        return handler.send_error(404, 'Arquivo não encontrado')
    with reader:
        handler.send_response(200)
        handler.send_header('Content-Type', content_type)
        handler.send_header('Content-Length', str(os.fstat(reader.fileno()).st_size))
        handler.send_header('Cache-Control', 'no-store')
        if download:
            handler.send_header('Content-Disposition', "attachment; filename*=UTF-8''" + quote(filepath.name))
        handler.end_headers()
        shutil.copyfileobj(reader, handler.wfile, length=1024**2)


def authorized(headers, token, origin):
    supplied = headers.get('X-GeneIn-Session', '')
    return (bool(token) and supplied.isascii() and hmac.compare_digest(supplied, token)
            and headers.get('Host') == urlsplit(origin).netloc
            and headers.get('Origin', origin) == origin
            and headers.get('Sec-Fetch-Site', 'same-origin') in ('same-origin', 'none'))


def active_jobs():
    with jobs_lock:
        return [key for key, value in jobs.items() if value.get('status') in ACTIVE_JOB_STATES]


def sample_exists(sample):
    raw = ROOT / 'data/raw'
    return any(os.path.lexists(raw / (sample+suffix)) for suffix in ('.fastq', '.fq', '.fastq.gz', '.fq.gz', '_R1.fastq.gz', '_R2.fastq.gz', '_R1.fastq', '_R2.fastq', '.desktop-import.json'))


def preview_artifact(handler, target, run_id, download):
    target = Path(target)
    suffix = target.suffix.lower()
    if download or suffix not in {'.md', '.txt', '.log', '.json', '.tsv', '.csv', '.fa', '.fasta', '.nwk'} or target.stat().st_size > 2 * 1024**2:
        return stream_file(handler, target, 'application/octet-stream', download=True)
    text = target.read_text(encoding='utf-8', errors='replace')
    content = artifact_document(target.name, text, run_id, handler.path + '&download=1')
    handler.send_response(200)
    handler.send_header('Content-Type', 'text/html; charset=utf-8')
    handler.send_header('Content-Length', str(len(content)))
    handler.end_headers()
    handler.wfile.write(content)


class DesktopHandler(DashboardHandler):
    def guard(self):
        if not authorized(self.headers, self.server.session_token, self.server.origin):
            self.close_connection = True
            json_response(self, 403, {'error': 'Sessão desktop inválida.'})
            return False
        return True

    def end_headers(self):
        self.send_header('X-Content-Type-Options', 'nosniff')
        self.send_header('Referrer-Policy', 'no-referrer')
        self.send_header('Content-Security-Policy', "default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data: blob:; font-src 'self'; connect-src 'self'; frame-ancestors 'none'; object-src 'none'")
        super().end_headers()

    def do_GET(self):
        parsed = urlsplit(self.path)
        if parsed.path == '/api/desktop/challenge':
            nonce = parse_qs(parsed.query).get('nonce', [''])[0]
            if len(nonce) != 64 or any(c not in '0123456789abcdef' for c in nonce):
                return json_response(self, 400, {'error': 'Desafio inválido.'})
            proof = hmac.new(self.server.session_token.encode(), ('genein-desktop-v1:'+nonce).encode(), hashlib.sha256).hexdigest()
            return json_response(self, 200, {'proof': proof})
        if not self.guard():
            return
        if (parsed.path in {'/api/history/file', '/api/evidence/artifact'}
                and (self.headers.get('Sec-Fetch-Mode') == 'navigate'
                     or parse_qs(parsed.query).get('view') == ['1']
                     or parse_qs(parsed.query).get('download') == ['1'])):
            try:
                query = parse_qs(parsed.query)
                run_id = query.get('run', [''])[0]
                kind = query.get('type', [''])[0]
                if any(len(query.get(key, [])) != 1 for key in ('run', 'type')):
                    raise ValueError('Informe uma única execução e um único artefato.')
                target = (resolve_history_file(run_id, kind) if parsed.path == '/api/history/file'
                          else EVIDENCE_SERVICE.artifact(run_id, kind))
                if not target:
                    raise ValueError('Artefato não encontrado.')
                download = query.get('download') == ['1'] or kind in {'candidate_fasta', 'candidate_sequences', 'candidate_queries'}
                return preview_artifact(self, target, run_id, download)
            except (ValueError, KeyError, OSError, TypeError) as error:
                return json_response(self, 400, {'error': str(error)})
        if parsed.path == '/api/preflight':
            return json_response(self, 200, desktop_preflight_status())
        if parsed.path == '/api/desktop/graded':
            try:
                query = parse_qs(parsed.query)
                result = annotated(EVIDENCE_SERVICE, query.get('run', [''])[0])
                if query.get('format') == ['md']:
                    content = result['report'].encode('utf-8')
                    self.send_response(200)
                    self.send_header('Content-Type', 'text/markdown; charset=utf-8')
                    self.send_header('Content-Length', str(len(content)))
                    self.send_header('Content-Disposition', 'attachment; filename="laudo-evidencia.md"')
                    self.end_headers()
                    return self.wfile.write(content)
                return json_response(self, 200, result)
            except (ValueError, KeyError, OSError, TypeError) as error:
                return json_response(self, 400, {'error': str(error)})
        if self.path == '/api/desktop/health':
            self.server.last_seen = time.monotonic()
            return json_response(self, 200, {'protocol': 1, 'active': active_jobs(), 'interrupted': RECOVERED, 'home': str(Path.home())})
        return super().do_GET()

    def do_POST(self):
        if not self.guard():
            return
        if self.path == '/api/desktop/confirmation':
            try:
                size = int(self.headers.get('Content-Length', '0'))
                if not 0 < size < 8192:
                    raise ValueError('Registro inválido.')
                payload = json.loads(self.rfile.read(size))
                return json_response(self, 200, annotated(EVIDENCE_SERVICE, payload['run'], payload['record']))
            except (ValueError, KeyError, OSError, TypeError) as error:
                return json_response(self, 400, {'error': str(error)})
        if self.path == '/api/desktop/ack-interrupted':
            warnings = []
            reviews = []
            try:
                acknowledged = acknowledge_import_reviews(ROOT)
                reviews = acknowledged['review_directories']
                warnings.extend(acknowledged['warnings'])
            except (OSError, ValueError) as error:
                warnings.append('Os arquivos para revisão foram preservados no local original: '+str(error))
            try:
                if REGISTRY:
                    REGISTRY.acknowledge()
            except (OSError, ValueError) as error:
                warnings.append('Não foi possível salvar o reconhecimento de interrupções: '+str(error))
            RECOVERED.clear()
            RECOVERED.extend({'id': 'recovery-warning-'+str(index), 'command': ['native-import'], 'status': 'recovery-warning', 'warning': warning} for index, warning in enumerate(warnings))
            return json_response(self, 200, {'ok': True, 'review_directories': reviews, 'warnings': warnings})
        if self.path == '/api/desktop/health':
            self.server.last_seen = time.monotonic()
            return json_response(self, 200, {'ok': True})
        if self.path == '/api/desktop/shutdown':
            # Never abandon running process trees on normal close.
            if active_jobs():
                return json_response(self, 409, {'error': 'Há trabalhos ativos. Cancele-os ou aguarde antes de encerrar.'})
            json_response(self, 200, {'ok': True})
            threading.Thread(target=self.server.shutdown, daemon=True).start()
            return
        if self.path == '/api/desktop/graph':
            try:
                size = int(self.headers.get('Content-Length', '0'))
                if not 0 < size < 16384:
                    raise ValueError('Pedido inválido.')
                payload = json.loads(self.rfile.read(size))
                directory = results_directory(payload['run_dir'])
                job_id = uuid.uuid4().hex
                output = ROOT / 'results' / 'desktop-graphs' / job_id
                command = [sys.executable, '-m', 'genein', 'graph', 'build', '--run-dir', str(directory), '--output-root', str(output)]
                with jobs_lock:
                    if active_jobs_unlocked():
                        raise ValueError('Aguarde os trabalhos ativos antes de construir o grafo.')
                    jobs[job_id] = {'status': 'starting', 'action': 'graph_build', 'output': [], 'command': 'genein graph build', 'returncode': None}
                threading.Thread(target=graph_worker, args=(job_id, command), daemon=True).start()
                return json_response(self, 200, {'job_id': job_id, 'output': str(output)})
            except (ValueError, KeyError, OSError, TypeError) as error:
                return json_response(self, 400, {'error': str(error)})
        if self.path == '/api/desktop/import':
            try:
                size = int(self.headers.get('Content-Length', '0'))
                if not 0 < size < 16384:
                    raise ValueError('Pedido de importação inválido.')
                payload = json.loads(self.rfile.read(size))
                sample = validate_sample_id(payload.get('sample'))
                keys = ('r1',) if payload.get('single') else ('r1', 'r2')
                sources = [Path(payload[key]).resolve(strict=True) for key in keys]
                for source in sources:
                    source.relative_to('/mnt')
                    if not source.is_file() or not source.name.lower().endswith(('.fq', '.fastq', '.fq.gz', '.fastq.gz')):
                        raise ValueError('Selecione arquivos FASTQ locais.')
                if len(sources) == 2 and os.path.samefile(*sources):
                    raise ValueError('R1 e R2 precisam ser arquivos diferentes.')
                raw = ROOT / 'data/raw'
                raw.mkdir(parents=True, exist_ok=True)
                if sample_exists(sample):
                    return json_response(self, 409, {'error': 'A amostra já existe. Use outro identificador; os dados anteriores foram preservados.'})
                needed = sum(p.stat().st_size for p in sources)
                budget = int(needed * 2.1) + 2*1024**3
                if shutil.disk_usage(raw).free < budget or int(payload.get('host_free_bytes', 0)) < budget:
                    raise ValueError('Espaço insuficiente para copiar as entradas com segurança.')
                with jobs_lock:
                    if any(value.get('sample') == sample and value.get('status') in ACTIVE_JOB_STATES for value in jobs.values()):
                        return json_response(self, 409, {'error': 'Esta amostra já tem um trabalho ativo.'})
                    job_id = uuid.uuid4().hex
                    jobs[job_id] = {'status': 'starting', 'action': 'desktop_import', 'sample': sample, 'output': [], 'returncode': None}
                command = [sys.executable, str(Path(__file__).with_name('import_job.py')), str(ROOT), sample, *map(str, sources)]
                threading.Thread(target=graph_worker, args=(job_id, command), daemon=True).start()
                return json_response(self, 200, {'job_id': job_id})
            except (ValueError, KeyError, OSError, TypeError) as error:
                return json_response(self, 400, {'error': str(error)})
        return super().do_POST()

    def start_job(self, action, params):
        if action == 'rebuild_env':
            return json_response(self, 409, {'error': 'Use Ambiente → Preparar/Reparar com o painel encerrado. O ambiente ativo não será reinstalado.'})
        if action in {'pipeline', 'evidence_pipeline', 'evidence_batch', 'assembly_only', 'advanced_analysis', 'compare_contigs'}:
            status = desktop_preflight_status()
            if not status['ok']:
                return json_response(self, 409, {'error': status['summary'], 'preflight': status})
        if action == 'import_sample':
            sample = str((params or {}).get('sample', ''))
            if sample and sample_exists(sample):
                return json_response(self, 409, {'error': 'Amostra existente; use outro identificador.'})
        return super().start_job(action, params)

    def log_message(self, fmt, *args):
        # Requests never contain the secret in their URL.
        super().log_message(fmt, *args)


def active_jobs_unlocked():
    return any(value.get('status') in ACTIVE_JOB_STATES for value in jobs.values())


def import_recovery_records(root):
    try:
        recovery = recover_imports(root)
    except (OSError, ValueError) as error:
        recovery = [{'stage': 'data/raw', 'status': 'recovery-warning', 'warning': str(error)}]
    return [{'id': value['stage'], 'status': value['status'], 'command': ['native-import'], **({'warning': value['warning']} if value.get('warning') else {})} for value in recovery]


def graph_worker(job_id, command):
    try:
        process = launch_claimed_job(job_id, command, os.environ.copy())
        if process is None:
            return
        for line in process.stdout:
            with jobs_lock:
                jobs[job_id]['output'] = (jobs[job_id]['output'] + [line.rstrip()])[-4000:]
        code = process.wait()
        with jobs_lock:
            cancelled = jobs[job_id].get('cancel_requested')
            jobs[job_id].update(status='done' if code == 0 else ('cancelled' if cancelled else 'failed'), returncode=code, process=None)
    except Exception as error:
        with jobs_lock:
            jobs[job_id].update(status='failed', output=[str(error)], process=None)


def watch_session(server, stop):
    while not stop.wait(5):
        if getattr(server, 'owner_eof', None) is not None and server.owner_eof.is_set():
            # A broken forwarding pipe alone must not cancel a live, heartbeating app.
            if time.monotonic() - server.last_seen < 30:
                continue
            stop_jobs()
            server.shutdown()
            return
        if time.monotonic() - server.last_seen < 60:
            continue
        if owner_alive(server) is not False:
            # Network interruption or resume is not proof that Electron died.
            stop.wait(20)
            continue
        stop_jobs()
        server.shutdown()
        return


def isolate_session_input():
    """Keep the liveness pipe private; tools inherit only /dev/null on fd 0."""
    owner_fd = os.dup(0)
    os.set_inheritable(owner_fd, False)
    try:
        with open(os.devnull, 'rb') as null:
            os.dup2(null.fileno(), 0)
    except BaseException:
        os.close(owner_fd)
        raise
    return owner_fd


def watch_owner_pipe(owner_fd, eof):
    try:
        while os.read(owner_fd, 1):
            pass
    finally:
        os.close(owner_fd)
        eof.set()


def owner_alive(server):
    if getattr(server, 'owner_eof', None) is not None:
        return not server.owner_eof.is_set()
    if not str(getattr(server, 'owner_pid', '')).isdigit() or not getattr(server, 'owner_ticks', ''):
        return None
    command = "$p=Get-Process -Id " + server.owner_pid + " -ErrorAction SilentlyContinue; if($p){$p.StartTime.ToUniversalTime().Ticks}else{'gone'}"
    try:
        result = subprocess.run(['/mnt/c/Windows/System32/WindowsPowerShell/v1.0/powershell.exe', '-NoProfile', '-NonInteractive', '-Command', command], capture_output=True, timeout=15, check=True)
        raw = result.stdout
        value = raw.decode('utf-16le' if b'\0' in raw else 'utf8').strip()
        return value == server.owner_ticks if value == 'gone' or value.isdigit() else None
    except (OSError, subprocess.SubprocessError, UnicodeError):
        return None


def stop_jobs():
        for job_id in active_jobs():
            result = request_job_cancellation(job_id)
            process = result.get('process')
            if process is not None:
                terminate_process_group(process, signal.SIGTERM)
                try:
                    process.wait(timeout=30)
                except subprocess.TimeoutExpired:
                    terminate_process_group(process, signal.SIGKILL)
        deadline = time.monotonic()+15
        while active_jobs() and time.monotonic() < deadline:
            time.sleep(.1)


def journal_previous(directory, target):
    """Retain interrupted records for inspection, without assuming PID ownership."""
    if not target.exists():
        return
    try:
        previous = json.loads(target.read_text())
        if not isinstance(previous, dict) or not all(isinstance(job, dict) for job in previous.values()):
            raise ValueError('Diário de trabalhos inválido')
    except (OSError, ValueError):
        target.rename(directory / f'jobs-corrupt-{time.time_ns()}.json')
        return
    for job in previous.values():
        if job.get('status') in ACTIVE_JOB_STATES:
            job['status'] = 'interrupted'
    if any(job.get('status') == 'interrupted' for job in previous.values()):
        recovery = directory / f'interrupted-{time.time_ns()}.json'
        recovery.write_text(json.dumps(previous, indent=2), encoding='utf8')


def journal_once(target):
    with jobs_lock:
        snapshot = {key: {field: value.get(field) for field in ('status', 'action', 'sample', 'started_at', 'finished_at', 'returncode')} for key, value in jobs.items()}
    temp = target.with_suffix('.tmp')
    temp.write_text(json.dumps(snapshot, indent=2), encoding='utf8')
    temp.replace(target)
    if REGISTRY:
        REGISTRY.completed(snapshot)


def journal(stop, directory, interval=1, report=None):
    """A write failure (full disk, permissions) must not end the journal for the session."""
    report = report or (lambda text: print(text, file=sys.stderr, flush=True))
    target = directory / 'jobs.json'
    try:
        directory.mkdir(parents=True, exist_ok=True)
        journal_previous(directory, target)
    except OSError as error:
        report('Diário de trabalhos: registro anterior não pôde ser preservado: '+str(error))
    failing = False
    while not stop.is_set():
        try:
            journal_once(target)
            if failing:
                report('Diário de trabalhos: gravação restabelecida.')
            failing = False
        except (OSError, ValueError) as error:
            # Reported once per failure period, never once per second.
            if not failing:
                report('Diário de trabalhos: gravação falhou e será repetida; o estado dos trabalhos pode ficar desatualizado: '+str(error))
            failing = True
        stop.wait(interval)


def main():
    global REGISTRY, RECOVERED, launch_claimed_job
    parser = argparse.ArgumentParser()
    parser.add_argument('--ready-file', required=True)
    parser.add_argument('--session-stdin', action='store_true')
    args = parser.parse_args()
    token = sys.stdin.readline().strip() if args.session_stdin else os.environ.pop('GENEIN_DESKTOP_TOKEN', '')
    if len(token) != 64:
        raise SystemExit('Sessão desktop ausente.')
    owner_fd = isolate_session_input() if args.session_stdin else None
    work = Path(os.environ['GENEIN_WORK_ROOT'])
    lock = (work / '.desktop.lock').open('w')
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        raise SystemExit('O Gene-In já está aberto neste ambiente.')
    import dashboard.jobs as upstream_jobs
    identity = json.loads((ROOT / 'DESKTOP_BUILD.json').read_text(encoding='utf8'))
    REGISTRY = Registry(work / 'desktop', identity)
    (work / 'desktop/build.json').write_text(json.dumps(identity, indent=2), encoding='utf8')
    RECOVERED = REGISTRY.reconcile()
    RECOVERED.extend(import_recovery_records(ROOT))
    for record in RECOVERED:
        if record['command'] == ['native-import']:
            continue
        try:
            upstream_jobs.force_evidence_state_terminal(record['id'], 'failed', 'Processamento interrompido; nenhuma retomada foi presumida.', 'PROCESS_TERMINATED')
        except Exception as error:
            record['warning'] = str(error)
    original_launch = upstream_jobs.launch_claimed_job
    launch_claimed_job = lambda job_id, command, env: REGISTRY.launch(original_launch, job_id, command, env)
    upstream_jobs.launch_claimed_job = launch_claimed_job
    ensure_dashboard_logging()
    import dashboard.handler as upstream_handler
    upstream_handler.serve_file = stream_file
    _ensure_config_env()
    # Bind directly with the restricted handler, avoiding a change to upstream.
    server = None
    occupied_windows = _windows_listener_ports()
    for port in range(18760, 18860):
        if port in occupied_windows:
            continue
        try:
            server = ThreadingHTTPServer(('127.0.0.1', port), DesktopHandler)
            break
        except OSError:
            continue
    if server is None:
        raise SystemExit('Não há porta local disponível.')
    server.session_token = token
    server.origin = f'http://127.0.0.1:{server.server_port}'
    server.last_seen = time.monotonic()
    server.owner_pid = os.environ.pop('GENEIN_DESKTOP_OWNER_PID', '')
    server.owner_ticks = os.environ.pop('GENEIN_DESKTOP_OWNER_TICKS', '')
    server.owner_eof = threading.Event() if args.session_stdin else None
    if server.owner_eof is not None:
        threading.Thread(target=watch_owner_pipe, args=(owner_fd, server.owner_eof), daemon=True).start()
    def terminate(*_):
        threading.Thread(target=lambda: (stop_jobs(), server.shutdown()), daemon=True).start()
    signal.signal(signal.SIGTERM, terminate)
    signal.signal(signal.SIGINT, terminate)
    stop = threading.Event()
    recorder = threading.Thread(target=journal, args=(stop, work / 'desktop'), daemon=True)
    recorder.start()
    threading.Thread(target=watch_session, args=(server, stop), daemon=True).start()
    ready = Path(args.ready_file)
    with ready.open('x', encoding='utf8') as receipt:
        receipt.write(server.origin + '/')
    try:
        server.serve_forever()
    finally:
        stop_jobs()
        stop.set()
        recorder.join(timeout=3)
        ready.unlink(missing_ok=True)
        server.server_close()


if __name__ == '__main__':
    main()

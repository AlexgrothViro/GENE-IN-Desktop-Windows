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
from urllib.parse import urlsplit, quote

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'scripts'))
sys.path.insert(0, str(ROOT / 'src'))
from dashboard.handler import DashboardHandler, json_response, ensure_dashboard_logging
from dashboard.server import _ensure_config_env, _windows_listener_ports
from dashboard.jobs import jobs, jobs_lock, ACTIVE_JOB_STATES, request_job_cancellation, terminate_process_group, launch_claimed_job
from input_validation import validate_sample_id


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
        if download:
            handler.send_header('Content-Disposition', "attachment; filename*=UTF-8''" + quote(filepath.name))
        handler.end_headers()
        shutil.copyfileobj(reader, handler.wfile, length=1024**2)


def authorized(headers, token, origin):
    return (bool(token) and hmac.compare_digest(headers.get('X-GeneIn-Session', ''), token)
            and headers.get('Host') == urlsplit(origin).netloc
            and headers.get('Origin', origin) == origin
            and headers.get('Sec-Fetch-Site', 'same-origin') in ('same-origin', 'none'))


def active_jobs():
    with jobs_lock:
        return [key for key, value in jobs.items() if value.get('status') in ACTIVE_JOB_STATES]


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
        if not self.guard():
            return
        if self.path == '/api/desktop/health':
            self.server.last_seen = time.monotonic()
            return json_response(self, 200, {'protocol': 1, 'active': active_jobs()})
        return super().do_GET()

    def do_POST(self):
        if not self.guard():
            return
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
                directory = Path(payload['run_dir']).resolve(strict=True)
                directory.relative_to((ROOT / 'results').resolve())
                if not directory.is_dir():
                    raise ValueError('Selecione um diretório de resultados.')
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
                sources = [Path(payload[key]).resolve(strict=True) for key in ('r1', 'r2')]
                for source in sources:
                    source.relative_to('/mnt')
                    if not source.is_file() or not source.name.lower().endswith(('.fq', '.fastq', '.fq.gz', '.fastq.gz')):
                        raise ValueError('Selecione arquivos FASTQ locais.')
                incoming = ROOT / 'data' / 'desktop-imports'
                incoming.mkdir(parents=True, exist_ok=True)
                needed = sum(p.stat().st_size for p in sources)
                if shutil.disk_usage(incoming).free < int(needed * 2.1) + 1024**3:
                    raise ValueError('Espaço insuficiente para copiar as entradas com segurança.')
                stage = Path(tempfile.mkdtemp(prefix='import-', dir=incoming))
                paths, records = [], []
                for index, source in enumerate(sources, 1):
                    suffix = '.fastq.gz' if source.name.lower().endswith('.gz') else '.fastq'
                    target = stage / f'R{index}{suffix}'
                    digest = hashlib.sha256()
                    before = source.stat()
                    with source.open('rb') as reader, target.open('xb') as writer:
                        for block in iter(lambda: reader.read(4 * 1024**2), b''):
                            writer.write(block)
                            digest.update(block)
                    after = source.stat()
                    if (before.st_size, before.st_mtime_ns) != (after.st_size, after.st_mtime_ns):
                        raise ValueError('Um arquivo foi modificado durante a importação. Tente novamente.')
                    paths.append(str(target))
                    records.append({'name': source.name, 'bytes': after.st_size, 'sha256': digest.hexdigest()})
                (stage / 'manifest.json').write_text(json.dumps(records, indent=2), encoding='utf8')
                return self.start_job('import_sample', {'sample': sample, 'r1': paths[0], 'r2': paths[1], 'copy': True})
            except (ValueError, KeyError, OSError, TypeError) as error:
                return json_response(self, 400, {'error': str(error)})
        return super().do_POST()

    def log_message(self, fmt, *args):
        # Requests never contain the secret in their URL.
        super().log_message(fmt, *args)


def active_jobs_unlocked():
    return any(value.get('status') in ACTIVE_JOB_STATES for value in jobs.values())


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
            jobs[job_id].update(status='cancelled' if cancelled else ('done' if code == 0 else 'failed'), returncode=code, process=None)
    except Exception as error:
        with jobs_lock:
            jobs[job_id].update(status='failed', output=[str(error)], process=None)


def watch_session(server, stop):
    while not stop.wait(5):
        if time.monotonic() - server.last_seen < 60:
            continue
        # Electron disappeared. Cancel only processes tracked by this backend.
        for job_id in active_jobs():
            result = request_job_cancellation(job_id)
            process = result.get('process')
            if process is not None:
                terminate_process_group(process, signal.SIGTERM)
                try:
                    process.wait(timeout=30)
                except subprocess.TimeoutExpired:
                    terminate_process_group(process, signal.SIGKILL)
        server.shutdown()
        return


def journal(stop, directory):
    directory.mkdir(parents=True, exist_ok=True)
    target = directory / 'jobs.json'
    # Retain interrupted records for inspection, without assuming PID ownership.
    if target.exists():
        previous = json.loads(target.read_text())
        for job in previous.values():
            if job.get('status') in ACTIVE_JOB_STATES:
                job['status'] = 'interrupted'
        recovery = directory / f'interrupted-{time.time_ns()}.json'
        recovery.write_text(json.dumps(previous, indent=2), encoding='utf8')
    while not stop.is_set():
        with jobs_lock:
            snapshot = {key: {field: value.get(field) for field in ('status', 'action', 'sample', 'started_at', 'finished_at', 'returncode')} for key, value in jobs.items()}
        temp = target.with_suffix('.tmp')
        temp.write_text(json.dumps(snapshot, indent=2), encoding='utf8')
        temp.replace(target)
        stop.wait(1)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--ready-file', required=True)
    args = parser.parse_args()
    token = os.environ.pop('GENEIN_DESKTOP_TOKEN', '')
    if len(token) != 64:
        raise SystemExit('Sessão desktop ausente.')
    work = Path(os.environ['GENEIN_WORK_ROOT'])
    lock = (work / '.desktop.lock').open('w')
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        raise SystemExit('O Gene-In já está aberto neste ambiente.')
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
        stop.set()
        recorder.join(timeout=3)
        ready.unlink(missing_ok=True)
        server.server_close()


if __name__ == '__main__':
    main()

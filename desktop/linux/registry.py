# SPDX-License-Identifier: GPL-3.0-or-later
"""Durable identities for desktop-owned process groups; no PID-only signalling."""
import json
import os
from pathlib import Path
import signal
import threading
import time
import uuid


class Registry:
    def __init__(self, directory, identity=None):
        self.identity = identity or {}
        self.directory = Path(directory)
        self.directory.mkdir(parents=True, exist_ok=True)
        self.file = self.directory / 'processes.json'
        self.lock = threading.RLock()
        self._written = None
        self.records = None
        damaged = False
        for candidate in (self.file, self.file.with_suffix('.bak')):
            try:
                self.records = json.loads(candidate.read_text())
                if not isinstance(self.records, dict):
                    raise ValueError('Registro inválido')
                break
            except FileNotFoundError:
                continue
            except (ValueError, OSError):
                self.records = None
                damaged = True
        if self.records is None:
            if damaged:
                raise RuntimeError('Registro de processos danificado; restaure processes.json de um backup antes de abrir.')
            self.records = {}

    def save(self):
        serialized = json.dumps(self.records, indent=2)
        if serialized == self._written:
            return
        temp = self.file.with_suffix('.tmp')
        temp.write_text(serialized, encoding='utf8')
        os.chmod(temp, 0o600)
        temp.replace(self.file)
        backup = self.file.with_suffix('.bak')
        backup.write_text(serialized, encoding='utf8')
        os.chmod(backup, 0o600)
        self._written = serialized

    def launch(self, original, job_id, command, env):
        token = uuid.uuid4().hex
        with self.lock:
            # Persist the token before spawn; children inherit it even if parent dies.
            self.records[job_id] = {'token': token, 'command': command, 'status': 'starting', 'pid': None, 'desktop_build': self.identity}
            self.save()
            process = original(job_id, command, {**env, 'GENEIN_DESKTOP_JOB_ID': token})
            self.records[job_id].update(pid=process.pid if process else None, status='running' if process else 'cancelled')
            self.save()
            return process

    def groups(self, token):
        groups = set()
        for entry in Path('/proc').iterdir():
            if not entry.name.isdigit():
                continue
            try:
                if entry.stat().st_uid != os.getuid():
                    continue
                if ('GENEIN_DESKTOP_JOB_ID='+token).encode() in (entry/'environ').read_bytes().split(b'\0'):
                    groups.add(os.getpgid(int(entry.name)))
            except (OSError, ValueError):
                continue
        return groups

    def reconcile(self):
        recovered = []
        for job_id, record in self.records.items():
            if record.get('status') not in {'starting', 'running'}:
                continue
            groups = self.groups(record['token'])
            for group in groups:
                if group != os.getpgrp():
                    try:
                        os.killpg(group, signal.SIGTERM)
                    except ProcessLookupError:
                        pass
            deadline = time.monotonic()+10
            while groups and time.monotonic() < deadline:
                groups = self.groups(record['token'])
                if groups:
                    time.sleep(.1)
            for group in groups:
                if group != os.getpgrp():
                    try:
                        os.killpg(group, signal.SIGKILL)
                    except ProcessLookupError:
                        pass
            record['status'] = 'interrupted'
            record['acknowledged'] = False
            recovered.append({'id': job_id, 'status': 'interrupted', 'command': record.get('command')})
        self.save()
        return [{'id': key, 'status': 'interrupted', 'command': value.get('command')} for key, value in self.records.items() if value.get('status') == 'interrupted' and not value.get('acknowledged')]

    def acknowledge(self):
        with self.lock:
            for value in self.records.values():
                if value.get('status') == 'interrupted':
                    value['acknowledged'] = True
            self.save()

    def completed(self, job_states):
        with self.lock:
            for job_id, record in self.records.items():
                status = job_states.get(job_id, {}).get('status')
                if status and status not in {'queued', 'starting', 'running', 'cancelling'}:
                    record['status'] = status
            terminal = [key for key, value in self.records.items() if value.get('status') not in {'starting', 'running'} and not (value.get('status') == 'interrupted' and not value.get('acknowledged'))]
            if len(terminal) > 100:
                with (self.directory / 'processes-archive.jsonl').open('a', encoding='utf8') as archive:
                    for key in terminal[:-100]:
                        archive.write(json.dumps({'id': key, **self.records.pop(key)})+'\n')
            self.save()

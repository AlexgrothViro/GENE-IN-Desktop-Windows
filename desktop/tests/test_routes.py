# SPDX-License-Identifier: GPL-3.0-or-later
"""Pin the status code and body of every desktop route, so the handler can be restructured safely."""
import importlib.util
import json
from pathlib import Path
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer
from unittest.mock import patch

spec = importlib.util.spec_from_file_location('desktop_server_routes', Path(__file__).parents[1] / 'linux/server.py')
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)

TOKEN = 'a' * 64


class RouteTests(unittest.TestCase):
    def setUp(self):
        self.server = ThreadingHTTPServer(('127.0.0.1', 0), module.DesktopHandler)
        self.server.session_token = TOKEN
        self.server.origin = f'http://127.0.0.1:{self.server.server_port}'
        self.thread = threading.Thread(target=self.server.serve_forever)
        self.thread.start()

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join()

    def call(self, route, body=None, raw=None, method=None, **headers):
        """Return (status, headers, bytes) without raising on HTTP errors."""
        data = raw if raw is not None else (json.dumps(body).encode() if body is not None else None)
        request = urllib.request.Request(self.server.origin + route, data=data, method=method or ('POST' if data is not None else 'GET'),
                                         headers={'X-GeneIn-Session': TOKEN, **headers})
        try:
            with urllib.request.urlopen(request) as response:
                return response.status, response.headers, response.read()
        except urllib.error.HTTPError as error:
            return error.code, error.headers, error.read()

    def call_json(self, route, body=None, **kwargs):
        status, _headers, content = self.call(route, body, **kwargs)
        return status, json.loads(content)

    # GET routes
    def test_challenge_rejects_a_malformed_nonce_without_a_session(self):
        request = urllib.request.Request(self.server.origin + '/api/desktop/challenge?nonce=xyz')
        with self.assertRaises(urllib.error.HTTPError) as error:
            urllib.request.urlopen(request)
        self.assertEqual(error.exception.code, 400)
        self.assertEqual(json.loads(error.exception.read()), {'error': 'Desafio inválido.'})

    def test_get_routes_other_than_the_challenge_require_the_session(self):
        for route in ('/api/preflight', '/api/desktop/graded?run=x', '/api/desktop/health'):
            status, _headers, _content = self.call(route, **{'X-GeneIn-Session': 'b' * 64})
            self.assertEqual(status, 403, route)

    def test_preflight_reports_the_desktop_status(self):
        with patch.object(module, 'desktop_preflight_status', return_value={'ok': True, 'summary': 'pronto'}):
            self.assertEqual(self.call_json('/api/preflight'), (200, {'ok': True, 'summary': 'pronto'}))

    def test_incompatible_builder_explains_the_409_before_launch(self):
        builder = {'state': 'incompatible', 'version': '1.2.0', 'expected_version': '1.1.1',
                   'message': 'Builder 1.2.0 incompatível. Use a versão incluída (1.1.1).'}
        with patch.object(module, 'desktop_preflight_status', return_value={
                'ok': True, 'builder_available': False, 'builder': builder,
        }), patch.object(module.DashboardHandler, 'start_job') as launch:
            self.assertEqual(
                self.call_json('/api/run', {'action': 'pipeline', 'params': {'assembler': 'builder'}},
                               Origin=self.server.origin),
                (409, {'error': builder['message'], 'code': 'BUILDER_UNAVAILABLE', 'builder': builder}),
            )
            launch.assert_not_called()

    def test_json_with_the_wrong_shape_is_a_400_not_a_500(self):
        # Resíduo do achado C7 nas rotas próprias do Desktop (rodada cega de 10/12/2026).
        status, payload = self.call_json('/api/desktop/import', raw=b'[]', Origin=self.server.origin)
        self.assertEqual(status, 400)
        self.assertIn('error', payload)
        with patch.object(module, 'desktop_preflight_status', return_value={'ok': True, 'builder_available': True}), \
                patch.object(module.DashboardHandler, 'start_job') as launch:
            status, _headers, _content = self.call('/api/run', {'action': 'pipeline', 'params': ['x']},
                                                   Origin=self.server.origin)
            self.assertEqual(status, 400)
            launch.assert_not_called()

    def test_outdated_builder_stays_available_for_analyses(self):
        outdated = {'state': 'outdated', 'version': '1.1.0', 'expected_version': '1.1.1', 'message': 'x'}
        with patch.object(module, 'builder_status', return_value=outdated), \
                patch.object(module, 'get_preflight_status', return_value={}), \
                patch.object(module, 'check_desktop_dependencies', return_value={}), \
                patch.object(module, 'dashboard_status', side_effect=lambda a, b: {'ok': True}):
            status = module.desktop_preflight_status()
        self.assertTrue(status['builder_available'])

    def test_graded_report_as_json_markdown_and_error(self):
        result = {'report': '# Laudo\nção\n', 'records': []}
        route = '/api/desktop/graded?run=run-test-0001'
        with patch.object(module, 'annotated', return_value=result) as annotated:
            self.assertEqual(self.call_json(route), (200, result))
            annotated.assert_called_with(module.EVIDENCE_SERVICE, 'run-test-0001')
            status, headers, content = self.call(route + '&format=md')
        self.assertEqual(status, 200)
        self.assertEqual(headers['Content-Type'], 'text/markdown; charset=utf-8')
        self.assertEqual(headers['Content-Disposition'], 'attachment; filename="laudo-evidencia-run-test-0001.md"')
        self.assertEqual(content.decode('utf-8'), result['report'])
        with patch.object(module, 'annotated', side_effect=KeyError('run')):
            self.assertEqual(self.call_json(route), (400, {'error': "'run'"}))
        with patch.object(module, 'annotated', side_effect=module.ValidationPending('em andamento')):
            self.assertEqual(self.call_json(route),
                             (409, {'error': 'em andamento', 'status': 'VALIDATION_PENDING'}))

    def test_health_get_lists_active_and_interrupted_work(self):
        with patch.object(module, 'active_jobs', return_value=['job']):
            status, payload = self.call_json('/api/desktop/health')
        self.assertEqual(status, 200)
        self.assertEqual(payload['protocol'], 1)
        self.assertEqual(payload['active'], ['job'])
        self.assertEqual(payload['interrupted'], module.RECOVERED)
        self.assertIn('home', payload)

    def test_health_with_a_query_string_falls_through_to_the_panel(self):
        # The exact-path comparison is part of the current contract.
        with patch.object(module.DashboardHandler, 'do_GET', lambda handler: module.json_response(handler, 299, {'panel': True})):
            self.assertEqual(self.call_json('/api/desktop/health?x=1'), (299, {'panel': True}))

    def test_artifact_navigation_errors_are_reported_as_bad_requests(self):
        status, payload = self.call_json('/api/history/file?run=a&run=b&type=x&view=1')
        self.assertEqual((status, payload), (400, {'error': 'Informe uma única execução e um único artefato.'}))
        with patch.object(module, 'resolve_history_file', return_value=None):
            self.assertEqual(self.call_json('/api/history/file?run=a&type=x&download=1'), (400, {'error': 'Artefato não encontrado.'}))

    def test_artifact_navigation_chooses_preview_or_download(self):
        calls = []
        def preview(handler, target, run_id, download):
            calls.append((target, run_id, download))
            return module.json_response(handler, 200, {'ok': True})
        with patch.object(module, 'preview_artifact', preview), \
             patch.object(module.EVIDENCE_SERVICE, 'artifact', return_value='/tmp/a.tsv'), \
             patch.object(module, 'resolve_history_file', return_value='/tmp/b.tsv'):
            self.call('/api/evidence/artifact?run=r&type=report&view=1')
            self.call('/api/evidence/artifact?run=r&type=candidate_fasta&view=1')
            self.call('/api/history/file?run=r&type=log&download=1')
            self.call('/api/history/file?run=r&type=log', **{'Sec-Fetch-Mode': 'navigate'})
        self.assertEqual(calls, [('/tmp/a.tsv', 'r', False), ('/tmp/a.tsv', 'r', True), ('/tmp/b.tsv', 'r', True), ('/tmp/b.tsv', 'r', False)])

    def test_artifact_api_calls_without_navigation_reach_the_panel(self):
        with patch.object(module.DashboardHandler, 'do_GET', lambda handler: module.json_response(handler, 299, {'panel': handler.path})):
            self.assertEqual(self.call_json('/api/history/file?run=r&type=log'), (299, {'panel': '/api/history/file?run=r&type=log'}))

    # POST routes
    def test_post_requires_the_session(self):
        status, _headers, _content = self.call('/api/desktop/health', {}, **{'X-GeneIn-Session': 'b' * 64})
        self.assertEqual(status, 403)

    def test_health_post_only_records_contact(self):
        self.assertEqual(self.call_json('/api/desktop/health', {}), (200, {'ok': True}))
        self.assertIsInstance(self.server.last_seen, float)

    def test_confirmation_validates_size_and_annotates_the_record(self):
        self.assertEqual(self.call_json('/api/desktop/confirmation', raw=b'', method='POST'), (400, {'error': 'Registro inválido.'}))
        self.assertEqual(self.call_json('/api/desktop/confirmation', raw=b'x' * 8192), (400, {'error': 'Registro inválido.'}))
        status, payload = self.call_json('/api/desktop/confirmation', raw=b'{bad')
        self.assertEqual(status, 400)
        self.assertIn('error', payload)
        self.assertEqual(self.call_json('/api/desktop/confirmation', {'run': 'r'}), (400, {'error': "'record'"}))
        with patch.object(module, 'annotated', return_value={'ok': 1}) as annotated:
            self.assertEqual(self.call_json('/api/desktop/confirmation', {'run': 'r', 'record': {'id': 1}}), (200, {'ok': 1}))
        annotated.assert_called_once_with(module.EVIDENCE_SERVICE, 'r', {'id': 1})

    def test_shutdown_refuses_active_work(self):
        with patch.object(module, 'active_jobs', return_value=['job']):
            self.assertEqual(self.call_json('/api/desktop/shutdown', {}),
                             (409, {'error': 'Há trabalhos ativos. Cancele-os ou aguarde antes de encerrar.'}))

    def test_shutdown_answers_before_stopping(self):
        with patch.object(module, 'active_jobs', return_value=[]):
            self.assertEqual(self.call_json('/api/desktop/shutdown', {}), (200, {'ok': True}))
        self.thread.join(5)
        self.assertFalse(self.thread.is_alive())

    def test_graph_validates_and_starts_a_job(self):
        self.assertEqual(self.call_json('/api/desktop/graph', raw=b'x' * 16384), (400, {'error': 'Pedido inválido.'}))
        self.assertEqual(self.call_json('/api/desktop/graph', {'other': 1}), (400, {'error': "'run_dir'"}))
        started = []
        with tempfile.TemporaryDirectory() as directory, \
             patch.object(module, 'results_directory', return_value=Path(directory)), \
             patch.object(module, 'graph_worker', lambda job_id, command: started.append((job_id, command))), \
             patch.dict(module.jobs, {}, clear=True):
            with patch.object(module, 'active_jobs_unlocked', return_value=['busy']):
                self.assertEqual(self.call_json('/api/desktop/graph', {'run_dir': directory}),
                                 (400, {'error': 'Aguarde os trabalhos ativos antes de construir o grafo.'}))
            with patch.object(module, 'active_jobs_unlocked', return_value=[]):
                status, payload = self.call_json('/api/desktop/graph', {'run_dir': directory})
                job = module.jobs[payload['job_id']]
        self.assertEqual(status, 200)
        self.assertEqual(payload['output'], str(module.ROOT / 'results' / 'desktop-graphs' / payload['job_id']))
        self.assertEqual(job['action'], 'graph_build')
        for _ in range(50):
            if started:
                break
            threading.Event().wait(0.05)
        self.assertEqual(started[0][1][-4:], ['--run-dir', directory, '--output-root', payload['output']])

    def test_import_validates_the_request(self):
        self.assertEqual(self.call_json('/api/desktop/import', raw=b'x' * 16384), (400, {'error': 'Pedido de importação inválido.'}))
        status, payload = self.call_json('/api/desktop/import', {'sample': '../x', 'r1': '/mnt/c/a.fq', 'r2': '/mnt/c/b.fq'})
        self.assertEqual(status, 400)
        with tempfile.NamedTemporaryFile(suffix='.fastq') as outside:
            status, payload = self.call_json('/api/desktop/import', {'sample': 'S1', 'single': True, 'r1': outside.name})
        self.assertEqual(status, 400)
        self.assertIn('/mnt', payload['error'])

    def test_other_posts_reach_the_panel(self):
        with patch.object(module.DashboardHandler, 'do_POST', lambda handler: module.json_response(handler, 299, {'panel': handler.path})):
            self.assertEqual(self.call_json('/api/other', {}), (299, {'panel': '/api/other'}))


if __name__ == '__main__':
    unittest.main()

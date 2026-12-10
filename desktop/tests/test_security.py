# SPDX-License-Identifier: GPL-3.0-or-later
"""Exercise the real authenticated handler using non-biological HTTP fixtures."""
import importlib.util
from pathlib import Path
import sys
import threading
import unittest
import urllib.request
import urllib.error
import tempfile
import io
import json
import hmac
import hashlib
from http.server import ThreadingHTTPServer
from unittest.mock import patch

spec = importlib.util.spec_from_file_location('desktop_server', Path(__file__).parents[1] / 'linux/server.py')
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)

class SecurityTests(unittest.TestCase):
    def setUp(self):
        self.server = ThreadingHTTPServer(('127.0.0.1', 0), module.DesktopHandler)
        self.server.session_token = 'a' * 64
        self.server.origin = f'http://127.0.0.1:{self.server.server_port}'
        self.thread = threading.Thread(target=self.server.serve_forever)
        self.thread.start()

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join()

    def request(self, route, **headers):
        return urllib.request.urlopen(urllib.request.Request(self.server.origin + route, headers=headers))

    def test_no_secret_is_forbidden(self):
        with self.assertRaises(urllib.error.HTTPError) as error:
            self.request('/api/desktop/health')
        self.assertEqual(error.exception.code, 403)

    def test_valid_session(self):
        with self.request('/api/desktop/health', **{'X-GeneIn-Session': 'a'*64}) as response:
            self.assertEqual(response.status, 200)
            self.assertIn('frame-ancestors', response.headers['Content-Security-Policy'])

    def test_security_headers_match_the_motor_session(self):
        # Achado #25: same framing, base and form rules as scripts/dashboard/session.py of the Motor.
        for headers in ({'X-GeneIn-Session': 'a'*64}, {}):
            try:
                response = self.request('/api/desktop/health', **headers)
            except urllib.error.HTTPError as error:
                response = error
            with response:
                self.assertEqual(response.headers['X-Frame-Options'], 'DENY')
                policy = response.headers['Content-Security-Policy']
                for directive in ("frame-ancestors 'none'", "base-uri 'none'", "form-action 'self'", "object-src 'none'"):
                    self.assertIn(directive, policy)

    def test_challenge_proves_the_server_without_receiving_the_secret(self):
        nonce = 'b'*64
        with self.request('/api/desktop/challenge?nonce='+nonce) as response:
            proof = json.load(response)['proof']
        expected = hmac.new(('a'*64).encode(), ('genein-desktop-v1:'+nonce).encode(), hashlib.sha256).hexdigest()
        self.assertEqual(proof, expected)

    def test_ack_route_persists_import_review_without_deleting_legacy_files(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            stage = root/'data/raw/.desktop-import-legacy'
            stage.mkdir(parents=True)
            (stage/'legacy.fastq.gz').write_bytes(b'preserve')
            with patch.object(module, 'ROOT', root), patch.object(module, 'RECOVERED', [{'id':'legacy'}]):
                request = urllib.request.Request(self.server.origin+'/api/desktop/ack-interrupted', data=b'{}', headers={'X-GeneIn-Session':'a'*64, 'Content-Type':'application/json'}, method='POST')
                with urllib.request.urlopen(request) as response:
                    result = json.load(response)
                self.assertTrue(result['ok'])
                self.assertEqual(module.RECOVERED, [])
                self.assertEqual(len(result['review_directories']), 1)
                self.assertEqual((Path(result['review_directories'][0])/'legacy.fastq.gz').read_bytes(), b'preserve')

    def test_ack_permission_failure_is_a_warning_and_health_stays_available(self):
        with patch.object(module,'acknowledge_import_reviews',side_effect=PermissionError('review folder is read-only')),patch.object(module,'RECOVERED',[{'id':'old'}]):
            request=urllib.request.Request(self.server.origin+'/api/desktop/ack-interrupted',data=b'{}',headers={'X-GeneIn-Session':'a'*64},method='POST')
            with urllib.request.urlopen(request) as response:
                result=json.load(response)
            self.assertTrue(result['ok']);self.assertEqual(len(result['warnings']),1)
            with self.request('/api/desktop/health',**{'X-GeneIn-Session':'a'*64}) as response:
                health=json.load(response)
            self.assertIn('warning',health['interrupted'][0])

    def test_foreign_origin_and_host_are_forbidden(self):
        for extra in ({'Origin': 'https://attacker.invalid'}, {'Host': 'attacker.invalid'}, {'Sec-Fetch-Site': 'cross-site'}):
            with self.assertRaises(urllib.error.HTTPError) as error:
                self.request('/api/desktop/health', **{'X-GeneIn-Session': 'a'*64, **extra})
            self.assertEqual(error.exception.code, 403)

    def test_browser_artifact_has_safe_return_navigation_and_original_download(self):
        with tempfile.TemporaryDirectory() as directory:
            artifact = Path(directory) / 'report.md'
            original = b'<script>alert("artifact")</script>\nscientific evidence\n'
            artifact.write_bytes(original)
            headers = {'X-GeneIn-Session': 'a'*64, 'Sec-Fetch-Mode': 'navigate'}
            with patch.object(module, 'resolve_history_file', return_value=artifact):
                with self.request('/api/history/file?run=run-test&type=report', **headers) as response:
                    page = response.read().decode()
                    self.assertIn('/#/results?run=run-test', page)
                    self.assertIn('Voltar aos resultados', page)
                    self.assertIn('&lt;script&gt;', page)
                    self.assertNotIn('<script>', page)
                with self.request('/api/history/file?run=run-test&type=report&download=1', **headers) as response:
                    self.assertEqual(response.read(), original)
                    self.assertIn('attachment', response.headers['Content-Disposition'])

    def test_invalid_batch_manifest_is_rejected_with_line_errors(self):
        invalid = {'valid': False, 'errors': [{'row': 2, 'errors': ['arquivo inexistente'], 'sample_id': 'test'}]}
        request = urllib.request.Request(self.server.origin+'/api/evidence/manifests/import',
            data=json.dumps({'content': 'synthetic manifest'}).encode(),
            headers={'X-GeneIn-Session': 'a'*64, 'Content-Type': 'application/json'}, method='POST')
        with patch.object(module.EVIDENCE_SERVICE, 'import_manifest', return_value=invalid):
            with self.assertRaises(urllib.error.HTTPError) as error:
                urllib.request.urlopen(request)
            self.assertEqual(error.exception.code, 400)
            self.assertIn('Linha 2: arquivo inexistente', json.load(error.exception)['error'])

    def test_html_artifact_downloads_instead_of_executing_in_application_origin(self):
        with tempfile.TemporaryDirectory() as directory:
            artifact = Path(directory) / 'qc.html'
            artifact.write_text('<script>artifact</script>')
            headers = {'X-GeneIn-Session': 'a'*64, 'Sec-Fetch-Mode': 'navigate'}
            with patch.object(module, 'resolve_history_file', return_value=artifact):
                with self.request('/api/history/file?run=run-test&type=qc_html', **headers) as response:
                    self.assertIn('attachment', response.headers['Content-Disposition'])

    def test_artifact_stream_preserves_content_and_unicode_filename(self):
        class Response:
            def __init__(self):
                self.wfile = io.BytesIO()
                self.headers = {}
            def send_response(self, code):
                self.status = code
            def send_header(self, name, value):
                self.headers[name] = value
            def end_headers(self):
                pass
        with tempfile.TemporaryDirectory() as directory:
            artifact = Path(directory) / 'resultado ação.tsv'
            content = b'artificial-output\t123\n' * 100000
            artifact.write_bytes(content)
            response = Response()
            module.stream_file(response, artifact, 'text/tab-separated-values', download=True)
            self.assertEqual(response.wfile.getvalue(), content)
            self.assertEqual(int(response.headers['Content-Length']), len(content))
            self.assertIn('%C3%A7', response.headers['Content-Disposition'])

if __name__ == '__main__':
    unittest.main()

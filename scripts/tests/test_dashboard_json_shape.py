# SPDX-License-Identifier: GPL-3.0-or-later
"""Corpo JSON com forma errada recebe 400, não 500 (achado C7 da caçada de 10/12/2026).

``[]``, ``null`` e ``123`` são JSON válido mas não são objetos; ``action`` e ``rows``
com tipo errado também caíam em AttributeError/TypeError e no "Erro interno".
Usa o handler real com o serviço de manifestos real numa pasta temporária.
"""
import http.client
import json
import sys
import tempfile
import threading
import unittest
from http.server import ThreadingHTTPServer
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts" / "lib"))
sys.path.insert(0, str(ROOT / "scripts" / "evidence"))

from evidence_dashboard import EvidenceDashboardService  # noqa: E402
from scripts.dashboard import handler  # noqa: E402

TOKEN = "f" * 64
ROUTES = (
    "/api/evidence/config/validate", "/api/evidence/manifests/validate", "/api/evidence/manifests/save",
    "/api/evidence/manifests/import", "/api/evidence/run", "/api/host-index/validate", "/api/config/env",
    "/api/history/rerun", "/api/run",
)


class JsonShapeTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        patcher = patch.object(handler, "EVIDENCE_SERVICE", EvidenceDashboardService(Path(self.temp.name)))
        patcher.start()
        self.addCleanup(patcher.stop)
        self.server = ThreadingHTTPServer(("127.0.0.1", 0), handler.DashboardHandler)
        self.server.dashboard_token = TOKEN
        self.port = self.server.server_address[1]
        thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        thread.start()
        self.addCleanup(thread.join)
        self.addCleanup(self.server.server_close)
        self.addCleanup(self.server.shutdown)

    def post(self, path: str, body: str) -> int:
        connection = http.client.HTTPConnection("127.0.0.1", self.port, timeout=5)
        try:
            connection.request("POST", path, body=body.encode("utf-8"),
                               headers={"Host": f"127.0.0.1:{self.port}", "Cookie": f"genein_session={TOKEN}",
                                        "Content-Type": "application/json"})
            response = connection.getresponse()
            response.read()
            return response.status
        finally:
            connection.close()

    def test_json_that_is_not_an_object_is_refused(self):
        for route in ROUTES:
            for body in ("[]", "null", "123", '"texto"'):
                with self.subTest(route=route, body=body):
                    self.assertEqual(self.post(route, body), 400)

    def test_fields_with_the_wrong_type_are_refused(self):
        self.assertEqual(self.post("/api/run", '{"action": ["x"]}'), 400)
        self.assertEqual(self.post("/api/evidence/manifests/validate", '{"rows": [1, 2]}'), 400)
        self.assertEqual(self.post("/api/evidence/manifests/save", '{"rows": ["a"]}'), 400)


if __name__ == "__main__":
    unittest.main()

# SPDX-License-Identifier: GPL-3.0-or-later
"""Achado #4 do parecer de 10/12/2026: manifesto de lote inválido não é "importado".

O handler real responde 400 com os erros por linha, em vez de 200 sem
``manifest_id`` (que a interface mostrava como "Manifesto importado: undefined").
O serviço de manifestos é o real, numa pasta temporária com FASTQs sintéticos.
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

TOKEN = "e" * 64
HEADER = "batch_id\tsample_id\trole\tlibrary_mode\tumi_mode\tr1\tr2\texpected_target\n"


class ManifestImportHttpTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        raw = self.root / "data" / "raw"
        raw.mkdir(parents=True)
        (raw / "a_R1.fastq").write_text("@t/1\nACGT\n+\nIIII\n", encoding="utf-8")
        (raw / "a_R2.fastq").write_text("@t/2\nACGT\n+\nIIII\n", encoding="utf-8")
        service = EvidenceDashboardService(self.root)
        patcher = patch.object(handler, "EVIDENCE_SERVICE", service)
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

    def post(self, content: str):
        connection = http.client.HTTPConnection("127.0.0.1", self.port, timeout=5)
        try:
            connection.request("POST", "/api/evidence/manifests/import", body=json.dumps({"content": content}),
                               headers={"Host": f"127.0.0.1:{self.port}", "Cookie": f"genein_session={TOKEN}",
                                        "Content-Type": "application/json"})
            response = connection.getresponse()
            return response.status, json.loads(response.read())
        finally:
            connection.close()

    def test_invalid_manifest_is_refused_with_line_errors(self):
        status, body = self.post(HEADER + "lote\tamostra\tsample\tshotgun\tnone\t"
                                 "data/raw/nao_existe_R1.fastq\tdata/raw/nao_existe_R2.fastq\t\n")
        self.assertEqual(status, 400)
        self.assertFalse(body["valid"])
        self.assertNotIn("manifest_id", body)
        self.assertTrue(body["error"].startswith("Linha "), body["error"])
        self.assertFalse(list((self.root / "data" / "manifests").glob("*.tsv")))

    def test_valid_manifest_is_still_imported(self):
        status, body = self.post(HEADER + "lote\tamostra\tsample\tshotgun\tnone\t"
                                 "data/raw/a_R1.fastq\tdata/raw/a_R2.fastq\t\n")
        self.assertEqual(status, 200)
        self.assertTrue(body["valid"])
        self.assertTrue((self.root / "data" / "manifests" / f"{body['manifest_id']}.tsv").is_file())


if __name__ == "__main__":
    unittest.main()

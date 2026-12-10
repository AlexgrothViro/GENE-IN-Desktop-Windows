# SPDX-License-Identifier: GPL-3.0-or-later
"""Conexão que promete um corpo e não o envia não prende a thread do painel (achado C14, 10/12/2026).

O handler tem tempo-limite de socket (``DashboardHandler.timeout``); aqui ele é
reduzido a 1 s e o servidor real precisa fechar a conexão parada.
"""
import socket
import threading
import unittest
from http.server import ThreadingHTTPServer
from pathlib import Path
import sys
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts" / "lib"))
sys.path.insert(0, str(ROOT / "scripts" / "evidence"))

from scripts.dashboard import handler  # noqa: E402

TOKEN = "d" * 64


class SocketTimeoutTests(unittest.TestCase):
    def test_handler_declares_a_socket_timeout(self):
        self.assertIsInstance(handler.DashboardHandler.timeout, (int, float))
        self.assertGreater(handler.DashboardHandler.timeout, 0)

    def test_stalled_body_is_dropped(self):
        with patch.object(handler.DashboardHandler, "timeout", 1):
            server = ThreadingHTTPServer(("127.0.0.1", 0), handler.DashboardHandler)
            server.dashboard_token = TOKEN
            port = server.server_address[1]
            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()
            try:
                client = socket.create_connection(("127.0.0.1", port), timeout=5)
                request = (f"POST /api/run HTTP/1.1\r\nHost: 127.0.0.1:{port}\r\n"
                           f"Cookie: genein_session={TOKEN}\r\nContent-Type: application/json\r\n"
                           "Content-Length: 100\r\n\r\n{\"a\":")
                client.sendall(request.encode("ascii"))
                try:
                    data = client.recv(4096)
                except ConnectionResetError:
                    data = b""
                except socket.timeout:
                    self.fail("o servidor manteve a conexão parada aberta por mais de 5 s")
                finally:
                    client.close()
                self.assertNotIn(b"200 OK", data)
            finally:
                server.shutdown()
                server.server_close()
                thread.join()


if __name__ == "__main__":
    unittest.main()

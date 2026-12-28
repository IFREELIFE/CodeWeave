from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import http.client
import json
import socket
import tempfile
import threading
import time
import unittest
import uvicorn
from api import create_app


class Orders(unittest.TestCase):
    def serve(self, path, step):
        with socket.socket() as sock:
            sock.bind(("127.0.0.1", 0))
            server = uvicorn.Server(uvicorn.Config(create_app(path), log_level="error", ws="none"))
            thread = threading.Thread(target=server.run, kwargs={"sockets": [sock]}, daemon=True)
            thread.start()

            def call(key=None, units=None):
                conn = http.client.HTTPConnection("127.0.0.1", sock.getsockname()[1], timeout=8)
                try:
                    if key is None:
                        conn.request("GET", "/stock")
                    else:
                        conn.request("POST", "/take", json.dumps(dict(order=key, units=units)),
                                     {"Content-Type": "application/json"})
                    response = conn.getresponse()
                    return response.status, json.loads(response.read())
                finally:
                    conn.close()

            try:
                for _ in range(200):
                    if server.started:
                        break
                    time.sleep(0.025)
                self.assertTrue(server.started)
                step(call)
            finally:
                server.should_exit = True
                thread.join(6)
                self.assertFalse(thread.is_alive())

    def test_recovery(self):
        def first(call):
            self.assertEqual(call("invalid", True)[0], 422)
            with ThreadPoolExecutor(2) as pool:
                results = list(pool.map(lambda _: call("r1", 5), range(2)))
            self.assertEqual(results, [(200, {"left": 3})] * 2)
            self.assertEqual(call("r1", 2)[0], 409)
            self.assertEqual(call("r2", 4)[0], 409)

        def restart(call):
            self.assertEqual(call("r2", 3), (200, {"left": 0}))
            self.assertEqual(call("r1", 5), (200, {"left": 3}))
            self.assertEqual(call(), (200, {"left": 0}))

        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "ledger.sqlite"
            self.serve(path, first)
            self.serve(path, restart)


if __name__ == "__main__":
    unittest.main()

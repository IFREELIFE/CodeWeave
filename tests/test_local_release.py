"""Local release drill. Stage two built zipapps, then restore the original bytes."""
from contextlib import contextmanager
from concurrent.futures import ThreadPoolExecutor
import hashlib
import http.client
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import zipapp

APP = r'''
import hashlib
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
from pathlib import Path
import sys

revision = hashlib.sha256(Path(sys.argv[0]).read_bytes()).hexdigest()


class Status(BaseHTTPRequestHandler):
    def do_GET(self):
        body = json.dumps(dict(revision=revision, ok=self.path == "/health" or EXACT)).encode()
        self.send_response(200)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


with HTTPServer(("127.0.0.1", 0), Status) as server:
    server.timeout = 6
    print(json.dumps(server.server_port), flush=True)
    for _ in range(2):
        server.handle_request()
'''


@contextmanager
def run_build(path, expected):
    if hashlib.sha256(path.read_bytes()).hexdigest() != expected:
        raise ValueError("unexpected artifact")
    with tempfile.TemporaryFile() as trace:
        proc = subprocess.Popen([sys.executable, "-I", "-B", path], cwd=path.parent,
                                stdout=subprocess.PIPE, stderr=trace)
        reader = ThreadPoolExecutor(max_workers=1)
        try:
            port = json.loads(reader.submit(proc.stdout.readline).result(timeout=10))

            def probe(endpoint):
                con = http.client.HTTPConnection("127.0.0.1", port, timeout=4)
                try:
                    con.request("GET", endpoint)
                    res = con.getresponse()
                    data = json.loads(res.read())
                    if res.status != 200 or data["revision"] != expected:
                        raise AssertionError("running revision")
                    return data["ok"]
                finally:
                    con.close()
            yield probe
            if proc.wait(timeout=10):
                raise AssertionError("unclean shutdown")
        finally:
            if proc.poll() is None:
                proc.terminate()
                proc.wait(timeout=5)
            reader.shutdown(wait=True)
            proc.stdout.close()


class LocalRelease(unittest.TestCase):
    def test_restore_original_after_healthy_bad_build(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / "source"
            source.mkdir()
            builds = []
            for name, exact in (("baseline", "qty <= balance"), ("candidate", "qty < balance")):
                artifact = root / (name + ".pyz")
                logic = "qty = balance = 1\n" + APP.replace("EXACT", "(" + exact + ")")
                (source / "__main__.py").write_text(logic, encoding="utf8")
                zipapp.create_archive(source, target=artifact)
                builds.append((artifact, hashlib.sha256(artifact.read_bytes()).hexdigest()))
            for index in (0, 1, 0):
                with run_build(*builds[index]) as probe:
                    self.assertTrue(probe("/health"))
                    self.assertEqual(probe("/stock/exact"), index == 0)
            with self.assertRaises(ValueError):
                with run_build(builds[1][0], builds[0][1]):
                    self.fail("unverified artifact ran")

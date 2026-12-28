import json
import runpy
import subprocess
import sys
import unittest

from doctor import ROOT

SCRIPT = ROOT / "skills/delivery-pipeline/scripts/runtime_evidence.py"
tools = runpy.run_path(str(SCRIPT))
record = """INSTRUMENTATION_STATUS: class=sample.Check
INSTRUMENTATION_STATUS: numtests=1
INSTRUMENTATION_STATUS: test=stock
INSTRUMENTATION_STATUS_CODE: {}
"""
sample = record.format(1) + record.format(0) + "OK (1 test)\nINSTRUMENTATION_CODE: -1\n"


class Runtime(unittest.TestCase):
    def test_instrumentation(self):
        self.assertEqual(tools["android"](sample), 1)
        for invalid in (sample.replace("CODE: 0", "CODE: -3"), sample.replace("CODE: 0", "CODE: -2"),
                        sample.replace("CODE: -1", "CODE: 0"), sample.replace("numtests=1", "numtests=2"),
                        sample + sample, sample.split("OK")[0], "OK (1 test)", sample + "INSTRUMENTATION_FAILED"):
            self.assertEqual(tools["android"](invalid), 0)

    def test_compose(self):
        row = dict(Project="demo", Image="api:1", Service="api", State="running", Health="healthy")
        check = tools["compose"]
        services = [("api", "api:1")]
        self.assertEqual(check(json.dumps([row]), "demo", services), 1)
        self.assertEqual(check(json.dumps(row), "demo", services), 1)
        for change in (dict(Health=""), dict(State="exited"), dict(Image="api:old"), dict(Project="prod")):
            self.assertFalse(check(json.dumps([{**row, **change}]), "demo", services))
        self.assertFalse(check(json.dumps([row, row]), "demo", services))
        self.assertFalse(check(json.dumps([row]), "demo", [*services, ("db", "db:1")]))

    def test_exit_code_blocks_pass_and_text_is_private(self):
        for code in (0, 1):
            res = subprocess.run([sys.executable, "-I", "-B", SCRIPT, "android", "--exit-code", str(code)],
                                 input=sample.encode(), capture_output=True, timeout=10)
            self.assertEqual(res.returncode, code)
            self.assertNotIn(b"sample.Check", res.stdout + res.stderr)

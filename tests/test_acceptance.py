"""Acceptance checks must not turn missing, stale, failed or skipped evidence green."""
import json
from pathlib import Path
import runpy
import shutil
import subprocess
import sys
import tempfile
import unittest

from doctor import ROOT

TOOL = ROOT / "skills/project-acceptance/scripts/assess.py"
assess = runpy.run_path(str(TOOL))["assess"]


class Acceptance(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.xml = self.root / "report.xml"
        self.plan = {"revision": "v1", "checks": {
            "api": {"minimum": 1, "kind": "integration", "source": "junit"},
            "page": {"minimum": 1, "kind": "chrome", "source": "summary"}}}
        self.result = {"revision": "v1", "checks": {
            "api": {"kind": "integration", "evidence": "run-11", "exit_code": 0},
            "page": {"kind": "chrome", "evidence": "private-text", "passed": 1, "skipped": 0, "failed": 0}}}
        self.xml.write_text('<testsuites><testcase name="x"/></testsuites>')

    def check(self):
        return assess(self.plan, self.result, {"api": self.xml})

    def test_independent_reports_and_locators(self):
        raw = self.xml.read_text()
        other = self.root / "browser.xml"
        other.write_text(raw)
        self.plan["checks"]["page"]["source"] = "junit"
        self.result["checks"]["page"] = dict(kind="chrome", evidence="other", exit_code=0)
        with self.assertRaises(ValueError):
            assess(self.plan, self.result, {"api": self.xml, "page": other})
        other.write_text(raw.replace('name="x"', 'name="y"'))
        self.assertTrue(assess(self.plan, self.result, {"api": self.xml, "page": other})["ok"])
        self.result["checks"]["page"]["evidence"] = "run-11"
        with self.assertRaises(ValueError):
            assess(self.plan, self.result, {"api": self.xml, "page": other})

    def test_node_without_statistics(self):
        self.result["checks"]["api"]["kind"] = self.plan["checks"]["api"]["kind"] = "node"
        with self.assertRaises(ValueError):
            self.check()

    def test_partial_totals(self):
        self.xml.write_text('<testsuites><testcase name="leaf"/><!-- tests 2 --><!-- pass 1 --></testsuites>')
        with self.assertRaises(ValueError):
            self.check()

    def test_nested_and_flat(self):
        self.assertEqual(self.check()["passed_checks"], 2)
        self.xml.write_text('<testsuites xmlns="urn:example" tests="1"><testsuite tests="1">'
                            '<testcase name="one"><system-out>private</system-out></testcase>'
                            '</testsuite></testsuites>')
        self.assertTrue(self.check()["ok"])

    def test_missing_or_stale(self):
        self.assertFalse(assess(self.plan, self.result)["ok"])
        self.result["revision"] = "other"
        self.assertEqual(self.check()["passed_checks"], 0)
        self.result["revision"] = "v1"
        self.result["checks"]["extra"] = self.result["checks"].pop("page")
        report = self.check()
        self.assertFalse(report["ok"])
        self.assertEqual(report["unexpected"], ["extra"])
        self.assertEqual(report["checks"]["page"]["issues"], ["missing"])

    def test_invalid_summaries(self):
        for issue, data in [("skipped", {"skipped": 1}), ("failed", {"failed": 1}),
                            ("evidence", {"evidence": " "}), ("kind", {"kind": "simulation"}),
                            ("insufficient", {"passed": 0})]:
            original = self.result["checks"]["page"]
            self.result["checks"]["page"] = {**original, **data}
            self.assertEqual(self.check()["checks"]["page"]["issues"], [issue])
            self.result["checks"]["page"] = original
        for n in [True, -1, "2", 2.0, None]:
            self.result["checks"]["page"]["passed"] = n
            with self.assertRaises(ValueError):
                self.check()

    def test_fail_skip_error_are_not_success(self):
        self.xml.write_text('<testsuite tests="4" failures="1" errors="1" skipped="1">'
                            '<testcase name="pass"/><testcase name="skip"><skipped/></testcase>'
                            '<testcase name="bug"><failure>private</failure></testcase>'
                            '<testcase name="err"><error/></testcase></testsuite>')
        report = self.check()
        self.assertFalse(report["ok"])
        self.assertEqual(report["checks"]["api"], dict(issues=["failed", "skipped"], passed=1, failed=2, skipped=1))

    def test_malformed_reports(self):
        for xml in ['<testsuite/>', '<testsuite tests="2"><testcase name="x"/></testsuite>',
                    '<testsuite disabled="1"><testcase name="ok"/></testsuite>',
                    '<testsuite status="failed"><testcase name="ok"/></testsuite>',
                    '<testsuite success="false"><testcase name="ok"/></testsuite>',
                    '<testsuite><testcase name="ok" success="false"/></testsuite>',
                    '<testsuite><testcase name="ok" failures="1"/></testsuite>',
                    '<testsuite><testcase name="ok" failure="assertion"/></testsuite>',
                    '<testsuite><testcase name="ok" skipped="true"/></testsuite>',
                    '<testsuite><testcase name="ok"><system-out><failure/></system-out></testcase></testsuite>',
                    '<testsuite><testcase name="a"/><testcase name="a"/></testsuite>',
                    '<testsuite><testcase name="a" status="notrun"/></testsuite>',
                    '<testsuite><testcase name="a"><flakyFailure/></testcase></testsuite>',
                    '<testsuite><testcase name="a" result="failed"/></testsuite>',
                    '<!DOCTYPE testsuite><testsuite><testcase name="x"/></testsuite>']:
            self.xml.write_text(xml)
            with self.assertRaises(ValueError):
                self.check()

    def test_process_result_required(self):
        row = self.result["checks"]["api"]
        row.pop("exit_code")
        self.assertEqual(self.check()["checks"]["api"]["issues"], ["process"])
        for code in [False, "0", 1, -1, None]:
            row["exit_code"] = code
            self.assertFalse(self.check()["ok"])

    def test_real_node_outcomes(self):
        cases = [
            ("test('ok',()=>{})", True, 0),
            ("test.skip('deferred',()=>{})", False, 0),
            ("test.todo('wip')", False, 0),
            ("test('main',async t=>{await t.test('child',()=>{});t.skip('blocked')})", False, 0),
            ("test('main',async t=>{await t.test('child',()=>{});t.todo('pending')})", False, 0),
            ("test('bad',()=>{throw Error('red')})", False, 1),
            ("test('parent',async t=>{await t.test('ok',()=>{});throw Error('parent')})", False, 1),
            ("describe('suite',()=>{after(()=>{throw Error('teardown')});test('ok',()=>{})})", False, 1),
        ]
        for body, expected, code in cases:
            (self.root / "suite.mjs").write_text("import {after,describe,test} from 'node:test';" + body)
            p = subprocess.run(["node", "--test", "--test-reporter=junit", "suite.mjs"],
                               cwd=self.root, capture_output=True, timeout=20)
            self.assertEqual(p.returncode, code)
            self.xml.write_bytes(p.stdout)
            self.result["checks"]["api"]["exit_code"] = p.returncode
            report = self.check()
            self.assertEqual(report["ok"], expected, body)
            if not code and not expected:
                self.assertGreater(report["checks"]["api"]["skipped"], 0)
            if code:
                self.assertIn("process", report["checks"]["api"]["issues"])

    def test_run_totals_never_add_passes(self):
        report = ('<testsuites><testcase name="leaf"/><!-- tests 2 --><!-- pass 2 -->'
                  '<!-- fail 0 --><!-- skipped 0 --><!-- cancelled 0 --><!-- todo 0 --></testsuites>')
        self.xml.write_text(report)
        self.assertEqual(self.check()["checks"]["api"]["passed"], 1)
        for invalid in (report.replace("pass 2", "pass 1"), report.replace("<!-- todo 0 -->", ""),
                        report.replace("<!-- todo 0 -->", "<!-- todo 0 --><!-- todo 0 -->")):
            self.xml.write_text(invalid)
            with self.assertRaises(ValueError):
                self.check()

    def test_node_distinct_files(self):
        for name in ("a.mjs", "b.mjs"):
            (self.root / name).write_text("import test from 'node:test';test('same title',()=>{});")
        p = subprocess.run(["node", "--test", "--test-reporter=junit", "a.mjs", "b.mjs"],
                           cwd=self.root, capture_output=True, timeout=20, check=True)
        self.xml.write_bytes(p.stdout)
        self.result["checks"]["api"]["exit_code"] = p.returncode
        self.assertEqual(self.check()["checks"]["api"]["passed"], 2)
        self.xml.write_text('<testsuite><testcase file="a.mjs" name="x"/>'
                            '<testcase file="./a.mjs" name="x"/></testsuite>')
        with self.assertRaises(ValueError):
            self.check()

    def test_lab_copy_must_match(self):
        revision = runpy.run_path(str(ROOT / "scripts/accept-labs.py"))["revision"]
        source = ROOT / "tests/labs"
        with self.assertRaises(ValueError):
            revision(source)
        lab = shutil.copytree(source, self.root / "copy", ignore=shutil.ignore_patterns("node_modules"))
        (lab / "node_modules").mkdir()
        self.assertEqual(len(revision(lab)), 64)
        extra = lab / "extra.py"
        extra.write_text("extra")
        with self.assertRaises(ValueError):
            revision(lab)
        extra.unlink()
        fixture = lab / "run.py"
        fixture.write_bytes(b"!" + fixture.read_bytes()[1:])
        with self.assertRaises(ValueError):
            revision(lab)

    def test_cli_privacy_and_status(self):
        plan, results = self.root / "plan.json", self.root / "results.json"
        plan.write_text(json.dumps(self.plan))
        results.write_text(json.dumps(self.result))
        cmd = [sys.executable, "-I", "-B", TOOL, plan, results, "--junit", "api", self.xml]
        for status in (0, 1, 2):
            if status == 1:
                self.xml.write_text('<testsuite><testcase name="err"><error>private</error></testcase></testsuite>')
            if status == 2:
                plan.write_text('{"revision":"private","revision":"duplicate"}')
            p = subprocess.run(cmd, capture_output=True, timeout=10)
            self.assertEqual(p.returncode, status)
            self.assertNotIn(b"private", p.stdout + p.stderr)
            self.assertEqual(len(list(self.root.iterdir())), 3)

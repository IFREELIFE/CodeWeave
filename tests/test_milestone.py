"""Run a new local project through a handoff, follow-up implementation and acceptance."""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from doctor import ROOT

TOOLS = ROOT / "skills"
CREATE = TOOLS / "project-creation/scripts/check_target.py"
SCAN = TOOLS / "project-intelligence/scripts/inspect_project.py"
BASE = TOOLS / "project-continuity/scripts/baseline.py"
PROGRESS = TOOLS / "project-planning/scripts/progress.py"
MILESTONE = TOOLS / "project-acceptance/scripts/milestone.py"


def run(*args, expected=0):
    p = subprocess.run([sys.executable, "-I", "-B", "-X", "utf8", *args],
                       capture_output=True, timeout=15)
    if p.returncode != expected:
        raise AssertionError((p.returncode, p.stderr[-400:], p.stdout[-300:]))
    return json.loads(p.stdout) if p.stdout else None


class Milestone(unittest.TestCase):
    def git(self, *args):
        subprocess.run(["git", "--no-pager", "-c", "core.hooksPath=NUL", "-c", "commit.gpgsign=false",
                        "-c", "user.name=Demo", "-c", "user.email=demo@example.invalid", *args],
                       cwd=self.project, capture_output=True, timeout=12, check=True)

    def write(self, name, obj):
        (self.notes / name).write_text(json.dumps(obj), encoding="utf8")

    def snapshot(self):
        self.write("base", run(BASE, self.project, *self.files))
        return self.delta()

    def delta(self, expected=0):
        return run(BASE, self.project, *self.files, "--previous", self.notes / "base", expected=expected)

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.project = Path(tmp.name).resolve() / "demo"
        self.assertEqual(run(CREATE, self.project)["state"], "absent")
        self.project.mkdir()
        self.git("init", "-b", "main")
        self.notes = self.project / ".work"
        self.notes.mkdir()
        (self.project / ".gitignore").write_text(".work/\n")
        (self.project / "package.json").write_text('{"type":"module"}')
        self.files = ["stock.mjs", "test.mjs", "package.json"]
        self.src = self.project / self.files[0]
        self.src.write_text("export const allowed = n => n > 0 && n < 5;\n")
        self.suite = self.project / self.files[1]
        self.suite.write_text("import test from 'node:test'; import assert from 'node:assert/strict';"
                              "import {allowed} from './stock.mjs';"
                              "test('reject',()=>assert.equal(allowed(6),false));\n")
        self.report = self.notes / "report.xml"
        self.command = [MILESTONE, self.project, *(self.notes / k for k in ("base", "tasks", "plan", "result")),
                        "--files", *self.files, "--max-age-days", "3", "--junit", "stock", self.report]
        self.commit()

    def commit(self):
        self.git("add", ".gitignore", *self.files)
        self.git("commit", "-m", "demo")
        self.rev = self.snapshot()["revision"]

    def freeze(self):
        digest = subprocess.check_output([sys.executable, "-I", "-B", MILESTONE, "--freeze",
                                          self.notes / "tasks", self.notes / "plan",
                                          "--max-age-days", "3"], timeout=10).decode().strip()
        if "--policy-sha256" in self.command:
            self.command = self.command[:self.command.index("--policy-sha256")]
        self.command.extend(["--policy-sha256", digest])

    def collect(self, minimum=1, expected=0, *, requirements=(), waiting=False, mixed=False):
        rules = {"stock": dict(kind="node", minimum=minimum, source="junit")}
        if mixed:
            rules["page"] = dict(kind="simulation", minimum=1, source="summary")
        self.write("plan", dict(revision=self.rev, checks=rules))
        self.tasks = dict(inventory=dict(state="active", needs=[], files=self.files, checks=list(rules),
                                         requirements=list(requirements)))
        if waiting:
            self.tasks["inventory"]["needs"] = ["review"]
            self.tasks["review"] = dict(state="blocked", files=["stock.mjs"], needs=[], checks=["stock"],
                                        reason="missing evidence")
        self.write("tasks", self.tasks)
        self.freeze()
        approved = self.command[-1]
        p = subprocess.run(["node", "--test", "--test-reporter=junit", "test.mjs"],
                           cwd=self.project, capture_output=True, timeout=15)
        self.assertEqual(p.returncode, expected)
        self.report.write_bytes(p.stdout)
        self.assertEqual(self.delta()["revision"], self.rev)
        stamp = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        self.result = dict(revision=self.rev, checks={
            "stock": dict(kind="node", exit_code=p.returncode, evidence="node-run", executed_at=stamp,
                          policy_sha256=approved, report_sha256=hashlib.sha256(p.stdout).hexdigest())})
        if mixed:
            self.result["checks"]["page"] = dict(kind="simulation", evidence="sample-run", passed=1,
                                                  failed=0, skipped=0, executed_at=stamp, policy_sha256=approved)
        self.write("result", self.result)
        if not expected:
            self.tasks["inventory"].update(state="verified", verified_at=stamp, verified_revision=self.rev,
                                           verified_policy_sha256=approved, evidence="node-run")
        self.write("tasks", self.tasks)

    def test_complete_then_resume(self):
        self.collect()
        self.assertTrue(run(*self.command)["ok"])
        report = run(SCAN, self.project)
        self.assertEqual(report["modules"][0]["stack_hints"], ["javascript"])
        self.assertEqual(run(CREATE, self.project, expected=2), None)
        with self.suite.open("a") as stream:
            stream.write("test('exact',()=>assert.equal(allowed(5),true));")
        self.write("delta", self.delta(expected=1))
        state = run(PROGRESS, self.notes / "tasks", "--delta", self.notes / "delta", "--max-age-days", "3")
        self.assertEqual(state["recheck"], ["inventory"])
        self.assertIn("workspace", run(*self.command, expected=1)["blockers"])
        self.rev = self.snapshot()["revision"]
        self.collect(2, expected=1)
        self.assertIn("checks", run(*self.command, expected=1)["blockers"])
        self.src.write_text("export const allowed = n => n > 0 && n <= 5;\n")
        self.commit()
        self.collect(2)
        final = run(*self.command)
        self.assertTrue(final["ok"])
        self.assertEqual(final["acceptance"]["checks"]["stock"]["passed"], 2)

    def test_revision_branch_and_undeclared_checks(self):
        self.collect()
        self.tasks["inventory"]["checks"] = ["other"]
        self.write("tasks", self.tasks)
        run(*self.command, expected=2)
        self.collect()
        self.git("switch", "-c", "other")
        outcome = run(*self.command, expected=1)
        self.assertIn("revision", outcome["blockers"])
        self.assertIn("workspace", outcome["blockers"])

    def test_report_replaced_or_expired(self):
        self.collect()
        original = self.report.read_bytes()
        self.report.write_bytes(original + b"\n")
        run(*self.command, expected=2)
        self.report.write_bytes(original)
        self.result["checks"]["stock"]["executed_at"] = "2000-01-01T00:00:00Z"
        self.write("result", self.result)
        outcome = run(*self.command, expected=1)
        self.assertEqual(outcome["evidence_issues"]["stock"], ["expired"])
        self.assertNotIn("node-run", str(outcome))

    def test_waiting_on_dependency_blocks_milestone(self):
        self.collect(waiting=True)
        outcome = run(*self.command, expected=1)
        self.assertEqual(outcome["blockers"], ["tasks"])
        self.assertEqual(outcome["progress"]["recheck"], ["inventory"])

    def test_policy_replaced(self):
        self.collect(minimum=2)
        run(*self.command, expected=1)
        plan = json.loads((self.notes / "plan").read_bytes())
        plan["checks"]["stock"]["minimum"] = 1
        self.write("plan", plan)
        run(*self.command, expected=2)

    def test_refrozen_requirements_cannot_reuse_previous_run(self):
        self.collect(requirements=["R02.v1"])
        self.assertTrue(run(*self.command)["ok"])
        before = (self.notes / "result").read_bytes()
        old = self.command[-1]
        self.tasks["inventory"]["requirements"] = ["R02.v2"]
        self.write("tasks", self.tasks)
        run(*self.command, expected=2)
        self.freeze()
        self.assertNotEqual(self.command[-1], old)
        self.assertEqual((self.notes / "result").read_bytes(), before)
        outcome = run(*self.command, expected=1)
        self.assertIn("policy", outcome["evidence_issues"]["stock"])
        self.assertIn("policy", outcome["progress"]["recheck_reasons"]["inventory"])
        self.assertFalse(outcome["ok"])
        new = self.command[-1]
        self.collect(requirements=["R02.v2"])
        self.assertEqual(self.command[-1], new)
        self.assertTrue(run(*self.command)["ok"])

    def test_legacy_records_require_retest(self):
        self.collect()
        self.tasks["inventory"].pop("verified_policy_sha256", None)
        self.result["checks"]["stock"].pop("policy_sha256", None)
        self.write("tasks", self.tasks)
        self.write("result", self.result)
        outcome = run(*self.command, expected=1)
        self.assertEqual(outcome["progress"]["recheck"], ["inventory"])
        self.assertEqual(outcome["evidence_issues"]["stock"], ["policy"])

    def test_progress_and_check_bindings_are_independent(self):
        self.collect()
        # A current result does not validate a stale task or its dependents.
        self.tasks["inventory"]["verified_policy_sha256"] = "0" * 64
        self.write("tasks", self.tasks)
        self.assertEqual(run(*self.command, expected=1)["blockers"], ["tasks"])
        self.tasks["panel"] = dict(self.tasks["inventory"], needs=["inventory"],
                                   verified_policy_sha256=self.command[-1])
        self.write("tasks", self.tasks)
        self.write("delta", self.delta())
        state = run(PROGRESS, self.notes / "tasks", "--delta", self.notes / "delta",
                    "--policy-sha256", self.command[-1])
        self.assertEqual(state["recheck_reasons"], {"inventory": ["policy"], "panel": ["dependency"]})

    def test_mixed_summary_and_junit_require_individual_bindings(self):
        self.collect(mixed=True)
        self.assertTrue(run(*self.command)["ok"])
        checks = self.result["checks"]
        approved = checks["stock"]["policy_sha256"]
        checks["stock"]["policy_sha256"] = "0" * 64
        self.write("result", self.result)
        stale = run(*self.command, expected=1)
        self.assertEqual(stale["blockers"], ["evidence_policy"])
        self.assertEqual(stale["evidence_issues"], {"stock": ["policy"]})
        checks["stock"]["policy_sha256"] = approved
        checks["page"].pop("policy_sha256")
        self.write("result", self.result)
        self.assertEqual(run(*self.command, expected=1)["evidence_issues"], {"page": ["policy"]})

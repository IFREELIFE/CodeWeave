import json
from datetime import datetime, timezone
import runpy
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from doctor import ROOT

SCRIPT = ROOT / "skills/project-planning/scripts/progress.py"
summarize = runpy.run_path(str(SCRIPT))["summarize"]


class Resume(unittest.TestCase):
    def test_framework_evidence(self):
        scan = runpy.run_path(str(ROOT / "skills/project-intelligence/scripts/inspect_project.py"))["inspect_project"]
        with tempfile.TemporaryDirectory() as t:
            p = Path(t).resolve()
            (p / "pyproject.toml").write_text('[project]\ndependencies=["fastapi[standard]>=0.1", "SQLAlchemy"]')
            (p / "requirements.txt").write_text("# django\npydantic>=2\n-r internal.txt\n")
            (p / "Cargo.toml").write_text('[package]\nname="x"\n[dependencies]\ntokio="1"\naxum="0.8"')
            (p / "package.json").write_text('{"dependencies":{"vue-router":"4","pinia":"3"}}')
            hints = scan(p)["modules"][0]["frameworks"]
            self.assertEqual(set(hints), {"Tokio", "Axum", "Vue Router", "Pinia", "FastAPI", "SQLAlchemy", "Pydantic"})

    def test_module_hints_and_safe_script_names(self):
        scan = runpy.run_path(str(ROOT / "skills/project-intelligence/scripts/inspect_project.py"))["inspect_project"]
        with tempfile.TemporaryDirectory() as t:
            p = Path(t).resolve()
            (p / "package.json").write_text('{"scripts":{"test":"secret body","private":"custom"}}')
            (p / "ui.vue").write_text('<script setup lang="ts"></script>')
            (p / "service").mkdir()
            (p / "service/Cargo.toml").write_text('[package]\nname="inventory"')
            web, service = scan(p)["modules"]
            self.assertEqual(web["stack_hints"], ["typescript", "vue"])
            self.assertEqual(service["stack_hints"], ["rust"])
            self.assertEqual(web["script_names"], ["test"])
            self.assertNotIn("secret", str(web))

    def setUp(self):
        self.graph = {
            "api": dict(state="verified", needs=[], files=["src/main.py"], evidence="test-12"),
            "client": dict(state="verified", needs=["api"], files=["web/a.ts"], evidence="test-13"),
            "web": dict(state="active", needs=["client"], files=["web/main.vue"]),
            "doc": dict(state="todo", needs=[], files=["guide.md"]),
            "deploy": dict(state="blocked", needs=["web"], files=["ci.yml"], reason="approval")}
        self.delta = dict(changes=[], conflicts=False, covered=["src/main.py", "web/a.ts", "web/main.vue"])

    def test_omitted_path_even_with_no_delta(self):
        self.delta["covered"].remove("src/main.py")
        result = summarize(self.graph, self.delta)
        self.assertEqual(result["missing_coverage"], ["src/main.py"])
        self.assertFalse(result["active"] or result["verified"])

    def test_change_propagates_only_downstream(self):
        self.assertEqual(summarize(self.graph, self.delta)["active"], ["web"])
        self.delta["changes"] = ["file:src/main.py"]
        result = summarize(self.graph, self.delta)
        self.assertEqual(result["recheck"], ["api", "client"])
        self.assertEqual(result["waiting"], ["web"])
        self.assertEqual(result["ready"], ["doc"])
        self.assertEqual(result["blocked"], ["deploy"])

    def test_unknown_scope(self):
        for delta in [None, dict(changes=[], conflicts=None), dict(changes=[], conflicts=True),
                      dict(changes=["branch"], conflicts=False), dict(changes=["file:outside"], conflicts=False)]:
            report = summarize(self.graph, {**self.delta, **delta} if delta else None)
            self.assertTrue(report["review_workspace"])
            self.assertFalse(report["verified"] or report["active"] or report["ready"])

    def test_bad_graph_and_evidence(self):
        for invalid in [dict(needs=["client"]), dict(needs=["bad"]), dict(files=["../secret"]),
                        dict(evidence=""), dict(state="done")]:
            with self.assertRaises(ValueError):
                summarize({**self.graph, "api": {**self.graph["api"], **invalid}}, self.delta)

    def test_expiry_propagates_without_losing_independent_work(self):
        now = datetime(2026, 1, 8, tzinfo=timezone.utc)
        self.delta["revision"] = "a" * 64
        for name in ("api", "client"):
            self.graph[name].update(verified_revision="a" * 64, verified_at="2026-01-01T00:00:00Z")
        run = lambda: summarize(self.graph, self.delta, max_age_days=7, now=now)
        self.assertEqual(run()["verified"], ["api", "client"])
        for value, reason in [("2025-12-31T23:59:59Z", "expired"), ("2026-01-08T00:00:01Z", "future"),
                              ("2026-02-31T00:00:00Z", "timestamp"), (None, "timestamp")]:
            self.graph["api"]["verified_at"] = value
            out = run()
            self.assertEqual(out["recheck_reasons"], {"api": [reason], "client": ["dependency"]})
            self.assertEqual(out["waiting"], ["web"])
            self.assertEqual(out["ready"], ["doc"])

    def test_revision_is_required_in_strict_mode(self):
        legacy = summarize(self.graph, self.delta, max_age_days=1)
        self.assertEqual(legacy["verified"], [])
        self.assertEqual(legacy["recheck_reasons"]["api"], ["revision", "timestamp"])
        self.delta["revision"] = "a" * 64
        self.graph["api"]["verified_revision"] = "b" * 64
        self.assertEqual(summarize(self.graph, self.delta)["recheck_reasons"]["api"], ["revision"])
        for invalid in (True, 0, -1, 1.2, 36501):
            with self.assertRaises(ValueError):
                summarize(self.graph, self.delta, max_age_days=invalid)

    def test_fresh_process(self):
        with tempfile.TemporaryDirectory() as t:
            p = Path(t) / "tasks.json"
            d = Path(t) / "delta.json"
            p.write_text(json.dumps(self.graph))
            d.write_text(json.dumps(self.delta))
            cmd = [sys.executable, "-I", "-B", SCRIPT, p, "--delta", d]
            out = subprocess.check_output(cmd, timeout=10)
            self.assertEqual(json.loads(out)["verified"], ["api", "client"])
            self.assertNotIn(b"test-12", out)
            self.assertEqual(json.loads(p.read_text()), self.graph)
            p.write_text('{"api":null,"api":{}}')
            self.assertEqual(subprocess.run(cmd, capture_output=True, timeout=10).returncode, 2)

"""Consumer impact and behavior preservation across two project revisions."""
import json
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile
import unittest

from doctor import ROOT

BATCH = ROOT / "skills/multi-repo-delivery/scripts/batches.py"
DIFF = ROOT / "skills/reference-project-development/scripts/compare.py"
compare = runpy.run_path(str(BATCH))["compare"]


class Refactor(unittest.TestCase):
    def setUp(self):
        self.old = {"db": [], "v1": ["db"], "sdk": ["v1"], "web": ["sdk"], "other": []}
        self.new = {"db": [], "v2": [], "sdk": ["v2"], "web": ["sdk"], "other": []}

    def test_removed_provider_and_new_path(self):
        result = compare(self.old, self.new, ["v1"], [("web", "db"), ("web", "v2")])
        self.assertEqual(result["batches"], [["v2"], ["sdk"], ["web"]])
        self.assertEqual(result["removed"], ["v1"])
        self.assertEqual(result["added"], ["v2"])
        self.assertEqual(result["changed_dependencies"], ["sdk"])
        self.assertEqual(result["changed_consumers"], ["db"])
        self.assertEqual(result["before_impact"], ["sdk", "v1", "web"])
        self.assertEqual(result["unaffected"], ["db", "other"])
        self.assertEqual(result["resolved"], [["web", "sdk", "v1", "db"]])
        self.assertEqual(result["violations"], [{"path": ["web", "sdk", "v2"], "existing": False}])

    def test_explicit_change_and_cycle(self):
        self.assertEqual(compare(self.old, self.old, ["sdk"])["batches"], [["sdk"], ["web"]])
        graph = {**self.new, "v2": ["sdk"]}
        result = compare(self.old, graph, forbidden=[("web", "sdk")])
        self.assertEqual(result["blocked"], ["sdk", "v2", "web"])
        self.assertTrue(result["violations"][0]["existing"])
        self.assertEqual(set(result["cycle_example"]), {"sdk", "v2"})

    def test_reordering_and_missing_input(self):
        first = {"app": ["b", "a"], "a": [], "b": []}
        second = {**first, "app": ["a", "b"]}
        self.assertEqual(compare(first, second)["batches"], [])
        for params in [dict(changed=["unknown"]), dict(forbidden=[("app", "missing")])]:
            with self.assertRaises(ValueError):
                compare(first, second, **params)
        with self.assertRaises(ValueError):
            compare(first, {"app": ["b"]})
        with self.assertRaises(ValueError):
            compare(self.old, self.new, forbidden=[("v1", "v2")])

    def test_long_graph_iterative(self):
        graph = {str(i): [str(i-1)] if i else [] for i in range(2500)}
        report = compare(graph, graph, ["0"], [("2499", "0")])
        self.assertEqual(len(report["batches"]), len(graph))
        self.assertEqual(len(report["violations"][0]["path"]), len(graph))

    def test_cli_forbidden_without_code_change(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "graph.json"
            p.write_text(json.dumps(self.old))
            result = subprocess.run([sys.executable, "-I", "-B", BATCH, p, "--before", p,
                                     "--forbid", "web", "db"], capture_output=True, timeout=10)
            self.assertEqual(result.returncode, 1)
            self.assertEqual(json.loads(result.stdout)["batches"], [])

    def transitions(self, before, after, changes, status):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for key, data in [("old", before), ("new", after), ("changes", changes)]:
                (root / key).write_text(json.dumps(data))
            result = subprocess.run([sys.executable, "-I", "-B", DIFF, "old", "new",
                                     "--transitions", "changes"], cwd=root, capture_output=True, timeout=8)
            self.assertEqual(result.returncode, status)
            self.assertNotIn(b"sensitive", result.stdout + result.stderr)
            if status != 2:
                return json.loads(result.stdout)

    def test_exact_transition_only(self):
        reviewed = {"case": {"before": 0, "after": "sensitive"}}
        self.assertEqual(self.transitions({"case": 0}, {"case": "sensitive"}, reviewed, 0)["matched"], ["case"])
        for actual in [{"case": 0}, {"case": True}, {"other": 1}]:
            self.assertEqual(self.transitions({"case": 0}, actual, reviewed, 1)["unmatched"], ["case"])
        result = self.transitions({"case": False}, {"case": "sensitive"}, reviewed, 1)
        self.assertEqual(result["changed"], ["case"])
        self.transitions({"case": 0}, {"case": "sensitive"}, {"case": {"after": "sensitive"}}, 2)

    def test_expected_change_cannot_hide_unrelated_regression(self):
        result = self.transitions({"a": 2, "b": 4, "c": 1}, {"b": 5, "a": 3, "d": 2},
                                  {"a": {"before": 2, "after": 3}}, 1)
        self.assertEqual(result, dict(missing=["c"], extra=["d"], changed=["b"], matched=["a"], unmatched=[]))

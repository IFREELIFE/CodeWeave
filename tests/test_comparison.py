import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import subprocess
import compare as c


class MatchedTrials(unittest.TestCase):
    def test_public_summary_recomputes(self):
        report = c.read(c.SUITE / "pilot.json")
        self.assertEqual(len(report["rows"]), 24)
        self.assertEqual(report["conditions"]["suite"], c.suite())
        for k, value in c.summarize(report["rows"]).items():
            self.assertEqual(report[k], value)

    def setUp(self):
        case = tempfile.TemporaryDirectory()
        self.addCleanup(case.cleanup)
        self.folder = Path(case.name) / "run"
        self.frozen = c.prepare(self.folder, c.ROOT, c.ROOT, 83, "fixture", "same", "offline")
        self.plan = c.verify_plan(self.folder, self.frozen)

    def test_paired_and_private(self):
        self.assertEqual(len(self.plan["jobs"]), 24)
        for trial in self.plan["jobs"]:
            text = (self.folder / trial["id"] / "prompt.txt").read_text("utf8")
            self.assertNotIn("judge.py", text)
            self.assertEqual("参考材料\n" in text, trial["arm"] != "A")
        with self.assertRaises(ValueError):
            c.prepare(self.folder, c.ROOT, c.ROOT, 83, "fixture", "same", "offline")

    def test_plan_or_input_drift(self):
        with self.assertRaises(ValueError):
            c.verify_plan(self.folder, "0" * 64)
        (self.folder / "0001/prompt.txt").write_bytes(b"changed")
        with self.assertRaises(ValueError):
            c.verify_plan(self.folder, self.frozen)

    def test_missing_and_seal(self):
        receipt = c.receipt(self.folder, self.plan)
        report = c.evaluate(self.folder, self.frozen, receipt)
        self.assertEqual(report["groups"]["A"]["graded"], 0)
        self.assertEqual(report["paired"]["C-A"]["n"], 0)
        self.assertIsNone(report["groups"]["A"]["metrics"]["fixes"]["total"])
        c.write(self.folder / "0001/answer.json", {})
        with self.assertRaisesRegex(ValueError, "交卷"):
            c.evaluate(self.folder, self.frozen, receipt)

    def test_bad_telemetry_and_duplicates(self):
        values = dict.fromkeys(c.METRICS)
        for item in (True, -1, "2", 2.5):
            with self.assertRaises(ValueError):
                c.validate_metrics(dict(values, elapsed_ms=item))
        c.validate_metrics(dict(values, fixes=0))
        with self.assertRaises(ValueError):
            json.loads('{"x": 1, "x": 2}', object_pairs_hook=c.unique)

    def test_grade_requires_real_checks(self):
        job = next(i for i in self.plan["jobs"] if i["case"] == "takeover")
        file = self.folder / job["id"] / "answer.json"
        c.write(file, {"lookup.py": "def resolve(*args): return 0"})
        with patch.object(c.subprocess, "run", return_value=subprocess.CompletedProcess([], 0, b"", b"")):
            self.assertEqual(c.grade(self.folder, job)["status"], "unverified")
        actual = c.grade(self.folder, job)
        self.assertEqual(actual["status"], "failed")
        self.assertLess(actual["checks"], 3)
        file.write_text(json.dumps({"lookup.py": """def resolve(rows, group, key, default=None):
    table = {(g,k): v for g,k,v in rows}
    while (group,key) not in table and group:
        group = group.rpartition('/')[0]
    return table.get((group,key),default)
"""}))
        self.assertEqual(c.grade(self.folder, job)["status"], "passed")

    def test_metrics_count_only_known_tools(self):
        events = [{"type": "item.completed", "item": {"type": kind}}
                  for kind in ("error", "reasoning", "command_execution", "agent_message")]
        events.append({"type": "turn.completed", "usage": {"input_tokens": 43}})
        stats = c.telemetry(events, 30)
        self.assertEqual(stats["tool_calls"], 1)
        self.assertEqual(stats["input_tokens"], 43)
        self.assertIsNone(stats["output_tokens"])
        events[0]["item"]["type"] = "unknown_event"
        self.assertIsNone(c.telemetry(events, 30)["tool_calls"])
        with self.assertRaises(ValueError):
            c.telemetry(events[:-1], 10)

    def test_pairs_exclude_incomplete(self):
        rows = [dict(case="sample", round=1, arm=a, metrics=dict.fromkeys(c.METRICS),
                     status=state, checks=n) for a, state, n in (
                         ("A", "failed", 1), ("B", "unverified", None), ("C", "passed", 3))]
        report = c.summarize(rows)
        self.assertEqual(report["paired"]["C-A"]["wins"], 1)
        self.assertEqual(report["paired"]["C-B"]["n"], 0)

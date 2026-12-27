"""Acceptance scenarios for personal engineering skills."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import yaml

from doctor import ROOT, practice_check
from route import suggest


class Selection(unittest.TestCase):
    def test_inventory(self):
        data = yaml.safe_load((ROOT / "tests/scenarios.yaml").read_text(encoding="utf8"))
        self.assertEqual(set(data), practice_check())
        for name, rows in data.items():
            for label, expected in (("include", True), ("exclude", False)):
                self.assertGreaterEqual(len(rows[label]), 2)
                for task in rows[label]:
                    with self.subTest(name=name, task=task):
                        actual = [row["primary"] for row in suggest(task, offline=True)]
                        self.assertEqual(name in actual, expected, actual)
                        self.assertNotIn("agent-reach", actual)
                        self.assertEqual(len(set(actual)), len(actual))
            self.assertEqual([r["primary"] for r in suggest("$" + name)], [name])


class Comparison(unittest.TestCase):
    def compare(self, a, b):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for name, data in zip(("a", "b"), (a, b)):
                (root / name).write_text(data, encoding="utf8")
            result = subprocess.run([sys.executable, "-I", "-B", "-X", "utf8",
                                     ROOT / "skills/reference-project-development/scripts/compare.py", "a", "b"],
                                    capture_output=True, cwd=root, timeout=8)
            self.assertEqual(sorted(p.name for p in root.iterdir()), ["a", "b"])
            return result

    def test_diff(self):
        p = self.compare('{"1":[true],"2":null,"4":"private"}', '{"1":[1],"3":null,"4":"new"}')
        self.assertEqual(p.returncode, 1)
        self.assertEqual(json.loads(p.stdout), dict(changed=["1", "4"], missing=["2"], extra=["3"]))
        self.assertNotIn(b"private", p.stdout + p.stderr)

    def test_equal_and_invalid(self):
        self.assertEqual(self.compare('{"1":{"x":1,"y":0.1}}', '{"1":{"y":1e-1,"x":1.0}}').returncode, 0)
        for invalid in ['{}', '[]', '{"a":NaN}', '{"a":{"x":1,"x":1}}', '{" ":1}']:
            self.assertEqual(self.compare(invalid, invalid).returncode, 2)

"""Negative controls for the local, trusted sample grader."""
from pathlib import Path
import runpy
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from doctor import ROOT

bench = runpy.run_path(str(ROOT / "scripts/bench.py"))


class Bench(unittest.TestCase):
    def test_silent_success_and_missing_runtime(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for filename in bench["FILES"]:
                (root / filename).write_text("empty")
            with patch("subprocess.run", return_value=subprocess.CompletedProcess([], 0, b"", b"")):
                self.assertEqual(set(bench["score"](root)["modules"].values()), {"unverified"})
            with patch("subprocess.run", side_effect=FileNotFoundError):
                self.assertEqual(set(bench["score"](root)["modules"].values()), {"unverified"})
            with patch("subprocess.run", return_value=subprocess.CompletedProcess([], 1, b"", b"")):
                self.assertEqual(set(bench["score"](root)["modules"].values()), {"failed"})

    def test_partial_and_skipped(self):
        check = bench["completed"]
        self.assertFalse(check("ledger.py", b"", b"\nRan 5 tests in 1.0s\nOK\n"))
        self.assertFalse(check("latest.mjs", b"# tests 4\n# pass 4\n", b""))
        self.assertFalse(check("frames.rs", b"test result: ok. 5 passed; 0 failed; 1 ignored;", b""))

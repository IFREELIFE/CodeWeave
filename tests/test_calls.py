import runpy
from pathlib import Path
import tempfile
import unittest

from doctor import ROOT

inspect = runpy.run_path(str(ROOT / "skills/change-impact-analysis/scripts/calls.py"))["inspect"]


class Calls(unittest.TestCase):
    def test_no_execution(self):
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / "api.py"
            src.write_text("raise RuntimeError()\nfrom shop.stock import take as t\nimport shop.stock as s\n"
                           "t(1)\ns.take(2)\nother.take(3)\n# t(4)\n")
            result = inspect(tmp, ["api.py"], "shop.stock", "take")
            self.assertEqual(result["candidates"], [["api.py", 4, 0], ["api.py", 5, 0]])
            src.write_text("from .stock import take")
            self.assertTrue(inspect(tmp, ["api.py"], "shop.stock", "take")["gaps"])
            self.assertRaises(ValueError, inspect, tmp, ["../api.py"], "shop.stock", "take")
            src.write_text("bad syntax")
            self.assertEqual(inspect(tmp, ["api.py"], "shop.stock", "take")["gaps"][0][1], "syntax")

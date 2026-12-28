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

    def test_from_parent_module_and_alias(self):
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / "api.py"
            src.write_text("from shop import stock, tax\nfrom shop import stock as s\n"
                           "from other import stock as foreign\n"
                           "stock.take(1)\ns.take(2)\ntax.take(3)\nforeign.take(4)\n")
            result = inspect(tmp, ["api.py"], "shop.stock", "take")
            self.assertEqual(result["candidates"], [["api.py", 4, 0], ["api.py", 5, 0]])
            self.assertEqual(result["gaps"], [])
            src.write_text("from app.shop import stock as x\nx.take()\n")
            self.assertEqual(inspect(tmp, ["api.py"], "app.shop.stock", "take")["candidates"],
                             [["api.py", 2, 0]])

"""Run local tests without live API calls."""
from pathlib import Path
import subprocess
import sys
import unittest

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / "scripts"))
sys.dont_write_bytecode = True
suite = unittest.defaultTestLoader.discover(str(root / "tests"))
if not suite.countTestCases():
    sys.exit("没有发现测试")
passed = unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful()
reach = subprocess.run([root / ".runtime/reach/Scripts/python.exe", "-I", "-B", "-X", "utf8",
                        root / "tests/reach_cases.py"], timeout=60)
sys.exit(not passed or reach.returncode != 0)

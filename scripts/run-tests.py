"""Run local tests without live API calls."""
from pathlib import Path
import argparse
import json
import subprocess
import sys
import unittest

root = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser(description=__doc__)
mode = parser.add_mutually_exclusive_group()
mode.add_argument("--online", action="store_true", help="离线测试通过后，另查五个公开样例")
mode.add_argument("--portable", action="store_true", help="运行独立仓库回归，不需要 Agent Reach 私有环境")
args = parser.parse_args()
sys.path.insert(0, str(root / "scripts"))
sys.dont_write_bytecode = True
loader = unittest.TestLoader()
if args.portable:
    class PortableLoader(unittest.TestLoader):
        def getTestCaseNames(self, cls):
            names = super().getTestCaseNames(cls)
            if cls.__module__ == "test_library" and cls.__name__ == "Library":
                names.remove("test_disallowed_workflows")
            return names

    loader = PortableLoader()
    print("PORTABLE 不运行 Agent Reach 环境专用的 1 项入口检查和 6 项模拟", flush=True)
suite = loader.discover(str(root / "tests"))
if not suite.countTestCases():
    sys.exit("没有发现测试")
result = unittest.TextTestRunner(verbosity=2).run(suite)
passed = result.wasSuccessful() and result.testsRun > len(result.skipped)
if args.portable:
    sys.exit(0 if passed else 1)
reach = subprocess.run([root / ".runtime/reach/Scripts/python.exe", "-I", "-B", "-X", "utf8",
                        root / "tests/reach_cases.py"], timeout=60)
if not passed or reach.returncode:
    sys.exit(1)
if args.online:
    from releases import policies
    enabled = policies()["agent-reach"]["channels"]
    cmd = [root / ".runtime/reach/Scripts/python.exe", "-I", "-B", root / "skills/agent-reach/scripts/public.py"]
    failures = 0
    for case in [("github", "read", "alibaba/open-code-review"), ("v2ex", "hot", "--limit", "1"),
                 ("bilibili", "read", "BV1xx411c7mD"), ("youtube", "read", "jNQXAC9IVRw"),
                 ("web", "read", "https://example.com/")]:
        if case[0] not in enabled:
            print("SKIP", case[0], "disabled")
            continue
        try:
            result = subprocess.run([*cmd, *case], capture_output=True, timeout=50)
            data = json.loads(result.stdout)
            if result.returncode or not data["ok"] or not data["items"]:
                raise ValueError((data.get("error") or {}).get("code", "EMPTY"))
            print("PASS", case[0], data["meta"].get("warnings", []), flush=True)
        except (subprocess.TimeoutExpired, ValueError, KeyError) as exc:
            print("FAIL", case[0], str(exc)[:140], flush=True)
            failures += 1
    sys.exit(int(failures > 0))

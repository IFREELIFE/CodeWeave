import copy
from pathlib import Path
import json
import runpy
import subprocess
import sys
import tempfile
import unittest

from doctor import ROOT

SCOPE = ROOT / "skills/project-continuity/scripts/scope_diff.py"
compare = runpy.run_path(str(SCOPE))["compare"]
policy = runpy.run_path(str(ROOT / "skills/project-acceptance/scripts/milestone.py"))["policy"]


class PlanDiff(unittest.TestCase):
    def setUp(self):
        self.before = {k: dict(state="todo", files=[k+".py"], checks=["run"], needs=deps)
                       for k, deps in (("api", []), ("client", ["api"]), ("release", ["client"]), ("docs", []))}
        self.before["api"].update(decisions=["ADR2.v1"], requirements=["R4.v1"])
        self.plan = dict(revision="head", checks=dict(run=dict(source="summary", kind="smoke", minimum=1)))
        self.after = copy.deepcopy(self.before)

    def test_revision_after_restart(self):
        self.after["api"]["requirements"] = ["R4.v2"]
        self.assertNotEqual(policy(self.before, self.plan, 3), policy(self.after, self.plan, 3))
        with tempfile.TemporaryDirectory() as tmp:
            files = [Path(tmp).resolve() / k for k in ("before", "after")]
            for path, content in zip(files, (self.before, self.after)):
                path.write_text(json.dumps(content))
            p = subprocess.run([sys.executable, "-I", "-B", SCOPE, *files], capture_output=True, timeout=8)
            self.assertEqual(p.returncode, 1)
            self.assertEqual(json.loads(p.stdout)["recheck"],
                             {"api":["requirements"], "client":["dependency"], "release":["dependency"]})

    def test_scope_only(self):
        self.after["api"]["state"] = "active"
        self.assertFalse(compare(self.before, self.after)["review"])
        self.after.pop("docs")
        self.assertEqual(compare(self.before, self.after)["removed"], ["docs"])
        self.after["api"]["decisions"] = ["ADR2.v2"]
        self.assertIn("decisions", compare(self.before, self.after)["recheck"]["api"])
        self.after["api"]["needs"] = ["client"]
        self.assertRaises(ValueError, compare, self.before, self.after)

    def test_invalid_freeze(self):
        self.assertRaises(ValueError, policy, self.before, self.plan, True)
        self.after["docs"]["checks"] = []
        self.assertRaises(ValueError, policy, self.after, self.plan, 3)
        self.plan["checks"]["other"] = dict(kind="browser", minimum=1, source="junit")
        self.assertRaises(ValueError, policy, self.before, self.plan, 3)
        self.plan["checks"].pop("other")
        self.plan["checks"]["run"]["minimum"] = 0
        self.assertRaises(ValueError, policy, self.before, self.plan, 3)

import json
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile
import unittest

from doctor import ROOT

CLI = ROOT / "skills/project-continuity/scripts/baseline.py"
tools = runpy.run_path(str(CLI))


class Continuity(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.source = self.root / "main.py"
        self.source.write_text("x=1")

    def git(self, *args, ok=True):
        return subprocess.run(["git", "-c", "user.name=Fixture", "-c", "user.email=test@example.invalid",
                               "-c", "commit.gpgsign=false", "-c", "core.hooksPath=NUL", *args],
                              cwd=self.root, capture_output=True, check=ok, timeout=12)

    def scan(self):
        return tools["baseline"](self.root, ["main.py", "new.py"])

    def test_non_git(self):
        old = self.scan()
        self.assertIsNone(old["conflicts"])
        self.source.unlink()
        (self.root / "new.py").write_text("x=2")
        self.assertEqual(tools["delta"](old, self.scan()), ["file:main.py", "file:new.py"])
        old["workspace"] = "different-project"
        self.assertEqual(tools["delta"](old, self.scan()), ["workspace"])
        for name in ["../outside", ".git/config", ".env", "prod.pem"]:
            with self.assertRaises(ValueError):
                tools["baseline"](self.root, [name])

    def test_branch_dirty_and_conflict(self):
        self.git("init", "-b", "main")
        self.assertIsNone(self.scan()["head"])
        self.git("add", "main.py")
        self.git("commit", "-m", "base")
        old = self.scan()
        self.git("switch", "-c", "next")
        self.assertEqual(tools["delta"](old, self.scan()), ["branch"])
        self.source.write_text("x=2")
        dirty = self.scan()
        self.source.write_text("x=3")
        self.assertEqual(tools["delta"](dirty, self.scan()), ["file:main.py"])
        self.git("commit", "-am", "next")
        self.git("switch", "main")
        self.source.write_text("x=4")
        self.git("commit", "-am", "main")
        self.assertNotEqual(self.git("merge", "next", ok=False).returncode, 0)
        before = self.source.read_bytes()
        self.assertTrue(self.scan()["conflicts"])
        self.assertEqual(self.source.read_bytes(), before)

    def test_nested_module_does_not_miss_branch(self):
        self.git("init", "-b", "main")
        module = self.root / "api"
        module.mkdir()
        (module / "source.py").write_text("v=1")
        self.git("add", ".")
        self.git("commit", "-m", "start")
        old = tools["baseline"](module, ["source.py"])
        self.assertEqual(old["branch"], "main")
        legacy = {k: v for k,v in old.items() if k not in {"module", "repository"}}
        self.assertEqual(tools["delta"](legacy, old), ["module", "repository"])
        self.git("switch", "-c", "other")
        self.source.write_text("x=3")
        self.git("commit", "-am", "config")
        new = tools["baseline"](module, ["source.py"])
        self.assertEqual(tools["delta"](old, new), ["branch", "head"])
        self.assertIsNone(tools["baseline"](module, ["source.py"], files_only=True)["branch"])

    def test_shared_file_content_not_just_git_status(self):
        self.git("init", "-b", "main")
        module = self.root / "lib"
        module.mkdir()
        (module / "a.py").write_text("test")
        old = tools["baseline"](module, ["a.py"], shared=["main.py"])
        self.source.write_text("x=9")
        new = tools["baseline"](module, ["a.py"], shared=["main.py"])
        self.assertEqual(tools["delta"](old, new), ["shared"])
        self.assertNotEqual(tools["revision"](old), tools["revision"](new))
        self.assertEqual(tools["revision"](old), tools["revision"](dict(reversed(list(old.items())))))
        for name in ["../secret", "missing", ".env"]:
            with self.assertRaises(ValueError):
                tools["baseline"](module, ["a.py"], shared=[name])

    def test_files_only(self):
        (self.root / ".git").write_text("not a git file")
        cmd = [sys.executable, "-I", "-B", CLI, self.root, "main.py", "--files-only"]
        previous = self.root / "base.json"
        previous.write_bytes(subprocess.check_output(cmd, timeout=10))
        data = json.loads(previous.read_bytes())
        self.assertTrue(all(data[k] is None for k in ("head", "branch", "conflicts", "status")))
        out = subprocess.check_output([*cmd, "--previous", previous], timeout=10)
        self.assertEqual(json.loads(out), {"changes": [], "conflicts": None, "covered": ["main.py"]})

    def test_saved_record_does_not_mask_siblings(self):
        self.git("init", "-b", "main")
        self.git("add", "main.py")
        cmd = [sys.executable, "-I", "-B", "-X", "utf8", CLI, self.root, "main.py"]
        previous = self.root / "progress" / "交接.json"
        previous.parent.mkdir()
        for _ in range(2):
            previous.write_bytes(subprocess.check_output(cmd, timeout=10))
            output = subprocess.check_output([*cmd, "--previous", previous], timeout=10)
            self.assertEqual(json.loads(output)["changes"], [])
        (previous.parent / "extra.txt").write_text("new")
        p = subprocess.run([*cmd, "--previous", previous], capture_output=True, timeout=10)
        self.assertEqual(p.returncode, 1)
        self.assertEqual(json.loads(p.stdout)["changes"], ["status"])

    def test_cli_readonly(self):
        cmd = [sys.executable, "-I", "-B", CLI, self.root, "main.py"]
        previous = self.root / "base.json"
        previous.write_bytes(subprocess.check_output(cmd, timeout=10))
        self.assertNotIn("x=1", previous.read_text())
        self.source.write_text("x=7")
        p = subprocess.run([*cmd, "--previous", previous], capture_output=True, timeout=10)
        self.assertEqual(p.returncode, 1)
        self.assertEqual(json.loads(p.stdout)["changes"], ["file:main.py"])
        self.assertEqual(self.source.read_text(), "x=7")

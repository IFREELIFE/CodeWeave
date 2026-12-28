import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

from doctor import ROOT, command, manifest, markdown, review_files
from index import catalog
from releases import policies


class Library(unittest.TestCase):
    def test_catalog(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            skill = root / "skills/demo"
            skill.mkdir(parents=True)
            entry = skill / "SKILL.md"
            entry.write_text("---\nname: demo\ndescription: 检查索引\n---\n正文", encoding="utf8")
            self.assertIn("检查索引", catalog(root))
            entry.write_text("---\nname: different\ndescription: test\n---\ntext", encoding="utf8")
            with self.assertRaises(ValueError):
                catalog(root)
            skill.rename(root / "archived")
            self.assertNotIn("demo", catalog(root))

    def test_missing_resource(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for folder in ["config", "skills", "templates", "scripts", "vendor", "docs", ".github", "tests/comparison",
                           "tests/v6"]:
                shutil.copytree(ROOT / folder, root / folder)
            shutil.copyfile(ROOT / "README.en.md", root / "README.en.md")
            manifest(root)
            (root / "skills/modern-web-guidance/scripts/mwg.mjs").unlink()
            with self.assertRaisesRegex(ValueError, "mwg.mjs"):
                manifest(root)

    def test_scope(self):
        files = review_files(ROOT)
        self.assertEqual(markdown(ROOT), len(manifest(ROOT)))
        for name in manifest(ROOT):
            self.assertIn(f"skills/{name}/SKILL.md", files)

    def test_disallowed_workflows(self):
        for channel, action in (("bilibili", "subtitle"), ("youtube", "transcribe"), ("github", "login")):
            p = subprocess.run([ROOT / ".runtime/reach/Scripts/python.exe", "-I", "-B",
                                ROOT / "skills/agent-reach/scripts/public.py", channel, action, "sample"],
                               capture_output=True, timeout=10)
            self.assertEqual(p.returncode, 2)
            allowed = channel in policies()["agent-reach"]["channels"]
            self.assertIn(b"Allowed actions" if allowed else b"invalid choice", p.stderr)

    def test_web(self):
        cli = ROOT / "skills/modern-web-guidance/scripts/mwg.mjs"
        with tempfile.TemporaryDirectory() as tmp:
            file = Path(tmp)/"app.js"
            file.write_text("const copy = JSON.parse(JSON.stringify(x));", encoding="utf8")
            scan = lambda: json.loads(command("node", cli, "legacy-scan", "app.js", "--json", cwd=tmp))
            self.assertGreater(scan()["totalFindings"], 0)
            file.write_text("const copy = structuredClone(x);", encoding="utf8")
            self.assertEqual(scan()["totalFindings"], 0)
            out = subprocess.check_output(["node", cli, "retrieve", "dialog"], cwd=tmp,
                                          env=dict(os.environ, TEMP=tmp, TMP=tmp), timeout=15).decode()
            if "saved to " in out:
                out = Path(out.split("saved to ")[1].split(" to prevent")[0]).read_text(encoding="utf8")
            self.assertIn("showModal", out)

    def test_guidance(self):
        study = (ROOT/"skills/study-by-date/SKILL.md").read_text(encoding="utf8")
        for required in ("用户报出的日期", "题号", "闭卷"):
            self.assertIn(required, study)
        net = (ROOT/"skills/windows-ethernet-check/SKILL.md").read_text(encoding="utf8")
        self.assertIn("--interface", net)
        self.assertIn("保留用户当前联网方式", net)

import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import install
import preflight
import yaml


class Profiles(unittest.TestCase):
    def test_workflow_contract(self):
        workflow = yaml.safe_load((install.ROOT / ".github/workflows/verify.yml").read_text("utf8"))
        self.assertEqual(workflow["permissions"], {"contents": "read"})
        self.assertEqual(set(workflow["on"]), {"push", "pull_request", "workflow_dispatch"})
        steps = workflow["jobs"]["windows"]["steps"]
        for step in steps:
            if "uses" in step:
                self.assertRegex(step["uses"], r"^actions/[^@]+@[0-9a-f]{40}$")
        self.assertFalse(steps[0]["with"]["persist-credentials"])
        self.assertIn("python scripts/run-tests.py --portable", [s.get("run") for s in steps])

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.home = Path(folder.name).resolve()
        self.config = self.home / ".codex"
        self.config.mkdir()
        self.alias = self.home / ".agents/skills"
        self.rules = self.config / "AGENTS.md"
        self.a, self.b = self.home / "我的 library", self.home / "other"
        for path in self.a, self.b:
            (path / "skills").mkdir(parents=True)
            (path / "INDEX.md").write_text("sample")
            (path / "skills/data").write_text("kept")

    def apply(self, action="install", root=None):
        return install.configure(action, root or self.a, self.home, self.config)

    def test_lifecycle(self):
        original = b"\xef\xbb\xbf# existing\r\nline"
        self.rules.write_bytes(original)
        self.apply()
        self.apply()
        self.apply("status")
        self.assertEqual(self.rules.read_bytes().count(install.MARKER), 1)
        with self.assertRaises(ValueError):
            self.apply(root=self.b)
        self.apply("switch", self.b)
        self.assertTrue(self.alias.samefile(self.b / "skills"))
        with self.assertRaises(ValueError):
            self.apply("uninstall")
        self.apply("switch", self.a)
        self.apply("uninstall")
        self.apply("uninstall")
        self.assertEqual(self.rules.read_bytes(), original)
        self.assertFalse(os.path.lexists(self.alias))
        for root in self.a, self.b:
            self.assertEqual((root / "skills/data").read_text(), "kept")

    def test_new_profile_and_override(self):
        self.apply()
        self.apply("uninstall")
        self.assertFalse(self.rules.exists())
        override = self.config / "AGENTS.override.md"
        override.write_bytes(b"custom\n")
        self.apply()
        self.assertFalse(self.rules.exists())
        self.apply("uninstall")
        self.assertEqual(override.read_bytes(), b"custom\n")

    def test_protect_existing(self):
        self.alias.mkdir(parents=True)
        (self.alias / "unrelated").write_text("unchanged")
        with self.assertRaises(ValueError):
            self.apply()
        self.assertFalse(self.rules.exists())
        self.assertEqual((self.alias / "unrelated").read_text(), "unchanged")

    def test_incomplete_install_can_be_detached(self):
        self.apply()
        (self.a / "INDEX.md").unlink()
        for action in ("install", "status"):
            with self.assertRaisesRegex(ValueError, "INDEX"):
                self.apply(action)
        self.apply("uninstall")

    def test_quoted_keys_and_negative_controls(self):
        for key in ("api_key", "secret-key", "access_token", "password"):
            for separator in (":", "="):
                with self.assertRaises(ValueError):
                    preflight.inspect("settings", ('"' + key + '"' + separator + '"'+ "demo"*6 + '"').encode())
        for value in (b'{"password":"${PASSWORD}"}', b'{"password_hint":"Use long passphrases"}'):
            preflight.inspect("settings", value)

    def test_protect_manual_link(self):
        self.alias.parent.mkdir()
        install.bind(self.a / "skills", self.alias)
        for action in ("install", "switch", "uninstall"):
            with self.assertRaises(ValueError):
                self.apply(action)
        self.assertTrue(self.alias.samefile(self.a / "skills"))

    def test_restore_link_on_failure_and_drift(self):
        self.apply()
        old = self.rules.read_bytes()
        with patch.object(install, "save", side_effect=PermissionError):
            with self.assertRaises(PermissionError):
                self.apply("switch", self.b)
        self.apply("status")
        self.assertEqual(self.rules.read_bytes(), old)
        self.rules.write_bytes(old + b"user edit")
        with self.assertRaises(ValueError):
            self.apply("uninstall")
        self.assertTrue(self.alias.samefile(self.a / "skills"))
        self.assertTrue(self.rules.read_bytes().endswith(b"user edit"))

    def test_secret_scan_never_echoes_data(self):
        with self.assertRaises(ValueError):
            preflight.inspect("settings", b'"access_token":\n  "' + b"demo"*6 + b'"')
        sample = b"gh" + b"p_" + b"Z" * 36
        for path, blob in [("src/test", sample), ("a/.env.prod", b""), (".runtime/x", b""),
                           ("key", b"-----BEGIN " + b"PRIVATE KEY-----")]:
            with self.assertRaises(ValueError) as exc:
                preflight.inspect(path, blob)
            self.assertNotIn(sample.decode(), str(exc.exception))
        preflight.inspect("docs/setup.md", b"PyYAML==6.0.4")

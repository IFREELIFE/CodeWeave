import hashlib
from io import BytesIO
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import releases
import restore


class Maintenance(unittest.TestCase):
    def test_version_order(self):
        self.assertLess(releases.version("1.9.2"), releases.version("v1.10.0"))
        with self.assertRaises(ValueError):
            releases.version("1.10.0-beta")

    def test_download_no_overwrite(self):
        with tempfile.TemporaryDirectory() as folder:
            dest = Path(folder) / "fixture"
            digest = hashlib.sha256(b"expected").hexdigest()
            with patch.object(restore, "urlopen", return_value=BytesIO(b"wrong")):
                with self.assertRaises(ValueError):
                    restore.acquire(dest, "local", digest)
                self.assertFalse(dest.exists())
            with patch.object(restore, "urlopen", return_value=BytesIO(b"expected")):
                restore.acquire(dest, "local", digest)
            with self.assertRaises(ValueError):
                restore.acquire(dest, "local", "0"*64)
            self.assertEqual(dest.read_bytes(), b"expected")

    def test_version_sources(self):
        with self.assertRaises(ValueError):
            releases.artifact("agent-reach", {"version": "1.6.3", "source": "other/project",
                                               "sha256": "0"*64})
        self.assertGreater(releases.vendor_check(), 0)

    def test_policy(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / "config").mkdir()
            text = (releases.ROOT / "config/policies.yaml").read_text(encoding="utf8")
            (root / "config/policies.yaml").write_text(text.replace("publish: false", "publish: true"),
                                                       encoding="utf8")
            with self.assertRaises(ValueError):
                releases.policies(root)

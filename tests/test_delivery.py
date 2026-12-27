"""Offline delivery fixtures. Only use temp repositories, data and local subprocesses."""
import json
from pathlib import Path
import runpy
import sqlite3
import subprocess
import sys
import tempfile
import unittest

from doctor import ROOT
from route import suggest

WINDOW = ROOT / "skills/performance-engineering/scripts/window.py"
summarize = runpy.run_path(str(WINDOW))["summarize"]


class Windows(unittest.TestCase):
    def test_errors_in_denominator_only(self):
        rows = [dict(ok=True, ms=i) for i in range(1, 101)] + [dict(ok=False, ms=8000)]
        self.assertEqual(summarize(rows, 2), dict(count=101, failures=1, error_fraction=1/101,
                         completed_per_second=50.5, success_ms=dict(p50=50, p95=95, p99=99)))

    def test_empty_failed_and_recovery(self):
        windows = [[], [dict(ok=False, ms=20)], [dict(ok=True, ms=0)]]
        data = [summarize(w, 1) for w in windows]
        self.assertEqual([w["error_fraction"] for w in data], [None, 1, 0])
        self.assertEqual([w["success_ms"]["p95"] for w in data], [None, None, 0])

    def test_rejects_bad_rows_without_echoing(self):
        for bad in [dict(ok=1, ms=1), dict(ok=True, ms=-1), dict(ok=False, ms=float("nan")),
                    dict(ok=True, ms=0, body="private")]:
            with self.assertRaises(ValueError):
                summarize([bad], 1)
        cmd = [sys.executable, "-I", "-B", WINDOW, "--seconds", "1"]
        for sample in (b'[{"private":3}]', b'[{"ok":false,"ok":true,"ms":4}]',
                       b'[{"ok":true,"ms":99,"ms":0}]'):
            p = subprocess.run(cmd, input=sample, capture_output=True, timeout=8)
            self.assertEqual(p.returncode, 2)
            self.assertNotIn(b"private", p.stdout + p.stderr)
        self.assertEqual(json.loads(subprocess.check_output(cmd, input=b"[]", timeout=8))["count"], 0)

    def test_select_readonly_pipeline(self):
        self.assertEqual([r["primary"] for r in suggest("只读检查 GitHub Actions 流水线配置")],
                         ["delivery-pipeline"])
        self.assertEqual([r["primary"] for r in suggest("审查 Git 提交的代码差异")],
                         ["open-code-review-delegate"])
        self.assertEqual([r["primary"] for r in suggest("只给 Docker Compose 部署方案")],
                         ["container-linux"])


class TenantBoundary(unittest.TestCase):
    def test_denied_writes_leave_no_business_side_effects(self):
        db = sqlite3.connect(":memory:")
        self.addCleanup(db.close)
        db.executescript("""
            CREATE TABLE stock(tenant TEXT PRIMARY KEY, qty INTEGER);
            INSERT INTO stock VALUES ('a', 5), ('b', 5);
            CREATE TABLE grants(actor TEXT, tenant TEXT);
            INSERT INTO grants VALUES ('owner', 'a');
            CREATE TABLE events(tenant TEXT);
        """)
        log = []

        def claim(actor, tenant):
            with db:
                n = db.execute("""UPDATE stock SET qty=qty-1 WHERE tenant=? AND qty>0
                               AND EXISTS(SELECT 1 FROM grants WHERE actor=? AND tenant=stock.tenant)""",
                               (tenant, actor)).rowcount
                if n:
                    db.execute("INSERT INTO events VALUES (?)", (tenant,))
            log.append({"action": "stock.take", "result": "ok" if n else "denied"})
            return n

        self.assertEqual(claim("owner", "b"), 0)
        self.assertEqual(claim("owner", "a"), 1)
        db.execute("DELETE FROM grants WHERE actor='owner'")
        self.assertEqual(claim("owner", "a"), 0)
        self.assertEqual(claim("unknown", "b"), 0)
        self.assertEqual(db.execute("SELECT * FROM stock ORDER BY tenant").fetchall(), [("a", 4), ("b", 5)])
        self.assertEqual(db.execute("SELECT * FROM events").fetchall(), [("a",)])
        self.assertEqual([x["result"] for x in log], ["denied", "ok", "denied", "denied"])
        self.assertTrue(all(set(x) == {"action", "result"} for x in log))


class VersionControl(unittest.TestCase):
    def test_separate_commit_and_revert(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            def git(*args):
                return subprocess.check_output(["git", "-c", "user.name=Fixture", "-c",
                    "user.email=test@example.invalid", "-c", "commit.gpgsign=false",
                    "-c", "core.hooksPath=NUL", *args], cwd=root, timeout=15).strip()
            git("init", "-b", "main")
            for name in ("user.txt", "app.txt"):
                (root / name).write_text("base")
            git("add", "app.txt", "user.txt")
            git("commit", "-m", "base")
            (root / "user.txt").write_text("staged")
            git("add", "user.txt")
            (root / "user.txt").write_text("unstaged")
            (root / "app.txt").write_text("next")
            git("commit", "--only", "-m", "feature", "--", "app.txt")
            self.assertEqual(git("show", ":user.txt"), b"staged")
            self.assertEqual(git("show", "HEAD:user.txt"), b"base")
            self.assertEqual((root / "user.txt").read_text(), "unstaged")
            # A separate clean checkout for the rollback rehearsal.
            clone = root / "sandbox"
            git("worktree", "add", "--quiet", "--detach", str(clone), "HEAD")
            git("-C", str(clone), "revert", "--no-edit", "HEAD")
            self.assertEqual((clone / "app.txt").read_text(), "base")
            self.assertEqual((root / "app.txt").read_text(), "next")

"""Isolated impact, migration and transactional delivery exercises."""
import json
import runpy
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from doctor import ROOT

CLI = ROOT / "skills/multi-repo-delivery/scripts/batches.py"
plan = runpy.run_path(str(CLI))["plan"]


class Graph(unittest.TestCase):
    def test_cross_repo(self):
        graph = {"schema": [], "web": ["sdk"], "mobile": ["sdk"], "sdk": ["schema"],
                 "test": ["mobile", "web", "stub"], "stub": [], "docs": []}
        self.assertEqual(plan(graph, ["schema", "mobile"]), dict(
            batches=[["schema"], ["sdk"], ["mobile", "web"], ["test"]],
            unaffected=["docs", "stub"], blocked=[], cycle_example=[]))

    def test_cli_cycle_does_not_block_independent_work(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "graph.json"
            cmd = [sys.executable, "-I", "-B", CLI, path, "core"]
            graph = {"core": [], "a": ["core", "b"], "b": ["a"], "ui": ["b"], "cli": ["core"]}
            path.write_text(json.dumps(graph))
            r = subprocess.run(cmd, capture_output=True, timeout=10)
            self.assertEqual(r.returncode, 1)
            result = json.loads(r.stdout)
            self.assertEqual(result["blocked"], ["a", "b", "ui"])
            self.assertEqual(set(result["cycle_example"]), {"a", "b"})
            self.assertEqual(result["batches"], [["core"], ["cli"]])
            self.assertEqual(json.loads(path.read_bytes()), graph)
            path.write_text('{"core":[],"core":["a"]}')
            self.assertEqual(subprocess.run(cmd, capture_output=True, timeout=10).returncode, 2)

    def test_dangling_input(self):
        for graph, changed in [({"a": ["unknown"]}, ["a"]), ({"a": []}, ["b"]),
                               ({"a": "b", "b": []}, ["b"]), ({"a": ["b", "b"], "b": []}, ["a"])]:
            with self.assertRaises(ValueError):
                plan(graph, changed)


class Migration(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.addCleanup(self.db.close)
        self.db.executescript("""
            CREATE TABLE balance(sku TEXT PRIMARY KEY, qty INTEGER NOT NULL CHECK(qty>=0));
            INSERT INTO balance VALUES ('A', 3), ('B', 0);
            CREATE TABLE outbox(id TEXT PRIMARY KEY, qty INTEGER NOT NULL);
            CREATE TABLE inbox(id TEXT PRIMARY KEY, qty INTEGER NOT NULL);
            CREATE TABLE projection(left INTEGER NOT NULL);
            INSERT INTO projection VALUES (3);
        """)

    def reserve(self, event, qty, crash=False):
        with self.db:
            n = self.db.execute("UPDATE balance SET qty=qty-? WHERE sku='A' AND qty>=?",
                                (qty, qty)).rowcount
            if not n:
                raise ValueError("underflow")
            if crash:
                raise RuntimeError("before event")
            self.db.execute("INSERT INTO outbox VALUES (?,?)", (event, qty))

    def receive(self, event, qty, crash=False):
        with self.db:
            inserted = self.db.execute("INSERT INTO inbox VALUES (?,?) ON CONFLICT(id) DO NOTHING",
                                       (event, qty)).rowcount
            if not inserted:
                if self.db.execute("SELECT qty FROM inbox WHERE id=?", (event,)).fetchone() != (qty,):
                    raise ValueError("payload conflict")
                return False
            self.db.execute("UPDATE projection SET left=left-?", (qty,))
            if crash:
                raise RuntimeError("consumer crash")
        return True

    def test_rollback_and_redelivery(self):
        with self.assertRaises(RuntimeError):
            self.reserve("msg", 2, crash=True)
        self.assertEqual(self.db.execute("SELECT COUNT(*) FROM outbox").fetchone(), (0,))
        self.reserve("msg", 2)
        payload = self.db.execute("SELECT id,qty FROM outbox").fetchone()
        with self.assertRaises(RuntimeError):
            self.receive(*payload, crash=True)
        self.assertTrue(self.receive(*payload))
        self.assertFalse(self.receive(*payload))
        with self.assertRaises(ValueError):
            self.receive("msg", 1)
        self.assertEqual(self.db.execute("SELECT left FROM projection").fetchone(), (1,))
        self.assertEqual(self.db.execute("SELECT qty FROM balance WHERE sku='A'").fetchone(), (1,))

    def test_backfill_and_old_reader(self):
        self.db.execute("ALTER TABLE balance ADD COLUMN available INTEGER")
        backfill = "UPDATE balance SET available=qty WHERE available IS NULL"
        self.assertEqual(self.db.execute(backfill).rowcount, 2)
        self.db.execute("UPDATE balance SET available=1,qty=1 WHERE sku='A'")
        self.assertEqual(self.db.execute(backfill).rowcount, 0)
        self.assertEqual(self.db.execute("SELECT qty FROM balance ORDER BY sku").fetchall(), [(1,), (0,)])
        mismatch = "SELECT sku FROM balance WHERE qty IS NOT available"
        self.assertEqual(self.db.execute(mismatch).fetchall(), [])
        # Old writer still in circulation. A row count alone would miss this drift.
        self.db.execute("UPDATE balance SET qty=2 WHERE sku='B'")
        self.assertEqual(self.db.execute(mismatch).fetchall(), [("B",)])
        self.db.execute("UPDATE balance SET available=qty WHERE qty IS NOT available")
        self.assertEqual(self.db.execute(mismatch).fetchall(), [])

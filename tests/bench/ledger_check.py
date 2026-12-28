"""Run in an isolated copy, after source review."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from threading import Barrier
from pathlib import Path
import runpy
import sqlite3
import tempfile
import unittest

take = runpy.run_path("ledger.py")["take"]


class Ledger(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.db = str(Path(tmp.name) / "stock.db")
        self.sql("CREATE TABLE stock(balance INTEGER NOT NULL)")
        self.sql("INSERT INTO stock VALUES(5)")
        self.sql("CREATE TABLE receipt(k TEXT PRIMARY KEY,qty INTEGER,left_after INTEGER)")

    def sql(self, q):
        with closing(sqlite3.connect(self.db)) as con, con:
            return con.execute(q).fetchall()

    def test_invalid(self):
        for k, n in [(" ", 3), (12, 1), ("ok", True), ("ok", 2.0), ("ok", 0), ("ok", 2**63)]:
            self.assertRaises(ValueError, take, self.db, k, n)
        self.assertEqual(self.sql("SELECT * FROM stock"), [(5,)])

    def test_exact_replay(self):
        self.assertEqual(take(self.db, "A", 2), 3)
        self.assertEqual(take(self.db, "B", 3), 0)
        self.assertEqual(take(self.db, "A", 2), 3)
        self.assertRaises(ValueError, take, self.db, "A", 3)
        self.assertRaises(ValueError, take, self.db, "C", 1)

    def test_rollback(self):
        self.sql("CREATE TRIGGER x BEFORE INSERT ON receipt BEGIN SELECT RAISE(ABORT, 'stop'); END")
        self.assertRaises(sqlite3.DatabaseError, take, self.db, "X", 1)
        self.assertEqual(self.sql("SELECT * FROM stock"), [(5,)])

    def race(self, keys):
        gate = Barrier(4, timeout=3)
        def one(k):
            gate.wait()
            try:
                return take(self.db, k, 4)
            except ValueError:
                return None
        with ThreadPoolExecutor(4) as pool:
            hits = list(pool.map(one, keys))
        self.assertEqual(self.sql("SELECT * FROM stock"), [(1,)])
        self.assertEqual(self.sql("SELECT count(*) FROM receipt"), [(1,)])
        return hits.count(1)

    def test_same(self):
        self.assertEqual(self.race(["x"] * 4), 4)

    def test_different(self):
        self.assertEqual(self.race("abcd"), 1)


if __name__ == "__main__":
    unittest.main()

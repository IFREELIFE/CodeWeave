from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from pathlib import Path
import runpy
import sqlite3
import tempfile
import threading
import unittest

from doctor import ROOT

store = runpy.run_path(str(ROOT / "tests/labs/store.py"))


class Stock(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.db = Path(temp.name) / "case.db"
        store["initialize"](self.db)

    def race(self, keys):
        gate = threading.Barrier(2, timeout=5)

        def request(key):
            gate.wait()
            try:
                return store["take"](self.db, key, 4)
            except ValueError as err:
                return str(err)
        with ThreadPoolExecutor(2) as pool:
            return list(pool.map(request, keys))

    def test_concurrent_oversell(self):
        self.assertCountEqual(self.race(["one", "two"]), [1, "insufficient"])
        self.assertEqual(store["snapshot"](self.db), (1, 1))

    def test_concurrent_replay(self):
        self.assertEqual(self.race(["one", "one"]), [1, 1])
        with self.assertRaisesRegex(ValueError, "conflict"):
            store["take"](self.db, "one", 1)
        self.assertEqual(store["snapshot"](self.db), (1, 1))

    def test_transaction_rollback(self):
        with closing(sqlite3.connect(self.db)) as con, con:
            con.execute("""CREATE TRIGGER fail BEFORE INSERT ON receipt
                           BEGIN SELECT RAISE(ABORT, 'forced'); END;""")
        with self.assertRaises(sqlite3.IntegrityError):
            store["take"](self.db, "one", 3)
        self.assertEqual(store["snapshot"](self.db), (5, 0))

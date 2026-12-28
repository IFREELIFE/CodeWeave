"""Two local databases, independent commits, explicit redelivery after injected failures."""
from contextlib import closing, contextmanager
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import sqlite3
import tempfile
import unittest


@contextmanager
def transaction(path):
    with closing(sqlite3.connect(path)) as con, con:
        con.execute("BEGIN IMMEDIATE")
        yield con


def debit(source, tenant, key, qty, fail=False):
    if type(qty) is not int or not 1 <= qty <= 5:
        raise ValueError("invalid")
    with transaction(source) as db:
        old = db.execute("SELECT seq,qty FROM events WHERE tenant=? AND k=?", (tenant, key)).fetchone()
        if old:
            if old[1] != qty:
                raise ValueError("idempotency conflict")
            return tenant, key, old[0], qty
        row = db.execute("UPDATE stock SET n=n-?,seq=seq+1 WHERE tenant=? AND n>=? RETURNING seq",
                         (qty, tenant, qty)).fetchone()
        if not row:
            raise ValueError("stock")
        if fail:
            raise RuntimeError("between writes")
        event = tenant, key, row[0], qty
        db.execute("INSERT INTO events(tenant,k,seq,qty) VALUES(?,?,?,?)", event)
        return event


def consume(target, event, fail=False):
    tenant, key, seq, qty = event
    with transaction(target) as db:
        old = db.execute("SELECT seq,qty FROM inbox WHERE tenant=? AND k=?", (tenant, key)).fetchone()
        if old:
            if old != (seq, qty):
                raise ValueError("mismatched replay")
            return "already applied"
        if db.execute("UPDATE ledger SET used=used+?,seq=? WHERE tenant=? AND seq=?",
                      (qty, seq, tenant, seq-1)).rowcount != 1:
            raise ValueError("missing predecessor or invalid sequence")
        if fail:
            raise RuntimeError("consumer interrupted")
        db.execute("INSERT INTO inbox VALUES(?,?,?,?)", event)
        return "applied"


class Outbox(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.source, self.target = (Path(tmp.name) / f for f in ("source.db", "target.db"))
        with transaction(self.source) as db:
            db.execute("CREATE TABLE stock(tenant TEXT PRIMARY KEY,n INT CHECK(n>=0),seq INT)")
            db.execute("INSERT INTO stock VALUES('a',5,0),('b',5,0)")
            db.execute("CREATE TABLE events(tenant TEXT,k TEXT,seq INT,qty INT,sent INT DEFAULT 0,"
                       "PRIMARY KEY(tenant,k),UNIQUE(tenant,seq))")
        with transaction(self.target) as db:
            db.execute("CREATE TABLE ledger(tenant TEXT PRIMARY KEY,used INT,seq INT)")
            db.execute("INSERT INTO ledger VALUES('a',0,0),('b',0,0)")
            db.execute("CREATE TABLE inbox(tenant TEXT,k TEXT,seq INT,qty INT,"
                       "PRIMARY KEY(tenant,k),UNIQUE(tenant,seq))")

    def replay(self):
        with transaction(self.source) as db:
            todo = db.execute("SELECT tenant,k,seq,qty FROM events WHERE sent=0 ORDER BY tenant,seq").fetchall()
        for event in todo:
            consume(self.target, event)
            with transaction(self.source) as db:
                db.execute("UPDATE events SET sent=1 WHERE tenant=? AND k=?", event[:2])
        return len(todo)

    def snapshot(self):
        with transaction(self.source) as db:
            left = db.execute("SELECT n FROM stock ORDER BY tenant").fetchall()
        with transaction(self.target) as db:
            used = db.execute("SELECT used FROM ledger ORDER BY tenant").fetchall()
            return left, used, db.execute("SELECT COUNT(*) FROM inbox").fetchone()[0]

    def test_crash_before_outbox_or_inbox(self):
        self.assertRaises(RuntimeError, debit, self.source, "a", "x", 3, True)
        self.assertEqual(self.replay(), 0)
        event = debit(self.source, "a", "x", 3)
        self.assertRaises(RuntimeError, consume, self.target, event, True)
        self.assertEqual(self.snapshot(), ([(2,), (5,)], [(0,), (0,)], 0))
        self.assertEqual(self.replay(), 1)
        self.assertEqual(self.snapshot(), ([(2,), (5,)], [(3,), (0,)], 1))

    def test_lost_ack_reorder_and_tenant(self):
        a = debit(self.source, "a", "x", 3)
        self.assertEqual(debit(self.source, "a", "x", 3), a)
        self.assertRaises(ValueError, debit, self.source, "a", "x", 1)
        b = debit(self.source, "a", "y", 2)
        debit(self.source, "b", "x", 1)
        self.assertRaises(ValueError, consume, self.target, b)
        with ThreadPoolExecutor(2) as pool:
            self.assertCountEqual(pool.map(lambda _: consume(self.target, a), range(2)),
                                  ["applied", "already applied"])
        self.assertRaises(ValueError, consume, self.target, ("a", "x", 1, 4))
        self.assertEqual(self.replay(), 3)
        self.assertEqual(self.replay(), 0)
        self.assertEqual(self.snapshot(), ([(0,), (4,)], [(5,), (1,)], 3))

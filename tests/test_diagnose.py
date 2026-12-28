import asyncio
import gc
from pathlib import Path
import runpy
import sqlite3
import tempfile
import unittest
import weakref
from contextlib import closing

from doctor import ROOT

tools = runpy.run_path(str(ROOT / "scripts/diagnose.py"))


class Diagnosis(unittest.TestCase):
    def test_cycle_and_contention(self):
        locks = tools["locks"]
        data = [["A","hold","x"],["B","hold","y"],["B","wait","x"]]
        self.assertFalse(locks(data)["review"])
        self.assertTrue(locks(data + [["A","wait","y"]])["cycle"])
        self.assertEqual(locks([["A","wait","unknown"]])["unknown"], 1)
        self.assertRaises(ValueError, locks, data + [["C","hold","x"]])

    def test_trace(self):
        check = tools["writes"]
        data = [["k","begin","a"],["k","commit","a"]]
        self.assertEqual(check(data)["unresolved_attempts"], 1)
        data += [["k","ack","a"],["k","begin","b"]]
        tail = [["k","ack","b"]]
        self.assertFalse(check(data + [["k","replay","b"]] + tail)["review"])
        self.assertEqual(check(data + [["k","commit","b"]] + tail)["duplicate_commits"],
                         [{"first_commit":2, "second_commit":5}])
        self.assertRaises(ValueError, check, tail)
        self.assertRaises(ValueError, tools["rows"], b"[]")

    def test_lingering_callback(self):
        class Page:
            def update(self): pass
        page = Page()
        observer = weakref.ref(page)
        callbacks = [page.update]
        del page
        gc.collect()
        self.assertIsNotNone(observer())
        callbacks.clear()
        gc.collect()
        self.assertIsNone(observer())

    def test_real_writer_lock(self):
        with tempfile.TemporaryDirectory() as folder:
            db = Path(folder) / "events.db"
            with closing(sqlite3.connect(db)) as a, closing(sqlite3.connect(db, timeout=0)) as b:
                a.execute("BEGIN IMMEDIATE")
                with self.assertRaises(sqlite3.OperationalError) as err:
                    b.execute("BEGIN IMMEDIATE")
                self.assertEqual(err.exception.sqlite_errorcode, sqlite3.SQLITE_BUSY)
                a.rollback()
                b.execute("BEGIN IMMEDIATE")
                b.rollback()


class Cancellation(unittest.IsolatedAsyncioTestCase):
    async def test_released_on_cancel(self):
        gate, held = asyncio.Event(), asyncio.Lock()
        async def worker():
            async with held:
                gate.set()
                await asyncio.Event().wait()
        job = asyncio.create_task(worker())
        await asyncio.wait_for(gate.wait(), timeout=2)
        self.assertTrue(held.locked())
        job.cancel()
        with self.assertRaises(asyncio.CancelledError):
            await job
        self.assertFalse(held.locked())

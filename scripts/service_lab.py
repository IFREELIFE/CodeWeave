"""Offline recovery drill. Optional commands use disposable resources only."""
import argparse
from contextlib import closing, contextmanager
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import runpy
import sqlite3
import subprocess
import sys
import tempfile
from threading import Barrier
import time

HERE = Path(__file__).resolve()
LAB = HERE.parents[1] / "tests/services"
LEASE = 10  # logical ticks of one scheduler, not a machine clock
BUDGET = 3
EXIT = 73


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


@contextmanager
def db(path):
    # Both connections are to independent stores. No distributed transaction.
    with closing(sqlite3.connect(path, timeout=5)) as conn, conn:
        conn.execute("BEGIN IMMEDIATE")
        yield conn


def create(root):
    with db(root / "source.sqlite") as conn:
        conn.executescript("""
          CREATE TABLE stock(tenant TEXT PRIMARY KEY, qty INTEGER CHECK(qty>=0));
          INSERT INTO stock VALUES ('east',5),('west',5);
          CREATE TABLE outbox(
            tenant TEXT, event TEXT, units INTEGER, state TEXT DEFAULT 'ready',
            epoch INTEGER DEFAULT 0, until_tick INTEGER DEFAULT 0,
            PRIMARY KEY(tenant,event));
        """)
    with db(root / "target.sqlite") as conn:
        conn.executescript("""
          CREATE TABLE ledger(tenant TEXT PRIMARY KEY, used INTEGER);
          INSERT INTO ledger VALUES ('east',0),('west',0);
          CREATE TABLE inbox(tenant TEXT,event TEXT,units INTEGER,PRIMARY KEY(tenant,event));
        """)


def submit(root, tenant, event, units, *, interrupt=False):
    if type(units) is not int or units <= 0:
        raise ValueError("invalid units")
    with db(root / "source.sqlite") as conn:
        prior = conn.execute("SELECT units FROM outbox WHERE tenant=? AND event=?", (tenant, event)).fetchone()
        if prior:
            if prior[0] != units:
                raise ValueError("key conflict")
            return "replay"
        row = conn.execute("UPDATE stock SET qty=qty-? WHERE tenant=? AND qty>=?", (units, tenant, units))
        if row.rowcount != 1:
            raise ValueError("no stock")
        if interrupt:
            os._exit(EXIT)  # in a disposable child, without unwinding the transaction
        conn.execute("INSERT INTO outbox(tenant,event,units) VALUES(?,?,?)", (tenant, event, units))
    return "created"


def claim(root, tenant, event, tick):
    with db(root / "source.sqlite") as conn:
        row = conn.execute("""
          UPDATE outbox SET epoch=epoch+1,until_tick=? WHERE tenant=? AND event=?
          AND state='ready' AND until_tick<=? AND epoch<? RETURNING units,epoch
        """, (tick + LEASE, tenant, event, tick, BUDGET)).fetchone()
        if row:
            return tenant, event, *row
        # A worker can crash while holding the final claim.
        conn.execute("""
          UPDATE outbox SET state='dead' WHERE tenant=? AND event=?
          AND state='ready' AND until_tick<=? AND epoch>=?
        """, (tenant, event, tick, BUDGET))
        return None


def consume(root, delivery, *, interrupt=False):
    tenant, event, units, _ = delivery
    with db(root / "target.sqlite") as conn:
        prior = conn.execute("SELECT units FROM inbox WHERE tenant=? AND event=?", (tenant, event)).fetchone()
        if prior:
            if prior[0] != units:
                raise ValueError("mismatched content")
            return "duplicate"
        require(conn.execute("UPDATE ledger SET used=used+? WHERE tenant=?", (units, tenant)).rowcount == 1,
                "unknown tenant")
        if interrupt:
            os._exit(EXIT)
        conn.execute("INSERT INTO inbox VALUES(?,?,?)", (tenant, event, units))
    return "applied"


def settle(root, delivery, tick, ok):
    tenant, event, units, epoch = delivery
    state = "sent" if ok else ("dead" if epoch >= BUDGET else "ready")
    with db(root / "source.sqlite") as conn:
        row = conn.execute("""
          UPDATE outbox SET state=?,until_tick=?
          WHERE tenant=? AND event=? AND units=? AND epoch=? AND state='ready' AND until_tick>?
        """, (state, tick + 2**epoch, tenant, event, units, epoch, tick))
    return row.rowcount == 1


def snapshot(root):
    with db(root / "source.sqlite") as conn:
        source = list(conn.execute("SELECT qty FROM stock ORDER BY tenant"))
        states = dict(conn.execute("SELECT state,COUNT(*) FROM outbox GROUP BY state"))
        attempts = conn.execute("SELECT COALESCE(SUM(epoch),0) FROM outbox").fetchone()[0]
    with db(root / "target.sqlite") as conn:
        target = list(conn.execute("SELECT used FROM ledger ORDER BY tenant"))
        entries = conn.execute("SELECT COUNT(*) FROM inbox").fetchone()[0]
    return dict(stock=[x[0] for x in source], used=[x[0] for x in target], inbox=entries,
                attempts=attempts, pending=states.get("ready", 0),
                sent=states.get("sent", 0), dead=states.get("dead", 0))


def alert(state):
    if state["dead"]:
        return "quarantined"
    if state["pending"]:
        return "backlog"
    if not state["sent"]:
        return "no_traffic"
    if (state["sent"] != state["inbox"]
            or any(left + used != 5 for left, used in zip(state["stock"], state["used"], strict=True))):
        return "diverged"
    return "reconciled"


def crash(root, window):
    # No CLI writes to a supplied database. Run tiny fixed snippets from an empty child cwd.
    statements = {
        "before_event": 'm["submit"](p,"east","order",3,interrupt=True)',
        "after_submit": 'm["submit"](p,"east","order",3)',
        "before_inbox": 'm["consume"](p,m["claim"](p,"east","order",0),interrupt=True)',
        "before_ack": 'm["consume"](p,m["claim"](p,"east","order",10))',
    }
    program = ("import os,sys,runpy,pathlib; p=pathlib.Path.cwd(); m=runpy.run_path(sys.argv[1]); "
               + statements[window] + "; os._exit(74)")
    result = subprocess.run([sys.executable, "-I", "-B", "-c", program, HERE], cwd=root,
                            timeout=20, capture_output=True)
    expected = EXIT if window in {"before_event", "before_inbox"} else 74
    require(result.returncode == expected, f"child failed at {window} with status {result.returncode}")


def local():
    with tempfile.TemporaryDirectory(prefix="cw-recovery-") as tmp:
        root = Path(tmp)
        create(root)
        crash(root, "before_event")
        state = snapshot(root)
        require(state["stock"] == [5, 5] and alert(state) == "no_traffic", "partial source commit")
        crash(root, "after_submit")
        require(submit(root, "east", "order", 3) == "replay", "unknown commit outcome")
        state = snapshot(root)
        require(state["stock"] == [2, 5] and alert(state) == "backlog", "outbox not recoverable")
        crash(root, "before_inbox")
        state = snapshot(root)
        require(state["used"] == [0, 0] and not state["inbox"], "consumer did not roll back")
        require(not claim(root, "east", "order", 9), "active lease stolen")
        crash(root, "before_ack")
        state = snapshot(root)
        require(state["used"] == [3, 0] and state["inbox"] == state["pending"] == 1, "lost durable result")
        start = time.monotonic()
        gate = Barrier(2, timeout=5)

        def contend(_):
            gate.wait()
            return claim(root, "east", "order", 20)

        with ThreadPoolExecutor(max_workers=2) as pool:
            owners = [item for item in pool.map(contend, range(2)) if item]
        require(len(owners) == 1 and owners[0][-1] == 3, "lease acquisition race")
        current = owners[0]
        require(not settle(root, ("east", "order", 3, 2), 21, True), "stale ACK accepted")
        require(consume(root, current) == "duplicate", "ledger written twice")
        require(settle(root, current, 21, True), "owner could not acknowledge")
        recovered = snapshot(root)
        require(alert(recovered) == "reconciled" and recovered["attempts"] == 3, "missing reconciliation")
        elapsed = round((time.monotonic() - start) * 1000, 3)
        # Separate tenant, same command key. Inject a poison payload on the wire only.
        submit(root, "west", "order", 2)
        for tick in (0, 2, 6):
            message = claim(root, "west", "order", tick)
            require(message and settle(root, message, tick, False), "retry budget")
            require(not claim(root, "west", "order", tick + 1), "retry without backoff")
        dead = snapshot(root)
        require(alert(dead) == "quarantined" and dead["dead"] == 1 and dead["used"] == [3, 0],
                "dead letter unaccounted")
        require(not claim(root, "west", "order", 100), "unbounded retries")
        return dict(process_exits=4, fenced_stale_ack=True, claim_winners=len(owners),
                    duplicate_effects=recovered["inbox"] - 1, recovery_ms=elapsed,
                    after_recovery=recovered, after_quarantine=dead)


def mysql(binary):
    # Reuse the existing throwaway InnoDB instance. The harness checks its actual
    # datadir, disables all networking and shuts it down before deleting the directory.
    verify = runpy.run_path(str(HERE.with_name("mysql-lab.py")))["verify"]
    metrics = {}

    def exercise(sql, _session, _env):
        sql("""CREATE TABLE queue(id INT PRIMARY KEY, epoch INT NOT NULL, until_tick INT NOT NULL,
            delivered INT NOT NULL DEFAULT 0) ENGINE=InnoDB;
            INSERT INTO queue(id,epoch,until_tick) VALUES(1,0,0);
            CREATE TABLE applied(id INT PRIMARY KEY, units INT NOT NULL) ENGINE=InnoDB;
            CREATE TABLE totals(id INT PRIMARY KEY, used INT NOT NULL) ENGINE=InnoDB;
            INSERT INTO totals VALUES(1,0);""")
        gate = Barrier(2, timeout=5)

        def attempt(_):
            gate.wait()
            return sql("UPDATE queue SET epoch=epoch+1,until_tick=10 WHERE id=1 AND until_tick<=0 "
                       "AND delivered=0; SELECT ROW_COUNT();")

        with ThreadPoolExecutor(max_workers=2) as pool:
            require(sorted(pool.map(attempt, range(2))) == ["0", "1"], "two owners")
        require(sql("UPDATE queue SET epoch=epoch+1,until_tick=20 WHERE id=1 AND until_tick<=10;"
                    "SELECT epoch FROM queue;") == "2", "missing lease takeover")
        require(sql("UPDATE queue SET delivered=1 WHERE id=1 AND epoch=1 AND delivered=0;"
                    "SELECT ROW_COUNT();") == "0", "stale SQL acknowledgment")
        applied = ("START TRANSACTION; INSERT INTO applied VALUES(1,3) "
                   "ON DUPLICATE KEY UPDATE units=applied.units; SET @fresh=ROW_COUNT(); "
                   "UPDATE totals SET used=used+3 WHERE id=1 AND @fresh=1; COMMIT; SELECT @fresh;")
        require([sql(applied), sql(applied)] == ["1", "0"], "unexpected duplicate effects")
        require(sql("UPDATE queue SET delivered=1 WHERE id=1 AND epoch=2 AND delivered=0;"
                    "SELECT ROW_COUNT();") == "1", "missing SQL acknowledgment")
        require(sql("START TRANSACTION; UPDATE totals SET used=used+100 WHERE id=1; ROLLBACK; "
                    "SELECT used,(SELECT COUNT(*) FROM applied),"
                    "(SELECT delivered FROM queue) FROM totals;") == "3\t1\t1", "rollback or ledger")
        metrics.update(claim_winners=1, takeover_epoch=2, stale_acks_accepted=0, attempts=2,
                       receipts=1, units=3, rollback_verified=True)

    if os.name != "nt" or not binary.is_absolute():
        raise ValueError("provide an absolute trusted MySQL 8 Windows bin path")
    with tempfile.TemporaryDirectory(prefix="cw-innodb-") as tmp:
        metrics["version"] = verify(binary.resolve(strict=True), Path(tmp).resolve(), exercise)
    return metrics


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mysql-bin", type=Path, help="also run a private Windows MySQL 8 instance")
    args = parser.parse_args()
    results = {"sqlite": local()}
    if args.mysql_bin:
        results["mysql"] = mysql(args.mysql_bin)
    print(json.dumps(results, sort_keys=True))


if __name__ == "__main__":
    main()

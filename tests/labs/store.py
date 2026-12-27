"""Single-item inventory exercise. Use only a new disposable database."""
from contextlib import closing
import sqlite3


def initialize(db):
    with closing(sqlite3.connect(db)) as con, con:
        con.executescript("""
            CREATE TABLE stock(balance INTEGER NOT NULL CHECK(balance >= 0));
            INSERT INTO stock VALUES(5);
            CREATE TABLE receipt(id TEXT PRIMARY KEY, qty INTEGER NOT NULL CHECK(qty>0), balance INTEGER NOT NULL);
        """)


def snapshot(db):
    with closing(sqlite3.connect(db)) as con:
        return con.execute("SELECT balance, (SELECT COUNT(*) FROM receipt) FROM stock").fetchone()


def take(db, key, qty):
    if type(qty) is not int or not 0 < qty <= 2147483647 or not isinstance(key, str) or not key.strip():
        raise ValueError("invalid")
    with closing(sqlite3.connect(db, timeout=4)) as con, con:
        con.execute("BEGIN IMMEDIATE")
        prior = con.execute("SELECT qty, balance FROM receipt WHERE id=?", (key,)).fetchone()
        if prior:
            if prior[0] != qty:
                raise ValueError("conflict")
            return prior[1]
        cursor = con.execute("UPDATE stock SET balance=balance-? WHERE balance>=?", (qty, qty))
        if cursor.rowcount != 1:
            raise ValueError("insufficient")
        left = con.execute("SELECT balance FROM stock").fetchone()[0]
        con.execute("INSERT INTO receipt VALUES(?,?,?)", (key, qty, left))
        return left

"""Single-site ledger. Use a separate local SQLite file for each deployment."""
from contextlib import closing
import sqlite3

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, ConfigDict, Field


class Request(BaseModel):
    model_config = ConfigDict(extra="forbid")
    order: str = Field(pattern=r"^[a-zA-Z0-9-]{1,64}$")
    units: int = Field(strict=True, ge=1, le=1000)


def create_app(path="stock.sqlite"):
    app = FastAPI()
    with closing(sqlite3.connect(path)) as db, db:
        db.executescript("""
            CREATE TABLE IF NOT EXISTS stock(id INTEGER PRIMARY KEY, units INTEGER CHECK(units >= 0));
            CREATE TABLE IF NOT EXISTS receipts(id TEXT PRIMARY KEY, units INTEGER, remaining INTEGER);
            INSERT OR IGNORE INTO stock VALUES(1, 8);
        """)

    @app.get("/stock")
    def balance():
        with closing(sqlite3.connect(path)) as db:
            return {"left": db.execute("SELECT units FROM stock WHERE id=1").fetchone()[0]}

    @app.post("/take")
    def take(request: Request):
        try:
            with closing(sqlite3.connect(path)) as db, db:
                db.execute("BEGIN IMMEDIATE")
                prior = db.execute("SELECT units,remaining FROM receipts WHERE id=?", (request.order,)).fetchone()
                if prior:
                    if prior[0] != request.units:
                        raise HTTPException(409, "changed order")
                    return {"left": prior[1]}
                row = db.execute("UPDATE stock SET units=units-? WHERE id=1 AND units>=? RETURNING units",
                                 (request.units, request.units)).fetchone()
                if not row:
                    raise HTTPException(409, "insufficient stock")
                db.execute("INSERT INTO receipts VALUES(?,?,?)", (request.order, request.units, row[0]))
                return {"left": row[0]}
        except sqlite3.OperationalError as error:
            raise HTTPException(503, "ledger unavailable") from error

    return app

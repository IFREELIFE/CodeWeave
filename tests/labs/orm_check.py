"""Check committed state from a separate SQLAlchemy connection on disposable SQLite."""
from pathlib import Path
import tempfile

from sqlalchemy import Column, Integer, MetaData, Table, String, create_engine, insert, select, update
from sqlalchemy.engine import URL
from sqlalchemy.exc import IntegrityError
from sqlalchemy.pool import NullPool
from sqlalchemy.orm import Session


def verify(engine):
    schema = MetaData()
    stock = Table("stock", schema, Column("id", Integer, primary_key=True), Column("qty", Integer))
    receipts = Table("receipts", schema, Column("key", String, primary_key=True))
    schema.create_all(engine)
    with engine.begin() as con:
        con.execute(insert(stock).values(id=1, qty=5))

    def claim(key, n):
        with Session(engine) as session, session.begin():
            row = session.execute(update(stock).where(stock.c.id == 1, stock.c.qty >= n).values(qty=stock.c.qty-n))
            if row.rowcount != 1:
                return False
            session.execute(insert(receipts).values(key=key))
            return True

    assert claim("one", 3)
    try:
        claim("one", 1)
    except IntegrityError:
        pass
    else:
        raise AssertionError("missing uniqueness constraint")
    assert not claim("two", 3)
    with engine.connect() as con:
        assert con.scalar(select(stock.c.qty)) == 2
        assert con.scalars(select(receipts.c.key)).all() == ["one"]


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("assertions required")
    with tempfile.TemporaryDirectory() as work:
        db = create_engine(URL.create("sqlite", database=str(Path(work) / "stock.db")), poolclass=NullPool)
        try:
            verify(db)
        finally:
            db.dispose()
    print("PASS SQLAlchemy commit, uniqueness rollback, readback")

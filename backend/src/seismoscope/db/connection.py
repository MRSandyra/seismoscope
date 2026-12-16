import hashlib
from collections.abc import Iterator
from contextlib import contextmanager

from sqlalchemy import Connection, Engine, create_engine, text

from seismoscope.config import settings


def engine() -> Engine:
    return create_engine(
        settings.database_url, pool_pre_ping=True, connect_args={"connect_timeout": 5}
    )


@contextmanager
def dataset_lock(db: Engine, dataset: str) -> Iterator[Connection]:
    key = int.from_bytes(hashlib.sha256(dataset.encode()).digest()[:8], "big", signed=True)
    with db.connect() as connection:
        locked = connection.scalar(text("SELECT pg_try_advisory_lock(:key)"), {"key": key})
        connection.commit()
        if not locked:
            raise RuntimeError("Dataset busy: stop worker before running a mutation command")
        try:
            yield connection
        finally:
            connection.rollback()
            connection.execute(text("SELECT pg_advisory_unlock(:key)"), {"key": key})
            connection.commit()

import gzip
import hashlib
from datetime import timedelta
from pathlib import Path

from sqlalchemy import Engine, text

from seismoscope.normalization.source import utcnow


def store_raw(root: Path, body: bytes) -> str:
    root.mkdir(parents=True, exist_ok=True)
    name = hashlib.sha256(body).hexdigest() + ".json.gz"
    path = root / name
    if not path.exists():
        path.write_bytes(gzip.compress(body, mtime=0))
    return name


def maintain(root: Path, hours: int, max_mib: int, db: Engine | None = None) -> list[str]:
    root = root.resolve()
    if not root.exists():
        return []
    files = sorted(
        (p for p in root.glob("*.json.gz") if not p.is_symlink() and p.resolve().parent == root),
        key=lambda p: p.stat().st_mtime,
    )
    total = sum(p.stat().st_size for p in files)
    cutoff = (utcnow() - timedelta(hours=hours)).timestamp()
    removed = []
    for path in files:
        if path.stat().st_mtime < cutoff or total > max_mib * 1024 * 1024:
            total -= path.stat().st_size
            path.unlink()
            removed.append(path.name)
            if db:
                with db.begin() as conn:
                    conn.execute(
                        text(
                            "UPDATE ingest_runs SET raw_expired_at=now() "
                            "WHERE raw_reference=:p AND raw_expired_at IS NULL"
                        ),
                        {"p": path.name},
                    )
    return removed

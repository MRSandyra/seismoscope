import os

from seismoscope.ingestion.storage import maintain, store_raw


def test_retention_stays_in_root(tmp_path):
    root = tmp_path / "raw"
    name = store_raw(root, b"public source")
    evidence = tmp_path / "evidence.json"
    evidence.write_text("keep")
    os.utime(root / name, (1, 1))
    assert maintain(root, 24, 512) == [name]
    assert evidence.read_text() == "keep"

from copy import deepcopy

from seismoscope.normalization.source import normalize


def test_explicit_deleted_status_verified_source_format(feature):
    # Source format verified against docs/evidence/deleted-source.geojson.
    # This mutation is SYNTHETIC, not an observed revision of the demo event.
    tombstone = deepcopy(feature)
    tombstone["properties"]["status"] = "deleted"
    assert normalize(tombstone)["is_deleted"] is True
    assert normalize(feature)["is_deleted"] is False

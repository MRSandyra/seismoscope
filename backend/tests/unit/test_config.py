import pytest

from seismoscope.config import Settings


def test_scope_change_fails_before_using_old_dataset():
    with pytest.raises(ValueError, match="new dataset/bootstrap"):
        Settings(study_bbox="90,-12,142,7")
    with pytest.raises(ValueError, match="new dataset/bootstrap"):
        Settings(acquisition_min_magnitude=3.0)
    with pytest.raises(ValueError, match=">=60"):
        Settings(feed_interval_seconds=30)

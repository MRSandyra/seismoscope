import json
from pathlib import Path

import pytest


@pytest.fixture
def feature():
    """Synthetic contract fixture; never imported into the real demo."""
    return json.loads((Path(__file__).parent / "fixtures/synthetic-earthquake.geojson").read_text())

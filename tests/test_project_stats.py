import json

import pytest

from ecommerce.project_stats import DBT_DIR, count_models, count_tests


def test_counts_models_per_layer():
    assert count_models() == {"staging": 8, "intermediate": 3, "core": 5, "analytics": 7}


@pytest.mark.skipif(
    not (DBT_DIR / "target" / "manifest.json").exists(), reason="run `make build` first"
)
def test_test_counts_match_the_dbt_manifest():
    manifest = json.loads((DBT_DIR / "target" / "manifest.json").read_text())
    data = sum(1 for n in manifest["nodes"].values() if n["resource_type"] == "test")
    unit = len(manifest.get("unit_tests", {}))
    assert count_tests() == {"data": data, "unit": unit}

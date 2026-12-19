"""Count the dbt models and tests from the project files.

The dashboard runs without dbt (it only reads Parquet exports), so it cannot ask dbt
how many models and tests there are. These counts are read from the model and schema
files instead, and a test checks them against dbt's own manifest.
"""

from __future__ import annotations

from pathlib import Path

import yaml

DBT_DIR = Path(__file__).resolve().parents[2] / "dbt"
LAYERS = {
    "staging": "models/staging",
    "intermediate": "models/intermediate",
    "core": "models/marts/core",
    "analytics": "models/marts/analytics",
}


def count_models(dbt_dir: Path = DBT_DIR) -> dict[str, int]:
    """Count the SQL models in each layer."""
    return {layer: len(list((dbt_dir / path).glob("*.sql"))) for layer, path in LAYERS.items()}


def _schema_tests(entry: dict) -> int:
    return len(entry.get("data_tests", []))


def count_tests(dbt_dir: Path = DBT_DIR) -> dict[str, int]:
    """Count the data tests (generic + singular) and unit tests defined in the project."""
    data = len(list((dbt_dir / "tests").glob("*.sql")))
    unit = 0
    for path in (dbt_dir / "models").rglob("*.yml"):
        spec = yaml.safe_load(path.read_text()) or {}
        unit += len(spec.get("unit_tests", []))
        for model in spec.get("models", []):
            data += _schema_tests(model)
            data += sum(_schema_tests(col) for col in model.get("columns", []))
        for source in spec.get("sources", []):
            for table in source.get("tables", []):
                data += _schema_tests(table)
                data += sum(_schema_tests(col) for col in table.get("columns", []))
    return {"data": data, "unit": unit}

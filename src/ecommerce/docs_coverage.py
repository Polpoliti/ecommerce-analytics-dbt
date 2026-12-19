"""Fail when a column that exists in the warehouse has no description in dbt.

Reads the ``manifest.json`` (what the schema files describe) and ``catalog.json``
(what the warehouse actually contains) that ``dbt docs generate`` writes, so a new
column cannot reach the published docs undocumented.

Usage: python -m ecommerce.docs_coverage [dbt/target]
"""

from __future__ import annotations

import json
import logging
import sys
from pathlib import Path

logger = logging.getLogger(__name__)

DEFAULT_TARGET = Path(__file__).resolve().parents[2] / "dbt" / "target"


def undocumented_columns(target: Path) -> list[str]:
    """Return ``model.column`` for every warehouse column without a description."""
    manifest = json.loads((target / "manifest.json").read_text())
    catalog = json.loads((target / "catalog.json").read_text())
    missing = []
    for node_id, node in manifest["nodes"].items():
        if node["resource_type"] != "model":
            continue
        described = {
            name.lower() for name, col in node["columns"].items() if col.get("description")
        }
        actual = catalog["nodes"].get(node_id, {}).get("columns", {})
        missing += [
            f"{node['name']}.{col['name'].lower()}"
            for col in actual.values()
            if col["name"].lower() not in described
        ]
    return sorted(missing)


def main() -> int:
    """Log undocumented columns and return a non-zero exit code if there are any."""
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    target = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_TARGET
    missing = undocumented_columns(target)
    for name in missing:
        logger.error("undocumented column: %s", name)
    if not missing:
        logger.info("every model column has a description")
    return 1 if missing else 0


if __name__ == "__main__":
    sys.exit(main())

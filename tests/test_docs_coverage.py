import json

from ecommerce.docs_coverage import undocumented_columns


def write(tmp_path, manifest_cols: dict, catalog_cols: list[str]):
    node = "model.olist.fct_orders"
    manifest = {
        "nodes": {
            node: {
                "resource_type": "model",
                "name": "fct_orders",
                "description": "One row per order.",
                "columns": {k: {"name": k, "description": v} for k, v in manifest_cols.items()},
            },
            "test.olist.x": {"resource_type": "test", "name": "x", "columns": {}},
        }
    }
    catalog = {"nodes": {node: {"columns": {c.upper(): {"name": c} for c in catalog_cols}}}}
    (tmp_path / "manifest.json").write_text(json.dumps(manifest))
    (tmp_path / "catalog.json").write_text(json.dumps(catalog))
    return tmp_path


def test_reports_columns_in_the_warehouse_without_a_description(tmp_path):
    target = write(
        tmp_path,
        {"order_id": "Primary key.", "items_value": ""},
        ["order_id", "items_value", "freight_value"],
    )
    assert undocumented_columns(target) == ["fct_orders.freight_value", "fct_orders.items_value"]


def test_fully_documented_project_passes(tmp_path):
    target = write(tmp_path, {"order_id": "Primary key."}, ["order_id"])
    assert undocumented_columns(target) == []

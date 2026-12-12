"""Export the analytics marts the dashboard needs as small Parquet files.

The dashboard reads these files instead of the DuckDB warehouse, so it can be
deployed without the raw data or a dbt run. Every file is an aggregate; no
customer-level rows leave the warehouse.
"""

from __future__ import annotations

import logging
import os
from pathlib import Path

import duckdb

logger = logging.getLogger(__name__)

ROOT = Path(__file__).resolve().parents[2]
WAREHOUSE = Path(os.getenv("OLIST_DUCKDB_PATH", ROOT / "warehouse" / "olist.duckdb"))
OUT_DIR = ROOT / "app" / "data"

QUERIES = {
    "monthly_kpis": "select * from analytics.mart_monthly_kpis order by purchase_month",
    "cohort_retention": """
        select * from analytics.mart_cohort_retention order by cohort_month, months_since_first
    """,
    "delivery_reviews": "select * from analytics.mart_delivery_reviews order by delay_bucket",
    "category_revenue": "select * from analytics.mart_category_revenue order by revenue desc",
    "state_performance": "select * from analytics.mart_state_performance order by revenue desc",
    "seller_concentration": """
        select revenue_rank, seller_percentile, cumulative_share
        from analytics.mart_seller_concentration order by revenue_rank
    """,
    "rfm_segments": """
        select
            segment,
            count(*) as customers,
            count(*) / sum(count(*)) over () as customer_share,
            sum(monetary) as revenue,
            sum(monetary) / sum(sum(monetary)) over () as revenue_share,
            avg(monetary) as avg_spend,
            avg(recency_days) as avg_recency_days
        from analytics.mart_customer_rfm
        group by segment
        order by revenue desc
    """,
}


def export(warehouse: Path = WAREHOUSE, out_dir: Path = OUT_DIR) -> None:
    """Write one Parquet file per query in ``QUERIES``."""
    out_dir.mkdir(parents=True, exist_ok=True)
    with duckdb.connect(str(warehouse), read_only=True) as con:
        for name, sql in QUERIES.items():
            # Rounding removes last-digit float noise from parallel aggregation, so
            # re-running the export on the same data gives byte-identical files.
            df = con.sql(sql).df().round(6)
            df.to_parquet(out_dir / f"{name}.parquet", index=False)
            logger.info("%-22s %6d rows", name, len(df))


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
    export()

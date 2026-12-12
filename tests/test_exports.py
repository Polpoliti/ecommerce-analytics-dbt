"""Checks on the Parquet files the dashboard reads.

The invariant tests run on the committed files. The freshness test compares them
with the warehouse and only runs where the warehouse has been built (`make build`).
"""

import duckdb
import pandas as pd
import pytest

from ecommerce.export import OUT_DIR, QUERIES, WAREHOUSE


def load(name: str) -> pd.DataFrame:
    return pd.read_parquet(OUT_DIR / f"{name}.parquet")


def test_every_export_exists_and_is_small():
    for name in QUERIES:
        path = OUT_DIR / f"{name}.parquet"
        assert path.exists(), f"missing {path}; run `make export`"
        assert path.stat().st_size < 500_000


def test_revenue_is_the_same_by_month_category_and_state():
    by_month = load("monthly_kpis")["revenue"].sum()
    assert load("category_revenue")["revenue"].sum() == pytest.approx(by_month)
    assert load("state_performance")["revenue"].sum() == pytest.approx(by_month)
    assert load("rfm_segments")["revenue"].sum() == pytest.approx(by_month)


def test_shares_sum_to_one():
    for name, col in [
        ("category_revenue", "revenue_share"),
        ("state_performance", "revenue_share"),
        ("delivery_reviews", "order_share"),
        ("rfm_segments", "customer_share"),
    ]:
        # Exports are rounded to 6 decimals, so allow a little rounding error.
        assert load(name)[col].sum() == pytest.approx(1.0, abs=1e-4), name


def test_cohort_retention_starts_at_one_and_stays_in_range():
    cohorts = load("cohort_retention")
    assert (cohorts.loc[cohorts["months_since_first"] == 0, "retention_rate"] == 1).all()
    assert cohorts["retention_rate"].between(0, 1).all()


def test_seller_pareto_curve_is_monotonic_and_ends_at_one():
    curve = load("seller_concentration")["cumulative_share"]
    assert curve.is_monotonic_increasing
    assert curve.iloc[-1] == pytest.approx(1.0)


@pytest.mark.skipif(not WAREHOUSE.exists(), reason="warehouse not built")
def test_exports_match_the_warehouse():
    with duckdb.connect(str(WAREHOUSE), read_only=True) as con:
        for name, sql in QUERIES.items():
            pd.testing.assert_frame_equal(
                load(name), con.sql(sql).df().round(6), check_dtype=False, obj=name
            )

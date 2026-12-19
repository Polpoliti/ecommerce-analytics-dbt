"""Rebuild the headline numbers from the raw CSVs in pandas and compare them with dbt.

The dbt models and this file are two independent implementations of the same definitions
(DECISIONS.md #5-#8). If a join or filter in the SQL goes wrong, the two disagree. The raw
data is downloaded by ``make data``, so these tests run in the CI job that builds dbt and
are skipped elsewhere.
"""

from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
EXPORTS = ROOT / "app" / "data"

pytestmark = pytest.mark.skipif(
    not (RAW / "olist_orders_dataset.csv").exists(), reason="run `make data` first"
)


@pytest.fixture(scope="module")
def orders() -> pd.DataFrame:
    """Valid orders in the analysis window, one row per order, with basket and review."""
    o = pd.read_csv(
        RAW / "olist_orders_dataset.csv",
        parse_dates=[
            "order_purchase_timestamp",
            "order_delivered_customer_date",
            "order_estimated_delivery_date",
        ],
    )
    o = o.merge(pd.read_csv(RAW / "olist_customers_dataset.csv"), on="customer_id")
    window = o["order_purchase_timestamp"].between("2017-01-01", "2018-08-31 23:59:59")
    o = o[window & ~o["order_status"].isin(["canceled", "unavailable"])]
    items = pd.read_csv(RAW / "olist_order_items_dataset.csv")
    basket = items.groupby("order_id").agg(
        items_value=("price", "sum"), freight=("freight_value", "sum")
    )
    reviews = pd.read_csv(
        RAW / "olist_order_reviews_dataset.csv",
        parse_dates=["review_creation_date", "review_answer_timestamp"],
    )
    latest = reviews.sort_values(["review_answer_timestamp", "review_creation_date"])
    latest = latest.drop_duplicates("order_id", keep="last")[["order_id", "review_score"]]
    o = o.merge(basket, left_on="order_id", right_index=True, how="left")
    o = o.merge(latest, on="order_id", how="left")
    o["month"] = o["order_purchase_timestamp"].dt.to_period("M").dt.to_timestamp()
    delivered = o["order_delivered_customer_date"].dt.normalize()
    o["delay_days"] = (delivered - o["order_estimated_delivery_date"].dt.normalize()).dt.days
    return o


@pytest.fixture(scope="module")
def items(orders) -> pd.DataFrame:
    """Order items of valid orders, with the English category name."""
    i = pd.read_csv(RAW / "olist_order_items_dataset.csv")
    i = i[i["order_id"].isin(orders["order_id"])]
    products = pd.read_csv(RAW / "olist_products_dataset.csv")
    names = pd.read_csv(RAW / "product_category_name_translation.csv")
    products = products.merge(names, on="product_category_name", how="left")
    products["category"] = (
        products["product_category_name_english"]
        .fillna(products["product_category_name"])
        .fillna("unknown")
    )
    return i.merge(products[["product_id", "category"]], on="product_id", how="left")


def export(name: str) -> pd.DataFrame:
    return pd.read_parquet(EXPORTS / f"{name}.parquet")


def test_monthly_orders_and_revenue(orders):
    mine = orders.groupby("month").agg(orders=("order_id", "size"), revenue=("items_value", "sum"))
    dbt = export("monthly_kpis").assign(month=lambda d: pd.to_datetime(d["purchase_month"]))
    dbt = dbt.set_index("month")[["orders", "revenue"]]
    pd.testing.assert_frame_equal(mine, dbt, check_dtype=False, check_names=False, atol=0.01)


def test_repeat_buyer_share(orders):
    per_person = orders.groupby("customer_unique_id")["order_id"].nunique()
    rfm = export("rfm_segments")
    assert rfm["customers"].sum() == len(per_person)
    loyal = rfm.loc[rfm["segment"].str.startswith("Loyal"), "customers"].sum()
    assert loyal == (per_person >= 2).sum()


def test_delivery_buckets(orders):
    d = orders[(orders["order_status"] == "delivered") & orders["review_score"].notna()]
    d = d[d["order_delivered_customer_date"].notna()]
    bucket = pd.cut(
        d["delay_days"],
        [-np.inf, -10, -1, 0, 3, 7, 14, np.inf],
        labels=["1", "2", "3", "4", "5", "6", "7"],
    )
    mine = d.groupby(bucket, observed=True).agg(
        orders=("order_id", "size"),
        avg=("review_score", "mean"),
        low=("review_score", lambda s: (s <= 2).mean()),
    )
    dbt = export("delivery_reviews").sort_values("delay_bucket")
    assert mine["orders"].tolist() == dbt["orders"].tolist()
    np.testing.assert_allclose(mine["avg"], dbt["avg_review_score"], atol=1e-6)
    np.testing.assert_allclose(mine["low"], dbt["low_review_share"], atol=1e-6)


def test_state_revenue_and_freight(orders):
    g = orders.assign(ratio=orders["freight"] / orders["items_value"]).groupby("customer_state")
    mine = pd.DataFrame({"revenue": g["items_value"].sum(), "freight": g["ratio"].mean()})
    dbt = export("state_performance").set_index("state")
    mine = mine.loc[dbt.index]
    np.testing.assert_allclose(mine["revenue"], dbt["revenue"], atol=1e-6)
    np.testing.assert_allclose(mine["freight"], dbt["avg_freight_ratio"], atol=1e-6)


def test_category_revenue(items):
    mine = items.groupby("category")["price"].sum()
    dbt = export("category_revenue").set_index("category")["revenue"]
    np.testing.assert_allclose(mine.loc[dbt.index], dbt, atol=1e-6)
    assert len(mine) == len(dbt)


def test_seller_concentration(items):
    revenue = items.groupby("seller_id")["price"].sum().sort_values(ascending=False)
    share = revenue.cumsum() / revenue.sum()
    dbt = export("seller_concentration")
    assert len(dbt) == len(revenue)
    np.testing.assert_allclose(share.to_numpy(), dbt["cumulative_share"].to_numpy(), atol=1e-6)

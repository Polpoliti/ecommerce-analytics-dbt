"""The numbers quoted in the README and the dashboard match the committed results.

The README is written by hand, so these tests stop it from drifting away from the
exports in ``app/data`` and the A/B results in ``reports/ab_results.json``.
"""

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
README = (ROOT / "README.md").read_text()
APP = (ROOT / "app" / "streamlit_app.py").read_text()
AB = json.loads((ROOT / "reports" / "ab_results.json").read_text())


def test_ab_p_values_are_labelled_raw_and_holm_in_the_readme():
    raw = AB["tests"][0]["p_value"]
    holm = AB["holm_adjusted_p"]["retention_7"]
    assert f"p = {raw:.4f}" in README
    assert f"{holm:.3f} after Holm" in README


def test_dashboard_summary_card_names_the_holm_p_value():
    summary = APP[APP.index('<div class="tag">Experiment</div>') :]
    summary = summary[: summary.index("</div>\n</div>")]
    assert 'holm_adjusted_p"]["retention_7"]' in summary


def _exports():
    import pandas as pd

    data = ROOT / "app" / "data"
    return {p.stem: pd.read_parquet(p) for p in data.glob("*.parquet")}


def test_headline_business_numbers_match_the_exports():
    import pandas as pd

    e = _exports()
    kpis = e["monthly_kpis"]
    months = pd.to_datetime(kpis["purchase_month"])
    revenue = float(kpis["revenue"].sum())
    orders = int(kpis["orders"].sum())
    jan_aug = kpis[months.dt.month <= 8].groupby(months.dt.year)["revenue"].sum()
    yoy = float(jan_aug[2018] / jan_aug[2017] - 1)

    rfm = e["rfm_segments"]
    repeat = float(rfm.loc[rfm["segment"].str.startswith("Loyal"), "customer_share"].sum())

    sellers = e["seller_concentration"]
    half = float(sellers.loc[sellers["cumulative_share"] >= 0.5, "seller_percentile"].iloc[0])
    eighty = float(sellers.loc[sellers["cumulative_share"] >= 0.8, "seller_percentile"].iloc[0])

    delivery = e["delivery_reviews"]
    late = delivery["delay_bucket"].str[0].astype(int) >= 4
    low = delivery["orders"] * delivery["low_review_share"]

    states = e["state_performance"].set_index("state")
    top10 = float(e["category_revenue"].head(10)["revenue_share"].sum())

    expected = [
        f"{orders:,} valid orders",
        f"R${revenue / 1e6:.1f}M",
        f"{yoy:.0%} year over year",
        f"Only **{repeat:.1%} of customers ever placed a second order**",
        f"top {half:.0%} of {len(sellers):,} sellers generate half of all revenue",
        f"top {eighty:.0%} generate 80%",
        f"Delivered orders that have a review ({int(delivery['orders'].sum()):,} orders",
        f"Only **{late_share(delivery, late):.1%} of orders arrive late",
        f"they produce {float(low[late].sum() / low.sum()):.0%} of all 1-2 star reviews",
        f"São Paulo state alone is {states.loc['SP', 'revenue_share']:.0%} of revenue",
        f"The top 10 categories are {top10:.0%}",
    ]
    missing = [text for text in expected if text not in README]
    assert not missing, f"README is out of date: {missing}"


def late_share(delivery, late) -> float:
    return float(delivery.loc[late, "order_share"].sum())


def test_ab_table_matches_the_results_file():
    r7 = AB["tests"][0]
    n = AB["groups"]
    expected = [
        f"{r7['rate_control']:.2%}",
        f"{r7['rate_treatment']:.2%}",
        f"**{r7['diff'] * 100:.2f} pt** ({r7['ci_low'] * 100:.2f} to {r7['ci_high'] * 100:.2f})",
        f"{n['n_control']:,} vs. {n['n_treatment']:,}",
        f"{n['n_control'] + n['n_treatment']:,} players",
        f"p = {AB['srm']['p_value']:.4f}",
    ]
    missing = [text for text in expected if text not in README]
    assert not missing, f"README is out of date: {missing}"


def test_model_and_test_counts_match_the_dbt_project():
    from ecommerce.project_stats import count_models, count_tests

    models, tests = count_models(), count_tests()
    expected = [
        f"builds {sum(models.values())} models in four layers",
        f"runs {tests['data']} data tests and {tests['unit']} unit tests",
        f"staging<br/>{models['staging']} views",
        f"intermediate<br/>{models['intermediate']} views",
    ]
    missing = [text for text in expected if text not in README]
    assert not missing, f"README is out of date: {missing}"


def test_secondary_ab_numbers_match_the_results_file():
    r1 = AB["tests"][1]
    holm = AB["holm_adjusted_p"]
    rounds = AB["game_rounds"]
    boot = AB["bootstrap_retention_7_ci"]
    power = AB["power"]
    peek = AB["peeking_false_positive_rate"]
    expected = [
        f"| 1-day retention | {r1['rate_control']:.2%} | {r1['rate_treatment']:.2%} | "
        f"{r1['diff'] * 100:.2f} pt ({r1['ci_low'] * 100:.2f} to {r1['ci_high'] * 100:+.2f}) | "
        f"{holm['retention_1']:.2f} |",
        f"| Game rounds (median) | {rounds['median_control']:.0f} | "
        f"{rounds['median_treatment']:.0f} | Mann-Whitney | {holm['sum_gamerounds']:.2f} |",
        f"| {holm['retention_7']:.3f} |",
        f"about {abs(AB['tests'][0]['relative_lift']):.0%} in relative terms",
        f"({boot[0] * 100:.2f} to {boot[1] * 100:.2f} pt)",
        f"detect a {power['mde_retention_7_at_80pct_power'] * 100:.2f}-point drop",
        f"would need {power['n_per_group_for_half_pt_drop']:,} players per group",
        f"from\n{peek['1']:.0%} to **{peek['20']:.0%}**",
    ]
    missing = [text for text in expected if text not in README]
    assert not missing, f"README is out of date: {missing}"


def test_seller_and_freight_numbers_match_the_exports():
    e = _exports()
    sellers = e["seller_concentration"]
    top_half = int((sellers["cumulative_share"] < 0.5).sum()) + 1
    states = e["state_performance"].set_index("state")["avg_freight_ratio"]
    expected = [
        f"top ~{round(top_half, -1)} sellers",
        f"{states['BA']:.1%} in BA vs. {states['SP']:.1%} in SP",
    ]
    missing = [text for text in expected if text not in README]
    assert not missing, f"README is out of date: {missing}"


def test_quality_section_and_decisions_use_the_project_counts():
    from ecommerce.project_stats import count_models, count_tests

    models, tests = sum(count_models().values()), count_tests()
    decisions = (ROOT / "DECISIONS.md").read_text()
    assert f"**{tests['data']} data tests:**" in README
    assert f"**{tests['unit']} unit tests**" in README
    assert f"across {models} models" in decisions


def test_dashboard_shows_the_holm_p_value_with_one_precision():
    holm7 = [
        line for line in APP.splitlines() if "holm_adjusted_p" in line and "retention_7" in line
    ]
    assert holm7, "the dashboard no longer shows the Holm-adjusted p-value"
    assert all(":.3f}" in line for line in holm7), holm7


def test_state_delivery_claims_match_the_exports():
    states = _exports()["state_performance"].set_index("state")
    rate = states["late_share"]
    late = states["orders"] * rate
    excess = (late - states["orders"] * late.sum() / states["orders"].sum()).clip(lower=0)
    top_two = excess.sort_values(ascending=False).head(2)
    readme = " ".join(README.split())
    expected = [
        f"Janeiro is late on {rate['RJ']:.1%} of orders, against {rate['SP']:.1%} in São Paulo",
        f"Bahia ({rate['BA']:.1%}) and Ceará ({rate['CE']:.1%}) are late as often",
        f"Rio de Janeiro and Bahia hold {top_two.sum() / excess.sum():.0%} of the extra late",
    ]
    missing = [text for text in expected if text not in readme]
    assert not missing, f"README is out of date: {missing}"
    assert list(top_two.index) == ["RJ", "BA"]
    sp_review = states.loc["SP", "avg_review_score"]
    assert (states.loc[["RJ", "BA", "CE"], "avg_review_score"] < sp_review).all()


def test_decisions_state_share_matches_the_exports():
    states = _exports()["state_performance"].set_index("state")
    share = states.loc["SP", "orders"] / states["orders"].sum()
    decisions = " ".join((ROOT / "DECISIONS.md").read_text().split())
    assert f"only because it has {share:.0%} of all orders" in decisions

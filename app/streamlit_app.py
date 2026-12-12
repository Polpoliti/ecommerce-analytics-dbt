"""Olist e-commerce dashboard: the findings behind the business memo in the README.

Reads the small Parquet exports in ``app/data`` (built by ``make export``) and
the A/B results in ``reports/ab_results.json``, so it runs without the warehouse.
"""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "app" / "data"
REPO_URL = "https://github.com/Polpoliti/ecommerce-analytics-dbt"

INK, MUTED, ACCENT, SOFT = "#1f2937", "#6b7280", "#1e4e79", "#c7d7e8"
GOOD, BAD = "#2f855a", "#c05621"
FONT = "Inter, -apple-system, Segoe UI, sans-serif"

st.set_page_config(page_title="Olist E-commerce Analytics", page_icon="📦", layout="wide")
st.markdown(
    f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');
html, body, [class*="css"], .stMarkdown {{ font-family: {FONT}; }}
#MainMenu, footer, header[data-testid="stHeader"] {{ visibility: hidden; height: 0; }}
.block-container {{ padding-top: 2.2rem; padding-bottom: 2rem; max-width: 1180px; }}
.hero-title {{ font-size: 2.0rem; font-weight: 700; color: {INK}; }}
.hero-sub {{ color: {MUTED}; font-size: 1.0rem; margin: 0.3rem 0 1.2rem 0; }}
.kpis {{ display: grid; grid-template-columns: repeat(4, 1fr); gap: 0.8rem;
         margin-bottom: 1.4rem; }}
.kpi {{ border: 1px solid #e5e7eb; border-radius: 12px; padding: 0.9rem 1.1rem; }}
.label {{ color: {MUTED}; font-size: 0.78rem; font-weight: 500; text-transform: uppercase;
         letter-spacing: 0.04em; }}
.value {{ font-size: 1.6rem; font-weight: 700; color: {INK}; }}
.sub {{ color: {MUTED}; font-size: 0.8rem; }}
.finding {{ border-left: 4px solid {ACCENT}; background: #f8fafc; border-radius: 0 10px 10px 0;
           padding: 0.8rem 1.1rem; margin: 0.4rem 0 1.0rem 0; color: {INK}; }}
.note {{ color: {MUTED}; font-size: 0.82rem; }}
.footer {{ color: {MUTED}; font-size: 0.8rem; border-top: 1px solid #e5e7eb;
          padding-top: 0.9rem; margin-top: 2rem; }}
.footer a {{ color: {ACCENT}; text-decoration: none; }}
</style>
""",
    unsafe_allow_html=True,
)


@st.cache_data
def load(name: str) -> pd.DataFrame:
    """Read one exported mart."""
    return pd.read_parquet(DATA / f"{name}.parquet")


@st.cache_data
def ab_results() -> dict:
    """A/B test results written by ``make ab``."""
    return json.loads((ROOT / "reports" / "ab_results.json").read_text())


def style(fig: go.Figure, height: int = 340) -> go.Figure:
    """Apply the dashboard's chart style."""
    fig.update_layout(
        height=height,
        margin={"l": 10, "r": 20, "t": 10, "b": 10},
        font={"family": FONT, "color": INK, "size": 13},
        plot_bgcolor="white",
        paper_bgcolor="white",
        showlegend=False,
        hoverlabel={"font_family": FONT},
    )
    fig.update_xaxes(showgrid=False, zeroline=False)
    fig.update_yaxes(showgrid=True, gridcolor="#f0f2f5", zeroline=False)
    return fig


def finding(text: str) -> None:
    """Render a highlighted takeaway."""
    st.markdown(f'<div class="finding">{text}</div>', unsafe_allow_html=True)


def note(text: str) -> None:
    """Render a muted footnote."""
    st.markdown(f'<div class="note">{text}</div>', unsafe_allow_html=True)


def weighted(df: pd.DataFrame, column: str) -> float:
    """Order-weighted mean of a per-group average."""
    return float((df[column] * df["orders"]).sum() / df["orders"].sum())


def brl(value: float) -> str:
    """R$13.4M / R$850K / R$137."""
    if value >= 1e6:
        return f"R${value / 1e6:.1f}M"
    return f"R${value / 1e3:.0f}K" if value >= 1e4 else f"R${value:,.0f}"


kpis = load("monthly_kpis")
cohorts = load("cohort_retention")
delivery = load("delivery_reviews")
categories = load("category_revenue")
states = load("state_performance")
sellers = load("seller_concentration")
rfm = load("rfm_segments")
ab = ab_results()

# --- Header ---------------------------------------------------------------------

repeat = cohorts[cohorts["months_since_first"] > 0]
repeat_rate = (
    1
    - rfm.loc[rfm["segment"].str.startswith(("New", "Lapsed")), "customers"].sum()
    / rfm["customers"].sum()
)
st.markdown(
    f"""
<div class="hero-title">Olist E-commerce Analytics</div>
<div class="hero-sub">What drives revenue and customer satisfaction at a Brazilian marketplace,
from {kpis["orders"].sum():,.0f} orders (Jan 2017 to Aug 2018), modelled with dbt and DuckDB.</div>
<div class="kpis">
  <div class="kpi"><div class="label">Revenue</div>
    <div class="value">{brl(kpis["revenue"].sum())}</div>
    <div class="sub">item prices, valid orders</div></div>
  <div class="kpi"><div class="label">Avg order value</div>
    <div class="value">{brl(kpis["revenue"].sum() / kpis["orders"].sum())}</div>
    <div class="sub">excluding freight</div></div>
  <div class="kpi"><div class="label">Repeat customers</div>
    <div class="value">{repeat_rate:.1%}</div>
    <div class="sub">bought twice or more</div></div>
  <div class="kpi"><div class="label">Avg review</div>
    <div class="value">{weighted(kpis, "avg_review_score"):.2f} / 5</div>
    <div class="sub">across all reviewed orders</div></div>
</div>
""",
    unsafe_allow_html=True,
)

tabs = st.tabs(["Growth", "Delivery and reviews", "Customers", "Revenue drivers", "A/B test"])

# --- Growth ----------------------------------------------------------------------

with tabs[0]:
    h1_17 = kpis[kpis["purchase_month"].between("2017-01-01", "2017-08-01")]["revenue"].sum()
    h1_18 = kpis[kpis["purchase_month"].between("2018-01-01", "2018-08-01")]["revenue"].sum()
    finding(
        f"Revenue grew <b>{h1_18 / h1_17 - 1:.0%}</b> year over year (Jan-Aug 2018 vs. 2017), "
        "almost entirely from new customers. Growth flattened from early 2018."
    )
    fig = go.Figure(
        go.Bar(
            x=kpis["purchase_month"],
            y=kpis["revenue"],
            marker_color=SOFT,
            hovertemplate="%{x|%b %Y}: R$%{y:,.0f}<extra></extra>",
        )
    )
    peak = kpis.loc[kpis["revenue"].idxmax()]
    fig.add_annotation(
        x=peak["purchase_month"], y=peak["revenue"], text="Black Friday", showarrow=False, yshift=12
    )
    fig.update_yaxes(tickprefix="R$", tickformat="~s")
    st.plotly_chart(style(fig), width="stretch")
    note("Monthly revenue = sum of item prices of orders that were not canceled or unavailable.")

# --- Delivery ----------------------------------------------------------------------

with tabs[1]:
    on_time = delivery[delivery["delay_bucket"].str[0].astype(int) <= 3]
    late = delivery[delivery["delay_bucket"].str[0].astype(int) >= 5]
    finding(
        f"Late delivery is the biggest lever on satisfaction. Orders arriving 4+ days late "
        f"average <b>{weighted(late, 'avg_review_score'):.1f}"
        f"</b> stars vs. <b>{weighted(on_time, 'avg_review_score'):.1f}"
        f"</b> for on-time orders, and <b>{weighted(late, 'low_review_share'):.0%}"
        "</b> of them get a 1-2 star review."
    )
    labels = delivery["delay_bucket"].str[3:]
    colors = [GOOD if int(b[0]) <= 3 else BAD for b in delivery["delay_bucket"]]
    left, right = st.columns(2, gap="large")
    with left:
        st.markdown("**Average review score**")
        fig = go.Figure(
            go.Bar(
                x=labels,
                y=delivery["avg_review_score"],
                marker_color=colors,
                text=delivery["avg_review_score"].round(2),
                textposition="outside",
                cliponaxis=False,
            )
        )
        fig.update_yaxes(range=[0, 5])
        st.plotly_chart(style(fig), width="stretch")
    with right:
        st.markdown("**Share of orders**")
        fig = go.Figure(
            go.Bar(
                x=labels,
                y=delivery["order_share"],
                marker_color=SOFT,
                text=(delivery["order_share"] * 100).round(1).astype(str) + "%",
                textposition="outside",
                cliponaxis=False,
            )
        )
        fig.update_yaxes(tickformat=".0%")
        st.plotly_chart(style(fig), width="stretch")
    st.markdown("**By state: slower regions are late more often and review worse**")
    top = states.head(12)
    fig = go.Figure(
        go.Scatter(
            x=top["late_share"],
            y=top["avg_review_score"],
            mode="markers+text",
            text=top["state"],
            textposition="top center",
            marker={
                "size": (top["orders"] / top["orders"].max()) ** 0.5 * 50 + 8,
                "color": ACCENT,
                "opacity": 0.75,
            },
            hovertemplate="%{text}: %{x:.1%} late, %{y:.2f} stars<extra></extra>",
        )
    )
    fig.update_xaxes(
        title="Share of orders delivered late", tickformat=".0%", showgrid=True, gridcolor="#f0f2f5"
    )
    fig.update_yaxes(title="Average review")
    st.plotly_chart(style(fig, 380), width="stretch")
    note(
        "Delivered orders with a review. Late = delivered after the estimated date shown to the "
        "customer at purchase. Bubble size = orders. 12 largest states."
    )

# --- Customers ------------------------------------------------------------------------

with tabs[2]:
    m1 = repeat[repeat["months_since_first"] == 1]
    m1_rate = m1["active_customers"].sum() / m1["cohort_size"].sum()
    finding(
        f"Olist is a one-purchase business: only <b>{repeat_rate:.1%}</b> of customers ever order "
        f"again, and <b>{m1_rate:.2%}</b> come back in the following month. Growth depends on "
        "acquisition, so the cheapest win is converting first-time buyers."
    )
    left, right = st.columns([1.3, 1], gap="large")
    with left:
        st.markdown("**Monthly retention by first-purchase cohort**")
        grid = repeat[repeat["months_since_first"] <= 12].pivot(
            index="cohort_month", columns="months_since_first", values="retention_rate"
        )
        grid.index = pd.to_datetime(grid.index).strftime("%b %Y")
        fig = go.Figure(
            go.Heatmap(
                z=grid.values * 100,
                x=[f"M{c}" for c in grid.columns],
                y=grid.index,
                colorscale=[[0, "#f8fafc"], [1, ACCENT]],
                zmin=0,
                zmax=1,
                hovertemplate="%{y}, %{x}: %{z:.2f}%<extra></extra>",
                colorbar={"ticksuffix": "%", "thickness": 10},
            )
        )
        fig.update_yaxes(autorange="reversed", showgrid=False)
        st.plotly_chart(style(fig, 460), width="stretch")
        note(
            "Share of each cohort that placed another order N months after its first. "
            "The colour scale stops at 1% because no cell is higher."
        )
    with right:
        st.markdown("**RFM segments: share of customers vs. revenue**")
        seg = rfm.sort_values("revenue_share")
        fig = go.Figure()
        fig.add_bar(
            y=seg["segment"],
            x=seg["customer_share"],
            name="Customers",
            orientation="h",
            marker_color=SOFT,
        )
        fig.add_bar(
            y=seg["segment"],
            x=seg["revenue_share"],
            name="Revenue",
            orientation="h",
            marker_color=ACCENT,
        )
        fig.update_layout(barmode="group", showlegend=True)
        fig = style(fig, 460)
        fig.update_layout(showlegend=True, legend={"orientation": "h", "y": -0.12})
        fig.update_xaxes(tickformat=".0%", showgrid=True, gridcolor="#f0f2f5")
        fig.update_yaxes(showgrid=False)
        st.plotly_chart(fig, width="stretch")
        note(
            "Recency and spend are scored in quintiles; frequency as 1 vs. 2+ orders, because "
            "almost everyone buys once."
        )

# --- Revenue drivers --------------------------------------------------------------------

with tabs[3]:
    p50 = sellers.loc[sellers["cumulative_share"] >= 0.5, "seller_percentile"].iloc[0]
    sp = states.iloc[0]
    finding(
        f"Revenue is concentrated: the top <b>{p50:.0%}</b> of {len(sellers):,} sellers make half "
        f"of it, and São Paulo state alone is <b>{sp['revenue_share']:.0%}</b>. The top 10 "
        f"categories are {categories.head(10)['revenue_share'].sum():.0%} of revenue."
    )
    left, right = st.columns(2, gap="large")
    with left:
        st.markdown("**Top categories by revenue, with growth vs. 2017**")
        top = categories.head(10).iloc[::-1]
        fig = go.Figure(
            go.Bar(
                y=top["category"].str.replace("_", " "),
                x=top["revenue"],
                orientation="h",
                marker_color=ACCENT,
                text=[f"{g:+.0%}" for g in top["yoy_growth"]],
                textposition="outside",
                cliponaxis=False,
                hovertemplate="%{y}: R$%{x:,.0f}<extra></extra>",
            )
        )
        fig.update_xaxes(
            tickprefix="R$",
            tickformat="~s",
            showgrid=True,
            gridcolor="#f0f2f5",
            range=[0, top["revenue"].max() * 1.18],
        )
        fig.update_yaxes(showgrid=False)
        st.plotly_chart(style(fig, 400), width="stretch")
        note("Label = revenue growth, Jan-Aug 2018 vs. Jan-Aug 2017.")
    with right:
        st.markdown("**Seller concentration (Pareto curve)**")
        fig = go.Figure(
            go.Scatter(
                x=sellers["seller_percentile"],
                y=sellers["cumulative_share"],
                mode="lines",
                line={"color": ACCENT, "width": 3},
                hovertemplate="Top %{x:.0%} of sellers: %{y:.0%} of revenue<extra></extra>",
            )
        )
        fig.add_shape(type="line", x0=0, y0=0, x1=1, y1=1, line={"dash": "dot", "color": MUTED})
        fig.update_xaxes(title="Share of sellers (ranked by revenue)", tickformat=".0%")
        fig.update_yaxes(title="Share of revenue", tickformat=".0%")
        st.plotly_chart(style(fig, 400), width="stretch")
        note("Dotted line = every seller earning the same.")

# --- A/B test ------------------------------------------------------------------------------

with tabs[4]:
    r7, r1 = ab["tests"]
    srm = ab["srm"]
    st.markdown(
        "A separate public experiment from the mobile game *Cookie Cats*: "
        f"{ab['groups']['n_control'] + ab['groups']['n_treatment']:,} new players were randomly "
        "given the first progress gate at level 30 (control) or level 40."
    )
    finding(
        f"Moving the gate to level 40 <b>lowered 7-day retention</b> from {r7['rate_control']:.1%} "
        f"to {r7['rate_treatment']:.1%} ({r7['diff'] * 100:+.2f} points, 95% CI "
        f"{r7['ci_low'] * 100:+.2f} to {r7['ci_high'] * 100:+.2f}; p = {r7['p_value']:.4f}, "
        f"{ab['holm_adjusted_p']['retention_7']:.4f} after Holm correction). Keep the gate at 30. "
        f"<br><b>Caveat:</b> the groups are {ab['groups']['n_control']:,} vs. "
        f"{ab['groups']['n_treatment']:,}, a sample ratio mismatch (p = {srm['p_value']:.4f}). "
        "Before shipping, the assignment logs should be checked."
    )
    left, right = st.columns(2, gap="large")
    with left:
        st.markdown("**Effect on retention (treatment minus control)**")
        rows = [r1, r7]
        fig = go.Figure(
            go.Scatter(
                x=[r["diff"] * 100 for r in rows],
                y=["1-day retention", "7-day retention"],
                mode="markers",
                marker={"size": 14, "color": [MUTED, BAD]},
                error_x={
                    "type": "data",
                    "symmetric": False,
                    "array": [(r["ci_high"] - r["diff"]) * 100 for r in rows],
                    "arrayminus": [(r["diff"] - r["ci_low"]) * 100 for r in rows],
                    "thickness": 3,
                    "color": INK,
                    "width": 8,
                },
                hovertemplate="%{y}: %{x:+.2f} points<extra></extra>",
            )
        )
        fig.add_vline(x=0, line={"dash": "dot", "color": MUTED})
        fig.update_xaxes(
            title="Change in percentage points (95% CI)",
            ticksuffix=" pt",
            showgrid=True,
            gridcolor="#f0f2f5",
        )
        fig.update_yaxes(showgrid=False)
        st.plotly_chart(style(fig, 260), width="stretch")
        lo, hi = ab["bootstrap_retention_7_ci"]
        note(
            f"Bootstrap 95% CI for 7-day retention: {lo * 100:+.2f} to {hi * 100:+.2f} points, "
            "matching the z-test."
        )
    with right:
        st.markdown("**Why you should not peek: false positives in A/A tests**")
        peek = ab["peeking_false_positive_rate"]
        fig = go.Figure(
            go.Bar(
                x=[f"{k} look{'s' if k != '1' else ''}" for k in peek],
                y=list(peek.values()),
                marker_color=[ACCENT] + [BAD] * (len(peek) - 1),
                text=[f"{v:.0%}" for v in peek.values()],
                textposition="outside",
                cliponaxis=False,
            )
        )
        fig.add_hline(y=0.05, line={"dash": "dot", "color": MUTED})
        fig.update_yaxes(tickformat=".0%", range=[0, max(peek.values()) * 1.25])
        st.plotly_chart(style(fig, 260), width="stretch")
        note(
            "Simulated tests with no real effect, stopped at the first p < 0.05. The dotted line "
            "is the 5% error rate the test promises."
        )
    pw = ab["power"]
    st.markdown(
        f"""
**Power.** With ~{ab["groups"]["n_control"]:,} players per group, the test could detect a
7-day retention drop of {pw["mde_retention_7_at_80pct_power"] * 100:.2f} points with 80% power,
so the observed {abs(r7["diff"]) * 100:.2f}-point drop was within reach. Planning for a 1-point
drop needs {pw["n_per_group_for_1pt_drop"]:,} players per group; a 0.5-point drop needs
{pw["n_per_group_for_half_pt_drop"]:,}.

**Secondary metrics.** 1-day retention ({r1["diff"] * 100:+.2f} points) and game rounds
(median {ab["game_rounds"]["median_control"]:.0f} vs.
{ab["game_rounds"]["median_treatment"]:.0f}) are not significant after Holm correction
(p = {ab["holm_adjusted_p"]["retention_1"]:.2f}). Testing several metrics without correcting
inflates the chance that one of them looks significant by luck.
"""
    )

st.markdown(
    f"""
<div class="footer">Built by Ariel Politi ·
<a href="{REPO_URL}">dbt models, SQL and methodology</a> ·
Data: Olist (CC BY-NC-SA 4.0), Cookie Cats A/B test.</div>
""",
    unsafe_allow_html=True,
)

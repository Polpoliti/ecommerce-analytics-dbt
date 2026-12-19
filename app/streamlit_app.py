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
from plotly.subplots import make_subplots

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "app" / "data"
REPO_URL = "https://github.com/Polpoliti/ecommerce-analytics-dbt"

NAVY = "#0f2a44"
INK, MUTED, ACCENT, SOFT = "#1f2937", "#6b7280", "#1e4e79", "#c7d7e8"
GOOD, BAD, GRID = "#2f855a", "#c05621", "#eef1f5"
# Chart series colours, validated for colour-blind separation and contrast.
SERIES, ALERT = "#257de0", "#ec4647"
FONT = "Inter, -apple-system, Segoe UI, sans-serif"

st.set_page_config(page_title="Olist E-commerce Analytics", page_icon="📦", layout="wide")
st.markdown(
    f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');
html, body, [class*="css"], .stMarkdown, button, input {{ font-family: {FONT}; }}
#MainMenu, footer, header[data-testid="stHeader"] {{ visibility: hidden; height: 0; }}
.block-container {{ padding-top: 1.6rem; padding-bottom: 2rem; max-width: 1200px; }}

.hero {{ background: linear-gradient(135deg, {NAVY} 0%, #1e4e79 100%); border-radius: 18px;
        padding: 1.9rem 2.1rem 1.6rem 2.1rem; color: #fff; margin-bottom: 1.4rem; }}
.eyebrow {{ font-size: 0.78rem; letter-spacing: 0.12em; text-transform: uppercase;
           color: #9fc3e6; font-weight: 600; }}
.hero h1 {{ color: #fff; font-size: 2.1rem; font-weight: 800; margin: 0.25rem 0 0.4rem 0;
           padding: 0; letter-spacing: -0.02em; }}
.hero p {{ color: #d6e4f2; font-size: 1.0rem; margin: 0 0 1.3rem 0; max-width: 820px; }}
.hero-kpis {{ display: grid; grid-template-columns: repeat(5, 1fr); gap: 0.7rem; }}
.hero-kpi {{ background: rgba(255,255,255,0.08); border: 1px solid rgba(255,255,255,0.14);
            border-radius: 12px; padding: 0.75rem 0.95rem; }}
.hero-kpi .k {{ font-size: 0.72rem; color: #9fc3e6; text-transform: uppercase;
               letter-spacing: 0.06em; font-weight: 600; }}
.hero-kpi .v {{ font-size: 1.5rem; font-weight: 700; color: #fff; line-height: 1.3; }}
.hero-kpi .s {{ font-size: 0.75rem; color: #b9cfe4; }}

.insights {{ display: grid; grid-template-columns: repeat(2, 1fr); gap: 1rem; margin-top: 0.6rem; }}
.insight {{ border: 1px solid #e5e7eb; border-radius: 14px; padding: 1.2rem 1.35rem;
           background: #fff; }}
.insight .tag {{ font-size: 0.72rem; font-weight: 700; letter-spacing: 0.08em;
                text-transform: uppercase; color: {ACCENT}; }}
.insight .big {{ font-size: 2.3rem; font-weight: 800; color: {INK}; line-height: 1.15;
                margin-top: 0.3rem; letter-spacing: -0.02em; }}
.insight .head {{ font-size: 1.0rem; font-weight: 600; color: {INK}; margin: 0.25rem 0 0.4rem 0; }}
.insight .body {{ font-size: 0.88rem; color: {MUTED}; line-height: 1.5; }}
.insight .act {{ margin-top: 0.8rem; padding-top: 0.7rem; border-top: 1px dashed #e5e7eb;
                font-size: 0.88rem; color: {INK}; }}
.insight .act b {{ color: {GOOD}; }}

.finding {{ border-left: 4px solid {ACCENT}; background: #f6f9fc; border-radius: 0 12px 12px 0;
           padding: 0.85rem 1.15rem; margin: 0.6rem 0 1.0rem 0; color: {INK}; line-height: 1.55; }}
.card-title {{ font-weight: 600; color: {INK}; font-size: 0.98rem; margin-bottom: 0.1rem; }}
.card-sub {{ color: {MUTED}; font-size: 0.82rem; margin-bottom: 0.3rem; }}
.note {{ color: {MUTED}; font-size: 0.8rem; line-height: 1.45; }}
div[data-testid="stVerticalBlockBorderWrapper"] {{ border-radius: 14px; border-color: #e5e7eb; }}
button[data-baseweb="tab"] p {{ font-size: 0.95rem; font-weight: 500; }}
.footer {{ display: flex; justify-content: space-between; flex-wrap: wrap; gap: 0.5rem;
          color: {MUTED}; font-size: 0.8rem; border-top: 1px solid #e5e7eb;
          padding-top: 0.9rem; margin-top: 2rem; }}
.footer a {{ color: {ACCENT}; text-decoration: none; font-weight: 500; }}
@media (max-width: 640px) {{
  .block-container {{ padding-left: 0.8rem; padding-right: 0.8rem; padding-top: 1rem; }}
  .hero {{ padding: 1.3rem 1.15rem; border-radius: 16px; }}
  .hero h1 {{ font-size: 1.6rem; }}
  .hero p {{ font-size: 0.95rem; }}
  .hero-kpis {{ grid-template-columns: repeat(2, 1fr); gap: 0.5rem; }}
  .hero-kpi {{ padding: 0.6rem 0.75rem; min-width: 0; }}
  .hero-kpi .v {{ font-size: 1.2rem; }}
  .insights {{ grid-template-columns: 1fr; }}
  .insight .big {{ font-size: 1.9rem; }}
  div[data-baseweb="tab-list"] {{ overflow-x: auto; scrollbar-width: none; }}
  button[data-baseweb="tab"] {{ min-height: 44px; }}
}}
</style>
""",
    unsafe_allow_html=True,
)


# --- Helpers ----------------------------------------------------------------------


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
        margin={"l": 8, "r": 16, "t": 8, "b": 8},
        font={"family": FONT, "color": INK, "size": 12.5},
        plot_bgcolor="white",
        paper_bgcolor="white",
        showlegend=False,
        hoverlabel={"font_family": FONT, "bgcolor": "white"},
        bargap=0.25,
    )
    fig.update_xaxes(showgrid=False, zeroline=False, linecolor="#d1d5db", tickfont_color=MUTED)
    fig.update_yaxes(showgrid=True, gridcolor=GRID, zeroline=False, tickfont_color=MUTED)
    return fig


def card_header(title: str, subtitle: str = "") -> None:
    """Title (and optional subtitle) at the top of a chart card."""
    sub = f'<div class="card-sub">{subtitle}</div>' if subtitle else ""
    st.markdown(f'<div class="card-title">{title}</div>{sub}', unsafe_allow_html=True)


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


def stacked(titles: tuple[str, str], height: int) -> go.Figure:
    """Two panels on one shared time axis, used instead of a dual-axis chart."""
    fig = make_subplots(
        rows=2, cols=1, shared_xaxes=True, vertical_spacing=0.14, subplot_titles=titles
    )
    fig.update_annotations(font={"size": 12.5, "color": MUTED}, x=0, xanchor="left")
    style(fig, height)
    fig.update_layout(margin={"l": 8, "r": 16, "t": 28, "b": 8})
    return fig


def chart(fig: go.Figure, height: int = 340) -> None:
    """Render a styled Plotly chart without the mode bar."""
    st.plotly_chart(style(fig, height), width="stretch", config={"displayModeBar": False})


# --- Data and headline numbers ----------------------------------------------------

kpis = load("monthly_kpis")
cohorts = load("cohort_retention")
delivery = load("delivery_reviews")
categories = load("category_revenue")
states = load("state_performance")
sellers = load("seller_concentration")
rfm = load("rfm_segments")
ab = ab_results()

revenue = kpis["revenue"].sum()
orders = kpis["orders"].sum()
months = pd.to_datetime(kpis["purchase_month"])
jan_aug_17 = kpis.loc[(months.dt.year == 2017) & (months.dt.month <= 8), "revenue"].sum()
jan_aug_18 = kpis.loc[(months.dt.year == 2018) & (months.dt.month <= 8), "revenue"].sum()
yoy = jan_aug_18 / jan_aug_17 - 1

repeat_rate = float(rfm.loc[rfm["segment"].str.startswith("Loyal"), "customer_share"].sum())
high_value = rfm[rfm["segment"].str.contains("high value")]

bucket_no = delivery["delay_bucket"].str[0].astype(int)
on_time, late, late_any = (
    delivery[bucket_no <= 3],
    delivery[bucket_no >= 5],
    delivery[bucket_no >= 4],
)
low_reviews = delivery["orders"] * delivery["low_review_share"]
late_share_of_low = float(low_reviews[bucket_no >= 4].sum() / low_reviews.sum())

p50 = float(sellers.loc[sellers["cumulative_share"] >= 0.5, "seller_percentile"].iloc[0])
top_sellers = round(p50 * len(sellers), -1)
late_order_share = float(late_any["order_share"].sum())
r7, r1 = ab["tests"]

# --- Hero -------------------------------------------------------------------------

st.markdown(
    f"""
<div class="hero">
  <div class="eyebrow">Analytics engineering · dbt + DuckDB · 91 data tests</div>
  <h1>Olist E-commerce Analytics</h1>
  <p>What drives revenue and customer satisfaction at a Brazilian online marketplace:
  {orders:,.0f} orders from January 2017 to August 2018, modelled into a tested star schema.</p>
  <div class="hero-kpis">
    <div class="hero-kpi"><div class="k">Revenue</div><div class="v">{brl(revenue)}</div>
      <div class="s">item prices, valid orders</div></div>
    <div class="hero-kpi"><div class="k">YoY growth</div><div class="v">+{yoy:.0%}</div>
      <div class="s">Jan-Aug 2018 vs. 2017</div></div>
    <div class="hero-kpi"><div class="k">Avg order</div><div class="v">{brl(revenue / orders)}</div>
      <div class="s">excluding freight</div></div>
    <div class="hero-kpi"><div class="k">Repeat buyers</div><div class="v">{repeat_rate:.1%}</div>
      <div class="s">ordered twice or more</div></div>
    <div class="hero-kpi"><div class="k">Avg review</div>
      <div class="v">{weighted(kpis, "avg_review_score"):.2f}<span style="font-size:0.95rem;
      color:#b9cfe4"> / 5</span></div><div class="s">reviewed orders</div></div>
  </div>
</div>
""",
    unsafe_allow_html=True,
)

tabs = st.tabs(
    ["Summary", "Growth", "Delivery & reviews", "Customers", "Revenue drivers", "A/B test"]
)

# --- Summary ----------------------------------------------------------------------

with tabs[0]:
    st.markdown(
        f"""
<div class="insights">
  <div class="insight">
    <div class="tag">Delivery</div>
    <div class="big">{late_share_of_low:.0%}</div>
    <div class="head">of 1-2 star reviews come from the {late_any["order_share"].sum():.1%}
      of orders that arrive late</div>
    <div class="body">Orders 4+ days late average {weighted(late, "avg_review_score"):.1f} stars,
      against {weighted(on_time, "avg_review_score"):.1f} for orders on time.</div>
    <div class="act"><b>Act:</b> make on-time delivery the top satisfaction KPI; fix the
      Rio de Janeiro and Bahia routes first.</div>
  </div>
  <div class="insight">
    <div class="tag">Retention</div>
    <div class="big">{repeat_rate:.1%}</div>
    <div class="head">of customers ever place a second order</div>
    <div class="body">Growth is bought through acquisition. The two high-value segments are
      {high_value["customer_share"].sum():.0%} of customers but
      {high_value["revenue_share"].sum():.0%} of revenue.</div>
    <div class="act"><b>Act:</b> A/B test a second-order incentive for new, high-value
      customers.</div>
  </div>
  <div class="insight">
    <div class="tag">Concentration</div>
    <div class="big">{p50:.0%}</div>
    <div class="head">of {len(sellers):,} sellers generate half of all revenue</div>
    <div class="body">São Paulo state is {states.iloc[0]["revenue_share"]:.0%} of revenue,
      and the top 10 categories are {categories.head(10)["revenue_share"].sum():.0%}.</div>
    <div class="act"><b>Act:</b> key-account management for the top ~{top_sellers:.0f}
      sellers; reduce freight costs outside the Southeast.</div>
  </div>
  <div class="insight">
    <div class="tag">Experiment</div>
    <div class="big">{r7["diff"] * 100:+.2f} pt</div>
    <div class="head">7-day retention when the game gate moves from level 30 to 40</div>
    <div class="body">95% CI {r7["ci_low"] * 100:+.2f} to {r7["ci_high"] * 100:+.2f} points,
      p = {r7["p_value"]:.4f} ({ab["holm_adjusted_p"]["retention_7"]:.3f} after Holm correction
      for three metrics). The groups fail the sample-ratio check (p =
      {ab["srm"]["p_value"]:.4f}), so assignment should be audited first.</div>
    <div class="act"><b>Act:</b> keep the gate at level 30.</div>
  </div>
</div>
""",
        unsafe_allow_html=True,
    )

# --- Growth -----------------------------------------------------------------------

with tabs[1]:
    finding(
        f"Revenue grew <b>{yoy:.0%}</b> year over year, almost entirely from new customers. "
        "It peaked on Black Friday 2017 and has been flat since early 2018."
    )
    with st.container(border=True):
        card_header(
            "Monthly revenue and average order value", "Valid orders, item prices excluding freight"
        )
        fig = stacked(("Revenue per month", "Average order value"), 440)
        fig.add_bar(
            x=kpis["purchase_month"],
            y=kpis["revenue"],
            marker_color=SERIES,
            name="Revenue",
            hovertemplate="%{x|%b %Y}: R$%{y:,.0f}<extra></extra>",
            row=1,
            col=1,
        )
        fig.add_scatter(
            x=kpis["purchase_month"],
            y=kpis["avg_order_value"],
            mode="lines+markers",
            line={"color": SERIES, "width": 2},
            marker={"size": 8},
            name="Avg order value",
            hovertemplate="%{x|%b %Y}: R$%{y:.0f}<extra></extra>",
            row=2,
            col=1,
        )
        peak = kpis.loc[kpis["revenue"].idxmax()]
        fig.add_annotation(
            x=peak["purchase_month"],
            y=peak["revenue"],
            text="Black Friday",
            showarrow=False,
            yshift=12,
            font={"color": MUTED},
            row=1,
            col=1,
        )
        fig.update_yaxes(tickprefix="R$", tickformat="~s", row=1, col=1)
        fig.update_yaxes(tickprefix="R$", range=[0, 200], dtick=50, row=2, col=1)
        st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})
        aov = kpis["avg_order_value"]
        note(
            f"The average order value stays between {brl(aov.min())} and {brl(aov.max())} with "
            "no trend: growth came from more orders, not bigger baskets."
        )

# --- Delivery ---------------------------------------------------------------------

with tabs[2]:
    finding(
        f"Late delivery is the biggest lever on satisfaction. The <b>{late_order_share:.1%}"
        f"</b> of orders that arrive late produce <b>{late_share_of_low:.0%}</b> of all 1-2 star "
        f"reviews; orders 4+ days late get a 1-2 star review "
        f"<b>{weighted(late, 'low_review_share'):.0%}</b> of the time."
    )
    labels = delivery["delay_bucket"].str[3:].str.replace(" days ", " days<br>", regex=False)
    colors = [GOOD if n <= 3 else BAD for n in bucket_no]
    left, right = st.columns(2, gap="medium")
    with left, st.container(border=True):
        card_header("Average review by delivery timing", "Compared with the promised date")
        fig = go.Figure(
            go.Bar(
                x=labels,
                y=delivery["avg_review_score"],
                marker_color=colors,
                text=delivery["avg_review_score"].map("{:.2f}".format),
                textposition="outside",
                cliponaxis=False,
                customdata=delivery["order_share"],
                hovertemplate="%{x}: %{y:.2f} stars, %{customdata:.1%} of orders<extra></extra>",
            )
        )
        fig.update_yaxes(range=[0, 5.2], dtick=1)
        chart(fig, 330)
    with right, st.container(border=True):
        card_header("Late deliveries drag the monthly review score", "Share late vs. avg review")
        fig = stacked(("Share of orders delivered late", "Average review score"), 330)
        fig.add_bar(
            x=kpis["purchase_month"],
            y=kpis["late_share"],
            marker_color=ALERT,
            name="Late share",
            hovertemplate="%{x|%b %Y}: %{y:.1%} late<extra></extra>",
            row=1,
            col=1,
        )
        fig.add_scatter(
            x=kpis["purchase_month"],
            y=kpis["avg_review_score"],
            mode="lines+markers",
            line={"color": SERIES, "width": 2},
            marker={"size": 8},
            name="Avg review",
            hovertemplate="%{x|%b %Y}: %{y:.2f} stars<extra></extra>",
            row=2,
            col=1,
        )
        fig.update_yaxes(tickformat=".0%", range=[0, 0.25], dtick=0.1, row=1, col=1)
        fig.update_yaxes(range=[3.5, 4.5], dtick=0.5, row=2, col=1)
        st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})
    with st.container(border=True):
        card_header(
            "Slower states are late more often and review worse",
            "12 largest states by orders; bubble size = orders",
        )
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
                    "color": [BAD if s > 0.1 else ACCENT for s in top["late_share"]],
                    "opacity": 0.75,
                    "line": {"color": "white", "width": 1},
                },
                hovertemplate="%{text}: %{x:.1%} late, %{y:.2f} stars<extra></extra>",
            )
        )
        fig.update_xaxes(
            title="Share of orders delivered late", tickformat=".0%", showgrid=True, gridcolor=GRID
        )
        fig.update_yaxes(title="Average review")
        chart(fig, 360)
    note(
        "Delivered orders with a review. Late = delivered after the estimated date shown to the "
        "customer at purchase."
    )

# --- Customers --------------------------------------------------------------------

with tabs[3]:
    repeat = cohorts[cohorts["months_since_first"] > 0]
    m1 = repeat[repeat["months_since_first"] == 1]
    finding(
        f"Olist is a one-purchase business: only <b>{repeat_rate:.1%}</b> of customers ever "
        f"order again, and <b>{m1['active_customers'].sum() / m1['cohort_size'].sum():.2%}</b> "
        "come back in the following month. The cheapest growth lever is converting first-time "
        "buyers."
    )
    left, right = st.columns([1.25, 1], gap="medium")
    with left, st.container(border=True):
        card_header("Monthly retention by first-purchase cohort", "Share active N months later")
        grid = repeat[repeat["months_since_first"] <= 12].pivot(
            index="cohort_month", columns="months_since_first", values="retention_rate"
        )
        grid.index = pd.to_datetime(grid.index).strftime("%b %Y")
        fig = go.Figure(
            go.Heatmap(
                z=grid.values * 100,
                x=[f"M{c}" for c in grid.columns],
                y=grid.index,
                colorscale=[[0, "#f6f9fc"], [1, ACCENT]],
                zmin=0,
                zmax=0.8,
                xgap=2,
                ygap=2,
                hovertemplate="%{y}, %{x}: %{z:.2f}%<extra></extra>",
                colorbar={"ticksuffix": "%", "thickness": 10, "outlinewidth": 0},
            )
        )
        fig.update_yaxes(autorange="reversed", showgrid=False)
        chart(fig, 470)
        note("No cell is above 0.8%: retention is uniformly low, not a problem of one cohort.")
    with right, st.container(border=True):
        card_header("RFM segments", "Share of customers vs. share of revenue")
        seg = rfm.sort_values("revenue_share")
        fig = go.Figure()
        fig.add_bar(
            y=seg["segment"],
            x=seg["customer_share"],
            name="Customers",
            orientation="h",
            marker_color=SOFT,
            hovertemplate="%{y}: %{x:.1%} of customers<extra></extra>",
        )
        fig.add_bar(
            y=seg["segment"],
            x=seg["revenue_share"],
            name="Revenue",
            orientation="h",
            marker_color=ACCENT,
            hovertemplate="%{y}: %{x:.1%} of revenue<extra></extra>",
        )
        style(fig, 470)
        fig.update_layout(
            barmode="group", showlegend=True, legend={"orientation": "h", "y": 1.06, "x": 0}
        )
        fig.update_xaxes(tickformat=".0%", showgrid=True, gridcolor=GRID)
        fig.update_yaxes(showgrid=False)
        st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})
        note(
            "Recency and spend in quintiles; frequency as 1 vs. 2+ orders, because almost "
            "everyone buys once."
        )

# --- Revenue drivers --------------------------------------------------------------

with tabs[4]:
    finding(
        f"Revenue is concentrated: the top <b>{p50:.0%}</b> of {len(sellers):,} sellers make "
        f"half of it, São Paulo state alone is <b>{states.iloc[0]['revenue_share']:.0%}</b>, and "
        f"the top 10 categories are <b>{categories.head(10)['revenue_share'].sum():.0%}</b>."
    )
    left, right = st.columns(2, gap="medium")
    with left, st.container(border=True):
        card_header("Top 10 categories", "Revenue, with growth Jan-Aug 2018 vs. 2017")
        top = categories.head(10).iloc[::-1]
        fig = go.Figure(
            go.Bar(
                y=top["category"].str.replace("_", " ").str.capitalize(),
                x=top["revenue"],
                orientation="h",
                marker_color=[GOOD if g >= 1 else SOFT for g in top["yoy_growth"]],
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
            gridcolor=GRID,
            range=[0, top["revenue"].max() * 1.2],
        )
        fig.update_yaxes(showgrid=False)
        chart(fig, 400)
        note("Green = revenue more than doubled year over year.")
    with right, st.container(border=True):
        card_header("Seller concentration", "Pareto curve of revenue by seller")
        fig = go.Figure(
            go.Scatter(
                x=sellers["seller_percentile"],
                y=sellers["cumulative_share"],
                mode="lines",
                fill="tozeroy",
                fillcolor="rgba(30,78,121,0.08)",
                line={"color": ACCENT, "width": 3},
                hovertemplate="Top %{x:.0%} of sellers: %{y:.0%} of revenue<extra></extra>",
            )
        )
        fig.add_shape(type="line", x0=0, y0=0, x1=1, y1=1, line={"dash": "dot", "color": MUTED})
        fig.add_annotation(
            x=p50,
            y=0.5,
            text=f"Top {p50:.0%} → 50%",
            showarrow=True,
            arrowhead=0,
            ax=60,
            ay=20,
            font={"color": INK},
        )
        fig.update_xaxes(title="Share of sellers, ranked by revenue", tickformat=".0%")
        fig.update_yaxes(title="Share of revenue", tickformat=".0%")
        chart(fig, 400)
        note("Dotted line = every seller earning the same.")

# --- A/B test ---------------------------------------------------------------------

with tabs[5]:
    srm = ab["srm"]
    st.markdown(
        "A separate public experiment from the mobile game *Cookie Cats*: "
        f"{ab['groups']['n_control'] + ab['groups']['n_treatment']:,} new players were randomly "
        "given the first progress gate at level 30 (control) or level 40 (treatment)."
    )
    finding(
        f"Moving the gate to level 40 <b>lowered 7-day retention</b> from {r7['rate_control']:.1%} "
        f"to {r7['rate_treatment']:.1%} ({r7['diff'] * 100:+.2f} points, 95% CI "
        f"{r7['ci_low'] * 100:+.2f} to {r7['ci_high'] * 100:+.2f}; p = {r7['p_value']:.4f}, "
        f"{ab['holm_adjusted_p']['retention_7']:.4f} after Holm correction). Keep the gate at 30."
        f"<br><b>Caveat:</b> the groups are {ab['groups']['n_control']:,} vs. "
        f"{ab['groups']['n_treatment']:,}, a sample ratio mismatch (p = {srm['p_value']:.4f}). "
        "Before shipping, the assignment logs should be checked."
    )
    left, right = st.columns(2, gap="medium")
    with left, st.container(border=True):
        card_header("Effect on retention", "Treatment minus control, with 95% CI")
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
            title="Change in percentage points",
            ticksuffix=" pt",
            showgrid=True,
            gridcolor=GRID,
        )
        fig.update_yaxes(showgrid=False)
        chart(fig, 260)
        lo, hi = ab["bootstrap_retention_7_ci"]
        note(
            f"Bootstrap 95% CI for 7-day retention: {lo * 100:+.2f} to {hi * 100:+.2f} points, "
            "matching the z-test."
        )
    with right, st.container(border=True):
        card_header("Why you should not peek", "False positives in simulated A/A tests")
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
        chart(fig, 260)
        note(
            "Tests with no real effect, stopped at the first p < 0.05. The dotted line is the "
            "5% error rate the test promises."
        )
    pw = ab["power"]
    with st.container(border=True):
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
<div class="footer">
  <span>Built by Ariel Politi · dbt, DuckDB, SQL, Python, Streamlit</span>
  <span><a href="{REPO_URL}">Source code, dbt models and methodology →</a></span>
</div>
<div class="note" style="margin-top:0.4rem">Data: Olist Brazilian E-Commerce (CC BY-NC-SA 4.0)
and the Cookie Cats A/B test.</div>
""",
    unsafe_allow_html=True,
)

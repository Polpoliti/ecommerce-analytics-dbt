"""Olist e-commerce dashboard: the findings behind the business memo in the README.

Reads the small Parquet exports in ``app/data`` (built by ``make export``) and
the A/B results in ``reports/ab_results.json``, so it runs without the warehouse.
"""

from __future__ import annotations

import itertools
import json
import sys
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from plotly.subplots import make_subplots

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from ecommerce.project_stats import count_models, count_tests  # noqa: E402

DATA = ROOT / "app" / "data"
REPO_URL = "https://github.com/Polpoliti/ecommerce-analytics-dbt"

DOCS_URL = "https://polpoliti.github.io/ecommerce-analytics-dbt/"

# Design tokens shared with the housing-price project: Swiss-minimal analytics palette,
# IBM Plex Sans, tabular figures for numbers.
NAVY = "#0F172A"
INK, MUTED, ACCENT, SOFT = "#0F172A", "#475569", "#1E40AF", "#BFDBFE"
LINE, PAGE, GRID = "#E2E8F0", "#F8FAFC", "#eef1f5"
# Chart series colours, validated for colour-blind separation and contrast:
# blue = the normal case / a series, red = late, worse or the risky option.
SERIES, ALERT = "#257de0", "#ec4647"
GOOD, BAD = "#2f855a", ALERT  # GOOD is only used for text (4.6:1 on white)
FONT = "'IBM Plex Sans', -apple-system, 'Segoe UI', sans-serif"

# Lucide icons (ISC licence), inlined so the page needs no icon font.
ICONS = {
    "cart": '<circle cx="8" cy="21" r="1"/><circle cx="19" cy="21" r="1"/>'
    '<path d="M2.05 2.05h2l2.66 12.42a2 2 0 0 0 2 1.58h9.78a2 2 0 0 0 1.95-1.57l1.65-7.43H5.12"/>',
    "layers": '<path d="m12.83 2.18a2 2 0 0 0-1.66 0L2.6 6.08a1 1 0 0 0 0 1.83l8.58 3.91a2 2 0 0 0 '
    '1.66 0l8.58-3.9a1 1 0 0 0 0-1.83Z"/><path d="m22 17.65-9.17 4.16a2 2 0 0 1-1.66 0L2 17.65"/>'
    '<path d="m22 12.65-9.17 4.16a2 2 0 0 1-1.66 0L2 12.65"/>',
    "check": '<path d="M20 6 9 17l-5-5"/>',
}


def icon(name: str, size: int = 18) -> str:
    """Return an inline, decorative (aria-hidden) SVG icon."""
    return (
        f'<svg class="icon" width="{size}" height="{size}" viewBox="0 0 24 24" fill="none" '
        'stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" '
        f'aria-hidden="true">{ICONS[name]}</svg>'
    )


MODELS = count_models()
TESTS = count_tests()

st.set_page_config(page_title="Olist E-commerce Analytics", page_icon="📦", layout="wide")
st.markdown(
    f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=IBM+Plex+Sans:wght@400;500;600;700&display=swap');
html, body, .stApp div, .stApp p, .stApp label, .stApp li, .stApp a, .stApp h1, .stApp h2,
.stApp h3, .stApp h4, .stApp button, .stApp input, .stApp textarea {{ font-family: {FONT}; }}
#MainMenu, footer, header[data-testid="stHeader"] {{ visibility: hidden; height: 0; }}
.stApp {{ background: {PAGE}; }}
.block-container {{ padding-top: 1.4rem; padding-bottom: 2rem; max-width: 1200px; }}
.icon {{ display: inline-block; vertical-align: -0.2em; flex-shrink: 0; }}
a:focus-visible, button:focus-visible, [tabindex]:focus-visible {{
  outline: 2px solid {ACCENT}; outline-offset: 2px; border-radius: 6px; }}

.nav {{ display: flex; align-items: center; justify-content: space-between; gap: 1rem;
       flex-wrap: wrap; margin-bottom: 0.9rem; }}
.nav .brand {{ display: inline-flex; align-items: center; gap: 0.55rem; font-weight: 700;
              color: {NAVY}; font-size: 1.02rem; }}
.nav .brand .mark {{ display: inline-grid; place-items: center; width: 30px; height: 30px;
                    border-radius: 8px; background: {NAVY}; color: #fff; }}
.nav .links {{ display: flex; gap: 0.3rem; flex-wrap: wrap; }}
.nav .links a {{ color: {MUTED}; text-decoration: none; font-size: 0.9rem; font-weight: 500;
                padding: 0.35rem 0.6rem; border-radius: 8px; transition: all 180ms ease; }}
.nav .links a:hover {{ color: {ACCENT}; background: #EFF6FF; }}

.hero {{ position: relative; overflow: hidden; border-radius: 20px; color: #fff;
        padding: 2rem 2.2rem 1.6rem 2.2rem; margin-bottom: 1.3rem;
        background:
          linear-gradient(rgba(255,255,255,0.045) 1px, transparent 1px) 0 0 / 32px 32px,
          linear-gradient(90deg, rgba(255,255,255,0.045) 1px, transparent 1px) 0 0 / 32px 32px,
          radial-gradient(120% 140% at 100% 0%, #1E40AF 0%, {NAVY} 60%); }}
.eyebrow {{ font-size: 0.75rem; letter-spacing: 0.12em; text-transform: uppercase;
           color: #BFDBFE; font-weight: 600; }}
.hero h1 {{ color: #fff; font-size: 2.3rem; font-weight: 700; margin: 0.35rem 0 0.45rem 0;
           padding: 0; letter-spacing: -0.02em; line-height: 1.15; }}
.hero p {{ color: #CBD5E1; font-size: 1.02rem; line-height: 1.6; margin: 0 0 1.3rem 0;
          max-width: 820px; }}
.hero-kpis {{ display: grid; grid-template-columns: repeat(5, 1fr); gap: 0.75rem; }}
.hero-kpi {{ background: rgba(255,255,255,0.06); border: 1px solid rgba(255,255,255,0.12);
            border-radius: 14px; padding: 0.8rem 1rem; }}
.hero-kpi .k {{ font-size: 0.75rem; color: #BFDBFE; text-transform: uppercase;
               letter-spacing: 0.06em; font-weight: 600; }}
.hero-kpi .v {{ font-size: 1.55rem; font-weight: 700; color: #fff; line-height: 1.3;
               font-variant-numeric: tabular-nums; }}
.hero-kpi .s {{ font-size: 0.78rem; color: #CBD5E1; }}

.insights {{ display: grid; grid-template-columns: repeat(2, 1fr); gap: 1rem; margin-top: 0.6rem; }}
.insight {{ border: 1px solid {LINE}; border-radius: 14px; padding: 1.2rem 1.35rem;
           background: #fff; box-shadow: 0 1px 2px rgba(15,23,42,0.04); }}
.insight .tag {{ font-size: 0.75rem; font-weight: 700; letter-spacing: 0.08em;
                text-transform: uppercase; color: {ACCENT}; }}
.insight .big {{ font-size: 2.3rem; font-weight: 700; color: {INK}; line-height: 1.15;
                margin-top: 0.3rem; letter-spacing: -0.02em; font-variant-numeric: tabular-nums; }}
.insight .head {{ font-size: 1.0rem; font-weight: 600; color: {INK}; margin: 0.25rem 0 0.4rem 0; }}
.insight .body {{ font-size: 0.9rem; color: {MUTED}; line-height: 1.55; }}
.insight .act {{ margin-top: 0.8rem; padding-top: 0.7rem; border-top: 1px dashed {LINE};
                font-size: 0.9rem; color: {INK}; }}
.insight .act b {{ color: {GOOD}; }}

.finding {{ border-left: 4px solid {ACCENT}; background: #EFF6FF; border-radius: 0 12px 12px 0;
           padding: 0.85rem 1.15rem; margin: 0.6rem 0 1.0rem 0; color: {INK}; line-height: 1.6; }}
.card-title {{ font-weight: 600; color: {INK}; font-size: 0.98rem; margin-bottom: 0.1rem; }}
.card-sub {{ color: {MUTED}; font-size: 0.85rem; margin-bottom: 0.3rem; }}
.note {{ color: {MUTED}; font-size: 0.82rem; line-height: 1.5; }}
div[class*="st-key-card-"] {{ border-radius: 14px; border: 1px solid {LINE};
  background: #fff; box-shadow: 0 1px 2px rgba(15,23,42,0.04); padding: 1rem 1.1rem; }}
[role="tab"] p {{ font-size: 0.95rem; font-weight: 500; }}
.context {{ color: {MUTED}; font-size: 0.92rem; line-height: 1.6; margin: 0.2rem 0 0.2rem 0; }}
.footer {{ display: flex; justify-content: space-between; flex-wrap: wrap; gap: 0.5rem;
          color: {MUTED}; font-size: 0.82rem; border-top: 1px solid {LINE};
          padding-top: 0.9rem; margin-top: 2rem; }}
.footer a {{ color: {ACCENT}; text-decoration: none; font-weight: 500; }}

.layers {{ display: grid; grid-template-columns: repeat(4, 1fr); gap: 0.75rem;
           margin: 0.4rem 0 1rem; }}
.layer {{ background: #fff; border: 1px solid {LINE}; border-radius: 14px; padding: 0.9rem 1rem; }}
.layer .n {{ font-size: 1.6rem; font-weight: 700; color: {INK};
            font-variant-numeric: tabular-nums; }}
.layer .k {{ font-size: 0.75rem; font-weight: 700; letter-spacing: 0.08em;
            text-transform: uppercase; color: {ACCENT}; }}
.layer .d {{ font-size: 0.85rem; color: {MUTED}; line-height: 1.45; margin-top: 0.2rem; }}
.star {{ display: grid; grid-template-columns: 1fr 1.25fr 1fr; gap: 0.75rem; align-items: center; }}
.star .col {{ display: grid; gap: 0.75rem; }}
.entity {{ background: #fff; border: 1px solid {LINE}; border-radius: 12px;
           padding: 0.75rem 0.9rem; }}
.entity.fact {{ border: 2px solid {ACCENT}; background: #EFF6FF; }}
.entity .t {{ font-weight: 700; color: {INK}; font-size: 0.9rem;
             font-family: ui-monospace, 'SFMono-Regular', monospace; }}
.entity .g {{ font-size: 0.8rem; color: {MUTED}; margin-top: 0.15rem; }}
.entity .c {{ font-size: 0.8rem; color: {INK}; margin-top: 0.4rem; line-height: 1.5;
             font-family: ui-monospace, 'SFMono-Regular', monospace; }}
.checks {{ display: grid; grid-template-columns: repeat(2, 1fr); gap: 0.4rem 1.2rem;
           margin: 0.3rem 0; }}
.checks div {{ display: flex; gap: 0.5rem; color: {INK}; font-size: 0.9rem; line-height: 1.45; }}
.checks .icon {{ color: {GOOD}; margin-top: 0.1rem; }}
@media (prefers-reduced-motion: reduce) {{
  *, *::before, *::after {{ transition: none !important; }}
}}
@media (max-width: 640px) {{
  .block-container {{ padding-left: 0.8rem; padding-right: 0.8rem; padding-top: 1rem; }}
  .hero {{ padding: 1.05rem 1rem 1rem; border-radius: 16px; margin-bottom: 0.9rem; }}
  .eyebrow {{ font-size: 0.68rem; }}
  .hero h1 {{ font-size: 1.45rem; margin: 0.25rem 0 0.35rem 0; }}
  .hero p {{ font-size: 0.88rem; line-height: 1.5; margin-bottom: 0.8rem; }}
  .hero-kpis {{ grid-template-columns: repeat(6, 1fr); gap: 0.4rem; }}
  .hero-kpi {{ grid-column: span 2; padding: 0.45rem 0.55rem; min-width: 0; border-radius: 12px; }}
  .hero-kpi:nth-child(n+4) {{ grid-column: span 3; }}
  .hero-kpi .k {{ font-size: 0.62rem; letter-spacing: 0.04em; }}
  .hero-kpi .v {{ font-size: 1.05rem; }}
  .hero-kpi .s {{ font-size: 0.68rem; line-height: 1.3; }}
  div[class*="st-key-card-"] {{ padding: 0.85rem 0.8rem; }}
  [data-testid="stCode"] pre, [data-testid="stCode"] code {{ white-space: pre-wrap !important;
    word-break: break-word; font-size: 0.74rem !important; }}
  .insights {{ grid-template-columns: 1fr; }}
  .layers {{ grid-template-columns: repeat(2, 1fr); }}
  .star {{ grid-template-columns: 1fr; }}
  .checks {{ grid-template-columns: 1fr; }}
  .nav {{ flex-wrap: nowrap; gap: 0.4rem; margin-bottom: 0.5rem; }}
  .nav .brand {{ font-size: 0.92rem; white-space: nowrap; }}
  .nav .links {{ flex-wrap: nowrap; gap: 0; }}
  .nav .links a {{ min-height: 44px; display: inline-flex; align-items: center;
                  padding: 0 0.4rem; font-size: 0.82rem; white-space: nowrap; }}
  .insight .big {{ font-size: 1.9rem; }}
  div[data-baseweb="tab-list"] {{ overflow-x: auto; scrollbar-width: none; }}
  [role="tab"] {{ min-height: 44px; }}
}}
@media (max-width: 360px) {{
  .nav .brand .name {{ display: none; }}
  .hero-kpis {{ grid-template-columns: repeat(2, 1fr); }}
  .hero-kpi, .hero-kpi:nth-child(n+4) {{ grid-column: auto; }}
  .hero-kpi:last-child {{ grid-column: 1 / -1; }}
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


_cards = itertools.count()


def card():
    """A bordered card; the key gives it a stable CSS class (``st-key-card-N``)."""
    return st.container(border=True, key=f"card-{next(_cards)}")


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
STATE_NAMES = {
    "AC": "Acre", "AL": "Alagoas", "AM": "Amazonas", "AP": "Amapá", "BA": "Bahia",
    "CE": "Ceará", "DF": "the Federal District", "ES": "Espírito Santo", "GO": "Goiás",
    "MA": "Maranhão", "MG": "Minas Gerais", "MS": "Mato Grosso do Sul", "MT": "Mato Grosso",
    "PA": "Pará", "PB": "Paraíba", "PE": "Pernambuco", "PI": "Piauí", "PR": "Paraná",
    "RJ": "Rio de Janeiro", "RN": "Rio Grande do Norte", "RO": "Rondônia", "RR": "Roraima",
    "RS": "Rio Grande do Sul", "SC": "Santa Catarina", "SE": "Sergipe", "SP": "São Paulo",
    "TO": "Tocantins",
}  # fmt: skip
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

# Late orders above what the national late rate would predict, per state.
late_by_state = (states["orders"] * states["late_share"]).set_axis(states["state"])
national_late_rate = late_by_state.sum() / states["orders"].sum()
excess_late = (late_by_state - states["orders"].to_numpy() * national_late_rate).clip(lower=0)
worst_two = excess_late.sort_values(ascending=False).head(2)
worst_two_share = float(worst_two.sum() / excess_late.sum())

p50 = float(sellers.loc[sellers["cumulative_share"] >= 0.5, "seller_percentile"].iloc[0])
top_sellers = round(p50 * len(sellers), -1)
late_order_share = float(late_any["order_share"].sum())
r7, r1 = ab["tests"]

# --- Navigation and hero ----------------------------------------------------------

st.markdown(
    f"""<div class="nav"><span class="brand"><span class="mark">{icon("cart", 17)}</span>
<span class="name">Olist Analytics</span></span><span class="links">
<a href="{REPO_URL}" target="_blank">Code</a>
<a href="{DOCS_URL}" target="_blank">dbt docs</a>
<a href="{REPO_URL}/blob/main/DECISIONS.md" target="_blank">Decisions</a></span></div>""",
    unsafe_allow_html=True,
)

st.markdown(
    f"""
<div class="hero">
  <div class="eyebrow">Analytics engineering · dbt + DuckDB · {TESTS["data"]} data tests</div>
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
    [
        "Summary",
        "Growth",
        "Delivery & reviews",
        "Customers",
        "Revenue drivers",
        "A/B test",
        "Data model",
    ]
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
    <div class="act"><b>Act:</b> make on-time delivery the top satisfaction KPI; start with
      {" and ".join(STATE_NAMES.get(s, s) for s in worst_two.index)}, which hold
      {worst_two_share:.0%} of the late orders above the national rate.</div>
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
    with card():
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
    colors = [SERIES if n <= 3 else ALERT for n in bucket_no]
    left, right = st.columns(2, gap="medium")
    with left, card():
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
    with right, card():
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
    with card():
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
    with left, card():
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
                colorscale=[[0, "#EFF6FF"], [1, ACCENT]],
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
    with right, card():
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
    with left, card():
        card_header("Top 10 categories", "Revenue, with growth Jan-Aug 2018 vs. 2017")
        top = categories.head(10).iloc[::-1]
        fig = go.Figure(
            go.Bar(
                y=top["category"].str.replace("_", " ").str.capitalize(),
                x=top["revenue"],
                orientation="h",
                marker_color=[SERIES if g >= 1 else SOFT for g in top["yoy_growth"]],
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
        note("Dark blue: revenue more than doubled year over year. Light blue: it grew less.")
    with right, card():
        card_header("Seller concentration", "Pareto curve of revenue by seller")
        fig = go.Figure(
            go.Scatter(
                x=sellers["seller_percentile"],
                y=sellers["cumulative_share"],
                mode="lines",
                fill="tozeroy",
                fillcolor="rgba(30,64,175,0.08)",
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
        '<p class="context">A separate public experiment from the mobile game <i>Cookie Cats</i>: '
        f"{ab['groups']['n_control'] + ab['groups']['n_treatment']:,} new players were randomly "
        "given the first progress gate at level 30 (control) or level 40 (treatment).</p>",
        unsafe_allow_html=True,
    )
    finding(
        f"Moving the gate to level 40 <b>lowered 7-day retention</b> from {r7['rate_control']:.1%} "
        f"to {r7['rate_treatment']:.1%} ({r7['diff'] * 100:+.2f} points, 95% CI "
        f"{r7['ci_low'] * 100:+.2f} to {r7['ci_high'] * 100:+.2f}; p = {r7['p_value']:.4f}, "
        f"{ab['holm_adjusted_p']['retention_7']:.3f} after Holm correction). Keep the gate at 30."
        f"<br><b>Caveat:</b> the groups are {ab['groups']['n_control']:,} vs. "
        f"{ab['groups']['n_treatment']:,}, a sample ratio mismatch (p = {srm['p_value']:.4f}). "
        "Before shipping, the assignment logs should be checked."
    )
    left, right = st.columns(2, gap="medium")
    with left, card():
        card_header("Effect on retention", "Treatment minus control, with 95% CI")
        rows = [r1, r7]
        fig = go.Figure(
            go.Scatter(
                x=[r["diff"] * 100 for r in rows],
                y=["1-day retention", "7-day retention"],
                mode="markers+text",
                marker={"size": 14, "color": [MUTED, BAD]},
                text=[f"{r['diff'] * 100:+.2f} pt" for r in rows],
                textposition="top center",
                textfont={"color": INK, "size": 13},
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
        fig.update_yaxes(showgrid=False, range=[-0.7, 1.7])
        chart(fig, 300)
        lo, hi = ab["bootstrap_retention_7_ci"]
        note(
            f"Bootstrap 95% CI for 7-day retention: {lo * 100:+.2f} to {hi * 100:+.2f} points, "
            "matching the z-test."
        )
    with right, card():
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
    with card():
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


# --- Data model -------------------------------------------------------------------

SQL_EXAMPLE = ROOT / "dbt" / "models" / "marts" / "analytics" / "mart_cohort_retention.sql"

with tabs[6]:
    finding(
        "Every number on this page comes from a dbt project on DuckDB: raw CSVs are cleaned "
        "in staging, joined once in intermediate models, modelled as a star schema, and "
        "summarised in one analytics mart per business question."
    )
    layers = [
        ("Staging", MODELS["staging"], "views", "One per source table: rename, cast, deduplicate."),
        (
            "Intermediate",
            MODELS["intermediate"],
            "views",
            "Items and payments rolled up to orders.",
        ),
        ("Core", MODELS["core"], "tables", "Star schema with enforced column contracts."),
        ("Analytics", MODELS["analytics"], "tables", "One mart per business question."),
    ]
    st.markdown(
        '<div class="layers">'
        + "".join(
            f'<div class="layer"><div class="k">{name}</div><div class="n">{n}</div>'
            f'<div class="d">{kind} · {text}</div></div>'
            for name, n, kind, text in layers
        )
        + "</div>",
        unsafe_allow_html=True,
    )

    def entity(name: str, grain: str, columns: str, fact: bool = False) -> str:
        """One table card in the star-schema diagram."""
        css = "entity fact" if fact else "entity"
        return (
            f'<div class="{css}"><div class="t">{name}</div><div class="g">{grain}</div>'
            f'<div class="c">{columns}</div></div>'
        )

    left, right = st.columns([1.35, 1], gap="medium")
    with left, card():
        card_header("Core star schema", "Two fact tables at order and item grain, three dimensions")
        st.markdown(
            '<div class="star"><div class="col">'
            + entity("dim_customers", "one row per person", "customer_unique_id<br>state")
            + entity("dim_products", "one row per product", "product_id<br>category")
            + '</div><div class="col">'
            + entity(
                "fct_orders",
                "one row per order",
                "order_id<br>customer_unique_id<br>items_value<br>"
                "review_score<br>delay_days<br>is_late",
                fact=True,
            )
            + entity(
                "fct_order_items",
                "one row per item",
                "order_id<br>order_item_id<br>product_id<br>seller_id<br>price",
                fact=True,
            )
            + '</div><div class="col">'
            + entity("dim_sellers", "one row per seller", "seller_id<br>state")
            + "</div></div>",
            unsafe_allow_html=True,
        )
    with right, card():
        card_header("How the data is checked", "Run on every push by GitHub Actions")
        checks = [
            f"{TESTS['data']} dbt data tests: keys, relationships, ranges, accepted values",
            f"{TESTS['unit']} dbt unit tests pin the late-delivery and RFM definitions",
            "Revenue reconciles across months, categories, states and dimensions",
            "Enforced contracts on the core tables' column names and types",
            "Every column documented; CI fails on an undocumented one",
            "SQL linted with sqlfluff, Python with ruff",
        ]
        st.markdown(
            '<div class="checks" style="grid-template-columns: 1fr">'
            + "".join(f"<div>{icon('check', 16)}<span>{c}</span></div>" for c in checks)
            + "</div>",
            unsafe_allow_html=True,
        )
        note(f'Browse every model, column and test in the <a href="{DOCS_URL}">dbt docs</a>.')
    with card():
        card_header(
            "Example model: monthly cohort retention",
            "dbt SQL behind the cohort heatmap in the Customers tab",
        )
        st.code(SQL_EXAMPLE.read_text(), language="sql")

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

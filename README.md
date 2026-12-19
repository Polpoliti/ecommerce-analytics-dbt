# Olist E-commerce Analytics with dbt and DuckDB

An analytics-engineering project on 100k real orders from Olist, a Brazilian marketplace:
a tested dbt star schema, analyses of growth, delivery, retention and revenue, and a rigorous
A/B test module.

**[Live dashboard](https://ecommerce-analytics-pol.streamlit.app/)** ·
**[dbt docs and lineage graph](https://polpoliti.github.io/ecommerce-analytics-dbt/)**

![Dashboard: executive summary](docs/dashboard_summary.png)

---

## Memo: what drives revenue and satisfaction at Olist

**To:** Head of Marketplace · **Data:** 97,910 valid orders, January 2017 to August 2018

Revenue grew **138% year over year** (Jan-Aug 2018 vs. 2017) to R$13.4M over the period, but
the growth came almost entirely from new customers and flattened from early 2018. Four
findings and what to do about them:

### 1. Late delivery is the main driver of bad reviews

*Delivered orders that have a review (95,560 orders, January 2017 to August 2018).*

| Delivered vs. the promised date | Share of orders | Avg review | 1-2 star reviews |
|---|---:|---:|---:|
| 10+ days early | 64.1% | 4.32 | 8.9% |
| 1-9 days early | 27.9% | 4.23 | 10.0% |
| On the day | 1.3% | 4.03 | 12.4% |
| 1-3 days late | 1.9% | 3.29 | 32.1% |
| 4-7 days late | 1.8% | 2.10 | 67.7% |
| 8-14 days late | 1.5% | 1.67 | 80.2% |
| 15+ days late | 1.4% | 1.72 | 78.3% |

![Delivery and reviews](docs/dashboard_delivery.png)

Only **6.7% of orders arrive late, but they produce 33% of all 1-2 star reviews.** Rio de
Janeiro is late on 12.1% of orders, against 4.5% in São Paulo; in the North-East, Bahia
(12.2%) and Ceará (13.8%) are late as often, and all three review lower than São Paulo.
Compared with the national late rate, Rio de Janeiro and Bahia hold 60% of the extra late
orders. Months with late-delivery spikes (Nov 2017,
Feb-Mar 2018, when up to 19% of orders were late) are the months the average review dropped.

**Recommendation:** Treat on-time delivery as the top satisfaction KPI. Start with the
Rio de Janeiro and Bahia routes, and when a carrier is running late, proactively update the customer's
estimate; the review is judged against the promise.

### 2. Olist is a one-purchase business

Only **3.0% of customers ever placed a second order**, and 0.48% come back in the month after
their first purchase. No cohort retains more than 0.71% in any later month.

![Cohort retention and RFM](docs/dashboard_customers.png)

**Recommendation:** Growth today is bought through acquisition. Even a small lift in
first-to-second-order conversion compounds, so test a post-delivery offer (for example a
voucher sent with an on-time delivery) on new customers, with a proper A/B test (see below).
The two "high value" RFM segments are 38% of customers but 71% of revenue; target them first.

### 3. Revenue depends on few sellers and one state

The **top 4% of 3,029 sellers generate half of all revenue** (top 18% generate 80%).
São Paulo state alone is 38% of revenue. The top 10 categories are 62%, led by health &
beauty (+211% YoY) and watches & gifts (+243%); "cool stuff" barely grew (+9%).

![Revenue drivers](docs/dashboard_revenue.png)

**Recommendation:** Run a key-account programme for the top ~130 sellers (losing a few would
show up in total revenue), and grow the long tail with better seller onboarding. Outside
São Paulo, freight is a larger share of the order (for example 38.5% in BA vs. 25.1% in SP),
which is a likely brake on demand there.

### 4. A/B test: keep the progress gate at level 30

A separate public experiment (the mobile game *Cookie Cats*, 90,189 players) shows the
analysis process used for any product test:

| | Control (gate 30) | Treatment (gate 40) | Difference (95% CI) | p (Holm) |
|---|---:|---:|---:|---:|
| **7-day retention (primary)** | 19.02% | 18.20% | **-0.82 pt** (-1.33 to -0.31) | 0.005 |
| 1-day retention | 44.82% | 44.23% | -0.59 pt (-1.24 to +0.06) | 0.10 |
| Game rounds (median) | 17 | 16 | Mann-Whitney | 0.10 |

Moving the gate later **lowers 7-day retention** by about 4% in relative terms (z-test
p = 0.0016, or 0.005 after Holm correction for the three metrics); a bootstrap CI
(-1.33 to -0.32 pt) agrees with the z-test. **Caveat:** the groups are 44,700 vs. 45,489,
a sample ratio mismatch (p = 0.0086). Before acting on it in a real company, the
assignment and logging would need to be checked; an SRM often means some users were
dropped unevenly.

![A/B test](docs/dashboard_ab_test.png)

The module also covers power (the test could detect a 0.73-point drop with 80% power; a
0.5-point drop would need 95,734 players per group) and **peeking**: in simulated A/A tests,
checking 20 times and stopping at the first p < 0.05 raises the false-positive rate from
5% to **23%**.

---

## Approach

1. **Ingest** (`make data`): download the 9 Olist files and the A/B data, pinned to fixed
   versions and checked by row count / SHA-256.
2. **Model** (`make build`): dbt on DuckDB reads the CSVs and builds 23 models in four layers,
   then runs 92 data tests and 2 unit tests. The core star schema has enforced column
   contracts, and CI fails if any model column is left undocumented.
3. **Analyse:** each business question is one analytics mart; the A/B analysis is a tested
   Python module (`src/ecommerce/abtest.py`).
4. **Serve** (`make export run`): small aggregated exports feed a Streamlit dashboard.

Every definition (what counts as revenue, a customer, a late order) and every choice is
explained in [DECISIONS.md](DECISIONS.md).

## Architecture

```mermaid
flowchart LR
    A[Olist CSVs<br/>pinned mirror] --> S
    B[Cookie Cats CSV<br/>pinned + SHA-256] --> S
    subgraph dbt on DuckDB
        S[staging<br/>8 views] --> I[intermediate<br/>3 views]
        I --> C[core star schema<br/>fct_orders, fct_order_items<br/>dim_customers, dim_products, dim_sellers]
        C --> M[analytics marts<br/>KPIs, cohorts, RFM,<br/>delivery, revenue]
    end
    B --> AB[abtest.py<br/>SRM, z-test, bootstrap,<br/>power, peeking]
    M --> E[export.py<br/>7 small Parquet files]
    E --> D[Streamlit dashboard]
    AB --> D
    C --> DOCS[dbt docs<br/>GitHub Pages]
```

### Data model (core)

```mermaid
erDiagram
    dim_customers ||--o{ fct_orders : places
    fct_orders ||--|{ fct_order_items : contains
    dim_products ||--o{ fct_order_items : "is sold as"
    dim_sellers ||--o{ fct_order_items : sells
    fct_orders {
        string order_id PK
        string customer_unique_id FK
        timestamp purchased_at
        double items_value
        int review_score
        int delay_days
        bool is_late
    }
    fct_order_items {
        string order_id FK
        int order_item_id
        string product_id FK
        string seller_id FK
        double price
    }
```

![Data model tab of the dashboard](docs/dashboard_data_model.png)

![dbt lineage graph](docs/dbt_lineage.png)

*Lineage from the dbt docs: sources (green) flow through staging, intermediate and the core
star schema into the analytics marts; singular tests sit at the end of the models they check.*

Data quality is enforced at three levels:

- **92 data tests:** keys (`unique`, `not_null`, `relationships` between facts and
  dimensions), ranges (custom `between`, `non_negative`), accepted values, and singular tests
  on business logic, for example that revenue reconciles across the month, category and
  state marts, and that seller and product revenue add up to the order-item total.
- **2 unit tests** pin the trickiest definitions on fixed inputs: what counts as a late
  delivery, and how RFM frequency is scored.
- **Contracts** on the five core tables: a model whose columns or types drift from the
  declared schema fails to build.

Every model column is described (shared definitions live in `models/docs.md`), the dashboard
is declared as a dbt exposure so the lineage graph shows what it depends on, and SQL style
is checked by sqlfluff in CI.

## Tech Stack

dbt-core 1.12 · dbt-duckdb · DuckDB · SQL · Python 3.12 · pandas · SciPy · statsmodels ·
Streamlit · Plotly · pytest · ruff · sqlfluff · pre-commit · GitHub Actions · GitHub Pages · uv

## How to Run

```bash
make setup                         # install dependencies with uv
make all                           # download data, dbt build, exports, A/B analysis
make run                           # dashboard on http://localhost:8501
```

Other commands: `make test`, `make lint` (ruff + sqlfluff), `make docs` (dbt docs with the
lineage graph on port 8080), `make docs-check` (fails on an undocumented column), `make help`.

## Project Structure

```
├── dbt/
│   ├── models/
│   │   ├── staging/          # one view per source table, tests on keys and values
│   │   ├── intermediate/     # order-level roll-ups of items and payments
│   │   └── marts/
│   │       ├── core/         # star schema: facts and dimensions
│   │       └── analytics/    # one table per business question
│   │   ├── docs.md           # shared column definitions (doc blocks)
│   │   ├── _unit_tests.yml   # unit tests on fixed inputs
│   │   └── exposures.yml     # the dashboard as a downstream consumer
│   ├── macros/               # custom generic tests and schema naming
│   └── tests/                # singular tests on business logic
├── src/ecommerce/
│   ├── ingest.py             # download + verify the raw data
│   ├── abtest.py             # SRM, z-test, bootstrap, power, peeking simulation
│   ├── export.py             # marts -> small Parquet files for the dashboard
│   ├── docs_coverage.py      # finds model columns without a description
│   └── project_stats.py      # counts models and tests for the dashboard and README check
├── scripts/keep_awake.py     # scheduled visit that keeps the live dashboards awake
├── app/                      # Streamlit dashboard and its data
├── reports/ab_results.json   # A/B results (regenerated by `make ab`)
├── tests/                    # pytest: statistics, exports, ingest, README numbers
└── DECISIONS.md              # why every choice was made
```

## Limitations & Next Steps

- **Correlation, not causation.** Late orders get worse reviews, but late orders may also
  differ in other ways (region, product size). A causal estimate would need an experiment,
  for example on proactive delay notifications.
- **Two years of data from 2016-2018.** The findings describe Olist then, not now.
- **Revenue excludes freight and payment fees**, because the data has no cost or margin
  information. Profitability analysis is not possible.
- **The A/B data has an SRM.** The analysis flags it but cannot diagnose its cause, since
  there are no assignment logs.
- **Next:** incremental dbt models and snapshots for a growing dataset; a delivery-delay
  prediction model to warn customers early; a cloud warehouse target (BigQuery or Snowflake)
  next to DuckDB.

## Author

**Ariel Politi** · [GitHub](https://github.com/Polpoliti)

Data: [Olist Brazilian E-Commerce Public Dataset](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce)
(CC BY-NC-SA 4.0) · [Cookie Cats A/B test](https://www.kaggle.com/datasets/mursideyarkin/mobile-games-ab-testing-cookie-cats).
Code under the MIT license.

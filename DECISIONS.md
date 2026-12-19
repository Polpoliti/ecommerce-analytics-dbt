# Decisions

Each entry records what was decided, the alternatives considered, and why.

## 1. Data source: a pinned mirror of the Olist dataset, verified against Kaggle

- **Decision:** Download the 9 Olist CSV files from a Hugging Face mirror
  (`bulutttt/olist-raw-data`) pinned to one commit, and verify each file's row count against
  the counts published with the original Kaggle release.
- **Alternatives:** The Kaggle API (needs every user to create an account and an API token);
  committing the CSVs (about 120 MB, and against the "no large data in git" rule).
- **Why:** Anyone can run `make data` without an account, and the row-count check catches a
  changed or truncated mirror. Pinning a commit means the files cannot change under us.

## 2. Cookie Cats A/B data pinned by commit and SHA-256

- **Decision:** Download `cookie_cats.csv` from a public GitHub copy pinned to one commit and
  check its SHA-256.
- **Why:** Same reasoning as above. A hash is stronger than a row count, and the file is small.

## 3. DuckDB + dbt-duckdb, reading the CSVs directly

- **Decision:** dbt sources point at the CSV files through `read_csv(...)` in
  `meta.external_location`; there is no separate load step.
- **Alternatives:** Postgres in Docker (a server to run); BigQuery or Snowflake (accounts, cost).
- **Why:** Free, local, a single file, and fast enough for 1.5M rows. The SQL and the dbt
  structure are the same as on a cloud warehouse, which is what an interviewer wants to see.

## 4. Layers: staging → intermediate → marts (core star schema + analytics)

- **staging:** one view per source table. Rename, cast, and fix known quirks. No joins.
- **intermediate:** reusable joins and roll-ups (items and payments to one row per order).
- **marts/core:** the star schema: `fct_orders`, `fct_order_items`, `dim_customers`,
  `dim_products`, `dim_sellers`. Tables, because they are queried often.
- **marts/analytics:** one table per business question (cohorts, RFM, delivery, revenue).
- **Why:** Each layer has a single job, so a bug is found in one place. The analytics marts
  read only the core marts, so every metric uses the same definitions.

## 5. A customer is `customer_unique_id`, not `customer_id`

- **Decision:** All customer-level metrics use `customer_unique_id`.
- **Why:** Olist issues a new `customer_id` for every order (99,441 ids for 96,096 people).
  Using `customer_id` would make repeat purchases invisible and retention exactly zero.

## 6. One review per order

- **Decision:** `stg_reviews` keeps the latest review per order (547 orders have more than one).
- **Why:** Otherwise joining reviews to orders duplicates orders and inflates revenue. The
  latest review is the customer's final opinion.

## 7. Revenue definition and analysis window

- **Revenue** = sum of item prices of *valid* orders (not `canceled` or `unavailable`),
  excluding freight, which is passed through to carriers.
- **Window:** January 2017 to August 2018. September to December 2016 and September to
  October 2018 together hold under 400 orders (the platform was starting up, and the export
  was cut mid-month). Including them would create fake trends at both ends.
- Both are dbt `vars`, so they are defined once and can be changed in one place.

## 8. Late = delivered after the estimated date, in calendar days

- **Decision:** `delay_days` compares *dates*, not timestamps, and "late" means at least one
  day after the estimate shown to the customer at purchase.
- **Why:** The estimate is a date, and that promise is what the customer judges against. A
  timestamp comparison would call an order delivered at 18:00 on the promised day "late".

## 9. RFM with a binary frequency score

- **Decision:** Recency and monetary value are scored in quintiles. Frequency is scored
  1 vs. 2+ orders. The segments are named in business terms (for example "New, high value").
- **Why:** 97% of customers bought once, so frequency quintiles would put almost everyone in
  the same bucket and the textbook 5×5×5 grid would be meaningless. The analysis adapts to
  the data rather than forcing the standard recipe.

## 10. Year-over-year growth compares January to August only

- **Decision:** Category growth compares Jan-Aug 2018 with Jan-Aug 2017.
- **Why:** 2018 has no data after August. Comparing a full 2017 with a partial 2018 would show
  a fake decline, and comparing different months would mix in seasonality (Black Friday).

## 11. No dbt packages: two small custom generic tests

- **Decision:** `non_negative`, `between` and `unique_combination` are written as macros
  instead of installing `dbt_utils` / `dbt_expectations`.
- **Why:** They are a few lines each, they show how dbt tests work under the hood, and the
  project has no package dependency to keep in sync. In a team project, `dbt_utils` would be
  the normal choice.

## 12. Singular tests that check business logic, not only schema

- Revenue must be identical whether summed by month, category or state (catches fan-out in
  joins). Month-0 cohort retention must be 100%. Orders cannot be delivered before purchase.
  Payments must cover items + freight for at least 99.5% of delivered orders (a few vouchers
  and rounding gaps are real; more would mean a broken join).

## 13. The dashboard reads small Parquet exports, not the warehouse

- **Decision:** `make export` writes 7 aggregated tables (124 KB) to `app/data`, which are
  committed. The dashboard reads only those.
- **Alternatives:** Running dbt on Streamlit Cloud at start-up (needs the raw data and a
  minute of build time on every cold start); committing the DuckDB file (tens of MB).
- **Why:** Fast, simple deployment, and no customer-level rows are published. A test checks
  that the exports match the warehouse, so they cannot silently go stale.

## 14. Streamlit for the dashboard (not Evidence)

- **Why:** One language across the project, the same free hosting as project 1, and the A/B
  section needs Python statistics. Evidence would be a good fit for a pure SQL report.

## 15. A/B analysis choices

- **SRM first, at α = 0.01.** A stricter threshold than the main test is common, because an
  SRM alarm stops the analysis. The Cookie Cats split (44,700 vs. 45,489) fails it
  (p = 0.0086). The result is still reported, with the caveat stated next to it rather than
  hidden. In a real company the next step would be to check the assignment and logging.
- **Primary metric decided up front:** 7-day retention (the longer-term signal). 1-day
  retention and game rounds are secondary, and the three p-values are Holm-corrected.
- **Two-proportion z-test** for retention (equivalent to a 2×2 chi-square test) with an
  unpooled Wald CI; n is ~45,000 per group, so the normal approximation is accurate.
- **Mann-Whitney U** for game rounds: the distribution is extremely skewed (median 16,
  max 49,854), so a t-test on the mean would be driven by a few players.
- **Bootstrap** as a check that does not assume normality. For binary metrics it resamples
  through binomial draws, which is mathematically the same as resampling rows and much faster.
- **Peeking** is shown with a simulation of A/A tests, not only described: checking 20 times
  and stopping at the first p < 0.05 gives a 23% false-positive rate instead of 5%.

## 16. dbt docs published to GitHub Pages

- **Decision:** A workflow builds the warehouse, runs `dbt docs generate --static` and
  deploys the single-file site to GitHub Pages.
- **Why:** Reviewers can browse the models, tests and lineage graph without cloning
  anything. The static single file needs no server.

## 17. Column contracts on the core star schema

- **Decision:** The five core tables (`fct_orders`, `fct_order_items`, `dim_customers`,
  `dim_products`, `dim_sellers`) declare `contract: enforced` with a `data_type` per column.
- **Alternatives:** Rely on data tests only, or enforce contracts on every model.
- **Why:** The core tables are the interface the analytics marts and any future consumer
  build on, so a renamed column or a changed type should fail the build, not surface later
  as a broken chart. Staging and intermediate models change often and are internal, so a
  contract there would add friction without protecting a consumer.

## 18. Unit tests for the two definitions most likely to be broken silently

- **Decision:** dbt unit tests on fixed inputs for the late-delivery flag
  (`int_orders_enriched`) and the RFM frequency score (`mart_customer_rfm`).
- **Why:** Data tests check the shape of whatever the data happens to contain. A unit test
  checks the logic on hand-picked edge cases (delivered on the estimated date, one order vs.
  two), so a change to the definition fails even if the real data still passes every range
  check.

## 19. Every model column documented, checked in CI

- **Decision:** Every column of every model has a description. Definitions used in several
  models (revenue, late, customer) are written once as doc blocks in `models/docs.md`.
  `make docs-check` compares the dbt manifest with the warehouse catalog and fails on any
  undocumented column; CI runs it after `dbt build`.
- **Why:** The dbt docs site is the data dictionary for anyone using the marts. A check
  keeps it complete as models change, instead of relying on review.

## 20. Seller and product revenue checked against the order-item total

- **Decision:** A singular test asserts that `dim_sellers` and `dim_products` revenue add up
  to the `fct_order_items` total.
- **Why:** Dimension roll-ups join through orders, and a join at the wrong grain repeats
  values once per order. An earlier version of `dim_sellers` did exactly that: its revenue
  column summed to far more than the order items. It was
  rebuilt with separate CTEs for revenue and for order-level metrics, and the test now
  guards against the same mistake in either dimension. The analytics marts and dashboard
  never read that column, so no reported number changed.

## 21. SQL style checked with sqlfluff

- **Decision:** sqlfluff (DuckDB dialect, Jinja templater) runs in `make lint` and in CI.
  Two rules are excluded: `AM04`, which flags `select *` (`fct_orders` and `dim_customers`
  pass through all columns of an upstream CTE on purpose, and their contracts pin the
  result), and `ST06`, which wants wildcards and plain columns before calculated ones (the
  marts keep columns in the order a reader expects).
- **Why:** One consistent SQL style across 23 models, enforced by a tool rather than by
  habit.

## 22. Dashboard charts: one axis per chart

- **Decision:** Measures with different units (revenue and average order value; late share
  and average review) are drawn as two stacked panels sharing a time axis, not one chart
  with two y-axes. Colors were checked for color-blind safety and contrast.
- **Why:** With two y-axes the apparent relationship between the lines depends on how each
  axis is scaled, which is easy to misread.

## 23. Keeping the free-tier dashboards awake

- **Decision:** A scheduled GitHub Actions workflow opens both live dashboards every six
  hours with a headless browser and wakes them if they are asleep.
- **Why:** Streamlit Community Cloud puts idle apps to sleep, and a reviewer opening the link
  would otherwise wait for a cold start. A scheduled visit is free and needs no secrets.
- **Limit:** GitHub disables scheduled workflows in a public repository after 60 days without
  commits. After a quiet period it has to be re-enabled from the Actions tab (one click), or
  a visitor may briefly see the wake-up page again.

## 24. Where to fix delivery first: excess late orders, not raw counts

- **Decision:** States are ranked by *excess* late orders: late orders minus what the national
  late rate would predict for that state's volume.
- **Alternatives:** Rank by late rate (favours small states such as Ceará) or by the number
  of late orders (favours São Paulo, which has the most late orders only because it has 42%
  of all orders, at a below-average late rate).
- **Why:** Excess late orders measure how much better things would be if a state performed
  at the national level. By this measure Rio de Janeiro and Bahia hold most of the problem,
  so they are where a logistics fix pays off first.

## 25. The headline numbers are rebuilt independently in pandas

- **Decision:** `tests/test_independent_recompute.py` recomputes monthly orders and revenue,
  repeat buyers, the delivery-delay table, state revenue and freight, category revenue and
  seller concentration directly from the raw CSVs, and compares them with the dbt exports.
  It runs in CI after the data download.
- **Why:** Data tests check that the output is well-formed, not that it is right. A second
  implementation of the same definitions catches a wrong join or filter in either one.

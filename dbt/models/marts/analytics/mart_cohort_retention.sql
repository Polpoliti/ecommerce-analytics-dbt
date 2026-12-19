-- Grain: one row per (first-purchase cohort month, months since first purchase).
-- A customer is active in a month if they placed at least one valid order in it.
with activity as (
    select distinct
        customer_unique_id,
        purchase_month
    from {{ ref('fct_orders') }}
    where
        is_valid
        and purchase_month between '{{ var("analysis_start") }}' and '{{ var("analysis_end") }}'
),

cohorts as (
    select
        customer_unique_id,
        min(purchase_month) as cohort_month
    from activity
    group by customer_unique_id
),

cohort_sizes as (
    select
        cohort_month,
        count(*) as cohort_size
    from cohorts
    group by cohort_month
)

select
    c.cohort_month,
    date_diff('month', c.cohort_month, a.purchase_month) as months_since_first,
    s.cohort_size,
    count(*) as active_customers,
    count(*) / s.cohort_size as retention_rate
from activity as a
inner join cohorts as c on a.customer_unique_id = c.customer_unique_id
inner join cohort_sizes as s on c.cohort_month = s.cohort_month
group by c.cohort_month, months_since_first, s.cohort_size

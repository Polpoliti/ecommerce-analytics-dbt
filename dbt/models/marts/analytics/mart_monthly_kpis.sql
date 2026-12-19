-- Grain: one row per month in the analysis window. Revenue = item prices of valid orders.
select
    purchase_month,
    count(*) as orders,
    count(distinct customer_unique_id) as customers,
    sum(items_value) as revenue,
    sum(items_value) / count(*) as avg_order_value,
    avg(review_score) as avg_review_score,
    avg(is_late::int) as late_share
from {{ ref('fct_orders') }}
where
    is_valid
    and purchase_month between '{{ var("analysis_start") }}' and '{{ var("analysis_end") }}'
group by purchase_month

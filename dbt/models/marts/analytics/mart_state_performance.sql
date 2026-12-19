-- Grain: one row per customer state (Brazilian UF).
select
    customer_state as state,
    count(*) as orders,
    sum(items_value) as revenue,
    sum(items_value) / sum(sum(items_value)) over () as revenue_share,
    avg(items_value) as avg_order_value,
    avg(freight_value / nullif(items_value, 0)) as avg_freight_ratio,
    avg(delivery_days) as avg_delivery_days,
    avg(is_late::int) as late_share,
    avg(review_score) as avg_review_score
from {{ ref('fct_orders') }}
where
    is_valid
    and purchase_month between '{{ var("analysis_start") }}' and '{{ var("analysis_end") }}'
group by customer_state

-- Grain: one row per product category. Compares Jan-Aug 2018 with Jan-Aug 2017
-- so that growth is not driven by seasonality.
with items as (
    select
        category,
        order_id,
        price,
        purchase_month
    from {{ ref('fct_order_items') }}
    where
        is_valid
        and purchase_month between '{{ var("analysis_start") }}' and '{{ var("analysis_end") }}'
)

select
    category,
    sum(price) as revenue,
    sum(price) / sum(sum(price)) over () as revenue_share,
    count(distinct order_id) as orders,
    sum(price) / count(*) as avg_item_price,
    sum(price) filter (where purchase_month between '2017-01-01' and '2017-08-01') as revenue_jan_aug_2017,
    sum(price) filter (where purchase_month between '2018-01-01' and '2018-08-01') as revenue_jan_aug_2018,
    revenue_jan_aug_2018 / nullif(revenue_jan_aug_2017, 0) - 1 as yoy_growth
from items
group by category

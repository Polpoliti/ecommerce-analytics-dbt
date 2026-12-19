-- Grain: one row per seller, ranked by revenue in the analysis window, with the
-- cumulative share of revenue (a Pareto curve).
with sellers as (
    select
        seller_id,
        sum(price) as revenue,
        count(distinct order_id) as orders
    from {{ ref('fct_order_items') }}
    where
        is_valid
        and purchase_month between '{{ var("analysis_start") }}' and '{{ var("analysis_end") }}'
    group by seller_id
)

select
    seller_id,
    revenue,
    orders,
    row_number() over (order by revenue desc, seller_id asc) as revenue_rank,
    revenue_rank / count(*) over () as seller_percentile,
    sum(revenue) over (order by revenue desc, seller_id asc) / sum(revenue) over () as cumulative_share
from sellers

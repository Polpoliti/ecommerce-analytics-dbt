-- Grain: one row per seller, with lifetime sales and delivery performance.
-- Revenue and order-level metrics are aggregated separately before the join, so a
-- seller's revenue is not repeated once per order.
with seller_revenue as (
    select
        seller_id,
        sum(price) as items_value
    from {{ ref('fct_order_items') }}
    where is_valid
    group by seller_id
),

seller_orders as (
    select distinct
        i.seller_id,
        o.order_id,
        o.is_late,
        o.review_score
    from {{ ref('fct_order_items') }} as i
    inner join {{ ref('fct_orders') }} as o on i.order_id = o.order_id
    where o.is_valid
),

order_metrics as (
    select
        seller_id,
        count(*) as orders,
        avg(is_late::int) as late_share,
        avg(review_score) as avg_review_score
    from seller_orders
    group by seller_id
)

select
    s.seller_id,
    s.city,
    s.state,
    coalesce(m.orders, 0) as orders,
    coalesce(r.items_value, 0) as items_value,
    m.late_share,
    m.avg_review_score
from {{ ref('stg_sellers') }} as s
left join seller_revenue as r on s.seller_id = r.seller_id
left join order_metrics as m on s.seller_id = m.seller_id

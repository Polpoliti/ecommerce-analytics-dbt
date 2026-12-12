-- Grain: one row per seller, with lifetime sales and delivery performance.
with seller_orders as (
    select distinct i.seller_id, o.order_id, o.is_late, o.review_score
    from {{ ref('fct_order_items') }} as i
    inner join {{ ref('fct_orders') }} as o on i.order_id = o.order_id
    where o.is_valid
)

select
    s.seller_id,
    s.city,
    s.state,
    count(distinct so.order_id) as orders,
    coalesce(sum(i.price), 0) as items_value,
    avg(so.is_late::int) as late_share,
    avg(so.review_score) as avg_review_score
from {{ ref('stg_sellers') }} as s
left join seller_orders as so on s.seller_id = so.seller_id
left join (
    select seller_id, sum(price) as price
    from {{ ref('fct_order_items') }}
    where is_valid
    group by seller_id
) as i on s.seller_id = i.seller_id
group by s.seller_id, s.city, s.state

-- Grain: one row per person (customer_unique_id). Location is taken from the
-- first order; lifetime metrics count valid (not canceled/unavailable) orders.
with orders as (
    select * from {{ ref('fct_orders') }}
),

first_order as (
    select
        customer_unique_id,
        customer_state
    from orders
    qualify row_number() over (partition by customer_unique_id order by purchased_at) = 1
)

select
    o.customer_unique_id,
    f.customer_state as state,
    min(o.purchased_at) as first_order_at,
    max(o.purchased_at) as last_order_at,
    count(*) filter (where o.is_valid) as valid_orders,
    coalesce(sum(o.items_value) filter (where o.is_valid), 0) as lifetime_items_value,
    count(*) filter (where o.is_valid) > 1 as is_repeat_customer
from orders as o
inner join first_order as f on o.customer_unique_id = f.customer_unique_id
group by o.customer_unique_id, f.customer_state

-- For delivered orders, what the customer paid should cover items plus freight.
-- Olist has a handful of vouchers and rounding gaps, so allow up to 0.5% of orders
-- to fall short by more than 1 BRL. More than that means a join is broken.
with gaps as (
    select
        count(*) as orders,
        count(*) filter (where payment_total < items_value + freight_value - 1) as short_orders
    from {{ ref('fct_orders') }}
    where order_status = 'delivered' and payment_total is not null
)

select *
from gaps
where short_orders > 0.005 * orders

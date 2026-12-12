-- One row per order: what was bought, from how many sellers, at what value.
select
    order_id,
    count(*) as item_count,
    count(distinct product_id) as distinct_products,
    count(distinct seller_id) as distinct_sellers,
    sum(price) as items_value,
    sum(freight) as freight_value
from {{ ref('stg_order_items') }}
group by order_id

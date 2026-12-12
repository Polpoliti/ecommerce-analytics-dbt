-- Grain: one row per item in an order.
select
    i.order_id,
    i.order_item_id,
    i.product_id,
    i.seller_id,
    o.customer_unique_id,
    o.purchased_at,
    o.purchase_month,
    o.order_status,
    o.is_valid,
    pr.category,
    i.price,
    i.freight
from {{ ref('stg_order_items') }} as i
inner join {{ ref('fct_orders') }} as o on i.order_id = o.order_id
left join {{ ref('stg_products') }} as pr on i.product_id = pr.product_id

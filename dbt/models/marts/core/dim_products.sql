-- Grain: one row per product.
select
    p.product_id,
    p.category,
    p.photos_qty,
    p.weight_g,
    p.volume_cm3,
    count(i.order_id) as items_sold,
    coalesce(sum(i.price), 0) as items_value
from {{ ref('stg_products') }} as p
left join {{ ref('fct_order_items') }} as i
    on p.product_id = i.product_id and i.is_valid
group by all

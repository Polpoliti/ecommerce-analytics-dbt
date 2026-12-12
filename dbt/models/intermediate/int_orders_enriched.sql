-- Orders joined to the person who placed them, their basket, payment, review,
-- and delivery performance. Delays are measured in calendar days.
select
    o.order_id,
    c.customer_unique_id,
    c.state as customer_state,
    o.order_status,
    o.order_status not in ('canceled', 'unavailable') as is_valid,
    o.purchased_at,
    date_trunc('month', o.purchased_at)::date as purchase_month,
    o.approved_at,
    o.shipped_at,
    o.delivered_at,
    o.estimated_delivery_at,
    i.item_count,
    i.distinct_sellers,
    i.items_value,
    i.freight_value,
    p.payment_total,
    p.main_payment_type,
    p.max_installments,
    r.review_score,
    r.has_comment as review_has_comment,
    date_diff('day', o.purchased_at, o.delivered_at) as delivery_days,
    date_diff('day', o.estimated_delivery_at::date, o.delivered_at::date) as delay_days,
    o.delivered_at::date > o.estimated_delivery_at::date as is_late
from {{ ref('stg_orders') }} as o
inner join {{ ref('stg_customers') }} as c on o.customer_id = c.customer_id
left join {{ ref('int_order_items_summary') }} as i on o.order_id = i.order_id
left join {{ ref('int_order_payments_summary') }} as p on o.order_id = p.order_id
left join {{ ref('stg_reviews') }} as r on o.order_id = r.order_id

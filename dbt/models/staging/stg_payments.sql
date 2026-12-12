select
    order_id,
    payment_sequential,
    payment_type,
    payment_installments as installments,
    payment_value::decimal(12, 2) as amount
from {{ source('olist', 'olist_order_payments_dataset') }}

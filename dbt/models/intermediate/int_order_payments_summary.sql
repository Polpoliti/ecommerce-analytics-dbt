-- One row per order: total paid and the method that covered the largest share.
with ranked as (
    select
        order_id,
        payment_type,
        amount,
        installments,
        row_number() over (partition by order_id order by amount desc, payment_sequential asc) as rn
    from {{ ref('stg_payments') }}
)

select
    order_id,
    sum(amount) as payment_total,
    count(distinct payment_type) as payment_methods,
    max(installments) as max_installments,
    max(case when rn = 1 then payment_type end) as main_payment_type
from ranked
group by order_id

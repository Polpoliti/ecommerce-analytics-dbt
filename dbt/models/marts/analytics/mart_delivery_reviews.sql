-- Grain: one row per delivery-delay bucket. Delivered orders with a review only.
-- delay_days < 0 means the order arrived before the promised date.
with orders as (
    select
        review_score,
        delay_days,
        case
            when delay_days <= -10 then '1. 10+ days early'
            when delay_days <= -1 then '2. 1-9 days early'
            when delay_days = 0 then '3. On the day'
            when delay_days <= 3 then '4. 1-3 days late'
            when delay_days <= 7 then '5. 4-7 days late'
            when delay_days <= 14 then '6. 8-14 days late'
            else '7. 15+ days late'
        end as delay_bucket
    from {{ ref('fct_orders') }}
    where
        order_status = 'delivered'
        and delivered_at is not null
        and review_score is not null
        and purchase_month between '{{ var("analysis_start") }}' and '{{ var("analysis_end") }}'
)

select
    delay_bucket,
    count(*) as orders,
    count(*) / sum(count(*)) over () as order_share,
    avg(review_score) as avg_review_score,
    avg((review_score <= 2)::int) as low_review_share
from orders
group by delay_bucket

-- Grain: one row per customer with an RFM segment, scored as of the day after
-- the analysis window. Frequency is scored as 1 vs 2+ orders because 97% of
-- customers buy only once, so quintiles of frequency would be meaningless.
-- customer_unique_id breaks ties so the scores are the same on every run.
with base as (
    select
        customer_unique_id,
        date_diff('day', max(purchased_at)::date, date '{{ var("analysis_end") }}' + 1) as recency_days,
        count(*) as frequency,
        sum(items_value) as monetary
    from {{ ref('fct_orders') }}
    where
        is_valid
        and purchase_month between '{{ var("analysis_start") }}' and '{{ var("analysis_end") }}'
    group by customer_unique_id
),

scored as (
    select
        *,
        6 - ntile(5) over (order by recency_days, customer_unique_id) as r_score,
        case when frequency >= 2 then 2 else 1 end as f_score,
        ntile(5) over (order by monetary, customer_unique_id) as m_score
    from base
)

select
    *,
    case
        when f_score = 2 and r_score >= 4 then 'Loyal, active'
        when f_score = 2 then 'Loyal, lapsing'
        when r_score >= 4 and m_score >= 4 then 'New, high value'
        when r_score >= 4 then 'New, low value'
        when m_score >= 4 then 'Lapsed, high value'
        else 'Lapsed, low value'
    end as segment
from scored

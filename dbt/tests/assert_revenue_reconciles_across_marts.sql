-- Revenue must be the same whether summed by month, by category or by state.
-- Returns a row (= fails) if any two differ by more than 1 BRL.
with totals as (
    select
        (select sum(revenue) from {{ ref('mart_monthly_kpis') }}) as by_month,
        (select sum(revenue) from {{ ref('mart_category_revenue') }}) as by_category,
        (select sum(revenue) from {{ ref('mart_state_performance') }}) as by_state
)

select *
from totals
where abs(by_month - by_category) > 1 or abs(by_month - by_state) > 1

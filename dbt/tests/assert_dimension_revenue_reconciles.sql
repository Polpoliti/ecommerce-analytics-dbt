-- Lifetime revenue on the seller and product dimensions must add up to the item
-- revenue of valid orders. Catches a join that repeats a seller's or product's
-- total once per order (fan-out).
with truth as (
    select sum(price) as revenue
    from {{ ref('fct_order_items') }}
    where is_valid
),

dims as (
    select
        'dim_sellers' as dimension,
        sum(items_value) as revenue
    from {{ ref('dim_sellers') }}
    union all
    select
        'dim_products' as dimension,
        sum(items_value) as revenue
    from {{ ref('dim_products') }}
)

select
    dims.dimension,
    dims.revenue,
    truth.revenue as expected
from dims
cross join truth
where abs(dims.revenue - truth.revenue) > 0.01

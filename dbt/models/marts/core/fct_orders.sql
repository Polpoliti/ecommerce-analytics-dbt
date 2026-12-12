-- Grain: one row per order. The central fact table for order-level analysis.
select * from {{ ref('int_orders_enriched') }}

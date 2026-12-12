-- customer_id is created per order; customer_unique_id is the actual person.
select
    customer_id,
    customer_unique_id,
    customer_zip_code_prefix::varchar as zip_code_prefix,
    lower(trim(customer_city)) as city,
    upper(customer_state) as state
from {{ source('olist', 'olist_customers_dataset') }}

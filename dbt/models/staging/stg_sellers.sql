select
    seller_id,
    seller_zip_code_prefix::varchar as zip_code_prefix,
    lower(trim(seller_city)) as city,
    upper(seller_state) as state
from {{ source('olist', 'olist_sellers_dataset') }}

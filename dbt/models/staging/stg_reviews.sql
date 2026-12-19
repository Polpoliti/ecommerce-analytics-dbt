-- review_id is not unique in the source and 547 orders have several reviews.
-- Keep the most recent answered review per order.
select
    review_id,
    order_id,
    review_score,
    review_creation_date as review_created_at,
    review_answer_timestamp as review_answered_at,
    review_comment_message is not null as has_comment
from {{ source('olist', 'olist_order_reviews_dataset') }}
qualify row_number() over (
    partition by order_id
    order by review_answer_timestamp desc, review_id asc
) = 1

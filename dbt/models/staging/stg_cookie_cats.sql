select
    userid as user_id,
    version as variant,
    sum_gamerounds as game_rounds,
    retention_1,
    retention_7
from {{ source('experiments', 'cookie_cats') }}

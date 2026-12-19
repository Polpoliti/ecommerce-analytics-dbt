-- Every customer is active in their own first month, so month-0 retention is 100%.
select
    cohort_month,
    retention_rate
from {{ ref('mart_cohort_retention') }}
where months_since_first = 0 and retention_rate <> 1

{{ config(materialized='view') }}

with tourist_base as (
    select * from {{ source('tourism_dw', 'dim_tourist') }}
)

select
    tourist_key,
    tourist_id,
    first_name,
    last_name,
    gender,
    date_of_birth,
    email,
    phone_number,
    country_name,
    valid_from,
    valid_to
from tourist_base
where is_current = true

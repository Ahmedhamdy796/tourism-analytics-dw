{{ config(materialized='table') }}

with daily_visits as (
    select
        date_key,
        site_key,
        count(visit_key) as total_visits,
        avg(duration_minutes) as avg_duration
    from {{ source('tourism_dw', 'fact_visits') }}
    group by 1, 2
),

daily_revenue as (
    select
        date_key,
        site_key,
        sum(ticket_revenue) as total_ticket_revenue,
        sum(total_revenue) as total_revenue
    from {{ source('tourism_dw', 'fact_revenue') }}
    group by 1, 2
),

daily_satisfaction as (
    select
        date_key,
        site_key,
        avg(rating) as avg_rating,
        count(satisfaction_key) as review_count
    from {{ source('tourism_dw', 'fact_satisfaction') }}
    group by 1, 2
)

select
    d.date_key,
    d.full_date,
    s.site_id,
    s.site_name,
    s.region,
    coalesce(v.total_visits, 0) as total_visits,
    coalesce(r.total_revenue, 0) as total_revenue,
    coalesce(sat.avg_rating, 0) as avg_rating,
    v.avg_duration
from {{ source('tourism_dw', 'dim_date') }} d
cross join {{ source('tourism_dw', 'dim_site') }} s
left join daily_visits v on d.date_key = v.date_key and s.site_key = v.site_key
left join daily_revenue r on d.date_key = r.date_key and s.site_key = r.site_key
left join daily_satisfaction sat on d.date_key = sat.date_key and s.site_key = sat.site_key
where d.full_date <= current_date

-- Staging Layer DDL
CREATE SCHEMA IF NOT EXISTS staging;

-- Drop existing tables for a clean load demo (if needed)
-- DROP TABLE IF EXISTS staging.stg_sites;
-- DROP TABLE IF EXISTS staging.stg_tourists;
-- DROP TABLE IF EXISTS staging.stg_visits;
-- DROP TABLE IF EXISTS staging.stg_revenue;
-- DROP TABLE IF EXISTS staging.stg_satisfaction;

-- Note: All columns are VARCHAR in staging to ensure loading, then cast in transform
CREATE TABLE staging.stg_sites (
    site_id VARCHAR(50),
    site_name VARCHAR(255),
    region VARCHAR(100),
    site_type VARCHAR(100),
    opening_year VARCHAR(10),
    daily_capacity VARCHAR(20),
    latitude VARCHAR(50),
    longitude VARCHAR(50),
    -- Audit Columns
    loaded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    source_file VARCHAR(255),
    row_hash VARCHAR(64),
    is_valid BOOLEAN DEFAULT TRUE
);

CREATE TABLE staging.stg_tourists (
    tourist_id VARCHAR(50),
    first_name VARCHAR(255),
    last_name VARCHAR(255),
    gender VARCHAR(50),
    date_of_birth VARCHAR(50),
    country_of_origin VARCHAR(255),
    email VARCHAR(255),
    phone_number VARCHAR(100),
    -- Audit Columns
    loaded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    source_file VARCHAR(255),
    row_hash VARCHAR(64),
    is_valid BOOLEAN DEFAULT TRUE
);

CREATE TABLE staging.stg_visits (
    visit_id VARCHAR(50),
    visit_date VARCHAR(50),
    site_id VARCHAR(50),
    tourist_id VARCHAR(50),
    entry_time VARCHAR(50),
    duration_minutes VARCHAR(20),
    booking_channel VARCHAR(100),
    -- Audit Columns
    loaded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    source_file VARCHAR(255),
    row_hash VARCHAR(64),
    is_valid BOOLEAN DEFAULT TRUE
);

CREATE TABLE staging.stg_revenue (
    revenue_id VARCHAR(50),
    visit_id VARCHAR(50),
    ticket_revenue VARCHAR(50),
    souvenir_revenue VARCHAR(50),
    food_revenue VARCHAR(50),
    total_revenue VARCHAR(50),
    payment_method VARCHAR(100),
    -- Audit Columns
    loaded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    source_file VARCHAR(255),
    row_hash VARCHAR(64),
    is_valid BOOLEAN DEFAULT TRUE
);

CREATE TABLE staging.stg_satisfaction (
    review_id VARCHAR(50),
    visit_id VARCHAR(50),
    rating VARCHAR(10),
    comment TEXT,
    is_recommend VARCHAR(20),
    -- Audit Columns
    loaded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    source_file VARCHAR(255),
    row_hash VARCHAR(64),
    is_valid BOOLEAN DEFAULT TRUE
);

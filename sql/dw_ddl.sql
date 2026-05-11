-- Dimensional Model DDL (Star Schema)
CREATE SCHEMA IF NOT EXISTS dw;

-- ==========================================
-- DIMENSION TABLES
-- ==========================================

-- 1. Date Dimension
CREATE TABLE dw.dim_date (
    date_key INT PRIMARY KEY, -- Format: YYYYMMDD
    full_date DATE NOT NULL,
    day_of_week INT NOT NULL,
    day_name VARCHAR(20) NOT NULL,
    day_of_month INT NOT NULL,
    month_number INT NOT NULL,
    month_name VARCHAR(20) NOT NULL,
    quarter INT NOT NULL,
    year INT NOT NULL,
    is_weekend BOOLEAN NOT NULL,
    is_holiday BOOLEAN DEFAULT FALSE,
    season_name VARCHAR(50)
);

-- 2. Tourist Dimension (SCD Type 2)
CREATE TABLE dw.dim_tourist (
    tourist_key SERIAL PRIMARY KEY,
    tourist_id VARCHAR(50) NOT NULL, -- Natural Key
    first_name VARCHAR(255),
    last_name VARCHAR(255),
    gender VARCHAR(50),
    date_of_birth DATE,
    email VARCHAR(255),
    phone_number VARCHAR(100),
    country_name VARCHAR(255),
    -- SCD Type 2 Columns
    valid_from TIMESTAMP NOT NULL,
    valid_to TIMESTAMP,
    is_current BOOLEAN DEFAULT TRUE,
    row_hash VARCHAR(64)
);

-- 3. Site Dimension (SCD Type 1)
CREATE TABLE dw.dim_site (
    site_key SERIAL PRIMARY KEY,
    site_id VARCHAR(50) UNIQUE NOT NULL, -- Natural Key
    site_name VARCHAR(255),
    region VARCHAR(100),
    site_type VARCHAR(100),
    opening_year INT,
    daily_capacity INT,
    latitude DECIMAL(10, 8),
    longitude DECIMAL(11, 8)
);

-- 4. Country Dimension
CREATE TABLE dw.dim_country (
    country_key SERIAL PRIMARY KEY,
    country_name VARCHAR(255) UNIQUE NOT NULL,
    region VARCHAR(100)
);

-- 5. Booking Channel Dimension
CREATE TABLE dw.dim_booking_channel (
    channel_key SERIAL PRIMARY KEY,
    channel_name VARCHAR(100) UNIQUE NOT NULL
);

-- 6. Season Dimension
CREATE TABLE dw.dim_season (
    season_key SERIAL PRIMARY KEY,
    season_name VARCHAR(50) NOT NULL,
    start_month INT,
    end_month INT
);

-- ==========================================
-- FACT TABLES
-- ==========================================

-- 1. Fact Visits
CREATE TABLE dw.fact_visits (
    visit_key SERIAL PRIMARY KEY,
    date_key INT REFERENCES dw.dim_date(date_key),
    site_key INT REFERENCES dw.dim_site(site_key),
    tourist_key INT REFERENCES dw.dim_tourist(tourist_key),
    channel_key INT REFERENCES dw.dim_booking_channel(channel_key),
    visit_id VARCHAR(50), -- Natural Key for traceability
    entry_time TIME,
    duration_minutes INT,
    load_timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 2. Fact Revenue
CREATE TABLE dw.fact_revenue (
    revenue_key SERIAL PRIMARY KEY,
    date_key INT REFERENCES dw.dim_date(date_key),
    site_key INT REFERENCES dw.dim_site(site_key),
    channel_key INT REFERENCES dw.dim_booking_channel(channel_key),
    visit_id VARCHAR(50),
    ticket_revenue DECIMAL(12, 2),
    souvenir_revenue DECIMAL(12, 2),
    food_revenue DECIMAL(12, 2),
    total_revenue DECIMAL(12, 2),
    payment_method VARCHAR(100),
    load_timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 3. Fact Satisfaction
CREATE TABLE dw.fact_satisfaction (
    satisfaction_key SERIAL PRIMARY KEY,
    date_key INT REFERENCES dw.dim_date(date_key),
    site_key INT REFERENCES dw.dim_site(site_key),
    tourist_key INT REFERENCES dw.dim_tourist(tourist_key),
    visit_id VARCHAR(50),
    rating INT CHECK (rating >= 1 AND rating <= 5),
    comment TEXT,
    is_recommend BOOLEAN,
    load_timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- INDEXING
CREATE INDEX idx_fact_visits_date ON dw.fact_visits(date_key);
CREATE INDEX idx_fact_visits_site ON dw.fact_visits(site_key);
CREATE INDEX idx_fact_revenue_site ON dw.fact_revenue(site_key);
CREATE INDEX idx_dim_tourist_id ON dw.dim_tourist(tourist_id);

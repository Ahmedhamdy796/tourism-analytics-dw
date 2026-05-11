-- ==========================================
-- AZURE SYNAPSE: POLYBASE INGESTION
-- ==========================================

-- 1. Create External Data Source (ADLS Gen2)
CREATE EXTERNAL DATA SOURCE AzureDataLake
WITH (
    LOCATION = 'wasbs://raw-data@<your_storage_account>.blob.core.windows.net'
);

-- 2. Create External File Format
CREATE EXTERNAL FILE FORMAT CsvFormat
WITH (
    FORMAT_TYPE = DELIMITEDTEXT,
    FORMAT_OPTIONS (
        FIELD_TERMINATOR = ',',
        STRING_DELIMITER = '"',
        FIRST_ROW = 2,
        USE_TYPE_DEFAULT = TRUE
    )
);

-- 3. Create External Table (Example: stg_visits)
-- This reads directly from ADLS Gen2 without loading into SQL storage
CREATE EXTERNAL TABLE staging.ext_visits (
    visit_id VARCHAR(50),
    visit_date VARCHAR(50),
    site_id VARCHAR(50),
    tourist_id VARCHAR(50),
    entry_time VARCHAR(50),
    duration_minutes VARCHAR(20),
    booking_channel VARCHAR(100)
)
WITH (
    LOCATION = '/visits_raw.csv',
    DATA_SOURCE = AzureDataLake,
    FILE_FORMAT = CsvFormat
);

-- 4. CTAS (Create Table As Select)
-- High-speed movement from ADLS to Distributed Dedicated SQL Storage
CREATE TABLE staging.stg_visits
WITH (
    DISTRIBUTION = ROUND_ROBIN,
    CLUSTERED COLUMNSTORE INDEX
)
AS
SELECT * FROM staging.ext_visits;

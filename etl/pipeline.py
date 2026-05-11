import os
import argparse
import logging
from datetime import datetime
import pandas as pd
import psycopg2
from dotenv import load_dotenv

# Import our modular scripts
import transform
import load
# We can also call extract.main() if we want a full run
import extract

def setup_logging():
    """Setup logging to both console and a timestamped file."""
    if not os.path.exists('logs'):
        os.makedirs('logs')
        
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    log_file = f'logs/pipeline_{timestamp}.log'
    
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler(log_file),
            logging.StreamHandler()
        ]
    )
    return logging.getLogger("ETL_Pipeline")

def get_stg_data(engine, table_name, schema):
    """Fetch all data from a staging table into a DataFrame."""
    query = f"SELECT * FROM {schema}.{table_name}"
    return pd.read_sql(query, engine)

def run_pipeline(dry_run=False):
    logger = setup_logging()
    logger.info(f"Starting ETL Pipeline (Dry Run: {dry_run})")
    
    load_dotenv(override=True)
    config = extract.load_config()
    db_conf = config['database']
    stg_schema = db_conf['staging_schema']
    dw_schema = db_conf['dw_schema']
    
    try:
        # Get both psycopg2 connection (for loads) and SQLAlchemy engine (for pandas)
        conn = extract.get_db_connection(config)
        engine = extract.get_sqlalchemy_engine(config)
        logger.info("Connected to database successfully.")
        
        # 1. GENERATE DATE DIMENSION
        logger.info("Generating Date Dimension...")
        df_date = transform.generate_dim_date(config['data_generation']['start_date'], config['data_generation']['end_date'])
        if not dry_run:
            load.load_dim_simple(conn, df_date, 'dim_date', dw_schema, 'date_key')
            logger.info("Date Dimension loaded.")

        # 2. TRANSFORM & LOAD SITES
        logger.info("Processing Site Dimension...")
        stg_sites = get_stg_data(engine, 'stg_sites', stg_schema)
        df_sites = transform.transform_sites(stg_sites)
        if not dry_run:
            load.upsert_site(conn, df_sites, dw_schema)
            logger.info("Site Dimension loaded.")
            
        # 3. TRANSFORM & LOAD TOURISTS (SCD Type 2)
        logger.info("Processing Tourist Dimension (SCD Type 2)...")
        stg_tourists = get_stg_data(engine, 'stg_tourists', stg_schema)
        df_tourists = transform.transform_tourists(stg_tourists)
        df_tourists['valid_from'] = datetime.now()
        if not dry_run:
            load.load_tourist_scd2(conn, df_tourists, dw_schema)
            logger.info("Tourist Dimension loaded.")

        # 4. LOAD HELPER DIMS (Channels)
        logger.info("Processing Helper Dimensions...")
        channels = pd.DataFrame({'channel_name': config['data_generation']['booking_channels']})
        if not dry_run:
            load.load_dim_simple(conn, channels, 'dim_booking_channel', dw_schema, 'channel_name')

        # 5. PREPARE LOOKUP MAPS FOR FACTS
        # Refresh current dimension keys from DW
        dim_site_map = pd.read_sql(f"SELECT site_id, site_key FROM {dw_schema}.dim_site", engine).set_index('site_id')['site_key'].to_dict()
        dim_tourist_map = pd.read_sql(f"SELECT tourist_id, tourist_key FROM {dw_schema}.dim_tourist WHERE is_current = TRUE", engine).set_index('tourist_id')['tourist_key'].to_dict()
        dim_channel_map = pd.read_sql(f"SELECT channel_name, channel_key FROM {dw_schema}.dim_booking_channel", engine).set_index('channel_name')['channel_key'].to_dict()

        # 6. TRANSFORM & LOAD FACT VISITS
        logger.info("Processing Fact Visits...")
        stg_visits = get_stg_data(engine, 'stg_visits', stg_schema)
        df_fact_visits = transform.transform_fact_visits(stg_visits, dim_site_map, dim_tourist_map, dim_channel_map)
        logger.info(f"Prepared {len(df_fact_visits)} records for Fact Visits.")
        if not dry_run:
            load.load_fact(conn, df_fact_visits, 'fact_visits', dw_schema)
            logger.info("Fact Visits loaded.")

        # 7. TRANSFORM & LOAD FACT REVENUE
        logger.info("Processing Fact Revenue...")
        stg_revenue = get_stg_data(engine, 'stg_revenue', stg_schema)
        df_fact_revenue = transform.transform_fact_revenue(stg_revenue, stg_visits, dim_site_map, dim_channel_map)
        logger.info(f"Prepared {len(df_fact_revenue)} records for Fact Revenue.")
        if not dry_run:
            load.load_fact(conn, df_fact_revenue, 'fact_revenue', dw_schema)
            logger.info("Fact Revenue loaded.")

        # 8. TRANSFORM & LOAD FACT SATISFACTION
        logger.info("Processing Fact Satisfaction...")
        stg_satisfaction = get_stg_data(engine, 'stg_satisfaction', stg_schema)
        df_fact_sat = transform.transform_fact_satisfaction(stg_satisfaction, stg_visits, dim_site_map, dim_tourist_map)
        logger.info(f"Prepared {len(df_fact_sat)} records for Fact Satisfaction.")
        if not dry_run:
            load.load_fact(conn, df_fact_sat, 'fact_satisfaction', dw_schema)
            logger.info("Fact Satisfaction loaded.")

        conn.close()
        # engine.dispose()
        logger.info("Pipeline completed successfully!")
        
    except Exception as e:
        logger.error(f"Pipeline failed: {e}", exc_info=True)
        if 'conn' in locals(): conn.close()

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Tourism Analytics ETL Pipeline")
    parser.add_argument("--dry-run", action="store_true", help="Validate and transform data without writing to DW")
    parser.add_argument("--ingest", action="store_true", help="Run raw ingestion (CSV to Staging) before DW load")
    
    args = parser.parse_args()
    
    if args.ingest:
        print("Running Raw Ingestion...")
        extract.main()
        
    run_pipeline(dry_run=args.dry_run)

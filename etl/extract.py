import os
import yaml
import pandas as pd
import psycopg2
from psycopg2 import extras
import hashlib
from datetime import datetime
import logging
from dotenv import load_dotenv
import re

# Load environment variables
load_dotenv(override=True)

# Initialize Logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

def load_config():
    """Load configuration and resolve environment variables."""
    config_path = 'config/config.yaml'
    if not os.path.exists(config_path):
        raise FileNotFoundError(f"Config file not found at {config_path}")
        
    with open(config_path, 'r') as f:
        content = f.read()
        
    # Replace ${VAR} with os.getenv('VAR')
    matches = re.findall(r'\$\{(.*?)\}', content)
    for match in matches:
        val = os.getenv(match, "")
        content = content.replace(f'${{{match}}}', val)
        
    return yaml.safe_load(content)

def get_db_connection(config):
    """Create a psycopg2 database connection."""
    db_conf = config['database']
    return psycopg2.connect(
        host=db_conf['host'],
        port=db_conf['port'],
        user=db_conf['user'],
        password=db_conf['password'],
        dbname=db_conf['dbname']
    )

from sqlalchemy import create_engine

def get_sqlalchemy_engine(config):
    """Create a SQLAlchemy engine."""
    db_conf = config['database']
    url = f"postgresql://{db_conf['user']}:{db_conf['password']}@{db_conf['host']}:{db_conf['port']}/{db_conf['dbname']}"
    return create_engine(url)

def generate_row_hash(row):
    """Generate a SHA-256 hash for a pandas row to detect duplicates/changes."""
    row_str = "".join(str(val) for val in row.values)
    return hashlib.sha256(row_str.encode()).hexdigest()

def process_file(file_path, table_name, conn, schema):
    """Process a single CSV file and load into staging."""
    logger.info(f"Processing {file_path} into {schema}.{table_name}...")
    
    # Read CSV
    try:
        df = pd.read_csv(file_path)
    except Exception as e:
        logger.error(f"Failed to read {file_path}: {e}")
        return

    # Add Audit Columns
    df['loaded_at'] = datetime.now()
    df['source_file'] = os.path.basename(file_path)
    # Apply row hash before casting to string for better uniqueness
    df['row_hash'] = df.apply(generate_row_hash, axis=1)
    
    # Basic validation: check for nulls in primary business keys
    business_keys = {
        'stg_sites': 'site_id',
        'stg_tourists': 'tourist_id',
        'stg_visits': 'visit_id',
        'stg_revenue': 'revenue_id',
        'stg_satisfaction': 'review_id'
    }
    
    key = business_keys.get(table_name)
    df['is_valid'] = True
    if key and key in df.columns:
        # Mark rows with null business keys as invalid
        df.loc[df[key].isnull(), 'is_valid'] = False
        
    # Convert all to string for staging to prevent type mismatch during raw load
    # Replace 'nan' and 'None' with actual SQL NULLs
    df = df.astype(str).replace(['nan', 'None', 'nan', '<NA>'], None)

    # Insert using execute_values for performance
    cursor = conn.cursor()
    columns = list(df.columns)
    query = f"INSERT INTO {schema}.{table_name} ({', '.join(columns)}) VALUES %s"
    
    # Convert dataframe to list of tuples for psycopg2
    data = [tuple(x) for x in df.values]
    
    try:
        # Clear staging table before loading (Trancate-Load strategy for staging)
        cursor.execute(f"TRUNCATE TABLE {schema}.{table_name}")
        extras.execute_values(cursor, query, data)
        conn.commit()
        logger.info(f"Successfully loaded {len(df)} rows into {table_name}")
    except Exception as e:
        conn.rollback()
        logger.error(f"Error loading {table_name}: {e}")
    finally:
        cursor.close()

def main():
    try:
        config = load_config()
    except Exception as e:
        logger.error(f"Configuration error: {e}")
        return

    raw_path = config['paths']['raw_data']
    schema = config['database']['staging_schema']
    
    file_mapping = {
        'sites_raw.csv': 'stg_sites',
        'tourists_raw.csv': 'stg_tourists',
        'visits_raw.csv': 'stg_visits',
        'revenue_raw.csv': 'stg_revenue',
        'satisfaction_raw.csv': 'stg_satisfaction'
    }
    
    try:
        conn = get_db_connection(config)
        
        for file_name, table_name in file_mapping.items():
            file_path = os.path.join(raw_path, file_name)
            if os.path.exists(file_path):
                process_file(file_path, table_name, conn, schema)
            else:
                logger.warning(f"File {file_path} not found.")
                
        conn.close()
        logger.info("Staging load process finished.")
        
    except Exception as e:
        logger.error(f"Database connection or execution failed: {e}")
        logger.info("Ensure your PostgreSQL instance is running and credentials in .env are correct.")

if __name__ == "__main__":
    main()

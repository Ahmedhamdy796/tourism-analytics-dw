import psycopg2
from psycopg2 import extras
import logging

logger = logging.getLogger(__name__)

def upsert_site(conn, df, dw_schema):
    """Upsert dim_site (SCD Type 1)."""
    cursor = conn.cursor()
    logger.info(f"Upserting {len(df)} sites into {dw_schema}.dim_site")
    
    query = f"""
    INSERT INTO {dw_schema}.dim_site (site_id, site_name, region, site_type, opening_year, daily_capacity, latitude, longitude)
    VALUES %s
    ON CONFLICT (site_id) DO UPDATE SET
        site_name = EXCLUDED.site_name,
        region = EXCLUDED.region,
        site_type = EXCLUDED.site_type,
        opening_year = EXCLUDED.opening_year,
        daily_capacity = EXCLUDED.daily_capacity,
        latitude = EXCLUDED.latitude,
        longitude = EXCLUDED.longitude;
    """
    
    data = [tuple(x) for x in df.values]
    try:
        extras.execute_values(cursor, query, data)
        conn.commit()
        logger.info("Sites upserted successfully.")
    except Exception as e:
        conn.rollback()
        logger.error(f"Error upserting sites: {e}")
    finally:
        cursor.close()

def load_tourist_scd2(conn, df, dw_schema):
    """Handle SCD Type 2 for dim_tourist."""
    cursor = conn.cursor()
    logger.info(f"Processing SCD Type 2 for {len(df)} tourists")
    processed_count = 0
    
    # 1. Identify records that need closing (natural key exists, hash changed, and is_current is true)
    # 2. Identify records that are new
    
    # For this portfolio project, we'll use a simplified version:
    # - Find existing current records for these tourist_ids
    # - If hash is different, expire old, insert new
    # - If not exists, insert new
    
    for _, row in df.iterrows():
        # Check if exists and current
        cursor.execute(f"SELECT tourist_key, row_hash FROM {dw_schema}.dim_tourist WHERE tourist_id = %s AND is_current = TRUE", (row['tourist_id'],))
        result = cursor.fetchone()
        
        if result:
            tourist_key, existing_hash = result
            if existing_hash != row['row_hash']:
                # Expire old
                cursor.execute(f"UPDATE {dw_schema}.dim_tourist SET valid_to = %s, is_current = FALSE WHERE tourist_key = %s", (row['valid_from'], tourist_key))
                # Insert new
                cursor.execute(f"""
                    INSERT INTO {dw_schema}.dim_tourist (tourist_id, first_name, last_name, gender, date_of_birth, email, phone_number, country_name, valid_from, is_current, row_hash)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, TRUE, %s)
                """, (row['tourist_id'], row['first_name'], row['last_name'], row['gender'], row['date_of_birth'], row['email'], row['phone_number'], row['country_name'], row['valid_from'], row['row_hash']))
        else:
            # Insert new
            cursor.execute(f"""
                INSERT INTO {dw_schema}.dim_tourist (tourist_id, first_name, last_name, gender, date_of_birth, email, phone_number, country_name, valid_from, is_current, row_hash)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, TRUE, %s)
            """, (row['tourist_id'], row['first_name'], row['last_name'], row['gender'], row['date_of_birth'], row['email'], row['phone_number'], row['country_name'], row['valid_from'], row['row_hash']))
            
    conn.commit()
    cursor.close()

def load_fact(conn, df, table_name, dw_schema):
    """Generic fact table loader (Insert only)."""
    cursor = conn.cursor()
    columns = list(df.columns)
    query = f"INSERT INTO {dw_schema}.{table_name} ({', '.join(columns)}) VALUES %s"
    
    data = [tuple(x) for x in df.values]
    try:
        extras.execute_values(cursor, query, data)
        conn.commit()
    except Exception as e:
        conn.rollback()
        logger.error(f"Error loading {table_name}: {e}")
    finally:
        cursor.close()

def load_dim_simple(conn, df, table_name, dw_schema, conflict_col):
    """Generic dimension loader for simple dims like dim_date, dim_country."""
    cursor = conn.cursor()
    columns = list(df.columns)
    query = f"INSERT INTO {dw_schema}.{table_name} ({', '.join(columns)}) VALUES %s ON CONFLICT ({conflict_col}) DO NOTHING"
    
    data = [tuple(x) for x in df.values]
    try:
        extras.execute_values(cursor, query, data)
        conn.commit()
    except Exception as e:
        conn.rollback()
        logger.error(f"Error loading {table_name}: {e}")
    finally:
        cursor.close()

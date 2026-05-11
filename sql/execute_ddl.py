import os
import psycopg2
from dotenv import load_dotenv

def execute_sql_file(file_path):
    load_dotenv(override=True)
    
    host = os.getenv('DB_HOST')
    port = os.getenv('DB_PORT')
    user = os.getenv('DB_USER')
    password = os.getenv('DB_PASSWORD')
    dbname = os.getenv('DB_NAME')
    
    print(f"Connecting to {dbname} as {user} on {host}...")
    
    try:
        conn = psycopg2.connect(
            host=host,
            port=port,
            user=user,
            password=password,
            dbname=dbname
        )
        cur = conn.cursor()
        
        with open(file_path, 'r') as f:
            sql = f.read()
            
        cur.execute(sql)
        conn.commit()
        print(f"Successfully executed {file_path}")
        
    except Exception as e:
        print(f"Error: {e}")
    finally:
        if 'cur' in locals(): cur.close()
        if 'conn' in locals(): conn.close()

import sys

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python sql/execute_ddl.py <path_to_sql_file>")
    else:
        execute_sql_file(sys.argv[1])

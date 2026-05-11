from airflow import DAG
from airflow.operators.bash import BashOperator
from airflow.utils.dates import days_ago
from datetime import timedelta

# --- CONFIGURATION ---
# In a production environment, you would use Environment Variables or Airflow Connections
# to pass these paths and credentials.
PROJECT_PATH = "/usr/local/airflow/documents/AI_Chief_of_Staff" # Update to your path

default_args = {
    'owner': 'data_engineer',
    'depends_on_past': False,
    'email': ['your_email@example.com'],
    'email_on_failure': True,
    'email_on_retry': False,
    'retries': 2,
    'retry_delay': timedelta(minutes=5),
}

with DAG(
    'tourism_analytics_workflow',
    default_args=default_args,
    description='End-to-end Tourism Analytics Warehouse Orchestration',
    schedule_interval=timedelta(days=1),
    start_date=days_ago(1),
    catchup=False,
    tags=['tourism', 'dw', 'dbt'],
) as dag:

    # 1. RAW INGESTION (Generate Synthetic Data)
    # Production Note: This would typically be an API extraction script or a S3/ADLS sensor
    raw_ingest = BashOperator(
        task_id='raw_ingest',
        bash_command=f'python {PROJECT_PATH}/etl/generate_data.py',
    )

    # 2. STAGING LOAD (CSV to Postgres Staging)
    # DockerOperator Example (Production):
    # staging_load = DockerOperator(
    #     task_id='staging_load',
    #     image='my-etl-image:latest',
    #     command='python etl/extract.py',
    #     docker_url='unix://var/run/docker.sock',
    #     network_mode='bridge'
    # )
    staging_load = BashOperator(
        task_id='staging_load',
        bash_command=f'python {PROJECT_PATH}/etl/extract.py',
    )

    # 3. DW PIPELINE (Staging to Dimensional DW)
    dw_pipeline = BashOperator(
        task_id='dw_pipeline',
        bash_command=f'python {PROJECT_PATH}/etl/pipeline.py',
    )

    # 4. dbt RUN (Transformations and Marts)
    # Note: Using the helper script to ensure environment variables are loaded
    dbt_run = BashOperator(
        task_id='dbt_run',
        bash_command=f'python {PROJECT_PATH}/run_dbt.py run',
    )

    # 5. dbt TEST (Data Quality Checks)
    dbt_test = BashOperator(
        task_id='dbt_test',
        bash_command=f'python {PROJECT_PATH}/run_dbt.py test',
    )

    # --- TASK DEPENDENCIES ---
    raw_ingest >> staging_load >> dw_pipeline >> dbt_run >> dbt_test

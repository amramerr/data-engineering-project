from datetime import datetime, timedelta
from airflow import DAG
from airflow.operators.bash import BashOperator

PROJECT_DIR = "/opt/airflow/project"

default_args = {
    "owner": "amr",
    "depends_on_past": False,
    "retries": 1,  # safe: incremental_load is idempotent (UNIQUE key + transactional watermark)
    "retry_delay": timedelta(minutes=2),
}

with DAG(
    dag_id="ecommerce_retail_etl_pipeline",
    default_args=default_args,
    description="End-to-end ETL pipeline for Online Retail dataset",
    schedule="@daily",
    start_date=datetime(2026, 1, 1),
    catchup=False,
    tags=["ecommerce", "etl", "airflow"],
) as dag:

    transform_task = BashOperator(
        task_id="transform_raw_data",
        bash_command=f'cd "{PROJECT_DIR}" && python etl/transform.py',
    )

    star_schema_task = BashOperator(
        task_id="build_star_schema",
        bash_command=f'cd "{PROJECT_DIR}" && python etl/build_star_schema.py',
    )

    load_db_task = BashOperator(
        task_id="load_to_sqlite",
        bash_command=f'cd "{PROJECT_DIR}" && python etl/load_to_db.py',
    )

    incremental_task = BashOperator(
        task_id="incremental_load",
        bash_command=f'cd "{PROJECT_DIR}" && python etl/incremental_load.py',
    )

    quality_task = BashOperator(
        task_id="quality_checks",
        bash_command=f'cd "{PROJECT_DIR}" && python etl/quality_checks.py',
    )

    analytics_task = BashOperator(
        task_id="run_analytics_queries",
        bash_command=f'cd "{PROJECT_DIR}" && python etl/run_analytics.py',
    )

    export_task = BashOperator(
        task_id="export_metrics",
        bash_command=f'cd "{PROJECT_DIR}" && python etl/export_metrics.py',
    )

    # load_to_sqlite only loads when the warehouse is empty, so it never erases incremental rows
    transform_task >> star_schema_task >> load_db_task >> incremental_task >> quality_task >> analytics_task >> export_task

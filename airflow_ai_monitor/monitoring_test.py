
from datetime import datetime, timedelta

from airflow import DAG
from airflow.operators.python import PythonOperator


def extract_data():
    print("Extracting data...")
    print("Extraction successful!")


def transform_data():
    print("Transforming data...")
    print("Transformation successful!")


def load_data():
    print("Loading data...")
    print("Loading successful!")


default_args = {
    "owner": "navin",
    "retries": 1,
    "retry_delay": timedelta(minutes=1),
}


with DAG(
    dag_id="monitoring_test_pipeline",
    default_args=default_args,
    description="Test DAG for centralized AI Airflow monitoring",
    start_date=datetime(2026, 11, 29),
    schedule_interval="@daily",
    catchup=False,
    tags=["monitoring", "test"],
) as dag:

    extract = PythonOperator(
        task_id="extract",
        python_callable=extract_data,
    )

    transform = PythonOperator(
        task_id="transform",
        python_callable=transform_data,
    )

    load = PythonOperator(
        task_id="load",
        python_callable=load_data,
    )

    extract >> transform >> load

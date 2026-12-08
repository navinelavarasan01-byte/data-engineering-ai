from datetime import datetime
from airflow import DAG
from airflow.operators.python import PythonOperator


def intentional_failure():
    raise ValueError(
        "TEST ERROR: Simulated database connection failure"
    )


with DAG(
    dag_id="monitoring_failure_test",
    start_date=datetime(2026, 11, 30),
    schedule_interval=None,
    catchup=False,
    tags=["monitoring", "testing"],
) as dag:

    failure_task = PythonOperator(
        task_id="simulate_failure",
        python_callable=intentional_failure,
    )

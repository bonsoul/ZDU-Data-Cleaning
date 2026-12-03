"""Manual Airflow pipeline: merge, clean, and load the cholera linelist."""

import os
import subprocess
import sys
from datetime import datetime, timedelta
from pathlib import Path

from airflow import DAG
from airflow.operators.python import PythonOperator


PROJECT_ROOT = Path(os.environ.get("PROJECT_ROOT", "/opt/airflow/project"))


def run_project_script(script_name):
    script_path = PROJECT_ROOT / "Cleaning_Scripts" / script_name
    subprocess.run([sys.executable, str(script_path)], cwd=PROJECT_ROOT, check=True)


with DAG(
    dag_id="cholera_data_pipeline",
    description="Merge, clean, and load the cholera line list into Databend.",
    start_date=datetime(2025, 1, 1),
    schedule=None,
    catchup=False,
    max_active_runs=1,
    default_args={
        "owner": "data-team",
        "retries": 1,
        "retry_delay": timedelta(minutes=5),
    },
    tags=["cholera", "databend"],
) as dag:
    merge_data = PythonOperator(
        task_id="merge_source_workbook",
        python_callable=run_project_script,
        op_args=["merging_script.py"],
    )
    clean_data = PythonOperator(
        task_id="clean_and_validate",
        python_callable=run_project_script,
        op_args=["clean_cholera_data.py"],
    )
    load_data = PythonOperator(
        task_id="load_databend_snapshot",
        python_callable=run_project_script,
        op_args=["push_to_databend.py"],
    )

    merge_data >> clean_data >> load_data

"""
Thin Apache Airflow DAG — IPL Analytics & Match Intelligence Pipeline

Orchestrates the 5 Medallion & ML scripts via BashOperator without embedding
any ETL, SQL, or ML logic inside the DAG file itself.
"""

from datetime import datetime, timedelta
from pathlib import Path
from airflow import DAG
try:
    from airflow.operators.bash import BashOperator
except ImportError:
    from airflow.operators.bash_operator import BashOperator

PROJECT_ROOT = Path(__file__).resolve().parents[2]
PYTHON_BIN = "/home/talentum/miniconda3/envs/iplytics/bin/python"

default_args = {
    "owner": "ipl_analytics",
    "depends_on_past": False,
    "retries": 1,
    "retry_delay": timedelta(minutes=2),
}

with DAG(
    dag_id="ipl_analytics_medallion_pipeline",
    description="Bronze -> Silver -> Gold -> SQLite -> Offline ML Training",
    default_args=default_args,
    start_date=datetime(2025, 1, 1),
    schedule_interval=None,  # Manual trigger when new season CSVs arrive
    catchup=False,
    tags=["ipl", "medallion", "pyspark", "ml"],
) as dag:

    validate_bronze = BashOperator(
        task_id="validate_bronze_data",
        bash_command=f"cd {PROJECT_ROOT} && {PYTHON_BIN} src/etl/inspect_raw_data.py",
    )

    bronze_to_silver = BashOperator(
        task_id="pyspark_bronze_to_silver",
        bash_command=f"cd {PROJECT_ROOT} && {PYTHON_BIN} src/etl/spark_clean.py",
    )

    silver_to_gold = BashOperator(
        task_id="pyspark_silver_to_gold_marts",
        bash_command=f"cd {PROJECT_ROOT} && {PYTHON_BIN} src/etl/spark_marts.py",
    )

    build_sqlite = BashOperator(
        task_id="build_serving_sqlite",
        bash_command=f"cd {PROJECT_ROOT} && {PYTHON_BIN} src/etl/build_sqlite.py",
    )

    train_ml = BashOperator(
        task_id="train_and_evaluate_ml",
        bash_command=f"cd {PROJECT_ROOT} && PYTHONPATH={PROJECT_ROOT} {PYTHON_BIN} src/ml/train_models.py",
    )

    validate_bronze >> bronze_to_silver >> silver_to_gold >> build_sqlite >> train_ml

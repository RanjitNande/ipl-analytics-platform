"""
End-to-End Local Pipeline Orchestrator (Bronze -> Silver -> Gold -> SQLite -> ML)

Runs all 5 pipeline stages sequentially with clear timing and fail-fast error
handling. Keeps orchestration completely separate from ETL and ML logic.
"""

import logging
import os
import subprocess
import sys
import time
from pathlib import Path

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
)
logger = logging.getLogger(__name__)

PROJECT_ROOT = Path(__file__).resolve().parents[1]

STAGES = [
    ("1. Bronze Data Audit", [sys.executable, "src/etl/inspect_raw_data.py"]),
    ("2. Bronze -> Silver PySpark ETL", [sys.executable, "src/etl/spark_clean.py"]),
    ("3. Silver -> Gold PySpark Marts", [sys.executable, "src/etl/spark_marts.py"]),
    ("4. Build Indexed SQLite Serving DB", [sys.executable, "src/etl/build_sqlite.py"]),
    ("5. Train & Evaluate Offline ML Models", [sys.executable, "src/ml/train_models.py"]),
]


def run_all_stages() -> None:
    """Execute every pipeline stage in order and log total runtime."""
    env = os.environ.copy()
    env["PYTHONPATH"] = str(PROJECT_ROOT)
    overall_t0 = time.perf_counter()

    for label, cmd in STAGES:
        logger.info("START: %s", label)
        t0 = time.perf_counter()
        result = subprocess.run(cmd, cwd=str(PROJECT_ROOT), env=env)
        elapsed = time.perf_counter() - t0
        if result.returncode != 0:
            logger.error("FAILED: %s (exit code %d after %.1fs)", label, result.returncode, elapsed)
            sys.exit(result.returncode)
        logger.info("DONE : %s (%.1fs)", label, elapsed)

    logger.info("FULL PIPELINE COMPLETED SUCCESSFULLY in %.1fs", time.perf_counter() - overall_t0)


if __name__ == "__main__":
    run_all_stages()

# Project Progress Tracker — IPL Analytics & Match Intelligence Platform

**Conda Env:** `iplytics` (Python 3.11.13, PySpark 3.5.1, Sklearn 1.5.1, Streamlit 1.67.0, Plotly 7.2.0)

| Phase | Status | Verified Outputs |
| :--- | :--- | :--- |
| **Phase 0:** Environment & Bronze Data Audit | Completed | `iplytics` env verified, 2 canonical Bronze CSVs audited, 100% FK & extras pass, `docs/DATA_AUDIT.md` |
| **Phase 1:** Repo Setup & Config | Completed | Folder structure, `.gitignore`, `requirements.txt`, `requirements-dev.txt` |
| **Phase 2:** Bronze -> Silver PySpark ETL | Completed | `src/etl/spark_clean.py`, Silver Parquet (`1,169` matches, `278,202` deliveries), dynamic reconciliation PASS |
| **Phase 3:** Gold Marts, SQLite & 7 Analytics Modules | Completed | `src/etl/spark_marts.py`, `src/etl/build_sqlite.py`, `ipl_serving.db` / `.db.gz`, `src/analytics/queries.py` |
| **Phase 4:** ML Pipeline (3 Tasks, Zero Leakage) | Completed | `src/ml/{features,train_models,predict}.py`, `models/*.joblib` (`0.541 MB`), honest `docs/ML_REPORT.md` |
| **Phase 5:** Ask IPL Natural Language Analyst | Completed | `src/ask_ipl/{entities,router,formatters}.py`, English/Hinglish + Bowler vs Batter + Season Champions |
| **Phase 6:** Midnight Bento Dashboard & Orchestration | Completed | 5-page Streamlit app, slim sidebar rail, searchable pickers, WebP media, `run_pipeline.py`, thin Airflow DAG |
| **Phase 7:** Benchmarks, Optimization & Deployment Docs | Completed | `scripts/benchmark_performance.py`, `docs/PERFORMANCE_REPORT.md`, `docs/ARCHITECTURE.md`, `README.md`, `ipl_serving.db.gz` |

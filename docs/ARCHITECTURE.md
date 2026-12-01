# System Architecture — IPL Analytics & Match Intelligence Platform

## 1. Three-Layer Medallion Architecture
1. **Bronze (`data/bronze/`):** Immutable Cricsheet-derived IPL CSVs (`matches_updated_ipl_upto_2025.csv`, `deliveries_updated_ipl_upto_2025.csv`, 2008–2025). Audited via `src/etl/inspect_raw_data.py` (100% FK pass, 0 extras mismatches).
2. **Silver (`data/silver/`):** Local-mode PySpark (`src/etl/spark_clean.py`) deduplicates 3 exact raw rows, standardizes 19 teams -> 15 franchises and 59 venues -> 36 stadiums, derives `over_number`, `match_phase` (Powerplay/Middle/Death/Super Over), `is_legal_ball`, `is_batter_ball`, `bowler_runs_conceded`, and `is_bowler_wicket`, reconciles dynamically against Bronze, and writes Parquet.
3. **Gold (`data/gold/`):** Local-mode PySpark (`src/etl/spark_marts.py`) builds 10 pre-aggregated analytics marts reconciled against Silver. `src/etl/build_sqlite.py` atomically loads all 10 marts plus indexed `matches` and lean `deliveries` (13 B-tree indexes) into `ipl_serving.db`, compressed to `ipl_serving.db.gz` (~13.1 MB) for Streamlit Community Cloud.

## 2. Offline ML & Zero-Leakage Design
- Features (`src/ml/features.py`) are built chronologically from Silver Parquet sorted by `(match_date, match_id)` using strictly prior history.
- Chronological split: **Train `2008–2022`** | **Validation `2023`** | **Test `2024–2025`**.
- Serialized artifacts (`models/*.joblib`, `0.541 MB` total) include `latest_feature_state.joblib` so `src/ml/predict.py` runs with zero Silver Parquet dependency and zero train-serve skew.

## 3. Shared Serving Layer & Ask IPL
- Both the 5-page Streamlit dashboard (`app/`) and Ask IPL (`src/ask_ipl/`) call the exact same read-only, parameterized functions in `src/analytics/queries.py` and `src/ml/predict.py`.
- Zero arbitrary SQL execution, zero paid LLM APIs, and explicit `HISTORICAL DATA` vs `ML PREDICTION` vs `STATISTICAL BASELINE` badges.

## 4. Orchestration
- `scripts/run_pipeline.py` runs all 5 Medallion & ML stages sequentially with stage timings and fail-fast exit codes.
- `airflow/dags/ipl_pipeline_dag.py` provides a thin Airflow DAG orchestrating the exact same scripts via `BashOperator`.

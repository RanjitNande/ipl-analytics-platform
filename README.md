# IPL Analytics & Match Intelligence Platform (2008-2025)

An end-to-end **Big Data Engineering, Machine Learning, and Natural Language Analytics** platform built on 18 seasons of historical IPL ball-by-ball cricket data (`2008-2025`, `1,169` matches, `278,202` cleaned deliveries).

## Key Capabilities
- **Medallion Data Pipeline (PySpark + Parquet + Indexed SQLite):** Immutable Bronze CSVs -> Silver cleaned Parquet (dynamic reconciliation) -> 10 Gold analytics marts -> compact indexed SQLite (`13.12 MB` `.db.gz` deployed).
- **7 IPL Analytics Modules:** Team Performance & Phase Dominance, Player Leaderboards & 6-Axis Radar, Venue Intelligence, Toss Impact, Paginated Ball-by-Ball Explorer, Head-to-Head, and Season Champions & Trends.
- **Ask IPL (English & Hinglish Natural Language Analyst):** Rule-based, zero-cost query engine supporting 20+ cricket intents (`2011 ka winner`, `Bumrah vs Kohli`, `most IPL titles`, `Virat Kohli CSK ke against kitne runs bana sakta hai?`, `MI vs CSK winner prediction`) using strictly predefined parameterized SQLite queries and offline ML models.
- **Leakage-Free Machine Learning Lab:** Chronological split (`Train 2008-2022 | Val 2023 | Test 2024-2025`) across Match Winner (Pre-Toss & Post-Toss, symmetric inference), 4-Stage First Innings Score (`Over 0 / 6 / 10 / 15`), and Batter vs Opponent Team Runs, plus transparent Empirical-Bayes baselines for Bowler matchups.
- **Midnight Bento Dashboard:** Dark navy/slate sports-tech UI (`Streamlit` + `Plotly`) with sub-second cached queries, searchable pickers across 768 players, and optimized WebP visuals.

## Quick Start (Local)
1. Create and activate Python 3.11 environment:
   `conda create -n iplytics python=3.11 -y && conda activate iplytics`
2. Install local dev dependencies:
   `pip install -r requirements-dev.txt`
3. (Optional) Re-run full Bronze -> Silver -> Gold -> SQLite -> ML pipeline:
   `python3 scripts/run_pipeline.py`
4. Launch the dashboard:
   `streamlit run app/streamlit_app.py`

## Cloud Deployment (Streamlit Community Cloud)
1. Push repository (including `data/gold/ipl_serving.db.gz`, `models/`, and `assets/`) to GitHub.
2. Connect the repository on https://share.streamlit.io with Main file path: `app/streamlit_app.py`.
3. `src/analytics/queries.py` atomically extracts `ipl_serving.db.gz` on cold start using lightweight `requirements.txt` (no PySpark or Airflow on the web host).

## Documentation
- `docs/DATA_AUDIT.md` — Verified Bronze schema, cleaning rules, 36-venue mapping & reconciliation
- `docs/ARCHITECTURE.md` — Medallion pipeline, serving layer & orchestration design
- `docs/ML_REPORT.md` — Chronological splits, baselines, honest Val/Test metrics & concept drift
- `docs/PERFORMANCE_REPORT.md` — Measured SQLite/Ask IPL/ML latencies & peak RAM

## Data Attribution & License
Historical IPL match and ball-by-ball data is derived from Cricsheet.org (https://cricsheet.org/) via `SahilGogna/IPL-Hackathon`, covered under the **Open Data Commons Attribution License (ODC-BY 1.0)** (https://cricsheet.org/licensing/).

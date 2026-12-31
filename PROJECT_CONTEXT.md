# CricIntel project brief

Ranjit Nande owns this individual CDAC portfolio project, **Real-Time Global Cricket Data Engineering & Business Intelligence Platform**. The additional budget is ₹0.

Use [progress](docs/progress.md) for measured results and the [15-phase roadmap](docs/progress.md#development-roadmap). Follow [AGENTS.md](AGENTS.md) for approvals, security and documentation. Keep the original VM and backups untouched.

Work on `main` in [the existing repository](https://github.com/RanjitNande/ipl-analytics-platform).

## The decision we want to improve

Scouts need to compare players who faced similar opportunities. Recruiters need eligible replacements and affordable squads under the rules for a particular season. The first planned SQL report will show runs by batter, team and season.

Each result must trace back to individual deliveries.

## Evidence and coverage

- Seek authorised history worldwide from the earliest documented play. Cover men’s and women’s international, associate, domestic and franchise cricket. Include qualifiers, appropriate youth events, renamed and defunct leagues, Tests, ODIs, T20s, The Hundred, T10 and other documented formats. [Coverage](docs/sources.md#historical-coverage) depends on accepted records.
- Start from the Women’s Premier League (WPL) pilot and its Register snapshot. Prefer Cricsheet JSON and the Register. Check other catalogues for gaps. Use one process for multiple providers and revisions. Reconcile sources before enrichment. Keep the historical Wikidata pilot within 16 MiB of the 55 GiB project budget.
- Preserve [four evidence levels](docs/data.md#historical-evidence). Keep official, non-official and unknown classifications separate. Record the source of every field. Retain unknown keys, order, arrays, reviews and replacements. Keep unknown values distinct from zero. Never infer tracking data from scores.
- Check [rights](docs/sources.md) before collecting, storing, transforming, exporting or publishing. Preserve owner, notices, credit, licence, retrieval time, version and checksum. Public access and external IDs confer no reuse rights. Omit unnecessary personal details.
- Review each proposed source for biographies, nationality, styles, team history, venue location, capacity and history, squads, rankings, auctions, contracts, weather, geography, advanced tracking and team or league visuals. Obtain approval before collection.

## Worldwide photographs

Keep approved photos in `data/bronze/images/` and player thumbnails in `data/previews/players/`. Reserve `data/previews/stadiums/` for future venue thumbnails. Never store image files in Silver or Gold.

Seek verified images for all identifiable players and grounds, including retired players and historical venues. Require a stable subject ID, visual review, permission for each file and visible credit. Use neutral placeholders when uncertain.

Never substitute someone else’s photo. Exclude photos from ranking and selection.

- **Players** need an individual professional portrait in a cricket jersey. Require a clear face and upper body, at least 600 × 800 pixels and a 3:4 view without stretching. Prefer clean media-day backgrounds. Reject groups, blur, casual clothing and match action. Follow the [12 approved examples](docs/progress.md#evidence-phase3d_acceptance). Never restore removed photos.
- **Venues** can have several distinct high-quality views. Look for interiors, exteriors, playing surfaces, aerial shots, panoramas and night views. Check renamed and rebuilt grounds.
- Keep originals unchanged. Use `player_name_id.ext` for player photos. Follow the [image paths](docs/architecture.md#photograph-enrichment) and [coverage rules](docs/architecture.md#photograph-coverage). Report gaps without promising full coverage.

## Architecture and tools by purpose

Develop on native dual-boot Ubuntu 26.04.1 LTS. Only the tools listed as tested in [the environment guide](docs/setup.md) have verified compatibility. The following design covers future phases too.

| Area | Tools and responsibilities |
| --- | --- |
| Development | Miniconda, Python, Bash, SQL, Git, GitHub, VS Code and Codex. Use pytest, Python logs, Markdown and Draw.io. Use Jupyter for justified exploration. |
| Collection | Python, JSON, CSV and ZIP. Use Requests and Pydantic where approved. Restrict BeautifulSoup to permitted pages. |
| Batch | Run local PySpark with compatible OpenJDK. Use Delta Lake on Parquet and MySQL Community. Use Connector/Python, SQLAlchemy when useful and Connector/J only for justified Spark JDBC. |
| Replay and streaming | Python producer, one Kafka KRaft broker, Spark Structured Streaming, Delta, MySQL, Grafana OSS and Dash. Schedule bounded jobs with Airflow and a separate compatible metadata store. |
| Analysis | pandas, NumPy, SciPy, scikit-learn, Joblib, OR-Tools CP-SAT, Matplotlib, Seaborn and Plotly. |
| Delivery | FastAPI, Uvicorn and Bruno for API checks. Plotly Dash with Bootstrap and CSS for scouting, Apache Superset for historical reports and Grafana OSS for monitoring. |
| Deployment | Docker Engine and Compose profiles, NGINX as the proposed local entry point. Run GitHub Actions checks separately. Keep batch jobs independent. |

Prepare permitted data, photos, models, dependencies and web assets locally. Demonstrate historical analysis and labelled replay offline on Ubuntu. Live feeds and external updates may require internet access.

Use the [same event fields](docs/architecture.md#streaming) for replay and authorised updates. Preserve order, timestamps, freshness, targets, corrections and gaps. Test restarts and late events.

Never invent deliveries from snapshots or claim live service without rights and latency measurements.

The [local website](docs/architecture.md#unified-local-website) must work without Windows, file transfers or hosted services. Power BI Desktop is an optional separate exercise. Keep settings portable.

Do not provision cloud accounts, servers, domains or public access. Cloud deployment requires an explicit request and separate approval.

## Decision support

Use the [analytical plan](docs/architecture.md#analytical-plan) for the six model choices, comparisons and evaluation rules. Keep predictions separate from observed and calculated statistics. Test against simple baselines in time order.

Record model versions, missing data, evaluation dates, bias and explanations.

Rank emerging players separately. Use CP-SAT to find squads that satisfy dated rules and maximise expected contribution. Check integer costs, budget, role balance, size, overseas limits, retained players, eligibility and availability independently.

Show alternatives and remaining funds. Withhold unsupported prices, savings and predictions.

## Naming conventions

Use short lowercase folders and `snake_case` for modules, functions, variables, configuration and Markdown. Use `PascalCase` for classes, `UPPER_CASE` for constants and `test_<module>.py` for tests.

Keep established filenames, provider IDs, library conventions and generated names.

Name tables for one row, such as `dim_player` or `fact_delivery`. Prefer names like `player_id`, `match_date` and `validate_match`. Use `total_matches` for a count and `MatchDownloader` for a class. Pair dashboard IDs like `player_comparison` with plain labels like “Player comparison”.

Follow [Bronze, Silver and Gold](docs/architecture.md#medallion-storage). Keep immutable evidence in `data/downloads/` and the verified catalogue in `data/bronze/manifests/`. Resolve old paths through [the path map](src/common/storage.py).

WPL and Register files are the only separate presentation copies. Keep one verified extraction per distinct new match version and every source observation. Show teams, first playing date and provider match ID in filenames.

Use stable IDs and revisions for identity. SQLite tracks acquisition. The [Bronze manifest](docs/data.md#bronze-processing) lists verified inputs for later processing. Approve the input snapshot and validation rules separately from the generated release. Keep immutable profile metadata by checksum. Protect batches shared by earlier releases. Resume from verified checkpoints and check the bytes each consumer uses. Keep failures by reference and preserve every analytical restriction. MySQL is the planned warehouse.

## No project downgrade

Simplify organisation only. Keep every capability, technology choice and roadmap requirement. Preserve complete data and field coverage, source history, accuracy, licences and analytical holds. Maintain security, performance, scalability, reliability, validation, incremental processing, recovery and replay. Retain every test, assertion and failure scenario. Follow the [comparison and commit rules](AGENTS.md#simplicity-and-capability).

## Delivery map

The code lives in `src/common/`, `src/data_collection/`, `src/bronze/` and `src/cli.py`. Keep root guides, `.gitignore`, `environment.yml`, `conda-linux-64.lock`, `conda-linux-64.sha256` and `pytest.ini`. Add folders and configuration only when needed.

| Location | Purpose |
| --- | --- |
| `scripts/`, `tests/`, `docs/` | Commands, tests, guides and links to dated evidence |
| `configs/`, `src/`, `sql/`, `airflow/dags/` | Safe settings, processing, warehouse SQL and scheduling |
| Planned under `src/` | `streaming/`, `cleaning/`, `validation/`, `analytics/`, `ml/`, `optimization/`, `utils/` |
| Planned services | `api/`, `dashboard/`, `grafana/`, `superset/`, `nginx/`, `notebooks/`, `.github/workflows/`, `docker-compose.yml`, `.env.example` |
| Private storage | `data/{downloads,bronze,previews,silver,gold,quarantine,reports}/`, `models/`, `logs/`, `artifacts/`, exports, checkpoints, scratch, environments, credentials and databases |

## Operating boundaries and risks

Check [current resources](docs/setup.md#native-resource-plan) on the 18-thread, 14.55 GiB laptop. Keep 2 GiB RAM and 20 GiB disk free. Use disk-backed Spark scratch. Run heavy jobs separately.

Verify TLS, restrict permissions, redact logs and use parameterised SQL. Require reproducible builds, explicit schemas, valid key relationships, bounded retries, reconciliation and recovery tests. Keep invalid records with reasons and source history.

Keep synthetic fixtures out of analysis. Treat missing rights, identity links, tracking, prices and eligibility as limits on use.

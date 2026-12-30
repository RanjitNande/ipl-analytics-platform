# CricIntel — Real-Time Global Cricket Data Engineering & Business Intelligence Platform

**Owner** Ranjit Nande · Individual CDAC Big Data Analytics portfolio · **Additional budget** ₹0

This is the durable project brief. Read [AGENTS.md](AGENTS.md) for working rules, the [README](README.md) for entry points, [progress](docs/project_progress.md) for the current phase and evidence, and [decisions](docs/decision_log.md) for rationale. A requirement here is a goal. Only measured results in progress and its linked reports establish implementation.

## The decision we want to improve

Cricket organisations have scattered scorecards, inconsistent player identities and incomplete price histories. A scout needs to compare candidates who faced similar opportunities. A recruiter needs to know which replacements are eligible, available and affordable, what trade-offs they make, and which matches support that judgment.

The flagship deliverable is a scouting and squad selection system backed by global cricket history. Consolidate permitted evidence, standardise people, teams, competitions and venues, calculate comparable metrics, surface overlooked players and alternatives, and test feasible squads under dated rules. The first small result is a reconciled team-season batting report with a path back to each scoring delivery. See [requirements and acceptance criteria](docs/business_requirements.md).

## Evidence and coverage

The target is the maximum authorised worldwide history from the earliest evidenced play to the present. Cricsheet is one provider. Preserve [four evidence levels](docs/data_dictionary.md#historical-evidence), provider identities and field provenance. Keep official, non-official and unknown status separate. Complete [multi-source acquisition and reconciliation](docs/phase3_readiness.md#historical-sequence) before player and stadium enrichment. Keep the [Wikidata pilot](docs/phase3c5a_acceptance.md) within 16 MiB allocated inside the 55 GiB project budget. Defer documentation consolidation until Phase 15.

- Seek every authorised season across men's and women's international, associate, domestic and franchise competitions. Include Tests, ODIs, T20s, The Hundred, shorter formats such as T10 and other formats where documented. Include qualifiers, youth cricket where appropriate, renamed competitions and defunct leagues. Discover additions from catalogues. The [coverage matrix](docs/global_coverage.md) separates desired scope from catalogue evidence. Recompute actual coverage from accepted records.
- Start with a Women's Premier League (WPL) pilot and a contemporaneous register snapshot. Expand only after validation and separate approval. One acquisition design must handle multiple providers, competitions and revisions. Preserve the deepest permitted microdata, including unknown keys, arrays, ordering, reviews and replacements. The [field matrix](docs/microdata_availability.md) distinguishes observations, calculations, enrichment, gaps and restrictions.
- Prefer Cricsheet JSON and the Register. Consult the [source review](docs/data_sources.md) before acquiring, retaining, transforming, exporting or publishing anything. Preserve owner, notices, licence, attribution, retrieval time, version and checksum. A public page or external ID grants no automatic reuse rights. Omit unnecessary personal details. Keep unknowns distinct from zeros. Never infer tracking signals from scores.
- Support a common event contract for authorised live updates and separate historical replay. Include scorecards, match and innings state, deliveries, wickets, targets, corrections and results when supplied. Label mode, source, observation time, freshness and gaps through every layer. Only claim live service with measured latency and explicit rights. Never turn snapshots into invented deliveries.

Future authorised enrichment includes player biographies, nationality, playing styles and team history, ground locations, coordinates, capacity and history, teams, squads, rankings, auctions, contracts, weather, geography and advanced tracking where available. Include authorised team and league visuals. Verify each source and get implementation approval before acquisition.

## Worldwide photographs

Keep approved photos in `data/bronze/images/` and player thumbnails in `data/previews/players/`. Reserve `data/previews/stadiums/` for future venue thumbnails. Never store image files in Silver or Gold.

Use only visually checked professional individual player portraits in cricket jerseys, with a clear face and upper body. Require at least 600 × 800 pixels. Prefer authorised media-day photos and clean backgrounds. Frame at 3:4 without stretching. Reject casual clothing, groups, blur and match action. Keep the source file unchanged and use `player_name_id.ext`. Ranjit approved the [twelve examples](docs/phase3d_acceptance.md) as the visual standard. Review every additional file individually. Keep deleted files excluded.

Seek maximum verified photographic coverage at ₹0 for every player and cricket venue represented in the acquired data. Include international, domestic, franchise and associate cricket worldwide, women and men, active, retired and historical players, and current, renamed and historical grounds. Support multiple authorised photos per subject, including exterior, interior, playing surface and aerial venue views. Track gaps without promising complete coverage.

Require stable identity evidence and per-file reuse permission. Show required credits with each use. Use a neutral placeholder when evidence is missing or ambiguous. Never substitute another person's or ground's image. Photographs must have no influence on rankings or selection. Follow the [image design](docs/architecture.md#photograph-enrichment) and [coverage rules](docs/business_requirements.md#photograph-coverage).

## Architecture and tools by purpose

The stack below identifies design choices for their respective phases. Check compatibility, licensing and resources before installation. The [compatibility matrix](docs/environment_setup.md#technology-compatibility) records the evidence boundary.

| Purpose | Design |
| --- | --- |
| Development | Native dual-boot Ubuntu, Miniconda, Python, Bash, SQL, Git, GitHub, VS Code and Codex. Use Jupyter for justified exploration, pytest and Python logging for evidence, Markdown and Draw.io for documentation. |
| Batch | Python Requests, Pydantic and standard JSON, CSV and ZIP handling → immutable Bronze → local PySpark with compatible OpenJDK → validated Silver Delta Lake on Parquet → compact Gold marts → MySQL Community. Use BeautifulSoup only for permitted page parsing. |
| Storage and processing | Keep original fields and provenance in Bronze, typed versioned facts and quarantine references in Silver, reconciled aggregates and as-of features in Gold. Serve selected dimensions and facts with Connector/Python, SQLAlchemy when useful, Connector/J only for justified Spark JDBC. See [grain and quality](docs/data_dictionary.md). |
| Streaming and scheduling | Python producer → one Kafka KRaft broker → Spark Structured Streaming → Delta → MySQL → Grafana OSS and Dash. Validate order, late events, corrections, checkpoints and idempotent restarts. Airflow coordinates bounded jobs with its own compatible metadata store. |
| Analytics and delivery | pandas, NumPy, SciPy, scikit-learn, Joblib, OR-Tools CP-SAT, Matplotlib, Seaborn and Plotly. FastAPI with Uvicorn and Bruno for API checks. Plotly Dash with Bootstrap and CSS for the main site and scouting, Apache Superset for SQL analytics and interactive MySQL reports, Grafana OSS for real-time scores and engineering monitoring. |
| Deployment | Native Ubuntu, Docker Engine and Docker Compose profiles. NGINX is the proposed single local entry point. GitHub Actions runs CI and automated tests separately from the demonstration. Keep batch jobs independently runnable. |

Completion requires a reproducible end-to-end interview demonstration entirely on native Ubuntu. After staging permitted data, images, models, dependencies and web assets locally, historical analytics and labelled historical replay must work offline. Genuine live feeds and external updates may need internet access. The [unified website](docs/architecture.md#unified-local-website) must work without Windows, file transfers, hosted services or paid infrastructure.

Keep deployment settings portable. Cloud deployment is an optional future enhancement requiring an explicit request and separate approval. Do not provision accounts, public domains, servers or internet exposure. Power BI Desktop is an optional independent portfolio exercise outside CricIntel.

## Decision support

1. Use separate random forest regressions for next-appearance batting runs and bowling wickets.
2. Use gradient boosting for auction price only with sufficient licensed transactions. Otherwise show performance comparisons and disclose the gap.
3. Use logistic regression for in-play win probability at recorded delivery states.
4. Use random forest regression for final innings totals at defined cutoffs.
5. Use K-means on scaled, role-appropriate features to identify comparable groups.
6. Use cosine similarity for replacements among eligible peers. Explain distances and validate useful alternatives.

Rank emerging talent separately using transparent statistics, sample size, improvement and context. Use CP-SAT to maximise a documented contribution objective with integer costs, budget, size, role bounds, balance, overseas limits, retained players, availability and competition-specific eligibility. Verify costs, dates, constraints and feasibility independently. Never assume one league's rules elsewhere. Report alternatives, remaining budget, bias and limitations. No invented prices, accuracy or savings.

Use dated evidence, chronological validation, reproducible baselines and only information available at decision time. Record model versions, missing-data policy, evaluation windows and explanations. Keep predictions separate from observed and calculated statistics.

## Naming conventions

Use short lowercase folder names and descriptive `snake_case` modules, functions, variables, configuration filenames and documentation. Use `PascalCase` classes, `UPPER_CASE` constants and `test_<module>.py`. Prefer `validate_match`, `total_matches` and `MatchDownloader` over unexplained abbreviations. Name SQL tables for what one row represents, as in `dim_player` and `fact_delivery`. Use clear columns like `player_id` and `match_date`. Give dashboard components descriptive IDs such as `player_comparison` and plain visible titles such as “Player comparison”. Keep established tooling, library conventions, provider IDs, abbreviations and system-generated names intact.

Keep **Bronze → Silver → Gold → MySQL → analytics and dashboards**. Use the exact [layer names and logical layout](docs/architecture.md#medallion-storage). Use `src/data_collection/` for local collection and verification. Keep immutable evidence in `data/downloads/` and a verified catalogue in `data/bronze/manifests/`. Resolve pre-move evidence keys through the [path rules](src/data_collection/paths.py). Expose [real read-only files](README.md#browse-bronze-offline) for direct browsing. Separate presentation copies are a WPL and Register exception. Keep one verified extraction per distinct new match version, retain every source observation and use the [revision policy](docs/data_dictionary.md#history-inventory). Reconcile calendar archives in the [local acquisition index](docs/data_dictionary.md#calendar-year-index). SQLite is limited to acquisition bookkeeping. MySQL remains the planned warehouse. Use the first playing date and provider match ID for display, stable IDs and revisions for identity, and the [image naming rules](docs/architecture.md#photograph-enrichment) for future assets.

## Delivery map

Follow the [15-phase roadmap and exit evidence](docs/project_progress.md#development-roadmap). The sequence is requirements (1), environment (2), acquisition (3), Bronze (4), Silver (5), Gold and MySQL (6), streaming (7), Airflow (8), analytics (9), models (10), optimisation (11), API (12), unified dashboards (13), local Linux integration and deployment (14), handover and interviews (15).

| Location | Responsibility, created only when needed |
| --- | --- |
| Root, `scripts/`, `tests/`, `docs/` | Working rules, brief, setup pins, Linux lock, commands, tests and evidence. Add scoped requirements, example configuration and Compose files only with their consumers. |
| `configs/`, `src/`, `sql/`, `airflow/dags/` | Safe configuration, ingestion, streaming, ETL, data quality, analytics, ML, optimisation, utilities, warehouse SQL and workflows. |
| `api/`, `dashboard/`, `grafana/`, `superset/`, `nginx/`, `notebooks/`, `.github/workflows/` | Service code, safe reporting definitions, reviewed notebooks and CI. |
| Ignored local storage | `data/{downloads,bronze,previews,silver,gold,quarantine,reports}/`, `models/`, `logs/`, `artifacts/`, exports, checkpoints, scratch, environments, credentials and databases. Never commit raw data or generated private outputs. |

Only `src/data_collection/` is implemented under `src/`. Add `streaming/`, `cleaning/`, `validation/`, `analytics/`, `ml/`, `optimization/` and `utils/` as needed. Retain the root guides, `.gitignore`, `environment.yml`, `conda-linux-64.lock`, `conda-linux-64.sha256` and `pytest.ini`. Defer `docker-compose.yml`, `.env.example`, CI, service and other unused folders until their approved phase.

## Operating boundaries and risks

- Work on existing `main` tracking `origin/main` in `RanjitNande/ipl-analytics-platform`. Protect the original VM. Leave unrelated history, backup branches, storage and models untouched. Commit reviewed changes locally. Phase changes, pilot expansion, system changes and publication have separate approvals.
- On the 18-thread, roughly 14.55 GiB laptop, size work from free memory and disk each time. Reserve at least 2 GiB memory for other activity and 20 GiB disk. Start with a proposed 55 GiB additional storage cap. Use disk-backed Spark scratch. Serialise heavy jobs. Follow the [resource plan](docs/environment_setup.md#native-resource-plan).
- Require reproducible builds, explicit schemas, referential integrity, versioned keys, bounded retries, reconciliation, quarantine with reasons and lineage, unit and integration tests and recovery drills. Protect secrets, restrict local permissions, verify TLS, use least privilege and parameterised SQL, and redact logs. Keep labelled synthetic fixtures isolated from analytics.
- Expect gaps in coverage, identity mappings, feed rights, tracking, prices, auction rules and eligibility. Withhold unsupported outputs. Future enhancements include new authorised feeds, historical revisions, tracking extensions, additional competitions and measured scaling. Consult the progress record for actual blockers.

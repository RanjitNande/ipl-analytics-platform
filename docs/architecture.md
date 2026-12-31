# System architecture

CricIntel runs on one native Ubuntu laptop. It uses one heavy job at a time and disk space for temporary work. The [resource plan](environment_setup.md#native-resource-plan) uses available memory before each run.

A failure can interrupt service. There is no standby host.

| Stage | Status | Purpose |
| --- | --- | --- |
| Downloads and Bronze | Working locally | Keep original evidence and readable files. [Collection and recovery](acquisition.md) explains the checks. |
| Historical reconciliation | Working with restrictions | Compare versions and sources. Count a match only once. |
| Player and stadium galleries | Working with partial coverage | Show verified local files and credits. |
| Silver | Planned | Validate records and standardise IDs in local Delta tables. |
| Gold and MySQL | Planned | Build reconciled summaries and serve reports. |
| Streaming, models and website | Planned | Replay historical events, compare players and test squad choices. |

See the [first planned workflow](#first-end-to-end-path), [website](#unified-local-website) and [phase order](project_progress.md#development-roadmap).

## Design boundaries

Discover competitions from authorised provider catalogues. Use one retrieval process that takes the provider, source identifier, format and snapshot. Map dated aliases to stable IDs so renamed or discontinued competitions retain their history.

Store the original bytes, including unknown fields. New schemas require explicit review. Silver can link back to source records without flattening every nested field. Send only selected summaries and model inputs to MySQL.

## Medallion storage

The medallion layout separates original records (Bronze), checked records (Silver) and summaries (Gold). Each layer keeps a link to its inputs.

**Implemented locally.** The acquisition store holds the original evidence. Bronze contains the two pilot catalogues, the [global index](manifests.md#calendar-year-index), physical match versions and four Register files.

The [path map](commands.md#move-an-older-checkout) preserves the former locations of immutable objects, snapshot links, extracted members, notices and retrieval manifests.

```text
data/
  downloads/
    objects/<sha256>
    extracted/wpl_<archive_key>/
    manifests/<acquisition_id>.json
    pilot/wpl_<snapshot_key>/inventory.json
    wikidata/{objects,manifests}/
  bronze/
    manifests/wpl_<snapshot_key>.json
    manifests/history_v2_<key>.json
    manifests/global.sqlite
    manifests/processing/ready_<key>.json
    manifests/processing/matches/batch_<key>.jsonl
    manifests/processing/profiles/{players,portraits,stadiums}_<key>.json
    profiles/players.json
    manifests/players/portraits_current.json
    manifests/stadiums/stadiums.json
    wikidata/<subject>_<qid>.json
    matches/international/<format>/<gender>/<year>/
    matches/domestic/<format>/<event>/<gender>/<year>/
    matches/leagues/<competition>/<gender>/<year>/
    matches/versions/<revision_and_hash>/<relative_match_path>  (when needed)
    matches/leagues/wpl/{2023,2024,2025,2026}/  (22 JSON files each)
    players/{players.csv,player_names.csv}
    stadiums/{stadiums.csv,stadium_names.csv}
  reports/{quality,coverage,competitions}.json
  reports/wikidata/coverage.json
  reports/historical_manifest_<key>.json
  quarantine/bronze/issue_<key>.json  (on failure)
  path_map.json
```

Store original images under `data/bronze/images/{players,stadiums}/`, portrait thumbnails in `data/previews/players/` and private galleries in `data/reports/{players,stadiums}/`. Reserve `data/previews/stadiums/` for future thumbnails. Silver and Gold contain no image files. See [photo checks](acquisition.md#photograph-enrichment).

[Bronze publication](../src/data_collection/bronze_io.py) writes a private staging file, flushes its bytes to disk and creates the final name without replacing an existing file. It syncs each parent directory even on retry, then syncs the output folder after linking and cleanup. [Release recovery](commands.md#process-bronze-offline) preserves earlier batch references and shares unchanged profile snapshots. The ready manifest appears last. Only a successful [verification and read](commands.md#read-a-verified-release) authorises use.

See [file verification and recovery](acquisition.md#recover-bronze-files) for the WPL copies and later archive members.

**Approved logical layout.** Create a destination only when needed. Bronze preserves original evidence. Silver will use local PySpark and Delta Lake on Parquet for validated, cleaned and standardised records.

Gold will hold business-ready datasets for MySQL, analytics and dashboards.

```text
data/
  bronze/
    matches/{leagues,international,domestic}/
    players/ teams/ stadiums/ auctions/ rankings/ weather/ live/
    images/ archives/ manifests/
  previews/
    players/ stadiums/
  silver/
    matches/ innings/ overs/ deliveries/ players/ teams/ stadiums/
    competitions/ seasons/ auctions/ weather/
  gold/
    batting/ bowling/ fielding/ player_stats/ team_stats/ stadium_stats/
    league_stats/ player_matchups/ scouting/ predictions/
    auction_analysis/ squad_optimization/
  quarantine/
  reports/
```

Future league keys can include `ipl`, `bbl` and `psl`. Use reviewed distinct competition keys with `men/` and `women/` folders for shared names. Plan international groupings by format such as `test`, `odi` and `t20i`, with category and year disambiguation.

Keep archive views as references to the internal objects. Before expansion, reconcile overlaps by provider, match ID, revision and digest, retain all source references and verify once per bounded batch.

The [batch plan](archive/phase3c2_plan.md) records the pre-acquisition estimates. See [year checkpoints](acquisition.md#year-checkpoints) for the implemented replay and recovery boundaries.

## First end-to-end path

The first planned end-to-end report follows this path. The working acquisition tools currently stop before Spark.

```mermaid
flowchart LR
    A[Cricsheet ZIP and CSV] --> B[Python acquisition]
    B --> C[Bronze originals and manifest]
    C --> D[Local PySpark validation]
    D -->|Rejected| Q[Quarantine and reason]
    D -->|Accepted| E[Silver Delta tables]
    E --> F[Spark SQL]
    F --> G[Gold performance marts]
    G --> H[MySQL Community]
    H --> I[Reconciled SQL report]
```

| Step | Action | Before continuing |
| --- | --- | --- |
| Preserve | [Process Bronze offline](commands.md#process-bronze-offline). Check matches, Register files, profiles and image evidence in place. | Verify the [processing manifest](manifests.md#bronze-processing) and use its full checksum as the run ID. |
| Validate | Local PySpark reads small batches. Check the JSON version, resolve IDs with the matching Register and keep delivery order. | Keep invalid material or a source pointer and reason in `data/quarantine/`. Withhold a match if scoring data is invalid. |
| Store | Write typed rows to local Delta tables in `data/silver/`. Use one writer per table. Delta records changes to Parquet files so readers can select a committed version. | Store the input revision and run ID. Check the [keys and rules](data_dictionary.md). |
| Summarise | Spark SQL groups by player, team, competition, format, season and gender. Write only required summaries to `data/gold/`. Compact CSVs with a schema and manifest per pilot run let Spark exit before loading. | Reconcile keys, counts and sums with Silver. Copy deliveries into MySQL only if a measured query requires it. |
| Serve | Create tables separately. Validate ready Gold files and load small batches into MySQL staging with parameterised Connector/Python operations. Reserve Spark JDBC for measured future needs. | Check foreign keys and totals. Publish changes and the load record in one InnoDB transaction. Verify the first SQL report before adding other consumers. |

### What happens on a retry?

| Condition | Response |
| --- | --- |
| Network failure or incomplete archive | Discard the incomplete download from processing, record the error and back off. Honor provider rate and retry instructions. Never publish a partial run. |
| Previously seen content | Record the observation, skip identical work and keep the same effective business keys. An unchanged archive must leave the report unchanged. |
| Changed match file | Compare per-member digest and provider revision. Hold conflicting or regressing revisions for review. For an accepted update, replace the entire match including removed balls. Recompute both old and new affected summary groups. |
| Failure between tables | Delta commits are per table. A run manifest records the set of compatible versions only after all checks pass. Serve the last successful release while retrying the incomplete stage. |
| Failure during publication | Roll back the MySQL transaction. Use a unique load identifier to distinguish a committed run from a retry after a lost acknowledgment. Remove obsolete keys in the affected slice. |
| Failed quality rule | Record run, source member, field or event key, rule, observed issue and disposition. Correct upstream or version the parser, then reprocess from Bronze. Never edit the original in place. |

A later check of the full snapshot must distinguish withdrawals from partial downloads. Missing from a recent-update archive alone does not mean deleted. Recheck source permission before reusing withdrawn material.

## Extensions after the historical milestone

### Streaming

Use one Python adapter per authorised feed and a separate replay adapter behind the same event contract. Keep delivery, scorecard, match status, innings update, wicket, target and result events distinct.

Store source time when known, processing time and the source sequence. Replay iterates genuine ordered historical records at a configured pace. An API snapshot is a score update, never evidence of unseen individual balls.

Carry `historical_replay`, `near_live` or `live` through every table, response and dashboard, with separate namespaces for replay runs. Reserve `live` for a verified feed with measured freshness.

```mermaid
flowchart LR
    R[Historical replay] --> P[Python producer]
    A[Permitted provider] --> P
    P --> K[Single KRaft broker]
    K --> S[Spark Structured Streaming]
    S -->|Invalid| D[Dead letter]
    S -->|Validated| L[Delta events and current state]
    L --> W[MySQL publication]
    W --> G[Grafana and Dash]
```

- Start with `cricket.live.deliveries` for authorised delivery events and an isolated `cricket.replay.deliveries` topic for replay. Add `cricket.live.matches`, `cricket.live.scorecards`, `cricket.live.corrections` and `cricket.dead_letter` as the corresponding payloads exist. Key messages by match. Ordering is partition-local.
- Validate schema and mode before processing. Use stable event IDs plus versions, bounded producer retries, one checkpoint per stream and idempotent writes. A correction references the affected event and supersedes its previous state. Recompute dependent totals. Handle delayed versions explicitly. Isolate invalid events with reason and safe source reference.
- Measure event time, arrival time, publication time, counts, duplicate rate and lag. Leave an unavailable event timestamp null. Checkpoints record progress. They cannot alone guarantee a single external MySQL write after a crash. One combined broker and controller is a development compromise with no replica failover.

### Automation, intelligence and presentation

| Layer | Responsibility and boundary |
| --- | --- |
| Airflow | Schedule validated jobs, enforce dependencies and serialize heavy work. Keep orchestration metadata separate from cricket facts. Use bounded retries and catch-up limits. Keep the daily batch independent of streaming availability. |
| ML and optimization | Build features as of a cutoff from versioned Silver, Gold or MySQL data. Record training partitions, baselines and evaluation. Load only trusted local Joblib artifacts. Combine predictions with licensed prices and validated rules in CP-SAT. |
| FastAPI and Plotly Dash | Provide filtered read queries, predictions, explanations and squad decisions. Use bounded pagination and read-only warehouse access for reports. Dash is the main interactive application. |
| Grafana OSS | Read actual score state and operational measurements, including run rate, wickets, throughput, failures, freshness, latency and quality counts. Mark stale and replay data clearly. |
| Apache Superset | Query read-only MySQL reporting views for historical BI, interactive charts and SQL exploration across competitions, seasons, teams, players and venues. Restrict SQL access to authorised analysts. |

Keep credentials out of logs and Git. Use Docker Compose profiles for reproducible local deployment. Run automated checks through GitHub Actions and retain local test commands.

Use Dash for player comparisons, team composition, scouting, replacement and squad scenarios. Show eligible auction prices, assumptions and solver status.

Use Grafana for pipeline health, exceptions, lag, resources and clearly labelled score or replay progress with target, rates, wickets and recent events. Display probabilities only after validation.

Link to Superset for historical trends instead of recreating its dashboards. Share metric definitions, release IDs, as-of times and attribution across views.

## Unified local website

These routes are proposals for Phases 13–14. Plotly Dash owns navigation. NGINX is the reverse proxy candidate. Verify every prefix with the selected versions before adopting it.

| Proposed path | Owner and purpose |
| --- | --- |
| `/` | Dash home, release status and links to available tools |
| `/players` | Dash player profiles, photographs and scouting |
| `/stadiums` | Dash venue profiles, photographs and ground intelligence |
| `/leagues` | Dash global competition overview with links to deeper BI |
| `/live` | Dash match view with source, freshness and explicit live or historical replay mode |
| `/analytics/` | Superset historical dashboards and authorised SQL analysis |
| `/predictions` | Dash predictions, evaluation context and limitations |
| `/optimizer` | Dash squad constraints, alternatives and solver results |
| `/monitoring/` | Protected Grafana score streams and engineering telemetry |
| `/api/docs` | Protected FastAPI documentation with local browser assets |

### Routing and access tests

- Expose only the proxy on loopback. Keep backends and databases on private networks. Route specific prefixes before the Dash fallback. Test deep links, trailing slashes, static assets, API schema URLs, callbacks, redirects and streaming connections. Accept forwarded identity and host information only from the trusted proxy.
- Start with authenticated navigation links. Retain service authentication, role checks and least-privilege database accounts. Test denied direct URLs, viewer versus analyst permissions, session expiry and logout across services. Use separate cookie names and appropriate paths, HttpOnly, SameSite and Secure over HTTPS. Test CSRF protection and session isolation.
- Embed only after verifying supported access controls, permitted frame origins and session behaviour. Keep CSP, framing restrictions and authentication in force. Never put secrets in URLs or browser code. If embedding or a prefix fails, retain protected links and report the compatibility gap.

### Offline demonstration and deployment

Prepare approved snapshots, local thumbnails, model artifacts, dependencies, container images and browser assets including fonts, map resources and API documentation. Start from a cold browser cache with external access disconnected.

Open a player profile, compare historical totals with MySQL, inspect predictions and run a feasible squad scenario. Switch to labelled replay and reconcile final scores with the stored match.

If a service is paused, show its availability and how to switch [profiles](environment_setup.md#interview-profiles). Never substitute replay for a failed live feed without an explicit mode change.

Phase 14 must test clean startup, restart, recovery, permissions, offline behaviour and resource use through this whole sequence. Keep paths, ports and origins configurable and secrets local. Local Ubuntu delivery completes deployment.

Future cloud work requires a separate request and approval. No public endpoints are planned.

# System architecture

[Code](#code-layout) · [Storage](#medallion-storage) · [Planned services](#extensions-after-the-historical-milestone) · [Requirements](#what-the-project-must-deliver) · [Collection and recovery](#collection-and-recovery)

CricIntel runs on one native Ubuntu laptop. It uses one heavy job at a time and disk space for temporary work. The [resource plan](setup.md#native-resource-plan) uses available memory before each run.

A failure can interrupt service. There is no standby host.

| Stage | Status | Purpose |
| --- | --- | --- |
| Downloads and Bronze | Working locally | Keep original evidence and readable files. [Collection and recovery](#collection-and-recovery) explains the checks. |
| Historical reconciliation | Working with restrictions | Compare versions and sources. Count a match only once. |
| Player and stadium galleries | Working with partial coverage | Show verified local files and credits. |
| Silver | Planned | Validate records and standardise IDs in local Delta tables. |
| Gold and MySQL | Planned | Build reconciled summaries and serve reports. |
| Streaming, models and website | Planned | Replay historical events, compare players and test squad choices. |

See the [first planned workflow](#first-end-to-end-path), [website](#unified-local-website) and [phase order](progress.md#development-roadmap).

## Code layout

| Location | Responsibility |
| --- | --- |
| `scripts/` | Set up the environment or launch collection, processing and verification. |
| `src/cli.py` | Parse commands. Reject abbreviated transfer options and conflicting modes. |
| `src/common/` | Check inputs, paths and resources. Lock work and publish files. |
| `src/data_collection/` | Verify sources, download and extract archives, reconcile matches, link profiles and check photo rights. |
| `src/bronze/` | Validate cricket schemas and inventory membership, publish releases and verify replay. |

Wikimedia and historical transfers use separate network policies. The decoder runs in its own process with resource limits. The scoring recount and inventory checks remain independent of acquisition.

## Design boundaries

Discover competitions from authorised provider catalogues. Use one retrieval process that takes the provider, source identifier, format and snapshot. Map dated aliases to stable IDs so renamed or discontinued competitions retain their history.

Store the original bytes, including unknown fields. New schemas require explicit review. Silver can link back to source records without flattening every nested field. Send only selected summaries and model inputs to MySQL.

## Medallion storage

The medallion layout separates original records (Bronze), checked records (Silver) and summaries (Gold). Each layer keeps a link to its inputs.

**Implemented locally.** The acquisition store holds the original evidence. Bronze contains the two pilot catalogues, the [global index](data.md#calendar-year-index), physical match versions and four Register files.

The [path map](testing.md#move-an-older-checkout) preserves the former locations of immutable objects, snapshot links, extracted members, notices and retrieval manifests.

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

Store original images under `data/bronze/images/{players,stadiums}/`, portrait thumbnails in `data/previews/players/` and private galleries in `data/reports/{players,stadiums}/`. Reserve `data/previews/stadiums/` for future thumbnails. Silver and Gold contain no image files. See [photo checks](#photograph-enrichment).

[Bronze publication](../src/bronze/recovery.py) writes a private staging file, flushes its bytes to disk and creates the final name without replacing an existing file. It syncs each parent directory even on retry, then syncs the output folder after linking and cleanup. [Release recovery](testing.md#process-bronze-offline) preserves earlier batch references and shares unchanged profile snapshots. The ready manifest appears last. Only a successful [verification and read](testing.md#read-a-verified-release) authorises use.

See [file verification and recovery](#recover-bronze-files) for the WPL copies and later archive members.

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

The [batch plan](progress.md#evidence-phase3c2_plan) records the pre-acquisition estimates. See [year checkpoints](#year-checkpoints) for the implemented replay and recovery boundaries.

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
| Preserve | [Process Bronze offline](testing.md#process-bronze-offline). Check matches, Register files, profiles and image evidence in place. | Verify the [processing manifest](data.md#bronze-processing) and use its full checksum as the run ID. |
| Validate | Local PySpark reads small batches. Check the JSON version, resolve IDs with the matching Register and keep delivery order. | Keep invalid material or a source pointer and reason in `data/quarantine/`. Withhold a match if scoring data is invalid. |
| Store | Write typed rows to local Delta tables in `data/silver/`. Use one writer per table. Delta records changes to Parquet files so readers can select a committed version. | Store the input revision and run ID. Check the [keys and rules](data.md). |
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

If a service is paused, show its availability and how to switch [profiles](setup.md#interview-profiles). Never substitute replay for a failed live feed without an explicit mode change.

Phase 14 must test clean startup, restart, recovery, permissions, offline behaviour and resource use through this whole sequence. Keep paths, ports and origins configurable and secrets local. Local Ubuntu delivery completes deployment.

Future cloud work requires a separate request and approval. No public endpoints are planned.

## What the project must deliver

Ranjit Nande defined these goals on 20 December 2026. The budget is ₹0. These are acceptance criteria. [Progress](progress.md) shows which checks have passed.

### Who makes which decision?

- Scouts need a shortlist of players with comparable opportunities.
- Recruiters need to compare price, performance and squad roles under a fixed budget.
- Match analysts need to explain how the conditions affected a result.

Show each reader the source, dates, sample size and gaps.

#### First planned report

Which batters scored the most runs for each team and season? Start with one competition. Return player ID, name, format, competition, season, gender, team, matches played, innings batted and runs.

Make every SQL total traceable to its innings and deliveries. Include context before drawing any recruitment conclusion.

### Global objectives

Measure [coverage](sources.md#historical-coverage) for each season, format and category. Include dates, uncertainty and the [level of evidence](data.md#historical-evidence).

Compare men’s and women’s international, associate, domestic and franchise cricket separately. Combining leagues or conditions requires a validated adjustment.

Support comparisons by opponent, venue, home or away, career stage, style, pressure, fielding and availability where the [fields](data.md#fields-available-for-analysis) allow. Distinguish observations, calculations, predictions and hypothetical choices.

Preserve original values. A reference alone cannot support a player comparison.

### Acceptance criteria by capability

| ID | User need | Evidence required to accept |
| --- | --- | --- |
| B1 | An analyst can trust the historical load | A manifest accounts for each source match, revision and rejection. Replay of unchanged input leaves published keys, counts and totals unchanged. A correction replaces the affected totals once. |
| B2 | A scout can compare players fairly | The first report reconciles against accepted Silver rows and a manual check of licensed score evidence. Display sample size, the observation window and unresolved coverage. Separate formats and competitions. |
| B3 | A match analyst can investigate performance | Drill from team, venue or batter–bowler summaries to innings and ordered events. Test extras, shortened games, no results, Super Overs and multiple innings with genuine examples before claiming support. |
| B4 | A recruiter can identify similar and emerging players | Show the comparison group, features, weights, minimum sample and missing-data policy. Explain a player's nearest alternatives and sensitivity to the chosen period. |
| B5 | A decision maker can assess model quality | Show prediction time, training window, chronological validation and held-out test results against a simple baseline. Withhold unsupported predictions. |
| B6 | A recruitment lead can compare feasible squads | Use documented competition rules, prices, currency, budget, retained players, role bounds, eligibility and overseas limits. Independently recalculate feasibility and cost. Show alternatives, remaining funds, projected contribution and a feasible baseline, or explain infeasibility. |
| B7 | A spectator can distinguish a replay from a current score | Label mode, source, last update and staleness in the payload, API and screen. A restart or duplicate does not double count. A correction updates the displayed state. |
| B8 | An operator can detect faults | Show the last successful run, failures, rejection reasons, throughput, freshness and resource use. Verify resumption after an interrupted load. |
| B9 | An analyst can explore historical cricket offline on Ubuntu | Open Apache Superset through the [local site](#unified-local-website), filter competition, season, player, team and venue, and reconcile MySQL row counts and totals within documented rounding. Show release time and attribution. Deny unauthorised queries. |
| B10 | A scout can identify players across views | Use the verified primary photo on profiles, comparisons, scouting, squad selection, auction intelligence, similar-player and replacement recommendations. Test namesakes and missing photos. |
| B11 | An analyst can recognise the correct ground | Support profiles, match dashboards, comparisons, stadium intelligence, historical statistics and maps. Test renamed venues, multiple views, credits and missing images. |

### Photograph coverage

Measure [expanded coverage](progress.md#evidence-phase3d1_acceptance) by distinct roster ID. Count file outcomes and temporary search failures separately.

The [approved player standard](progress.md#evidence-phase3d_acceptance) requires individual professional portraits, cricket jerseys, clear faces and upper bodies, source renditions of at least 600 × 800 pixels and a 3:4 display.

Reject action, casual, group and blurred photos. Prefer clean studio or media-day backgrounds. Quality, verified identity and reuse rights take priority over coverage.

For each release report players and venues separately. Count distinct stable IDs in the accepted records, including entities never searched. Exclude officials who did not play.

Count an entity once if it has at least one verified, authorised and displayable photo with the required credit. Multiple views and thumbnails never increase the entity count. Report unresolved identities separately.

- **Without a photo** = total unique entities minus covered entities. **Coverage percentage** = 100 × covered / total. Report unavailable for an empty denominator. Break out gaps by competition, category and era where known.
- Report distinct restricted source files, failed downloads after retries and duplicate files detected per run. Measure total image storage in bytes across retained files and thumbnails, counting each physical file once. Never count placeholders as photos.
- Keep all views functional with a neutral placeholder and accessible text. Missing rights, broken paths or uncertain identities must never cause a fallback to another entity's photograph.

### Delivery boundaries

- **Interview acceptance.** Demonstrate the full historical workflow and clearly labelled replay on native Ubuntu with external connectivity off after local preparation. Test unified navigation, protected routes, offline assets, restart and resource limits. Genuine live data and external updates may require internet access. Windows, CSV handoff and cloud hosting are outside the acceptance criteria. Local deployment suffices.

- **Phase 3A.** Demonstrate offline planning, controlled HTTPS transfer, safe ZIP handling, verifiable provenance, repeatability and recovery using synthetic tests. The [Phase 3B pilot](progress.md#evidence-phase3b_acceptance) was the first approved download.
- **Readable evidence.** In [Bronze](testing.md#browse-bronze-offline), open each pilot match directly in a file manager by teams, date and provider ID and each Register by a plain name. Verify original bytes and locate the matching source, rights and revision without another download.
- **Historical coverage.** Reconcile [calendar-year history](progress.md#evidence-phase3c2_acceptance) by provider match and version across every archive membership. Require verified evidence before crediting a player in a disputed roster. Separate unsupported, conflicting and warning records. Never count a directory listing as the current match population.
- **First release path, phases 3–6.** Use the [verified WPL acquisition](progress.md#evidence-phase3b_acceptance), immutable raw files, validated matches and deliveries, then player and team totals in MySQL. Expand to men's and women's international, domestic and franchise cricket by source availability. Measure Tests, ODI, T20, other formats and coverage gaps separately. T10 coverage is unverified.
- **Analysis and application.** Plan Global Cricket Overview, Player Intelligence, Team Intelligence, Global Talent Scouting, Venue Intelligence and Player Matchup Analysis. Offer format, competition, season, country, team, player, venue, gender and date filters where supported. Unknown values remain visible. Provide responsive layouts and empty states.
- **Data-dependent modules.** Live Match Center requires replay or authorised events. Auction Intelligence and Squad Optimizer require licensed player prices, rule versions and eligibility. ML Intelligence Lab requires genuine evaluation. Data Operations Center requires measured pipeline events.
- **Limits.** Rankings, transfers, weather, profiles and photos require individual source review. An auction price is an observed transaction, distinct from a salary, retention fee, reserve price or estimate. Missing or unsold players have no known sale price. Do not claim financial savings, full global coverage or uninterrupted live service.

### Analytical plan

| Question | Method | Check against |
| --- | --- | --- |
| Next appearance runs or wickets | Separate random forest regressors for batting and bowling by format | Prior rolling mean, MAE and RMSE, R² when meaningful |
| Auction price, if enough distinct auctions exist | Gradient boosting regression on pre-auction features | Prior auctions' role median, MAE and RMSE in the original currency, report sold-player selection bias |
| In-play win probability | Logistic regression on delivery states with score, wickets, legal balls remaining and then-known target. Evaluate at fixed checkpoints | Historical format and phase win rate, Brier score, log loss and calibration. Add ROC-AUC and threshold metrics where defined |
| Final innings score | Random forest regression at a specified legal-ball cutoff | Run-rate projection under the known innings limit, MAE and RMSE by phase |
| Similar players | K-means on scaled, role-specific features | Silhouette, stability across periods and cricket relevance |
| Replacement candidates | Cosine similarity within eligible peers using role and format | Review neighbours against a role-only shortlist and test sensitivity to weights |
| Emerging talent | Transparent statistical ranking with sample-size controls | Simple rate ranking under the same eligibility criteria and subsequent performance |
| Budget allocation | OR-Tools CP-SAT with integer costs and a documented contribution objective | Compare with a greedy feasible squad under identical constraints and report solver status |

#### How to evaluate models

Record the question, target, eligibility, source versions and how missing values were handled. Save the features and the transformations fitted to the training set. Use recent form, experience, opposition and venue only as known at the cutoff.

Check overlap by player, match and season, including held-out player tests for claims about newcomers. Explain influential features, uncertainty, selection bias and excluded cases. Keep an entire match in one chronological split.

Fit preprocessing on training data only. Use later validation dates for choices and reserve the last period for a single evaluation. Historical in-play states must exclude final outcomes, later target revisions and post-match statistics.

Save seeds, input versions, feature definitions and model artifacts locally.

#### How to compare squads

Explain how each emerging player ranks. Publish the minimum observations, weights, comparison group, recent trend, consistency, role effectiveness, competition level and verified age if used.

For CP-SAT, set dated bounds on batters, bowlers, all-rounders, keepers and squad size. Check team balance, availability, retained players and overseas status against that edition's rules. Recalculate feasible cost with integer minor units.

When sale data is insufficient, offer role-matched comparisons and leave prices and real budget recommendations unavailable.

### How success will be measured

MAE measures the average size of an error. RMSE gives larger errors more weight. R² measures how much variation a model explains. Calibration checks how often events happen at each predicted probability. The Brier score measures squared probability errors.

Log loss penalises confident mistakes. ROC-AUC measures how well a model ranks the two classes. A silhouette score compares similarity within a group with similarity to nearby groups.

Report results by source, competition, format and time window when possible. No production values have been measured.

| Measure | Definition |
| --- | --- |
| Coverage | Distinct accepted match, player and competition IDs and delivery keys, with dates and gaps. Count people in playing roles separately from officials. |
| Completeness and accuracy | Populated required values / expected required values. For accuracy, independently verified values in agreement / values checked, with the reference, sample size and selection method. Self-consistency alone does not measure accuracy. |
| Duplicates and quality | Repeated input keys beyond the first / input rows at that grain, plus rejected records by reason and unresolved identities. Report revisions separately. |
| Reliability and speed | Successful runs / attempted runs, wall time, accepted deliveries per elapsed second, peak resident memory, CPU time and incremental disk use. Record native host resources, concurrent processes and workload. |
| Timeliness | Time since latest source update, provider lag when observable, ingestion-to-publication delay and API response percentiles. Separate replay timing from provider latency. |
| Recruitment utility | Held-out model error versus baseline, constraint violations, cost, budget remaining, role mix and projected contribution versus a feasible baseline. |

Report an undefined rate as unavailable when its denominator is zero. See the [dictionary](data.md) for counting rules and [roadmap](progress.md) for delivery order.

## Collection and recovery

The [commands](testing.md) use one worker. It verifies rights, checks available space, saves the original bytes and records where they came from. A manifest lists the files and checksums for a run. A checksum detects a change in content.

It cannot establish ownership or permission.

| Problem | Where to look |
| --- | --- |
| Interrupted transfer or unsafe ZIP | [Limits and recovery](#limits-and-recovery) |
| Missing or conflicting files | [Year checkpoints](#year-checkpoints) and [Bronze recovery](#recover-bronze-files) |
| Different records for the same match | [Cross-source reconciliation](#cross-source-reconciliation) |
| Missing image, credit or consent | [Photographs](#photograph-enrichment) |

Only the [approved endpoints](sources.md) are eligible. Keep the combined ZIP blocked. Recheck the [original limits](progress.md#evidence-phase3_readiness) before any approved refresh.

### Historical acquisition

Phase 3A implements a serial [Python library](../src/data_collection/download.py) and an [offline planner](../scripts/collect.py). The separate [Phase 3B runner](../scripts/collect.py) permits execution only for the five reviewed pilot URLs.

The Python standard library supplies certificate validation, HTTP, hashing, ZIP and JSON support. No extra dependencies or services are needed.

#### Choose a source

Use a configured ID from the [reviewed catalogue](sources.md#phase-3a-source-configuration). One `Downloader` handles the job. Identify the client with its User-Agent. Verify HTTPS certificates and use only approved paths.

Space requests at least one second apart, including retries and redirects. Redirects are disabled by default. Require explicit permission for each redirect. Reject loops and more than three hops.

#### Check resources and lock the workspace

- Allow 0.5 GiB for the worker and leave 2 GiB of memory available.
- Count allocated blocks for the whole checkout, including the environment, against 55 GiB. Keep 20 GiB free beyond the source byte limit and overhead. Recheck space while writing and [measure external storage separately](setup.md#native-resource-plan).
- Take a nonblocking Linux `flock` on the checkout directory before measuring usage or writing. It covers downloads, manifests and extraction. A second worker stops before writing. Linux releases the lock when the last holder closes its file descriptor.

#### Transfer limits

The `Policy` defaults apply to the historical downloader.

| Check | Required behaviour |
| --- | --- |
| Time | Allow 10 s to connect, 30 s per socket read and 600 s overall (`total_timeout`). |
| Retries | Retry twice after 2 and 4 s for timeouts, broken connections, incomplete responses and HTTP 408, 429, 500, 502, 503 or 504. Follow provider delays up to 300 s. Stop on invalid or longer delays. Start again at byte zero. |
| Response | Reject TLS errors, unexpected status, MIME type or encoding, ambiguous framing and empty, oversized or incomplete bodies. |
| Body length | Accept strict decimal lengths or plain hexadecimal chunks with CRLF line endings and an empty trailer section. Require a trusted digest for unframed data. |
| Storage | Write 64 KiB blocks to a private temporary file. Compare the SHA-256 with the reviewed value when supplied. |

One monotonic clock measures elapsed time from preflight through rate waits, connection, headers, transfer, backoff, validation and publication. Use a dedicated Linux main thread. Keep SIGALRM unblocked and avoid competing interval timers.

#### Validate the archive

The [ZIP reader](../src/data_collection/download.py) limits the central directory before loading it. The directory lists the files inside the ZIP. The default `ZipLimits` are 16 MiB for that list, 50,000 entries, 16 MiB per member and 2 GiB expanded in total. Each file can expand to at most 200 times its compressed size.

1. Compare the local headers with the central directory. File spans must touch without overlapping. Include optional 32-bit descriptors.
2. Read stored or raw Deflate data in bounded blocks. Require exact byte counts, a clean Deflate end with no trailing bytes, matching CRC checks and a SHA-256 for every member. Preserve the original archive unchanged.
3. Allow regular JSON files, safe directories and the root files README.txt and LICENSE.txt. The licence must have that exact name and contain nonempty UTF-8 text of at most 64 KiB.
4. Reject encryption, links, devices, traversal, absolute paths, drive paths, backslashes, path conflicts and duplicates that differ only in case.

#### Save and reuse files

Flush and sync the file. Create a hard link at `data/downloads/objects/<sha256>` in one atomic step. Never replace an existing file. Verify its digest before reuse. Save a separate [manifest](data.md#acquisition-manifest) the same way. Both stay private and outside Git.

Prefer streaming checks. Optional `extract_zip` checks space for expanded files. It stages them privately beside the destination, then renames the complete tree to a new `data/downloads/extracted/<name>/`. It ignores archive permissions and preserves the JSON.

By default, recheck the latest successful file, metadata and ZIP limits locally. Return the original record. A different source can reuse identical bytes with a matching trusted digest and its own source history. An approved `refresh=True` checks for revisions. Keep every observation and one copy of each distinct payload.

#### Limits and recovery

Use ordinary single-disk stored or Deflate ZIPs without archive comments or ZIP64. The conservative ASCII path policy permits eight levels and 120 characters per component. Review unexpected formats before broadening it.

Transfer success does not validate CSV columns, JSON schemas, identities or scoring. Real files have been tested for [WPL and Register](progress.md#evidence-phase3b_acceptance) and the [bounded history selection](progress.md#evidence-phase3c1_acceptance).

Use a trusted private workspace on one local filesystem. Acquisition, extraction and pilot reconciliation take the same lock at separate operation boundaries. Keep internal storage and manifest calls inside those operations. Do not fork with a lock held.

Symlink checks reject redirected storage folders. Advisory locking cannot stop a hostile local writer, directory replacement races or unrelated disk consumers.

1. On a normal exception or keyboard interrupt, temporary contexts clean up. On forced termination, stop competing jobs and inspect storage under the same exclusive workspace lock. Account for abandoned files before restarting. Never remove a lock path or clear the storage tree.
2. Treat `*.part` and `extracted/.extract-*` as incomplete. Keep them out of processing. Preserve them for review or isolate only confirmed remnants with owner-only permissions. Never delete valid originals or unrelated files. Resolve disk pressure before retrying.
3. If publication was interrupted, check the ID, outcome, source definition, path, size, digest and ZIP validity. An orphan object alone proves no successful acquisition. A retry can verify existing bytes against a trusted digest or a new transfer. Preserve inconsistent records and damaged objects separately for manual reconciliation. Never overwrite them.
4. Restart from byte zero when a transfer is needed. Use only validated successful or verified reuse records. An unavailable manifest store may leave only a safe log event. See the [corrective review](progress.md#evidence-phase3a_security).

Use bounded subsets for acquisition. The combined archive remains blocked. Do not schedule all nine plans together. Use provider and match filename stem across competitions, preserve every original season label, format, gender and nested delivery, compare per-member SHA-256 and provider revision, and flag conflicts or regressions.

Identical members count once with links to all observations. Cross-provider matching requires independent identity evidence. The [history inventory](data.md#history-inventory) detects ambiguous revisions and withholds them for review.

For [photographs](#photograph-enrichment), check the provider, MIME type, `entity_id`, rights, byte and pixel limits, content decoding, destination, checksum and duplicates. Changes to these rules need approval.

#### Pilot snapshots

The [pilot](../src/data_collection/catalogue.py) checks every requested ID, URL, redirect policy and licence before the first transfer. A complete set is reconciled against the five current successful manifests under the storage lock before and after the separately locked extraction.

Verify each member against the ZIP, then validate one match at a time. Invalid matches contribute no totals. Quarantine by member reference and reason. Invalid Register inputs stop inventory publication.

A directory keyed by the five observation IDs holds read-only hard links under original names and a deterministic inventory. Extraction is keyed by archive SHA-256. A new observation never overwrites a snapshot.

Inspections can produce a rejection report and a failing exit status. Treat only fully reconciled sets without rejected members as accepted. Inspect abandoned `.pilot-*` directories as incomplete. Retain the last verified set after any failed refresh.

Individual cached observations may have different ages, so review all five timestamps and IDs before claiming a new snapshot.

#### Year checkpoints

The [year runner](../src/data_collection/matches.py) holds the existing worker lock from preflight through final checks. Revalidate the 618-match pilot and original Register files once per run. Read the reviewed years in order. Reuse successful manifests.

For each archive verify SHA-256, validate the ZIP, reconcile the listing count and read one member at a time. The 2 GiB expansion limit, 16 MiB member limit, 2 MiB JSON parsing allowance and original HTTPS controls remain in force.

One SQLite transaction links each archive to original member names, versions and canonical decisions. A crash rolls back the unfinished transaction. Files published before a rollback remain independently verifiable.

Reuse them only on exact hash and permission agreement. A completed archive's transaction is independent of later failures. Full verification checks all original members, canonical choices and the physical tree.

It never promotes an older diagnostic report.

**Restart.** Stop competing writers. Preserve suspicious files privately outside managed paths. Investigate a hot SQLite journal with its database and allow the writer to recover it under the lock.

Retry the same approved command after checking space and access. Transfers restart at byte zero. Completed observations are checked locally. If disconnected, use `--rebuild` through the last available year.

If the index is damaged or a reviewed validator change alters stored decisions, preserve the closed index with any sidecars in a private ignored directory under the worker lock and rebuild from verified archives. A missing or damaged original requires separate source recovery.

Never remove the original evidence to force a retry.

The index uses a bounded page cache. Each invocation rechecks earlier inputs once. It does not rebuild the entire history after every ZIP. Verification cost still grows with total bytes and file count.

Report counters scale with distinct entities and categories. Original ZIPs, notices, version files, the original WPL copies and diagnostic evidence all consume storage.

Include temporary output, journals, recovery space and the checkout in preflight. A disappearing workspace entry triggers a bounded full recount.

### Recover Bronze files

The [offline reader](../src/data_collection/catalogue.py) checks the five current observations under the acquisition lock, repeats ZIP, Register and match validation and compares the exact saved inventory.

Rejected matches, unresolved pilot IDs or writable source files stop the build. A [catalogue](data.md#bronze-catalogue) maps logical match and Register names to verified original bytes.

Each invocation reconstructs the mapping before trusting a stored catalogue. User input is an exact lookup key and never becomes a filesystem path.

**Pilot copies.** Under the same worker lock, `materialize` checks all existing destinations before writing, budgets missing bytes plus overhead, stages each copy privately and verifies its SHA-256 after syncing.

Atomic publication links the staged copy to a vacant name and drops the temporary name. The finished files are owner-read-only with one link each. No link points to a source inode. Publication is atomic per file.

Only a successful full verification establishes a complete set. Direct browsing does not check freshness or integrity.

**Copy recovery.** After interruption, run `materialize` again, then `verify`. Existing good copies are reused. For a mismatch, unexpected file, stale revision or unsafe link, stop writers and inspect the reported path.

Preserve conflicting items separately in a private ignored location outside the managed folders before regenerating missing copies. Never edit the originals, follow a suspect link or clear the tree. A forced stop can leave a private `.part` file.

If it still shares a copy's inode, isolate the conflicting copy too. Resolve revision changes against the inventory before accepting a new set.

**Catalogue recovery.** Run [build](testing.md#browse-bronze-offline) again after interruption. The writer stages metadata privately, syncs it and links the complete file into place without replacing anything.

Identical reruns leave the existing file untouched. Ignore abandoned `.part` files. Preserve a conflicting catalogue for investigation outside the active location under the workspace lock. Rebuild only after verifying the original snapshot.

Missing or inconsistent acquisition evidence requires [acquisition recovery](#limits-and-recovery). No automatic refresh or fallback to older observations occurs. Keep earlier catalogues and inventories. The CLI serves the current reconciled set only.

**Implemented history storage.** Retain immutable compressed archives, notices and per-observation manifests. Validate bounded member streams in private staging, reconcile provider ID, revision and digest across archive memberships, then publish one verified extraction per distinct member version directly under readable Bronze names.

Reference that file from every matching catalogue entry. Keep conflicting revisions separate for review and recover from verified archives. Avoid a second persistent extraction tree.

Keep the original pilot and manifest bytes intact and resolve historical locations through the path map.

The [history runner](../scripts/collect.py) reuses the existing downloader and strict ZIP verifier. It verifies WPL first and takes the same exclusive worker lock for reconciliation.

It checks every approved historical observation and reads one bounded JSON member at a time. It publishes verified files without replacement, verifies membership and publishes the complete inventory last. Readable paths use gender and first playing year.

Domestic records without an event use the format key. The first observed version keeps the ordinary name. Later distinct content adds a directory containing revision and digest. The catalogue alone selects the current version.

**History recovery.** Use `--verify` first. After interruption, `--rebuild` reconciles only locally verified inputs and recreates missing outputs. A reused membership creates no second extraction.

Preserve a damaged or unlisted file for investigation outside the managed tree before rebuilding. Never use it to repair an archive. Verify again before consuming a snapshot. A partial directory is not evidence of success.

Missing originals require the separate acquisition recovery procedure. A worker lock protects cooperating processes within a trusted checkout.

### Cross-source reconciliation

[3C.5A](progress.md#evidence-phase3c5a_acceptance) compares canonical Cricsheet start dates read-only. One worker checks reserves, verifies a separate Wikidata cache and publishes immutable copies and a checksum-verified report.

The [offline reconciliation](progress.md#evidence-phase3c6_acceptance) accepts only the pinned snapshot and one corroborated reference. The following rules also govern future source extensions.

Preserve the private acquisition objects, manifests, physical Bronze paths and provider-specific indexes. The existing global SQLite index remains authoritative **only for Cricsheet**. Do not inject foreign keys from other suppliers into it.

Use the [evidence levels and links](data.md#historical-evidence).

1. Verify rights per source and version before retrieval. Retain the original bytes, notices, hash, timestamps and exact field paths. Replayed identical bytes reuse the object with provenance intact. A new revision retains prior bytes. Hold divergent payloads at equal revision, revision regressions and unexplained ID reuse.
2. Resolve teams, competitions, players and venues through reviewed identifier crosswalks valid on the match date. Keep aliases as search evidence. Distinguish senior, youth, A, development, composite and historical sides. Never equate grounds by punctuation or players by spelling. Missing or approximate dates, renames and local time differences generate candidates only.
3. Reuse an existing provider ID link only while its evidence agrees. For a new source, require a verified common authority ID or one unique exact match across all the following fields.
   - Resolved teams, gender and squad class.
   - Local start and end dates, competition edition, format and official class.
   - Ground ID and match number from the relevant authority.

   Require compatible outcomes and no conflicting evidence. Review doubleheaders, replays, rescheduled games and abandoned fixtures separately. Scores alone cannot identify a match.
4. Route uncertain cases to a private review list with both versions, candidate IDs, disagreeing fields and source citations. Ranjit may confirm a link, split records, reject a candidate or retain unknown. Record the reason and superseded decision. Unmatched new records need confirmation before entering global counts. Never update the original observations.
5. Within a confirmed match select fields individually using documented corrections, applicable scoring authority and supporting detail. Keep conflicts visible. A richer record may fill gaps but cannot silently displace a corrected score. Preserve both L1 sequences if alignment is uncertain. Never append two providers' deliveries or add L2 totals to L1. Select one verified sequence per innings or hold it.
6. Carry [all 3C.3 restrictions](data.md#scoring) by original match, revision, person and delivery key through every link. Include uncertain aliases, unnamed fielders, wide credits, legal-ball exceptions and missing data. Require explicit review to lift a hold. On correction invalidate dependent selections and recount affected groups, preserving previous decisions. Replay must yield the same accepted keys, held counts and hashes before release.

The [reconciler](../src/data_collection/reconcile.py) replays the accepted competition inventory, checks each acquisition and member hash, and streams one physical match at a time through [role and eligibility checks](../src/data_collection/coverage.py).

It compares generated delivery keys to independent array positions without holding millions of keys. It writes one immutable derived manifest under the existing worker lock. A new source, revision or competing identity needs review before changing the input digests.

The command works offline and keeps one source of truth.

#### Offline competition reporting

The [competition audit](progress.md#evidence-phase3c5d_acceptance) locks the workspace, checks reserves and pins the accepted quality and Wikidata reports by digest.

It validates SQLite read-only, checks archive observation IDs against manifests and hashes each physical canonical match before reading its event fields. One fixture index supports several overlapping views. No second match tree or database.

The report uses the existing immutable publication helper. On interruption rerun offline. If verification rejects changed evidence, preserve both versions and check the upstream year and pilot inventories.

Review any new snapshot and its scope rules before updating the pins.

### Incremental strategy after expansion approval

Cricsheet publishes recently added and recently played windows of 2, 7 and 30 days. Prefer overlapping **added** windows matched to elapsed time since the last successful run. A late historical addition can be missed by a played-date window.

Neither listing guarantees every correction or withdrawal. Compare member hashes with periodic full snapshots and after gaps beyond the available windows. Investigate absences before removing any previously accepted match.

Keep one immutable original per unique payload with references from each observation. Use the [correction rules](#what-happens-on-a-retry) when publishing later layers.

### Photograph enrichment

[Phase 3D](progress.md#evidence-phase3d_acceptance) implements the player path. [Phase 3D.1](progress.md#evidence-phase3d1_acceptance) preserves the first 25 approved portraits. [Phase 3D.2](sources.md#player-photo-coverage) adds four and records all 29 in `portraits_current.json`.

Replay cached responses and check the exact reviewed bytes before displaying any addition. [Phase 3E](progress.md#evidence-phase3e_acceptance) applies those checks to stadiums.

Keep the selection, cached evidence and transfer receipts separate from display decisions. Check images separately from scoring and warehouse publication. Missing photographs must never block a match load. Reuse local storage, Python and MySQL.

No new service is needed.

1. **Identify the subject (Phase 3).** Start from stable player or venue IDs. Cross-check external identifiers against the Register and the file's depicted subject. Review namesakes using team and era, or ground aliases using city, coordinates and dates. Hold ambiguous cases. Check [file permissions](sources.md#photograph-sources) before retrieving bytes.
2. **Retrieve and record (Phases 3–4).** Request the smallest authorised size sufficient for display. Use approved HTTPS hosts, bounded timeouts and byte limits, per-source rate limits, caching and bounded backoff for transient errors. Honour retry instructions. Record a [download manifest](data.md#photograph-metadata) even for misses. Skip unchanged source revisions after checking rights. Revisit missing files and retry eligible failures on later runs.
3. **Validate and store (Phases 4–5).** Stage files privately. Check the detected MIME type, decode the full image and enforce dimension and pixel limits. Record why a file failed. Compare SHA-256 checksums to avoid storing identical files twice. Keep each credit.
   - Publish originals atomically under `data/bronze/images/`. Keep the approved twelve portraits in `players/review/`.
   - Use `players/<player_name>_<player_id>.<ext>` and `stadiums/<name>_<venue_id>/<view>_<image_id>_r<revision>.<ext>`. Use short snake_case names, verified IDs and the detected format. Use a digest if no revision exists.
   - Keep revisions in permanent receipts. Review each revision at a new path. Support exterior, interior, ground and aerial views. Reserve `teams/`, `leagues/`, `flags/` and `trophies/` for separately approved work.
   - Keep player thumbnails in `data/previews/players/` and reserve `data/previews/stadiums/` for future venue thumbnails. Keep image files out of Silver and Gold. Use the original filename stem. Phase 3D uses Ubuntu Pillow to make 120 × 160 JPEG previews.
4. **Publish metadata (Phase 6).** Reconcile the verified ID links, file paths, source revisions and credits in MySQL. Use the existing 55 GiB project budget and retain at least 20 GiB free. Count temporary files and thumbnails in projections. Defer downloads that would exceed either limit.
5. **Display (Phases 12–13).** Serve approved thumbnails by ID with attribution and alt text. Start with a 160 px longest edge for cards and 480 px for profiles. Show a neutral placeholder on failure. On corrections, missing files or lost permission, suppress affected links and invalidate cached views until reverified. Follow retention obligations. Serve approved images locally during offline demonstrations.

# Proposed architecture

**Development host.** Native Ubuntu 26.04.1 LTS exposes 18 logical CPUs and about 14 GiB of usable RAM. The [native resource plan](environment_setup.md#native-resource-plan) uses current available memory to decide which workloads fit. Start with bounded batches, one heavy stage at a time and project-local disk for spill. Only the Python environment has passed [native acceptance](native_acceptance.md). This single-developer design has no high-availability guarantee.

## Design boundaries

Discover competitions from authorised provider catalogues. Use one retrieval process parameterised by provider, source identifier, format and snapshot. Map dated aliases to stable IDs so renamed or discontinued competitions retain their history. Store the original bytes, including unknown fields. New schemas require explicit review. Silver can link back to source-specific material without flattening every nested field. Publish only selected marts and features to MySQL.

## First end-to-end path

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

1. **Acquire and preserve.** Python requests a permitted archive and register snapshot with timeouts and bounded retry. Write to a temporary file, check type, size, archive members and checksum, then atomically rename within the same filesystem. Keep the original bytes and a sidecar manifest under ignored `data/bronze/`. Reject unsafe paths and decompression beyond the configured disk allowance.
2. **Validate and standardize.** PySpark in local mode reads a bounded set of members. Check the JSON version before parsing, resolve IDs with the corresponding register, and preserve delivery order. Store invalid material or a pointer to its immutable source with a reason under `data/quarantine/`. Hold a match out of published totals when a scoring record is invalid.
3. **Store clean history.** Write typed rows to local Delta tables under `data/silver/`. Delta adds a transaction log to Parquet files, allowing a reader to select a committed table version. One writer per table keeps the local setup simple. Persist the input revision and run ID. See [grain and invariants](data_dictionary.md).
4. **Summarize.** Spark SQL groups accepted results by player, team, competition, format, season and gender as defined in the dictionary. Write only the required summaries under `data/gold/`. For the pilot, use compact run-specific CSV files with a typed schema and manifest so the loader can run after Spark exits. Reconcile keys, counts and sums with Silver before marking the run ready. Avoid a second full copy of deliveries in MySQL unless a measured query needs it.
5. **Serve.** Read only ready Gold files, validate types and load bounded batches into MySQL staging with parameterized Connector/Python operations. Validate foreign keys and totals, then publish changes and the load record together in an InnoDB transaction. Precreate table definitions separately. Keep Spark JDBC available for later measured volume needs. Verify the first SQL report before adding consumers.

### What happens on a retry?

| Condition | Response |
| --- | --- |
| Network failure or incomplete archive | Discard the incomplete download from processing, record the error and back off. Honor provider rate and retry instructions. Never publish a partial run. |
| Previously seen content | Record the observation, skip identical work and keep the same effective business keys. An unchanged archive must leave the report unchanged. |
| Changed match file | Compare per-member digest and provider revision. Hold conflicting or regressing revisions for review. For an accepted update, replace the entire match including removed balls. Recompute both old and new affected summary groups. |
| Failure between tables | Delta commits are per table. A run manifest records the set of compatible versions only after all checks pass. Serve the last successful release while retrying the incomplete stage. |
| Failure during publication | Roll back the MySQL transaction. Use a unique load identifier to distinguish a committed run from a retry after a lost acknowledgment. Remove obsolete keys in the affected slice. |
| Failed quality rule | Record run, source member, field or event key, rule, observed issue and disposition. Correct upstream or version the parser, then reprocess from Bronze. Never edit the original in place. |

A later full-snapshot reconciliation must distinguish withdrawals from partial downloads. Missing from a recent-update archive alone does not mean deleted. Recheck source permission before reusing withdrawn material.

## Extensions after the historical milestone

### Streaming

Use one Python adapter per authorized feed and a separate replay adapter behind the same event contract. Keep delivery, scorecard, match status, innings update, wicket, target and result events distinct. Store source time when known, processing time and the source sequence. Replay iterates genuine ordered historical records at a configured pace. An API snapshot is a score update, never evidence of unseen individual balls. Carry `historical_replay`, `near_live` or `live` through every table, response and dashboard, with separate namespaces for replay runs. Reserve `live` for a verified feed with measured freshness.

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

- Start with `cricket.live.deliveries` for authorized delivery events and an isolated `cricket.replay.deliveries` topic for replay. Add `cricket.live.matches`, `cricket.live.scorecards`, `cricket.live.corrections` and `cricket.dead_letter` as the corresponding payloads exist. Key messages by match. Ordering is partition-local.
- Validate schema and mode before processing. Use stable event IDs plus versions, bounded producer retries, one checkpoint per stream and idempotent writes. A correction references the affected event and supersedes its previous state. Recompute dependent totals. Handle delayed versions explicitly. Isolate invalid events with reason and safe source reference.
- Measure event time, arrival time, publication time, counts, duplicate rate and lag. Leave an unavailable event timestamp null. Checkpoints record progress. They cannot alone guarantee a single external MySQL write after a crash. One combined broker and controller is a development compromise with no replica failover.

### Automation, intelligence and presentation

| Layer | Responsibility and boundary |
| --- | --- |
| Airflow | Schedule validated jobs, enforce dependencies and serialize heavy work. Keep orchestration metadata separate from cricket facts. Use bounded retries and catch-up limits. Keep the daily batch independent of streaming availability. |
| ML and optimization | Build features as of a cutoff from versioned Silver, Gold or MySQL data. Record training partitions, baselines and evaluation. Load only trusted local Joblib artifacts. Combine predictions with licensed prices and validated rules in CP-SAT. |
| FastAPI and Plotly Dash | Provide filtered read queries, predictions, explanations and squad decisions. Use bounded pagination and read-only warehouse access for reports. Dash is the main interactive application. |
| Grafana OSS | Read actual score state and operational measurements, including run rate, wickets, throughput, failures, freshness, latency and quality counts. Mark stale and replay data clearly. |
| Power BI Desktop | Import an approved, versioned aggregate snapshot after rebooting into Windows. The Ubuntu database is offline during the Windows session. |

Keep service ports local and credentials out of logs and Git. Use Docker Compose profiles only when they simplify isolated services. No paid cloud, separate storage cluster or additional dashboard framework is required. Implement tests and GitHub Actions as executable components appear.

Use Dash for player comparisons, team composition, scouting, replacement and squad scenarios. Show eligible auction prices, assumptions and solver status. Use Grafana for pipeline health, exceptions, lag, resources and clearly labelled score or replay progress with target, rates, wickets and recent events. Display probabilities only after validation. Use Power BI for global and historical coverage, participation, season trends and management summaries. Share metric definitions across views.

### Photograph enrichment

Design one reusable Python workflow for both subjects. Run it independently of scoring and warehouse publication. Missing photographs must never block a match load. Reuse local storage, Python and MySQL. No new service is needed.

1. **Resolve and discover (Phase 3, once approved).** Start from stable player or venue IDs. Cross-check external identifiers against the Register and the file's depicted subject. Review namesakes using team and era, or ground aliases using city, coordinates and dates. Hold ambiguous cases. Check [file permissions](data_sources.md#photograph-sources) before retrieving bytes.
2. **Retrieve and record (Phases 3–4).** Request the smallest authorised size sufficient for display. Use approved HTTPS hosts, bounded timeouts and byte limits, per-source rate limits, caching and bounded backoff for transient errors. Honour retry instructions. Record a [download manifest](data_dictionary.md#photograph-metadata) even for misses. Skip unchanged source revisions after checking rights. Revisit missing files and retry eligible failures on later runs.
3. **Validate and store (Phases 4–5).** Stage privately. Check detected MIME type, full decoding, dimensions and pixel limits. Reject corrupt or oversized files with a reason. Hash the downloaded bytes with SHA-256 and reuse an existing file for an exact duplicate, preserving separate credits. Publish validated files atomically under `data/assets/players/` or `data/assets/venues/`. Use generated paths. Consider Pillow only after dependency approval for validation and aspect-preserving thumbnails in `data/assets/thumbnails/`.
4. **Publish metadata (Phase 6).** Reconcile the verified ID links, file paths, source revisions and credits in MySQL. Use the existing 55 GiB project budget and retain at least 20 GiB free. Count temporary files and thumbnails in projections. Defer downloads that would exceed either limit.
5. **Display (Phases 12–13).** Serve approved thumbnails by ID with attribution and alt text. Start with a 160 px longest edge for cards and 480 px for profiles. Show a neutral placeholder on failure. On corrections, missing files or lost permission, suppress affected links and invalidate cached views until reverified. Follow retention obligations. Keep the Windows aggregate handoff unchanged unless a separate permitted media transfer is approved.

### Windows Power BI handoff

Planned for Phase 13. Use a file-based refresh on this dual-boot machine. A new reporting period requires another Ubuntu export.

1. On Ubuntu, select a committed release. Allow only licensed summary columns. Reconcile counts, keys and totals against MySQL. Stage UTF-8 CSVs under ignored `exports/<run_id>/` with owner-only access. Exclude raw rows, protected fields, tokens, credentials and connection strings.
2. Include the [export manifest](data_dictionary.md#aggregate-export-manifest) and [source notices](data_sources.md). Use `sha256sum` to record each file digest. Keep a trusted copy of the manifest digest separate from the transfer. A checksum alone cannot establish the sender.
3. Use an existing approved, encrypted transfer location accessible from both systems. Keep access limited to the intended user. If no suitable location exists, defer the transfer. Close writes, safely unmount removable storage and shut Ubuntu down. Leave partitions unchanged.
4. Boot Windows and verify the manifest against the trusted digest and each CSV against the manifest with [Get-FileHash](https://learn.microsoft.com/en-us/powershell/module/microsoft.powershell.utility/get-filehash) using SHA-256. Reject incomplete, unexpected or mismatched files. Use [Power Query Text/CSV](https://learn.microsoft.com/en-us/power-query/connectors/text-csv) with explicit column types and text IDs to preserve leading zeros.
5. Display release time, coverage and attribution. Compare row counts and totals with the saved MySQL control values, using documented rounding. Keep the last verified report if validation fails. Protect the imported PBIX and retire temporary copies according to the approved retention terms. No cloud upload or database password is needed.

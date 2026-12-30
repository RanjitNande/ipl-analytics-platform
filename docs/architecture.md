# Proposed architecture

**Development host.** Native Ubuntu 26.04.1 LTS exposes 18 logical CPUs and about 14 GiB of usable RAM. The [native resource plan](environment_setup.md#native-resource-plan) uses current available memory to decide which workloads fit. Start with bounded batches, one heavy stage at a time and project-local disk for spill. Only the Python environment has passed [native acceptance](native_acceptance.md). This single-developer design has no high-availability guarantee.

## Design boundaries

Discover competitions from authorised provider catalogues. Use one retrieval process parameterised by provider, source identifier, format and snapshot. Map dated aliases to stable IDs so renamed or discontinued competitions retain their history. Store the original bytes, including unknown fields. New schemas require explicit review. Silver can link back to source-specific material without flattening every nested field. Publish only selected marts and features to MySQL.

## Cross-source reconciliation

[3C.5A](phase3c5a_acceptance.md) compares canonical Cricsheet start dates read-only. One worker checks reserves, verifies a separate Wikidata cache and publishes immutable copies and a checksum-verified report. The [offline reconciliation](phase3c6_acceptance.md) accepts only the pinned snapshot and one corroborated reference. The following rules also govern future source extensions. Preserve the private acquisition objects, manifests, physical Bronze paths and provider-specific indexes. The existing global SQLite index remains authoritative **only for Cricsheet**. Do not inject foreign keys from other suppliers into it. Use the [evidence levels and links](data_dictionary.md#historical-evidence).

1. Verify rights per source and version before retrieval. Retain the original bytes, notices, hash, timestamps and exact field paths. Replayed identical bytes reuse the object with provenance intact. A new revision retains prior bytes. Hold divergent payloads at equal revision, revision regressions and unexplained ID reuse.
2. Resolve teams, competitions, players and venues through reviewed identifier crosswalks valid on the match date. Keep aliases as search evidence. Distinguish senior, youth, A, development, composite and historical sides. Never equate grounds by punctuation or players by spelling. Missing or approximate dates, renames and local time differences generate candidates only.
3. Reuse an accepted provider ID link if still consistent. For new providers link automatically only through a verified common authority ID or an exact, unique combination of resolved sides, gender and squad class, local start and end dates, competition edition, format, official class, ground ID and authority-scoped match number. Require all fields, compatible outcomes and no conflicting evidence. Doubleheaders, replays, reschedules and abandoned fixtures require separate identities or review. Never infer equivalence from scores alone.
4. Route uncertain cases to a private review list with both versions, candidate IDs, disagreeing fields and source citations. Ranjit may confirm a link, split records, reject a candidate or retain unknown. Record the reason and superseded decision. Unmatched new records need confirmation before entering global counts. Never update the original observations.
5. Within a confirmed match select fields individually using documented corrections, applicable scoring authority and supporting detail. Keep conflicts visible. A richer record may fill gaps but cannot silently displace a corrected score. Preserve both L1 sequences if alignment is uncertain. Never append two providers' deliveries or add L2 totals to L1. Select one verified sequence per innings or hold it.
6. Carry [all 3C.3 restrictions](phase3c3_acceptance.md) by original match, revision, person and delivery key through every link. Include uncertain aliases, unnamed fielders, wide credits, legal-ball exceptions and missing data. Require explicit review to lift a hold. On correction invalidate dependent selections and recount affected groups, preserving previous decisions. Replay must yield the same accepted keys, held counts and hashes before release.

The [reconciler](../src/data_collection/reconcile.py) replays the accepted competition inventory, checks each acquisition and member hash, and streams one physical match at a time through [role and eligibility checks](../src/data_collection/eligibility.py). It compares generated delivery keys to independent array positions without holding millions of keys. It writes one immutable derived manifest under the existing worker lock. A new source, revision or competing identity needs review before changing the input digests. No network switch or second authoritative store.

### Offline competition reporting

The [competition audit](phase3c5d_acceptance.md) locks the workspace, checks reserves and pins the accepted quality and Wikidata reports by digest. It validates SQLite read-only, checks archive observation IDs against manifests and hashes each physical canonical match before reading its event fields. One fixture index supports several overlapping views. No second match tree or database. The report uses the existing immutable publication helper. On interruption rerun offline. If verification rejects changed evidence, preserve both versions and check the upstream year and pilot inventories. Review any new snapshot and its scope rules before updating the pins.

## Historical acquisition

Phase 3A implements a serial [Python library](../src/data_collection/download.py) and an [offline planner](../scripts/plan_acquisition.py). The separate [Phase 3B runner](../scripts/acquire_pilot.py) permits execution only for the five reviewed pilot URLs. The Python standard library supplies certificate validation, HTTP, hashing, ZIP and JSON support. No extra dependencies or services are needed.

1. **Select.** Review the [catalogue and terms](data_sources.md#phase-3a-source-configuration). The caller selects a configured ID. One `Downloader` per job spaces requests at least one second apart, including redirects and retries. It uses an identifying User-Agent, verified HTTPS and exact approved paths. Every redirect needs explicit permission on that source. Reject loops and more than three hops. The default list is empty.
2. **Budget.** Before work, require 2 GiB available memory plus a 0.5 GiB worker allowance. Count allocated checkout blocks conservatively against 55 GiB, including the existing environment. Reserve 20 GiB free plus overhead and the source byte ceiling, then recheck free space during writes. [Check external storage and live usage](environment_setup.md#native-resource-plan) separately. A nonblocking Linux `flock` on the checkout directory covers accounting, downloads, manifests and extraction. A busy worker fails before writes. The kernel releases the lock when the last holding descriptor closes.
3. **Transfer.** `Policy` defaults to a 10 s connection timeout, 30 s per socket read, a 600 s overall `total_timeout` and two retries after 2 and 4 s. Back off for timeouts, broken connections, incomplete bodies and HTTP 408, 429, 500, 502, 503 or 504. Honour retry delays up to 300 s, halt on invalid or longer instructions. Restart from byte zero. Reject TLS failures, unexpected status, MIME or encoding, ambiguous framing, empty responses and oversized or incomplete streams. Stream 64 KiB blocks to a private temporary file. Compare a reviewed SHA-256 when supplied. Accept strict decimal lengths or plain hexadecimal chunks with CRLF and an empty trailer section. An unframed body requires a trusted digest. The monotonic deadline includes preflight, rate waits, connections, headers, transfers, retry backoff, validation and success publication. Use a dedicated Linux main thread with SIGALRM unblocked and no competing interval timer.
4. **Validate.** [ZIP checks](../src/data_collection/archives.py) bound the central directory before loading it. Default `ZipLimits` allow 16 MiB of directory metadata, 50,000 entries, 16 MiB per member, 2 GiB expanded and 200 times compressed size per file. Compare local and central metadata and verify contiguous non-overlapping spans including optional 32-bit descriptors. Read stored or raw Deflate data in bounded blocks. Require exact byte counts, a valid Deflate end marker without trailing data, CRC agreement and a per-member SHA-256. Retain the original archive byte for byte. Only regular JSON files, root README.txt, a root LICENSE.txt (exact name, nonempty UTF-8 text up to 64 KiB) and safe directory entries are permitted. Reject encrypted files, links, devices, traversal, absolute and drive paths, backslashes, conflicting paths and case-insensitive duplicates.
5. **Publish.** Flush and sync, then atomically hard-link the file at `data/downloads/objects/<sha256>` without replacing any existing file. Verify the digest before sharing an existing object. Publish a separate [manifest](data_dictionary.md#acquisition-manifest) the same way. Both are private and ignored. Prefer streaming validation. Optional `extract_zip` checks expanded space, stages bytes in a private sibling and renames the complete tree into a new `data/downloads/extracted/<name>/`. It never uses archive permissions or rewrites JSON.
6. **Repeat.** The default call rechecks the most recent successful object's hash, metadata and current ZIP limits, returning the original record without another request. With a trusted matching digest, another source can reuse an object with independent provenance. Explicit `refresh=True` checks for revisions, retaining each observation and one copy per distinct payload. Identical archives share bytes even when their origins differ.

### Limits and recovery

Use ordinary single-disk stored or Deflate ZIPs without archive comments or ZIP64. The conservative ASCII path policy permits eight levels and 120 characters per component. Review unexpected formats before broadening it. Transfer success does not validate CSV columns, JSON schemas, identities or scoring. Real files have been tested for [WPL and Register](phase3b_acceptance.md) and the [bounded history selection](phase3c1_acceptance.md).

Use a trusted private workspace on one local filesystem. Acquisition, extraction and pilot reconciliation take the same lock at separate operation boundaries. Keep internal storage and manifest calls inside those operations. Do not fork with a lock held. Symlink checks reject redirected storage folders. Advisory locking cannot stop a hostile local writer, directory replacement races or unrelated disk consumers.

1. On a normal exception or keyboard interrupt, temporary contexts clean up. On forced termination, stop competing jobs and inspect storage under the same exclusive workspace lock. Account for abandoned files before restarting. Never remove a lock path or clear the storage tree.
2. Treat `*.part` and `extracted/.extract-*` as incomplete. Keep them out of processing. Preserve them for review or isolate only confirmed remnants with owner-only permissions. Never delete valid originals or unrelated files. Resolve disk pressure before retrying.
3. If publication was interrupted, check the ID, outcome, source definition, path, size, digest and ZIP validity. An orphan object alone proves no successful acquisition. A retry can verify existing bytes against a trusted digest or a new transfer. Preserve inconsistent records and damaged objects separately for manual reconciliation. Never overwrite them.
4. Restart from byte zero when a transfer is needed. Use only validated successful or verified reuse records. An unavailable manifest store may leave only a safe log event. See the [corrective review](phase3a_security.md).

Use bounded subsets for acquisition. The combined archive remains blocked. Do not schedule all nine plans together. Use provider and match filename stem across competitions, preserve every original season label, format, gender and nested delivery, compare per-member SHA-256 and provider revision, and flag conflicts or regressions. Identical members count once with links to all observations. Cross-provider matching requires independent identity evidence. The [history inventory](data_dictionary.md#history-inventory) detects ambiguous revisions and withholds them for review.

For [later photographs](#photograph-enrichment), extend the provider and MIME rules only after approval. Reuse per-source byte caps, `entity_id`, rights, checksum and deduplication. Add content decoding, pixel limits and asset-specific destinations before accepting images.

### Pilot snapshots

The [pilot](../src/data_collection/pilot.py) checks every requested ID, URL, redirect policy and licence before the first transfer. A complete set is reconciled against the five current successful manifests under the storage lock before and after the separately locked extraction. Verify each member against the ZIP, then validate one match at a time. Invalid matches contribute no totals. Quarantine by member reference and reason. Invalid Register inputs stop inventory publication.

A directory keyed by the five observation IDs holds read-only hard links under original names and a deterministic inventory. Extraction is keyed by archive SHA-256. A new observation never overwrites a snapshot. Inspections can produce a rejection report and a failing exit status. Treat only fully reconciled sets without rejected members as accepted. Inspect abandoned `.pilot-*` directories as incomplete. Retain the last verified set after any failed refresh. Individual cached observations may have different ages, so review all five timestamps and IDs before claiming a new snapshot.

### Year checkpoints

The [year runner](../src/data_collection/years.py) holds the existing worker lock from preflight through final checks. Revalidate the 618-match pilot and original Register files once per run. Read the reviewed years in order. Reuse successful manifests. For each archive verify SHA-256, validate the ZIP, reconcile the listing count and read one member at a time. The 2 GiB expansion limit, 16 MiB member limit, 2 MiB JSON parsing allowance and original HTTPS controls remain in force.

One SQLite transaction links each archive to original member names, versions and canonical decisions. A crash rolls back the unfinished transaction. Files published before a rollback remain independently verifiable. Reuse them only on exact hash and permission agreement. A completed archive's transaction is independent of later failures. Full verification checks all original members, canonical choices and the physical tree. It never promotes an older diagnostic report.

**Restart.** Stop competing writers. Preserve suspicious files privately outside managed paths. Investigate a hot SQLite journal with its database and allow the writer to recover it under the lock. Retry the same approved command after checking space and access. Transfers restart at byte zero. Completed observations are checked locally. If disconnected, use `--rebuild` through the last available year. If the index is damaged or a reviewed validator change alters stored decisions, preserve the closed index with any sidecars in a private ignored directory under the worker lock and rebuild from verified archives. A missing or damaged original requires separate source recovery. Never remove the original evidence to force a retry.

The index uses a bounded page cache. Each invocation rechecks earlier inputs once. It does not rebuild the entire history after every ZIP. Verification cost still grows with total bytes and file count. Report counters scale with distinct entities and categories. Original ZIPs, notices, version files, the original WPL copies and diagnostic evidence all consume storage. Include temporary output, journals, recovery space and the checkout in preflight. A disappearing workspace entry triggers a bounded full recount.

## Medallion storage

**Implemented locally.** The acquisition store holds the original evidence. Bronze contains the two pilot catalogues, the [global index](data_dictionary.md#calendar-year-index), physical match versions and four Register files. The [path map](../README.md#move-an-older-checkout) preserves the former locations of immutable objects, snapshot links, extracted members, notices and retrieval manifests.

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
  path_map.json
```

The [offline reader](../src/data_collection/bronze.py) checks the five current observations under the acquisition lock, repeats ZIP, Register and match validation and compares the exact saved inventory. Rejected matches, unresolved pilot IDs or writable source files stop the build. A [catalogue](data_dictionary.md#bronze-catalogue) maps logical match and Register names to verified original bytes. Each invocation reconstructs the mapping before trusting a stored catalogue. User input is an exact lookup key and never becomes a filesystem path.

**Pilot copies.** Under the same worker lock, `materialize` checks all existing destinations before writing, budgets missing bytes plus overhead, stages each copy privately and verifies its SHA-256 after syncing. Atomic publication links the staged copy to a vacant name and drops the temporary name. The finished files are owner-read-only with one link each. No link points to a source inode. Publication is atomic per file. Only a successful full verification establishes a complete set. Direct browsing does not check freshness or integrity.

**Copy recovery.** After interruption, run `materialize` again, then `verify`. Existing good copies are reused. For a mismatch, unexpected file, stale revision or unsafe link, stop writers and inspect the reported path. Preserve conflicting items separately in a private ignored location outside the managed folders before regenerating missing copies. Never edit the originals, follow a suspect link or clear the tree. A forced stop can leave a private `.part` file. If it still shares a copy's inode, isolate the conflicting copy too. Resolve revision changes against the inventory before accepting a new set.

**Catalogue recovery.** Run [build](../README.md#browse-bronze-offline) again after interruption. The writer stages metadata privately, syncs it and links the complete file into place without replacing anything. Identical reruns leave the existing file untouched. Ignore abandoned `.part` files. Preserve a conflicting catalogue for investigation outside the active location under the workspace lock. Rebuild only after verifying the original snapshot. Missing or inconsistent acquisition evidence requires [acquisition recovery](#limits-and-recovery). No automatic refresh or fallback to older observations occurs. Keep earlier catalogues and inventories. The CLI serves the current reconciled set only.

**Implemented history storage.** Retain immutable compressed archives, notices and per-observation manifests. Validate bounded member streams in private staging, reconcile provider ID, revision and digest across archive memberships, then publish one verified extraction per distinct member version directly under readable Bronze names. Reference that file from every matching catalogue entry. Keep conflicting revisions separate for review and recover from verified archives. Avoid a second persistent extraction tree. Keep the original pilot and manifest bytes intact and resolve historical locations through the path map.

The [history runner](../scripts/acquire_history.py) reuses the existing downloader and strict ZIP verifier. It verifies WPL first and takes the same exclusive worker lock for reconciliation. It checks every approved historical observation and reads one bounded JSON member at a time. It publishes verified files without replacement, verifies membership and publishes the complete inventory last. Readable paths use gender and first playing year. Domestic records without an event use the format key. The first observed version keeps the ordinary name. Later distinct content adds a directory containing revision and digest. The catalogue alone selects the current version.

**History recovery.** Use `--verify` first. After interruption, `--rebuild` reconciles only locally verified inputs and recreates missing outputs. A reused membership creates no second extraction. Preserve a damaged or unlisted file for investigation outside the managed tree before rebuilding. Never use it to repair an archive. Verify again before consuming a snapshot. A partial directory is not evidence of success. Missing originals require the separate acquisition recovery procedure. A worker lock protects cooperating processes within a trusted checkout.

**Approved logical layout.** Create a destination only when needed. Bronze preserves original evidence. Silver will use local PySpark and Delta Lake on Parquet for validated, cleaned and standardised records. Gold will hold business-ready datasets for MySQL, analytics and dashboards.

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

Future league keys can include `ipl`, `bbl` and `psl`. Use reviewed distinct competition keys with `men/` and `women/` folders for shared names. Plan international groupings by format such as `test`, `odi` and `t20i`, with category and year disambiguation. Keep archive views as references to the internal objects. Before expansion, reconcile overlaps by provider, match ID, revision and digest, retain all source references and verify once per bounded batch. The [batch plan](phase3c2_plan.md) records the pre-acquisition estimates. See [year checkpoints](#year-checkpoints) for the implemented replay and recovery boundaries.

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

1. **Acquire and preserve.** Use verified acquisition objects and manifests for the approved Register snapshot and matches. Phase 4 will formalise processing beyond the pilot catalogue.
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
| Apache Superset | Query read-only MySQL reporting views for historical BI, interactive charts and SQL exploration across competitions, seasons, teams, players and venues. Restrict SQL access to authorised analysts. |

Keep credentials out of logs and Git. Use Docker Compose profiles for reproducible local deployment. Run automated checks through GitHub Actions and retain local test commands.

Use Dash for player comparisons, team composition, scouting, replacement and squad scenarios. Show eligible auction prices, assumptions and solver status. Use Grafana for pipeline health, exceptions, lag, resources and clearly labelled score or replay progress with target, rates, wickets and recent events. Display probabilities only after validation. Link to Superset for historical trends instead of recreating its dashboards. Share metric definitions, release IDs, as-of times and attribution across views.

### Photograph enrichment

[Phase 3D](phase3d_acceptance.md) implements the player path. [Phase 3D.1](phase3d1_acceptance.md) preserves the first 25 approved portraits. [Phase 3D.2](photo_review.md) adds four and records all 29 in `portraits_current.json`. Replay cached responses and check the exact reviewed bytes before displaying any addition. [Phase 3E](phase3e_acceptance.md) applies those checks to stadiums. Keep the selection, cached evidence and transfer receipts separate from display decisions. Run it independently of scoring and warehouse publication. Missing photographs must never block a match load. Reuse local storage, Python and MySQL. No new service is needed.

1. **Resolve and discover (Phase 3, once approved).** Start from stable player or venue IDs. Cross-check external identifiers against the Register and the file's depicted subject. Review namesakes using team and era, or ground aliases using city, coordinates and dates. Hold ambiguous cases. Check [file permissions](data_sources.md#photograph-sources) before retrieving bytes.
2. **Retrieve and record (Phases 3–4).** Request the smallest authorised size sufficient for display. Use approved HTTPS hosts, bounded timeouts and byte limits, per-source rate limits, caching and bounded backoff for transient errors. Honour retry instructions. Record a [download manifest](data_dictionary.md#photograph-metadata) even for misses. Skip unchanged source revisions after checking rights. Revisit missing files and retry eligible failures on later runs.
3. **Validate and store (Phases 4–5).** Stage privately. Check detected MIME type, full decoding, dimensions and pixel limits. Reject corrupt or oversized files with a reason. Hash the downloaded bytes with SHA-256 and reuse an existing file for an exact duplicate, preserving separate credits. Publish originals atomically under `data/bronze/images/`. Name player files `players/<player_name>_<player_id>.<ext>` and stadium views `stadiums/<name>_<venue_id>/<view>_<image_id>_r<revision>.<ext>`. Use short snake_case display names, verified IDs, detected formats and a digest when no revision is supplied. Keep the same stem for a thumbnail. Support exterior, interior, ground and aerial views. Reserve `teams/`, `leagues/`, `flags/` and `trophies/` for separately authorised assets. Store player thumbnails in `data/previews/players/`. Reserve `data/previews/stadiums/` for future venue thumbnails. Keep image files out of Silver and Gold. Keep the approved twelve in their original `players/review/` folder. Keep revision identifiers in immutable receipts. A future revision needs a separate reviewed path. Phase 3D uses the existing Ubuntu Pillow decoder and makes 120 × 160 JPEG previews.
4. **Publish metadata (Phase 6).** Reconcile the verified ID links, file paths, source revisions and credits in MySQL. Use the existing 55 GiB project budget and retain at least 20 GiB free. Count temporary files and thumbnails in projections. Defer downloads that would exceed either limit.
5. **Display (Phases 12–13).** Serve approved thumbnails by ID with attribution and alt text. Start with a 160 px longest edge for cards and 480 px for profiles. Show a neutral placeholder on failure. On corrections, missing files or lost permission, suppress affected links and invalidate cached views until reverified. Follow retention obligations. Serve approved images locally during offline demonstrations.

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

Prepare approved snapshots, local thumbnails, model artifacts, dependencies, container images and browser assets including fonts, map resources and API documentation. Start from a cold browser cache with external access disconnected. Open a player profile, compare historical totals with MySQL, inspect predictions and run a feasible squad scenario. Switch to labelled replay and reconcile final scores with the stored match. If a service is paused, show its availability and how to switch [profiles](environment_setup.md#interview-profiles). Never substitute replay for a failed live feed without an explicit mode change.

Phase 14 must test clean startup, restart, recovery, permissions, offline behaviour and resource use through this whole sequence. Keep paths, ports and origins configurable and secrets local. Local Ubuntu delivery completes deployment. Future cloud work requires a separate request and approval. No public endpoints are planned.

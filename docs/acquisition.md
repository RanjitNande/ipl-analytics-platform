# Collection and recovery

The [commands](commands.md) use one worker. It verifies rights, checks available space, saves the original bytes and records where they came from. A manifest lists the files and checksums for a run. A checksum detects a change in content.

It cannot establish ownership or permission.

| Problem | Where to look |
| --- | --- |
| Interrupted transfer or unsafe ZIP | [Limits and recovery](#limits-and-recovery) |
| Missing or conflicting files | [Year checkpoints](#year-checkpoints) and [Bronze recovery](#recover-bronze-files) |
| Different records for the same match | [Cross-source reconciliation](#cross-source-reconciliation) |
| Missing image, credit or consent | [Photographs](#photograph-enrichment) |

Only the [approved endpoints](data_sources.md) are eligible. Keep the combined ZIP blocked. Recheck the [original limits](archive/phase3_readiness.md#phase-3c-decision) before any approved refresh.

## Historical acquisition

Phase 3A implements a serial [Python library](../src/data_collection/download.py) and an [offline planner](../scripts/plan_acquisition.py). The separate [Phase 3B runner](../scripts/acquire_pilot.py) permits execution only for the five reviewed pilot URLs.

The Python standard library supplies certificate validation, HTTP, hashing, ZIP and JSON support. No extra dependencies or services are needed.

### Choose a source

Use a configured ID from the [reviewed catalogue](data_sources.md#phase-3a-source-configuration). One `Downloader` handles the job. Identify the client with its User-Agent. Verify HTTPS certificates and use only approved paths.

Space requests at least one second apart, including retries and redirects. Redirects are disabled by default. Require explicit permission for each redirect. Reject loops and more than three hops.

### Check resources and lock the workspace

- Allow 0.5 GiB for the worker and leave 2 GiB of memory available.
- Count allocated blocks for the whole checkout, including the environment, against 55 GiB. Keep 20 GiB free beyond the source byte limit and overhead. Recheck space while writing and [measure external storage separately](environment_setup.md#native-resource-plan).
- Take a nonblocking Linux `flock` on the checkout directory before measuring usage or writing. It covers downloads, manifests and extraction. A second worker stops before writing. Linux releases the lock when the last holder closes its file descriptor.

### Transfer limits

The `Policy` defaults apply to the historical downloader.

| Check | Required behaviour |
| --- | --- |
| Time | Allow 10 s to connect, 30 s per socket read and 600 s overall (`total_timeout`). |
| Retries | Retry twice after 2 and 4 s for timeouts, broken connections, incomplete responses and HTTP 408, 429, 500, 502, 503 or 504. Follow provider delays up to 300 s. Stop on invalid or longer delays. Start again at byte zero. |
| Response | Reject TLS errors, unexpected status, MIME type or encoding, ambiguous framing and empty, oversized or incomplete bodies. |
| Body length | Accept strict decimal lengths or plain hexadecimal chunks with CRLF line endings and an empty trailer section. Require a trusted digest for unframed data. |
| Storage | Write 64 KiB blocks to a private temporary file. Compare the SHA-256 with the reviewed value when supplied. |

One monotonic clock measures elapsed time from preflight through rate waits, connection, headers, transfer, backoff, validation and publication. Use a dedicated Linux main thread. Keep SIGALRM unblocked and avoid competing interval timers.

### Validate the archive

The [ZIP reader](../src/data_collection/archives.py) limits the central directory before loading it. The directory lists the files inside the ZIP. The default `ZipLimits` are 16 MiB for that list, 50,000 entries, 16 MiB per member and 2 GiB expanded in total. Each file can expand to at most 200 times its compressed size.

1. Compare the local headers with the central directory. File spans must touch without overlapping. Include optional 32-bit descriptors.
2. Read stored or raw Deflate data in bounded blocks. Require exact byte counts, a clean Deflate end with no trailing bytes, matching CRC checks and a SHA-256 for every member. Preserve the original archive unchanged.
3. Allow regular JSON files, safe directories and the root files README.txt and LICENSE.txt. The licence must have that exact name and contain nonempty UTF-8 text of at most 64 KiB.
4. Reject encryption, links, devices, traversal, absolute paths, drive paths, backslashes, path conflicts and duplicates that differ only in case.

### Save and reuse files

Flush and sync the file. Create a hard link at `data/downloads/objects/<sha256>` in one atomic step. Never replace an existing file. Verify its digest before reuse. Save a separate [manifest](manifests.md#acquisition-manifest) the same way. Both stay private and outside Git.

Prefer streaming checks. Optional `extract_zip` checks space for expanded files. It stages them privately beside the destination, then renames the complete tree to a new `data/downloads/extracted/<name>/`. It ignores archive permissions and preserves the JSON.

By default, recheck the latest successful file, metadata and ZIP limits locally. Return the original record. A different source can reuse identical bytes with a matching trusted digest and its own source history. An approved `refresh=True` checks for revisions. Keep every observation and one copy of each distinct payload.

### Limits and recovery

Use ordinary single-disk stored or Deflate ZIPs without archive comments or ZIP64. The conservative ASCII path policy permits eight levels and 120 characters per component. Review unexpected formats before broadening it.

Transfer success does not validate CSV columns, JSON schemas, identities or scoring. Real files have been tested for [WPL and Register](archive/phase3b_acceptance.md) and the [bounded history selection](archive/phase3c1_acceptance.md).

Use a trusted private workspace on one local filesystem. Acquisition, extraction and pilot reconciliation take the same lock at separate operation boundaries. Keep internal storage and manifest calls inside those operations. Do not fork with a lock held.

Symlink checks reject redirected storage folders. Advisory locking cannot stop a hostile local writer, directory replacement races or unrelated disk consumers.

1. On a normal exception or keyboard interrupt, temporary contexts clean up. On forced termination, stop competing jobs and inspect storage under the same exclusive workspace lock. Account for abandoned files before restarting. Never remove a lock path or clear the storage tree.
2. Treat `*.part` and `extracted/.extract-*` as incomplete. Keep them out of processing. Preserve them for review or isolate only confirmed remnants with owner-only permissions. Never delete valid originals or unrelated files. Resolve disk pressure before retrying.
3. If publication was interrupted, check the ID, outcome, source definition, path, size, digest and ZIP validity. An orphan object alone proves no successful acquisition. A retry can verify existing bytes against a trusted digest or a new transfer. Preserve inconsistent records and damaged objects separately for manual reconciliation. Never overwrite them.
4. Restart from byte zero when a transfer is needed. Use only validated successful or verified reuse records. An unavailable manifest store may leave only a safe log event. See the [corrective review](archive/phase3a_security.md).

Use bounded subsets for acquisition. The combined archive remains blocked. Do not schedule all nine plans together. Use provider and match filename stem across competitions, preserve every original season label, format, gender and nested delivery, compare per-member SHA-256 and provider revision, and flag conflicts or regressions.

Identical members count once with links to all observations. Cross-provider matching requires independent identity evidence. The [history inventory](manifests.md#history-inventory) detects ambiguous revisions and withholds them for review.

For [photographs](#photograph-enrichment), check the provider, MIME type, `entity_id`, rights, byte and pixel limits, content decoding, destination, checksum and duplicates. Changes to these rules need approval.

### Pilot snapshots

The [pilot](../src/data_collection/pilot.py) checks every requested ID, URL, redirect policy and licence before the first transfer. A complete set is reconciled against the five current successful manifests under the storage lock before and after the separately locked extraction.

Verify each member against the ZIP, then validate one match at a time. Invalid matches contribute no totals. Quarantine by member reference and reason. Invalid Register inputs stop inventory publication.

A directory keyed by the five observation IDs holds read-only hard links under original names and a deterministic inventory. Extraction is keyed by archive SHA-256. A new observation never overwrites a snapshot.

Inspections can produce a rejection report and a failing exit status. Treat only fully reconciled sets without rejected members as accepted. Inspect abandoned `.pilot-*` directories as incomplete. Retain the last verified set after any failed refresh.

Individual cached observations may have different ages, so review all five timestamps and IDs before claiming a new snapshot.

### Year checkpoints

The [year runner](../src/data_collection/years.py) holds the existing worker lock from preflight through final checks. Revalidate the 618-match pilot and original Register files once per run. Read the reviewed years in order. Reuse successful manifests.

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

## Recover Bronze files

The [offline reader](../src/data_collection/bronze.py) checks the five current observations under the acquisition lock, repeats ZIP, Register and match validation and compares the exact saved inventory.

Rejected matches, unresolved pilot IDs or writable source files stop the build. A [catalogue](manifests.md#bronze-catalogue) maps logical match and Register names to verified original bytes.

Each invocation reconstructs the mapping before trusting a stored catalogue. User input is an exact lookup key and never becomes a filesystem path.

**Pilot copies.** Under the same worker lock, `materialize` checks all existing destinations before writing, budgets missing bytes plus overhead, stages each copy privately and verifies its SHA-256 after syncing.

Atomic publication links the staged copy to a vacant name and drops the temporary name. The finished files are owner-read-only with one link each. No link points to a source inode. Publication is atomic per file.

Only a successful full verification establishes a complete set. Direct browsing does not check freshness or integrity.

**Copy recovery.** After interruption, run `materialize` again, then `verify`. Existing good copies are reused. For a mismatch, unexpected file, stale revision or unsafe link, stop writers and inspect the reported path.

Preserve conflicting items separately in a private ignored location outside the managed folders before regenerating missing copies. Never edit the originals, follow a suspect link or clear the tree. A forced stop can leave a private `.part` file.

If it still shares a copy's inode, isolate the conflicting copy too. Resolve revision changes against the inventory before accepting a new set.

**Catalogue recovery.** Run [build](commands.md#browse-bronze-offline) again after interruption. The writer stages metadata privately, syncs it and links the complete file into place without replacing anything.

Identical reruns leave the existing file untouched. Ignore abandoned `.part` files. Preserve a conflicting catalogue for investigation outside the active location under the workspace lock. Rebuild only after verifying the original snapshot.

Missing or inconsistent acquisition evidence requires [acquisition recovery](#limits-and-recovery). No automatic refresh or fallback to older observations occurs. Keep earlier catalogues and inventories. The CLI serves the current reconciled set only.

**Implemented history storage.** Retain immutable compressed archives, notices and per-observation manifests. Validate bounded member streams in private staging, reconcile provider ID, revision and digest across archive memberships, then publish one verified extraction per distinct member version directly under readable Bronze names.

Reference that file from every matching catalogue entry. Keep conflicting revisions separate for review and recover from verified archives. Avoid a second persistent extraction tree.

Keep the original pilot and manifest bytes intact and resolve historical locations through the path map.

The [history runner](../scripts/acquire_history.py) reuses the existing downloader and strict ZIP verifier. It verifies WPL first and takes the same exclusive worker lock for reconciliation.

It checks every approved historical observation and reads one bounded JSON member at a time. It publishes verified files without replacement, verifies membership and publishes the complete inventory last. Readable paths use gender and first playing year.

Domestic records without an event use the format key. The first observed version keeps the ordinary name. Later distinct content adds a directory containing revision and digest. The catalogue alone selects the current version.

**History recovery.** Use `--verify` first. After interruption, `--rebuild` reconciles only locally verified inputs and recreates missing outputs. A reused membership creates no second extraction.

Preserve a damaged or unlisted file for investigation outside the managed tree before rebuilding. Never use it to repair an archive. Verify again before consuming a snapshot. A partial directory is not evidence of success.

Missing originals require the separate acquisition recovery procedure. A worker lock protects cooperating processes within a trusted checkout.

## Cross-source reconciliation

[3C.5A](archive/phase3c5a_acceptance.md) compares canonical Cricsheet start dates read-only. One worker checks reserves, verifies a separate Wikidata cache and publishes immutable copies and a checksum-verified report.

The [offline reconciliation](archive/phase3c6_acceptance.md) accepts only the pinned snapshot and one corroborated reference. The following rules also govern future source extensions.

Preserve the private acquisition objects, manifests, physical Bronze paths and provider-specific indexes. The existing global SQLite index remains authoritative **only for Cricsheet**. Do not inject foreign keys from other suppliers into it.

Use the [evidence levels and links](data_dictionary.md#historical-evidence).

1. Verify rights per source and version before retrieval. Retain the original bytes, notices, hash, timestamps and exact field paths. Replayed identical bytes reuse the object with provenance intact. A new revision retains prior bytes. Hold divergent payloads at equal revision, revision regressions and unexplained ID reuse.
2. Resolve teams, competitions, players and venues through reviewed identifier crosswalks valid on the match date. Keep aliases as search evidence. Distinguish senior, youth, A, development, composite and historical sides. Never equate grounds by punctuation or players by spelling. Missing or approximate dates, renames and local time differences generate candidates only.
3. Reuse an existing provider ID link only while its evidence agrees. For a new source, require a verified common authority ID or one unique exact match across all the following fields.
   - Resolved teams, gender and squad class.
   - Local start and end dates, competition edition, format and official class.
   - Ground ID and match number from the relevant authority.

   Require compatible outcomes and no conflicting evidence. Review doubleheaders, replays, rescheduled games and abandoned fixtures separately. Scores alone cannot identify a match.
4. Route uncertain cases to a private review list with both versions, candidate IDs, disagreeing fields and source citations. Ranjit may confirm a link, split records, reject a candidate or retain unknown. Record the reason and superseded decision. Unmatched new records need confirmation before entering global counts. Never update the original observations.
5. Within a confirmed match select fields individually using documented corrections, applicable scoring authority and supporting detail. Keep conflicts visible. A richer record may fill gaps but cannot silently displace a corrected score. Preserve both L1 sequences if alignment is uncertain. Never append two providers' deliveries or add L2 totals to L1. Select one verified sequence per innings or hold it.
6. Carry [all 3C.3 restrictions](archive/phase3c3_acceptance.md) by original match, revision, person and delivery key through every link. Include uncertain aliases, unnamed fielders, wide credits, legal-ball exceptions and missing data. Require explicit review to lift a hold. On correction invalidate dependent selections and recount affected groups, preserving previous decisions. Replay must yield the same accepted keys, held counts and hashes before release.

The [reconciler](../src/data_collection/reconcile.py) replays the accepted competition inventory, checks each acquisition and member hash, and streams one physical match at a time through [role and eligibility checks](../src/data_collection/eligibility.py).

It compares generated delivery keys to independent array positions without holding millions of keys. It writes one immutable derived manifest under the existing worker lock. A new source, revision or competing identity needs review before changing the input digests.

The command works offline and keeps one source of truth.

### Offline competition reporting

The [competition audit](archive/phase3c5d_acceptance.md) locks the workspace, checks reserves and pins the accepted quality and Wikidata reports by digest.

It validates SQLite read-only, checks archive observation IDs against manifests and hashes each physical canonical match before reading its event fields. One fixture index supports several overlapping views. No second match tree or database.

The report uses the existing immutable publication helper. On interruption rerun offline. If verification rejects changed evidence, preserve both versions and check the upstream year and pilot inventories.

Review any new snapshot and its scope rules before updating the pins.

## Incremental strategy after expansion approval

Cricsheet publishes recently added and recently played windows of 2, 7 and 30 days. Prefer overlapping **added** windows matched to elapsed time since the last successful run. A late historical addition can be missed by a played-date window.

Neither listing guarantees every correction or withdrawal. Compare member hashes with periodic full snapshots and after gaps beyond the available windows. Investigate absences before removing any previously accepted match.

Keep one immutable original per unique payload with references from each observation. Use the [correction rules](architecture.md#what-happens-on-a-retry) when publishing later layers.

## Photograph enrichment

[Phase 3D](archive/phase3d_acceptance.md) implements the player path. [Phase 3D.1](archive/phase3d1_acceptance.md) preserves the first 25 approved portraits. [Phase 3D.2](photo_review.md) adds four and records all 29 in `portraits_current.json`.

Replay cached responses and check the exact reviewed bytes before displaying any addition. [Phase 3E](archive/phase3e_acceptance.md) applies those checks to stadiums.

Keep the selection, cached evidence and transfer receipts separate from display decisions. Check images separately from scoring and warehouse publication. Missing photographs must never block a match load. Reuse local storage, Python and MySQL.

No new service is needed.

1. **Identify the subject (Phase 3).** Start from stable player or venue IDs. Cross-check external identifiers against the Register and the file's depicted subject. Review namesakes using team and era, or ground aliases using city, coordinates and dates. Hold ambiguous cases. Check [file permissions](data_sources.md#photograph-sources) before retrieving bytes.
2. **Retrieve and record (Phases 3–4).** Request the smallest authorised size sufficient for display. Use approved HTTPS hosts, bounded timeouts and byte limits, per-source rate limits, caching and bounded backoff for transient errors. Honour retry instructions. Record a [download manifest](data_dictionary.md#photograph-metadata) even for misses. Skip unchanged source revisions after checking rights. Revisit missing files and retry eligible failures on later runs.
3. **Validate and store (Phases 4–5).** Stage files privately. Check the detected MIME type, decode the full image and enforce dimension and pixel limits. Record why a file failed. Compare SHA-256 checksums to avoid storing identical files twice. Keep each credit.
   - Publish originals atomically under `data/bronze/images/`. Keep the approved twelve portraits in `players/review/`.
   - Use `players/<player_name>_<player_id>.<ext>` and `stadiums/<name>_<venue_id>/<view>_<image_id>_r<revision>.<ext>`. Use short snake_case names, verified IDs and the detected format. Use a digest if no revision exists.
   - Keep revisions in permanent receipts. Review each revision at a new path. Support exterior, interior, ground and aerial views. Reserve `teams/`, `leagues/`, `flags/` and `trophies/` for separately approved work.
   - Keep player thumbnails in `data/previews/players/` and reserve `data/previews/stadiums/` for future venue thumbnails. Keep image files out of Silver and Gold. Use the original filename stem. Phase 3D uses Ubuntu Pillow to make 120 × 160 JPEG previews.
4. **Publish metadata (Phase 6).** Reconcile the verified ID links, file paths, source revisions and credits in MySQL. Use the existing 55 GiB project budget and retain at least 20 GiB free. Count temporary files and thumbnails in projections. Defer downloads that would exceed either limit.
5. **Display (Phases 12–13).** Serve approved thumbnails by ID with attribution and alt text. Start with a 160 px longest edge for cards and 480 px for profiles. Show a neutral placeholder on failure. On corrections, missing files or lost permission, suppress affected links and invalidate cached views until reverified. Follow retention obligations. Serve approved images locally during offline demonstrations.

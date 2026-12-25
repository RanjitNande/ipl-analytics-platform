# Phase 3 readiness and approval checklist

**20 December 2026 · Phase 3A implemented. Phase 3B awaits approval.** [Offline planning and synthetic tests](../README.md#plan-historical-acquisition-offline) exercise the [acquisition framework](architecture.md#historical-acquisition). No dataset, Register snapshot, photograph, service or database has been acquired or created.

## What has been verified

- [x] The [environment review](native_acceptance.md#final-migration-review) confirms the pinned Python runtime, package integrity, offline recovery and HTTPS connectivity.
- [x] Reviewed [Cricsheet downloads](https://cricsheet.org/downloads/), [coverage](https://cricsheet.org/coverage/), [known omissions](https://cricsheet.org/missing/), [JSON 1.3.0](https://cricsheet.org/format/json/), [Register](https://cricsheet.org/register/) and [licensing](https://cricsheet.org/licensing/). Use ODC-By 1.0 for JSON and the Register. Retain notices, source links and attribution. Recheck before retrieval and display.
- [x] [Header observations](data_sources.md) support an initial estimate of **1,807,391 bytes** for the WPL ZIP and four CSVs combined. The full JSON ZIP and those CSVs would total **152,670,097 bytes** at those sizes. These are transfer estimates. Expansion, indexes, revisions and shuffle space are unknown.
- [x] [Competition targets](global_coverage.md) and [microdata fields](microdata_availability.md) are mapped. The catalogue can change. No actual ingested counts, schema distribution or completeness can be reported.
- [x] Phase 3A checks cover [nine configured endpoints](data_sources.md#phase-3a-source-configuration), simulated transfers and recovery, ZIP safety, [manifests](data_dictionary.md#acquisition-manifest) and repeatability. See [test evidence](project_progress.md#phase-3a-verification). Online tests exercise connectivity only.

## Decisions and order

- [ ] **Ranjit approves the Phase 3B pilot.** Limit the first run to WPL JSON, the four Register files, manifests and a measured inventory. Keep the original files intact from the first retrieval. Phase 4 formalises Bronze processing.
- [ ] **Validate the pilot.** Review permissions, costs, filesystem access, ignored paths, tests and the evidence below. Report discrepancies before any expansion.
- [ ] **Ranjit separately approves expansion.** Use a combined baseline for all then-permitted matches if measured resources fit. Reconcile the earlier pilot by member ID and digest. Use competition archives for bounded repairs or when a combined run cannot fit. A year archive may straddle two cricket seasons. No separate season-series archive was verified.
- [ ] **Ranjit approves further phases individually.** GitHub publication is independent of all of these decisions.

## Photograph enrichment boundary

The current WPL and Register pilot excludes photographs. Its transfer estimates exclude media. The [photograph workflow](architecture.md#photograph-enrichment) can follow within Phase 3 when explicitly included in scope. Complete these checks before image retrieval.

- [ ] Verify stable subject IDs and resolve namesakes, historical aliases and changed grounds. Check [per-file rights](data_sources.md#photograph-sources) and required attribution.
- [ ] Agree on byte and pixel limits, rate limits, retry policy, storage headroom and permitted thumbnail sizes. Confirm asset paths are ignored. Evaluate Pillow only if needed and approved.
- [ ] Test missing, ambiguous, restricted, damaged, duplicate and revised files in isolation. Require repeatable manifests and [coverage reporting](business_requirements.md#photograph-coverage). Keep missing imagery independent of scoring and acquisition success.

## Phase 3B pilot design and exit evidence

After approval, use explicit `refresh=True` for each new WPL and Register observation. A local cache hit cannot establish upstream freshness. Identical bytes share an object. Changed bytes create a distinct object. Record all five IDs together and keep the preceding complete snapshot if any refresh fails. On restart verify the intended observation IDs before reusing work. Follow [recovery instructions](architecture.md#limits-and-recovery).

Before running the pilot, add the bounded pilot runner, CSV header and JSON schema tests, member inventory, revision handling and rejection reporting. The Phase 3A CLI only prints plans. Verify publication of all five linked inputs before using a snapshot.

1. **Preflight.** Use one Python worker with a proposed 0.5 GiB total target. Check `free -h`, `df -h . /tmp`, swap activity and ignore rules. Retain at least 2 GiB available memory and 20 GiB disk, with a proposed 55 GiB additional storage cap. Stage on the project filesystem. Keep credentials and logs private.
2. **Acquire safely.** Use approved HTTPS hosts and exact paths, certificate checks, bounded connect/read timeouts, retry limits, backoff and provider retry instructions. Reject unexpected redirects. Limit actual streamed bytes independently of headers. Use a private partial file. The framework restarts interrupted requests from byte zero. Record HTTP failures without secrets.
3. **Verify original bytes.** Compare a provider checksum if offered. Otherwise retain a locally computed SHA-256 for change detection and label its origin. Check ZIP structure, member CRCs, per-member hashes and sizes. Set finite caps on member count, total and individual expanded bytes, compression ratio and streamed output before processing. Reject absolute paths, traversal components, drive prefixes, backslashes, links, special files and duplicate normalised names. Prefer bounded member reads over extraction. Quarantine malformed inputs with reason and source pointer. Atomically publish validated files on the same filesystem.
4. **Record one retrieval and its members.** Include run ID, provider, sanitised URL, UTC start and completion, status, validators, bytes, SHA-256, licence URI and notices. For each member keep original name, provider match ID, revision, created date, schema version, digest, linked register snapshot and disposition. Preserve original nested and optional fields, unknown keys, position and source-specific metadata. Flag unsupported schemas and identities for review.
5. **Prove repeatability.** Check interrupted transfers, damaged archives, unsafe paths, bad CSV headers, duplicate members, unsupported schema, revised matches and unchanged reruns. Use isolated, labelled test fixtures. A provider and match ID identify one logical match. Identical content is a repeat. Preserve new revisions and flag changed bytes at equal revision or revision regression. Cross-provider matches require evidenced identity mapping.
6. **Report coverage and resource cost.** Produce an inventory by competition, original season, category and format with observed dates, entities, missing fields, unknowns, revisions and rejection counts. Use the [coverage rules](global_coverage.md#reports-after-approved-acquisition). Mark legal-ball and scoring totals pending until applicable rules are validated. Measure elapsed time, CPU, peak RAM, expanded bytes, cache and disk peaks. Keep these separate from catalogue claims.

## Incremental strategy after expansion approval

Cricsheet publishes recently added and recently played windows of 2, 7 and 30 days. Prefer overlapping **added** windows matched to elapsed time since the last successful run. A late historical addition can be missed by a played-date window. Neither listing guarantees every correction or withdrawal. Compare member hashes with periodic full snapshots and after gaps beyond the available windows. Investigate absences before removing any previously accepted match. Keep one immutable original per unique payload with references from each observation. Use the [correction rules](architecture.md#what-happens-on-a-retry) when publishing later layers.

The principal open decision is pilot authorisation. Gaps in live-feed rights, tracking, auction prices and league rules constrain later deliverables. They do not prevent the historical pilot.

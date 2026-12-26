# Phase 3 readiness and approval checklist

**26 December 2026 · Phase 3B published and physical Bronze files verified locally.** [Acceptance evidence](phase3b_acceptance.md) covers WPL and four Register files. Phase 3C has not started. Further acquisition and publication require separate approvals.

The [offline catalogue](../README.md#browse-bronze-offline) maps 92 directly readable pilot files to their sources. Keep the pilot copies bounded. Use the [single extraction design](architecture.md#medallion-storage) for expansion. Phase 3C.1 is ready for a separate scope decision only. Before any new retrieval, verify a bounded source, rights, format, schedule, competition and gender keys, overlapping IDs, revisions and resource headroom. The current WPL validator and per-command snapshot verification have only been measured on this pilot.

## Phase 3C decision

**Combined acquisition is blocked for Phase 3C.** Keep the 2 GiB ZIP limit in place. The 25 December Phase 3A HEAD observation of 151,351,872 bytes gives a planning baseline of 144.34 MiB compressed. Applying the measured WPL ratio of 19.83× suggests about 2.79 GiB extracted, above the current 2 GiB ZIP cap. This is an estimate. Different formats, longer matches, revisions and notices can change the ratio. No global archive was retrieved during the pilot.

After separate approval, first verify the availability and permissions of each proposed competition or calendar-year archive. Retrieve bounded archives serially, measure actual expansion and validate each format separately. Retain original season labels across year boundaries and competition changes. Reconsider a combined baseline only with evidence that it fits. Check size, member count, schemas, ZIP layout, private staging, temporary copies, remaining 55 GiB budget and 20 GiB disk reserve each time. Require 2 GiB available RAM beyond the worker. Keep security limits in force. Avoid simultaneous overlapping bulk requests. Reconcile membership across archives and the pilot before reporting new coverage.

Use provider and match ID as the logical identity. Link identical digests to all observations once. Preserve new payloads and superseded versions. Flag changed content at the same revision, revision regressions and possible withdrawals for adjudication. Never infer cross-provider identity solely from names. Resolve the [alias-count discrepancy](phase3b_acceptance.md#identity-and-remaining-gaps) before claiming Register completeness. The WPL-specific checks and source allowlist must be reviewed before accepting other formats.

## What has been verified

- [x] The [environment review](native_acceptance.md#final-migration-review) confirms the pinned Python runtime, package integrity, offline recovery and HTTPS connectivity.
- [x] Reviewed [Cricsheet downloads](https://cricsheet.org/downloads/), [coverage](https://cricsheet.org/coverage/), [known omissions](https://cricsheet.org/missing/), [JSON 1.3.0](https://cricsheet.org/format/json/), [Register](https://cricsheet.org/register/) and [licensing](https://cricsheet.org/licensing/). Use ODC-By 1.0 for JSON and the Register. Retain notices, source links and attribution. Recheck before retrieval and display.
- [x] [Header observations](data_sources.md) support an initial estimate of **1,807,391 bytes** for the WPL ZIP and four CSVs combined. The full JSON ZIP and those CSVs would total **152,670,097 bytes** at those sizes. These are transfer estimates. Expansion, indexes, revisions and shuffle space are unknown.
- [x] [Competition targets](global_coverage.md) and [microdata fields](microdata_availability.md) are mapped. The catalogue can change. Only the five pilot inputs have measured coverage.
- [x] Phase 3A checks cover [nine configured endpoints](data_sources.md#phase-3a-source-configuration), simulated transfers and recovery, ZIP safety, [manifests](data_dictionary.md#acquisition-manifest) and repeatability. See [test evidence](project_progress.md#phase-3a-verification). Online tests exercise connectivity only.

## Decisions and order

- [x] **Ranjit approved the Phase 3B pilot.** Limit the first run to WPL JSON, the four Register files, manifests and a measured inventory. Keep the original files intact from the first retrieval. Phase 4 formalises Bronze processing.
- [x] **Validate the pilot.** Review permissions, costs, filesystem access, ignored paths, tests and the evidence below. Report discrepancies before any expansion.
- [ ] **Ranjit separately approves expansion.** Use bounded verified sources while combined acquisition is blocked. Reconcile the earlier pilot by member ID and digest. Use competition archives for bounded repairs or when a combined run cannot fit. A year archive may straddle two cricket seasons. No separate season-series archive was verified.
- [ ] **Ranjit approves further phases individually.** GitHub publication is independent of all of these decisions.

## Photograph enrichment boundary

The current WPL and Register pilot excludes photographs. Its transfer estimates exclude media. The [photograph workflow](architecture.md#photograph-enrichment) can follow within Phase 3 when explicitly included in scope. Complete these checks before image retrieval.

- [ ] Verify stable subject IDs and resolve namesakes, historical aliases and changed grounds. Check [per-file rights](data_sources.md#photograph-sources) and required attribution.
- [ ] Agree on byte and pixel limits, rate limits, retry policy, storage headroom and permitted thumbnail sizes. Confirm asset paths are ignored. Evaluate Pillow only if needed and approved.
- [ ] Test missing, ambiguous, restricted, damaged, duplicate and revised files in isolation. Require repeatable manifests and [coverage reporting](business_requirements.md#photograph-coverage). Keep missing imagery independent of scoring and acquisition success.

## Phase 3B pilot design and exit evidence

After approval, use explicit `refresh=True` for each new WPL and Register observation. A local cache hit cannot establish upstream freshness. Identical bytes share an object. Changed bytes create a distinct object. Record all five IDs together and keep the preceding complete snapshot if any refresh fails. On restart verify the intended observation IDs before reusing work. Follow [recovery instructions](architecture.md#limits-and-recovery).

Use the [bounded runner](../README.md#wpl-pilot) for acquisition and validation. The Phase 3A catalogue planner remains offline.

1. **Preflight.** Use one Python worker with a proposed 0.5 GiB total target. Check `free -h`, `df -h . /tmp`, swap activity and ignore rules. Retain at least 2 GiB available memory and 20 GiB disk, with a proposed 55 GiB additional storage cap. Stage on the project filesystem. Keep credentials and logs private.
2. **Acquire safely.** Use approved HTTPS hosts and exact paths, certificate checks, bounded connect/read timeouts, retry limits, backoff and provider retry instructions. Reject unexpected redirects. Limit actual streamed bytes independently of headers. Use a private partial file. The framework restarts interrupted requests from byte zero. Record HTTP failures without secrets.
3. **Verify original bytes.** Compare a provider checksum if offered. Otherwise retain a locally computed SHA-256 for change detection and label its origin. Check ZIP structure, member CRCs, per-member hashes and sizes. Set finite caps on member count, total and individual expanded bytes, compression ratio and streamed output before processing. Reject absolute paths, traversal components, drive prefixes, backslashes, links, special files and duplicate normalised names. Prefer bounded member reads over extraction. Quarantine malformed inputs with reason and source pointer. Atomically publish validated files on the same filesystem.
4. **Record one retrieval and its members.** Include run ID, provider, sanitised URL, UTC start and completion, status, validators, bytes, SHA-256, licence URI and notices. For each member keep original name, provider match ID, revision, created date, schema version, digest, linked register snapshot and disposition. Preserve original nested and optional fields, unknown keys, position and source-specific metadata. Flag unsupported schemas and identities for review.
5. **Prove repeatability.** Check interrupted transfers, damaged archives, unsafe paths, bad CSV headers, duplicate members, unsupported schema, revised matches and unchanged reruns. Use isolated, labelled test fixtures. A provider and match ID identify one logical match. Identical content is a repeat. Preserve new revisions and flag changed bytes at equal revision or revision regression. Cross-provider matches require evidenced identity mapping.
6. **Report coverage and resource cost.** Produce an inventory by competition, original season, category and format with observed dates, entities, missing fields, unknowns, revisions and rejection counts. Use the [coverage rules](global_coverage.md#reports-after-approved-acquisition). Mark legal-ball and scoring totals pending until applicable rules are validated. Measure elapsed time, CPU, peak RAM, expanded bytes, cache and disk peaks. Keep these separate from catalogue claims.

## Incremental strategy after expansion approval

Cricsheet publishes recently added and recently played windows of 2, 7 and 30 days. Prefer overlapping **added** windows matched to elapsed time since the last successful run. A late historical addition can be missed by a played-date window. Neither listing guarantees every correction or withdrawal. Compare member hashes with periodic full snapshots and after gaps beyond the available windows. Investigate absences before removing any previously accepted match. Keep one immutable original per unique payload with references from each observation. Use the [correction rules](architecture.md#what-happens-on-a-retry) when publishing later layers.

The next decision is bounded Phase 3C scope. No approval for expansion, photographs or Phase 4 is implied.

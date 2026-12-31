# Project progress

[Corrective cycle 3](#corrective-cycle-3) · [Current coverage](#what-works-now) · [Roadmap](#development-roadmap) · [Decisions](#decision-log) · [Earlier audits](#audit-evidence)

## Corrective cycle 3

At `05aa8df`, 16 isolated tests reproduced the two failures. The corrections keep the version 3 release format. Phase 5 still needs separate approval.

- **F4.2** Builds and verification now check each distinct profile snapshot referenced by a committed release. A missing, damaged or linked historical file stops the run. Versions 1 and 2 use the full checksum to locate the immutable file. Shared snapshots stay in place.
- **F6** Bronze tracks the SQLite directory and checks for unexpected journal, WAL and SHM files before publication and at the end of reading. A process termination test left a real rollback journal. Bronze preserved it and the writable inventory recovered the original records. Follow the [recovery steps](testing.md#process-bronze-offline). External writers must still stay stopped.

All 659 existing cases and 24 new cases passed in 20.10 seconds, including both HTTPS checks. The 25,241 data files kept their fingerprints. All 144 batch references and three profile replays matched. The 23,661 matches, 11,904,372 deliveries and restrictions on 4,957 matches were unchanged.

An initial corrective replay took 83.20 seconds before the final version check was added. The table compares two runs per finished version using the same private files. Each run verified Bronze, read every match, compared the analytical restrictions and replayed the historical releases.

| Version | Replay times | Peak memory |
| --- | --- | ---: |
| Before simplification (`b1d9995`) | 83.95 s, 83.22 s | 211,044 KiB |
| Before cycle 3 (`05aa8df`) | 84.86 s, 84.52 s | 210,784 KiB |
| Cycle 3 | 84.23 s, 83.37 s | 210,972 KiB |

The earlier 78.01-second replay did not repeat. The final processor checks took 56.77 and 55.69 seconds within the replays. CPU use was 79% and 78% of one core. This small sample cannot establish the cause of the original timing difference.

## Project simplification

The [command guide](testing.md) covers one setup script and three Python entry points. Data paths and release hashes are unchanged. The [earlier audit records](#audit-evidence) remain in Git.

Tracked files fell from 130 to 60. The independent scoring checks, network policies, decoder and recovery code stay separate. The source permissions table has its own guide. Use the new command names in saved jobs.

- All 637 original cases and 646 assertions matched after accounting for renamed functions and commands. The full suite passed 659 tests in 19.28 seconds, including both HTTPS checks and 22 new command tests.
- Twelve offline commands returned identical output. The setup script and isolated decoder retained their original bytes. The package lock, cached archives and dependency checks passed.
- `verify.py all` reproduced the release in 384.32 seconds at 88% CPU and 273,944 KiB peak memory. The lowest one-second sample showed 3.66 GiB available RAM. About 89 GiB of disk space remained free.
- All 25,241 private files retained their fingerprints. Replay checked 144 batch references and the profile snapshots for all three releases. Every eligibility field matched, including the restrictions on 4,957 matches.

| Read-only workload | Before | After | Peak memory before and after |
| --- | ---: | ---: | --- |
| Bronze verification on the same checkout | 55.01 s | 55.80 s | 174,388 and 175,108 KiB |
| Verified match reader, reconciliation and replay | 78.01 s | 83.68 s | 210,560 and 210,516 KiB |

These are single runs. Processor CPU use was 84% before and 83% after. The longer replay used 79% of one CPU, compared with 81% before. Neither run wrote data.

## Phase 4 Bronze processing

The [offline processor](testing.md#process-bronze-offline) prepared 48 batches for the approved snapshot. The 24,138 memberships represent 23,661 match versions and 477 overlaps. All 11,904,372 delivery records stayed in their original files. The 1988 reference remains separate.

Verified all four Register files, 14,137 roster players, 60 other participants and 598 venues. Checked 29 portraits, 133 stadium views and 29 player previews. No image files entered Silver or Gold.

Compared every batch row with the historical manifest. All 4,955 warning records, 2,852 missing-field flags and [analytical restrictions](#phase-3f-final-collection-audit) matched. No inputs needed quarantine. The original processor pinned this release. The correction below supersedes its verification procedure. Phase 5 remains blocked.

### Original version 1 results

The [collection checks](testing.md#final-collection-audit) passed. All 25,091 pre-existing data files kept the same paths, file identities, sizes, modification times, permissions and SHA-256 checksums. The 49 new private manifest files used 17,449,513 bytes. No raw data was copied. The release checksum was `f5a93f24e544116671279c9687100614fad9e4625f6192bd3ace9d572a18866d`.

| Offline run | Seconds | CPU | Peak memory |
| --- | ---: | ---: | ---: |
| Full schema check | 122.63 | 90% | 172,136 KiB |
| Repeat | 48.34 | 84% | 172,216 KiB |
| Read-only verification | 49.82 | 83% | 171,876 KiB |

All three returned the same checksum. The last two left every manifest unchanged. The checkout used 4.74 GiB of 55 GiB. Free disk was 88.51 GiB. Available memory stayed above 3.02 GiB in one-second samples. Additional cost was ₹0.

All 34 package archives and installed builds passed verification. The [full suite](testing.md#test-the-environment) passed 538 tests in 13.26 seconds with both HTTPS checks enabled. The 23 new tests include recovery, corrupt files, competing revisions, identity restrictions and resource checks.

### Engineering corrections · 31 December 2026

Reproduced the audit failures on isolated fixtures at `2df7193`. [Version 2](data.md#approval-and-revision-history) fixes the processing checks. Phase 5 remains blocked.

| Finding | Evidence after correction |
| --- | --- |
| F1 · Recovery | Eight child processes exited at publication or cleanup boundaries. Each restart verified the stage and finished without stray links. The directory sync order passed. Hardware power loss was not tested. |
| F2 · Membership | New tables reject null keys. Read-only checks rejected missing, duplicate, extra, null and conflicting links in older tables. |
| F3 · Archive metadata | Verified counts, expanded sizes, Register references and notice hashes against the ZIPs. Rejected altered and oversized summaries. |
| F4 · Revisions | An unapproved input or validation version stopped before batch publication. A reviewed synthetic revision reused the unchanged batch and retained both releases. |
| F5 · Optional fields | Rejected malformed officials, missing-field declarations and nested values. All 23,661 real files passed the revised checks. |
| F6 · Concurrent changes | Rejected changes to content, file identity and presence. A [verified reader](testing.md#read-a-verified-release) detected a replacement before returning the affected bytes. Other writers must respect the lock. |
| F7 · Photo decoding | Deferred caching. The audit measured 19.27 seconds of decoding. Keep the full check until cached results can be safely invalidated. |
| F8 · Tests | Replaced the stubbed source and profile steps with local ZIPs, Register files, manifests and SQLite records. The network fixture supplies synthetic responses. |

An independent read of the archives, Bronze files and 48 batch manifests found no differences. All 4,957 matches with a warning or scoring hold retained their restrictions. All 25,091 original files kept the same fingerprints. The 162 photographs and 29 previews matched. Version 1 remains available as evidence. Version 2 added 17,449,646 bytes of private metadata.

The new release SHA-256 is `a42e7a0805d9839aaf3a438912a67d22e5843d7810bf58ba6c722e3d9c8c0623`. The initial build and both final checks produced this hash. The repeat and read-only checks left all files in both releases unchanged.

| Run | Seconds | CPU | Peak memory |
| --- | ---: | ---: | ---: |
| Initial validation | 137.61 | 88% | 172,364 KiB |
| Repeat | 53.23 | 83% | 172,180 KiB |
| Read-only verification | 51.95 | 85% | 172,476 KiB |

All 590 tests passed in 15.73 seconds with HTTPS enabled, including 52 added cases. All 34 locked builds and package checksums passed. The checkout used 4.76 GiB of 55 GiB. Free disk was 88.46 GiB and sampled available RAM stayed above 3.77 GiB during processing. Cost was ₹0.

### Corrective cycle 2 · 31 December 2026

The re-audit of `598de88` found gaps in the earlier checks. Version 3 keeps the same approved history and version records. Phase 5 remains blocked pending approval.

| Finding | Previous behaviour and verified correction |
| --- | --- |
| F1 | A retry skipped the parent of a newly created directory. It now syncs that parent again. All 14 isolated process kills around file and directory syncs recovered. Hardware power loss remains untested. |
| F2 | One match could appear in two annual archives. The processor now requires one distinct calendar year across all observations. Same-year revisions and competition overlaps passed. All 24 membership corruption cases were blocked. |
| F3 | An invalid 200,000-byte detection time passed. The processor now bounds the fields in SQLite and checks the exact UTC format. Summary sizes of 16,384 bytes passed and 16,385 failed. |
| F4.1 | A newer revision left an interrupted batch behind. Four process kills at batch and release boundaries preserved committed batches. Unfinished promotions went to private quarantine. Unknown final batches blocked the build. |
| F4.2 | Updating live profiles broke old references. All three releases replayed the same checked profiles from [immutable metadata](data.md#bronze-processing). A changed synthetic revision reused the unchanged portrait list. |
| F5 | Invalid teams, decisions, mixed margins and empty reviews passed. These cases now fail. All real matches passed, including six method-based wins without margins and two technical review failures. |
| F6 | Added receipts and substituted directories escaped final checks. Isolated changes now stop publication or reader completion. A further test caught a substituted cleanup folder. Cleanup now uses the verified directory handle and leaves unrelated files alone. |
| F7 | Image caching remains deferred. Every run still checks the full media. |

The full suite passed 637 tests in 17.11 seconds, including 47 new cases and both HTTPS checks. The first sandbox run could not resolve the two host names. The network-enabled run passed. All 34 installed builds and cached archives passed the lock checks.

The [verified reader](testing.md#read-a-verified-release) returned 23,661 distinct matches and 11,904,372 deliveries. All eligibility fields matched the historical manifest. The 4,955 warned matches and three scoring holds overlap once, leaving 4,957 distinct affected matches. The two disputed rosters and two over-level holds remain in place. All 48 batches in each of the three releases matched their checksums.

All 25,091 original files and the 98 files in versions 1 and 2 retained their paths, file identities, sizes, modification times, permissions, link counts and SHA-256 checksums. Version 3 added 52 private metadata files totalling 28,172,400 bytes. The build, repeat and final read-only check returned `116de45b53590099e620086ca8acc587d584f759dfb584a1db677bd1e1a44e20`.

| Offline run | Seconds | CPU | Peak memory |
| --- | ---: | ---: | ---: |
| Initial validation | 136.10 | 90% | 175,344 KiB |
| Repeat | 53.10 | 86% | 175,168 KiB |
| Final read-only verification | 53.85 | 84% | 175,636 KiB |
| Verified reader and reconciliation | 75.54 | 83% | 210,472 KiB |

The checkout used 4.78 GiB of 55 GiB. Free disk was about 88.38 GiB. One-second samples during repeat, reconciliation and final checks showed at least 4.08 GiB available RAM. The initial build had no continuous memory sampling. Cost was ₹0.

## Player preview migration

Moved 29 JPEG thumbnails (174,284 bytes) to `data/previews/players/`. Every filename, file identity and SHA-256 checksum matched. The 162 approved Bronze photos stayed in place. The stadium preview folder is empty. Removed 18 empty legacy folders and the unused Silver image path after verification.

Updated 14 private manifests, reports and galleries. The current galleries display previews and link to the original files. The original approval gallery remains evidence. The [offline checks](testing.md#final-collection-audit) reproduced the historical records, both photo releases and the combined preview checksum. The migration took 0.75 seconds and used 112,016 KiB of peak memory. A repeat plan found no pending changes.

A synthetic test hit the disk reserve on the temporary filesystem. The fixture now isolates that check. Production limits are unchanged. All 515 tests passed with HTTPS in 9.13 seconds. No new downloads or phase changes.

## Phase 3F final collection audit

**Conditional pass · 30 December 2026.** The local snapshot passed the collection checks. Keep the original files private and carry every restriction forward.

- **History.** All 28 archives (26 calendar years plus WPL and The Hundred) and four Register files matched their receipts. The 24,138 archive memberships include 477 identical overlaps. The 23,661 distinct matches contain 11,904,372 deliveries with unique IDs. The 1988 final adds one reference only. Exclude it from score and delivery totals.
- **Players.** Of 14,137 roster IDs, 7,320 link to profiles, 220 await identity review and 6,597 lack a link. Keep 60 other participants and 1,493 officials without playing roles separate. The 29 portraits cover 0.205% of the roster. Use placeholders for 14,108 players.
- **Venues.** The 550 match venues include 280 linked profiles and 127 views of 85 grounds (15.45%). Across all 598 Register venues, 300 profiles link and 133 views cover 90 grounds (15.05%). Only 84 profiles have capacity claims and 44 have opening claims. Preserve unknown values.
- **Images.** All 162 photos have distinct source pages, file hashes and verified credits. We compared 29 saved player thumbnails and regenerated 133 stadium previews in memory. The combined preview checksum matched on repeat. Stadium galleries display the licensed files directly.
- **Limits.** Keep the 4,955 matches with warnings identifiable. Of all matches, 2,852 declare missing fields. Keep two roster disputes, three scoring cases, two over issues and the Register alias discrepancies open. Do not infer 499 unnamed substitutes or fielders for 4,018 run-outs. Keep official status under review. Apply the [record-level holds](data.md#analytical-eligibility).
- **Rights and coverage.** The released catalogue leaves gaps, including 388 withheld matches. Keep the combined archive, unreviewed formats, ESPNcricinfo photos and 13 permission-dependent sources blocked. This audit reused cached evidence and made no new access or licensing determination.

[Offline checks](testing.md#final-collection-audit) passed from `dd27425`. SQLite integrity, foreign keys, 1,026 mapped files, all 34 dependency builds and archive hashes, Git exclusions and local documentation links passed. All 505 tests passed in 8.33 seconds with HTTPS enabled, including eight new tests. The first network approval timed out before the suite ran. The retry passed.

The largest measured process used 273,676 KiB of memory during historical reconciliation (62.30 seconds, 89% of one CPU). The checkout used 4.72 GiB of 55 GiB. About 88.6 GiB disk and at least 3.5 GiB RAM were available at the five main verifier starts. The required reserves are 20 GiB disk and 2 GiB RAM. Additional cost was ₹0.

## Earlier checks

**[Phase 3D.2](sources.md#player-photo-coverage) passed with limits.** Four new portraits bring coverage to 29 players. The offline check reproduced the manifest, report and gallery in 28.11 seconds at 77% of one CPU and 229,724 KiB peak memory. The four files and thumbnails added 852,682 bytes. The checkout used 4.72 GiB with 88.7 GiB free. Live peak memory was not measured.

The first build stopped because four older exclusions kept their URLs in transfer receipts. The reader now checks those receipts. A new test needed private directory permissions to reach the rejected-file check. With that fixture fixed, all 497 tests passed with HTTPS in 12.44 seconds. Dependency checks passed. The original 25 portraits, 133 stadium photos, 23,661 match hashes and four Register files verified offline. No spending or publication.

**Phase 3E passed with limits.** The local checks passed. Some records remain incomplete or restricted. The final collection audit above covers this snapshot.

## What works now

| Local evidence | Verified result | Limit |
| --- | --- | --- |
| [Cricsheet history](#evidence-phase3c2_acceptance) | 23,661 matches, 11,904,372 delivery attempts and 23,665 readable dataset files | Released catalogue only. The combined archive is blocked. |
| [Historical review](#evidence-phase3c6_acceptance) | One more match confirmed by a reference, giving 23,662 identities | No extra scorecard or deliveries. Exclude the reference from statistics. |
| [Players](sources.md#player-photo-coverage) | 14,137 roster IDs, 7,320 linked profiles and 29 approved portraits | 14,108 players need placeholders. |
| [Grounds](#evidence-phase3e_acceptance) | 598 Register IDs, 300 linked profiles and 133 photos for 90 venues | 31 venues have several views. 508 have none. |

See the [verification commands](testing.md) and [dated test records](#evidence-progress). Git excludes private evidence.

## Historical sequence

These steps belong to Phase 3. An earlier pilot’s counts describe its own inputs. Do not add them to later totals.

| Step | Work and evidence | Result |
| --- | --- | --- |
| 3A | [Offline planner and security fixes](#evidence-phase3a_security) | Controlled transfers and archive tests |
| 3B | [WPL JSON and four Register CSVs](#evidence-phase3b_acceptance) | 88 matches and four CSVs |
| 3C.1 | [2001, 2003 and all-gender Hundred pilot](#evidence-phase3c1_acceptance) | 618 matches including WPL |
| 3C.2 | [26 calendar archives](#evidence-phase3c2_acceptance) | 477 identical overlaps counted once |
| 3C.3 | [Quality audit](data.md#scoring) | Accepted with scoring and identity restrictions |
| 3C.4 | [Historical source research](#evidence-phase3c4_acceptance) | Conditional pass. No blanket permission to download. |
| 3C.5A | [Wikidata pilot](#evidence-phase3c5a_acceptance) | Ten items, including one confirmed reference |
| 3C.5B | [Permissions](#evidence-phase3c5b_acceptance) | 13 sources still require permission |
| 3C.5C | [Additional acquisition review](#evidence-phase3c5c_acceptance) | No new imports |
| 3C.5D | [Competition and series checks](#evidence-phase3c5d_acceptance) | Reproducible inventory with provisional groups |
| 3C.6 | [Reconciliation](#evidence-phase3c6_acceptance) | Conditional pass. Keep record-level restrictions. |
| 3D and 3D.1 | [Profiles](#evidence-phase3d_acceptance), [portrait expansion](#evidence-phase3d1_acceptance) and [final review](sources.md#player-photo-coverage) | Conditional pass. Coverage remains partial. |
| 3E | [Stadium profiles and photos](#evidence-phase3e_acceptance) | Conditional pass. All 12 approved samples preserved. |
| 3D.2 | [Four more jersey portraits](sources.md#player-photo-coverage) | 29 licensed portraits. Earlier snapshots preserved. |
| 3F | [Final collection audit](#phase-3f-final-collection-audit) | Conditional pass. Keep scoring and identity holds. |

## Before expanding coverage

Review [permissions](sources.md#historical-source-permissions), [known gaps](sources.md#historical-coverage), [resource limits](setup.md#native-resource-plan) and [the acquisition checks](#evidence-phase3_readiness).

Use the [calendar-year verifier](testing.md#calendar-year-history) before relying on counts. Keep the 2 GiB ZIP limit and all security controls. Never infer a new match from a count difference.

The [scoring restrictions](data.md#scoring) and [identity holds](data.md#identity-readiness) still apply.

Keep results with warnings separate from unrestricted results. A photo cannot resolve a disputed identity.

## Development roadmap

Phases 1 and 2 are complete. Phase 3 passed with limits. Phase 4 preserved those limits. Phases 5–15 are planned. Each phase requires approval and evidence before the next one can start.

| Phase | Objective | Exit evidence |
| --- | --- | --- |
| 1 · Complete | Requirements and feasibility | Clean starting state, VM audit, rights review, proposed architecture, working agreements and roadmap |
| 2 · Complete | Establish a reproducible local runtime | Native acceptance passed with pinned builds, offline rebuild, repeat setup and HTTPS tests |
| 3 · Conditional pass | Acquire licensed historical data | [Final audit](#phase-3f-final-collection-audit) verified history, provenance, identities and photographs. Keep all analytical restrictions and placeholders. |
| 4 · Corrective cycle 3 | Preserve Bronze inputs | [Verified batches](#phase-4-bronze-processing), provenance, image manifests, repeat runs, interrupted jobs, duplicate and damaged-input tests |
| 5 | Validate Silver history | Local Spark and Delta read/write and correction tests, resolved identities and a quality report with quarantine counts. Validate photo links, duplicates and thumbnails |
| 6 | Publish Gold and MySQL reports | Reviewed grain, keys and indexes, transactional load, reconciled team-season report and repeat-run evidence. Publish verified image metadata and coverage |
| 7 | Stream real records | Isolated replay topic, KRaft and Structured Streaming restart, correction, duplicate and latency tests. Authorized feeds only if available |
| 8 | Schedule workflows | Compatible isolated metadata store, resource-tested Airflow tasks, dependencies, retries, backfills and failure visibility |
| 9 | Analyze performance | Verified player, team, matchup, scouting and venue metrics with denominators and coverage filters |
| 10 | Evaluate models | Chronological baselines, held-out metrics, reproducible artifacts and documented unavailable targets |
| 11 | Support squad selection | Licensed costs and rules, feasibility checks, alternatives and baseline comparison, or explicit evidence of missing inputs |
| 12 | Serve FastAPI | Documented player, match, analytical, prediction, recommendation and optimisation endpoints with validation, pagination, mode labels and timing tests. Serve approved thumbnails and credits |
| 13 | Deliver unified dashboards | Plotly Dash navigation and player and stadium photographs with credits and placeholders, Apache Superset historical BI reconciled to MySQL, Grafana OSS live or replay views and monitoring |
| 14 | Deploy locally on Ubuntu | NGINX integration, Docker Compose profiles, GitHub Actions CI, end-to-end offline and security tests, recovery drill, resource and latency benchmarks and a repeatable interview demonstration |
| 15 | Prepare handover | Reproducible demo, README, architecture and lineage diagrams, dictionary, report, résumé, presentation, interviews, limitations and next steps |

See the [decision log](#decision-log) and [archive](#audit-evidence) for approvals and test evidence. Publication always requires separate approval.

## Decision log

Decisions began on 19 December 2026. A proposal still needs approval. Entries describe the decision at that time. See [current progress](progress.md) for implementation status.

### Repository and first design

| ID | Status | Decision and reason | Revisit when |
| --- | --- | --- | --- |
| D01 | Applied | Develop on the existing empty `main`. The direct workspace instruction supersedes the earlier orphan-branch proposal. GitHub HEAD, local HEAD and the tracking ref agreed before edits. Preserve history and leave the backup alone. | Ranjit explicitly changes branch policy. |
| D02 | Applied | Commit locally after a scoped review. Keep all pushes approval-only. The GitHub branch metadata reported `protected: false` for main. No server-side policy was changed. | Before any approved push, check main again and stop on divergence. |
| D03 | Applied | Exclude private settings, source data, models, binary archives, checkpoints and service state from version control. Keep the repository focused on reproducible code and documentation. | New runtime directories or file formats appear. |
| D04 | Superseded by D11 | Ubuntu 24.04 LTS was the proposed replacement guest because Ubuntu 18.04 is outside standard maintenance. | Retained to explain the original Phase 1 recommendation. |
| D05 | Proposed | Use Cricsheet JSON and registers with attribution. Validate WPL first. See D14 and D24 for expansion. | A measured pilot shows its actual resource use, completeness and gaps. |
| D06 | Proposed | Keep original files immutable, use local Spark and Delta for validated rows, and publish compact summaries into MySQL Community. Run resource-heavy stages sequentially. | Query plans, observed resource use or recovery tests justify a change. |
| D07 | Proposed | Use clearly labeled historical replay for the first streaming demo. Free API evidence is insufficient for sustained delivery-level ingestion, archiving and display. | A provider confirms ₹0 access, permitted uses, coverage and a measured update cadence. |
| D08 | Proposed | Delay auction predictions and optimized recruitment until licensed prices, roles, eligibility and dated rules exist. Do not infer costs from performance. | Adequate data supports chronological evaluation and constraint checks. |
| D09 | Proposed | Introduce Airflow, streaming services, ML and dashboards after a reconciled historical report. Use scoped environments and service profiles. | Each phase fits the measured native workload budget. |

### Environment and data scope

| ID | Status | Decision and reason | Revisit when |
| --- | --- | --- | --- |
| D10 | Applied, Phase 2 | Use the existing Miniconda executable to provision a local Python 3.12.16 environment from 34 pinned conda-forge builds. Package compatibility was verified on glibc 2.27. | Native rebuild verified in D12. Preserve the original guest. |
| D11 | Applied | Use the existing native Ubuntu 26.04.1 LTS dual boot for development through Phase 2. Root measured 137 GiB. Preserve the VM and the original main-only handoff. | Phase 3 and publication each need approval. |
| D12 | Applied | Install checksum-verified Miniconda 26.10.0 per user approval. Use the unchanged lock and override default channels in the creation command. The unmodified client requested unrelated terms. | Recheck the [acceptance evidence](#evidence-native_acceptance) after a dependency or host change. |
| D13 | Planning limits adopted | Reserve 20 GiB disk and 2 GiB available RAM. Start with a 55 GiB additional storage budget. D19 supersedes the former Windows reporting proposal. | Measure each [workload](setup.md#native-resource-plan) within the same reserves. |
| D14 | Applied to scope | Record durable requirements in [PROJECT_CONTEXT.md](../PROJECT_CONTEXT.md) and current evidence in progress. WPL is a pilot for all permitted competitions. Preserve raw microdata. Separate K-means peer groups and cosine replacement recommendations. | Require approval for the pilot and separate approval for expansion. |
| D15 | Applied | Preserve pinned builds and the MD5 lock. Bind the lock and exact archives to an independently verified SHA-256 list. Use a fresh private cache and offline Conda creation to avoid reusing extracted content. | Recheck published metadata and repeat negative and recovery tests whenever the lock or installer changes. |
| D16 | Superseded by D24 | Prefer one combined baseline after the pilot, overlapping recent additions and periodic full reconciliation. Use targeted archives for bounded trials and repairs. | Reassess after measuring overlap, omissions, corrections and actual disk use. |
| D17 | Requirements approved, implementation pending | Seek worldwide [player and venue photographs](architecture.md#photograph-enrichment) at ₹0. Keep files on disk, source rights and verified entity links in MySQL. Use placeholders for gaps. | Before acquisition, confirm per-file permissions, identity and remaining storage. Assess Pillow only in an approved implementation phase. |

### Acquisition and local deployment

| ID | Status | Decision and reason | Revisit when |
| --- | --- | --- | --- |
| D18 | Applied in Phase 3A | Use standard-library HTTPS and ZIP handling, a [reviewed catalogue](sources.md#phase-3a-source-configuration), offline CLI and single writer. Publish digest-named originals and [outcome records](data.md#acquisition-manifest) separately. Keep the existing lock. | A hard stop can leave a valid orphan. Recheck bytes on restart and require a successful manifest before use. Review archive limits, permissions and measured resources before the separately approved Phase 3B pilot. |
| D19 | Approved design · 25 December 2026 | Complete deployment on Ubuntu at ₹0. Plotly Dash owns navigation, Apache Superset queries MySQL for historical BI and Grafana OSS monitors streams. Replace the Windows transfer with local reporting. Use FastAPI, Docker Compose and GitHub Actions. | Validate the [NGINX routing proposal](architecture.md#unified-local-website), metadata persistence, access controls and full offline interview performance in Phases 13–14. Cloud deployment is optional and requires separate approval. |
| D20 | Applied in Phase 3A correction | Require complete bounded ZIP and HTTP streams, a single deadline and an exclusive Linux workspace lock. Schema 3A.2 distinguishes retrieval, reuse and failure. | Recheck [compatibility limits](#evidence-phase3a_security) on Python or provider changes. Reconcile uncertain publications before restart. |
| D21 | Applied in Phase 3B | Restrict execution to five reviewed sources. Preserve the publisher’s bounded root licence alongside the README. Publish a read-only local [inventory](data.md#pilot-inventory) with original-name hard links, independently verified member bytes and separately counted Super Overs. | Recheck rights, pilot-specific assumptions, alias gaps and [expanded size](#evidence-phase3_readiness) before any expansion. Preserve prior complete sets after failure. |
| D22 | Extended by D23 · 26 December 2026 | Use [readable Bronze keys](architecture.md#medallion-storage) over immutable acquisition files. One read-only catalogue per observation set avoids a second dataset and writable aliases. Browse by first playing year, keep original seasons and revisions. Retain descriptive module names. | Rebuild missing metadata offline after verifying originals. Check overlap, category keys and batch performance before expansion. Never replace conflicting evidence. |
| D23 | Applied · 26 December 2026 | Provide [direct Explorer access](testing.md#browse-bronze-offline) with separate read-only pilot copies. The 8.61 MiB allocation keeps immutable sources independent of editor changes. Detect conflicts and regenerate only missing copies. | For expansion, keep archives and one verified extraction per distinct version. Preserve the pilot's existing provenance. |
| D24 | Applied · 26 December 2026 | Restrict [Phase 3C.1](#evidence-phase3c1_acceptance) to 2001, 2003 and one all-gender Hundred archive. Prefer bounded yearly batches over the combined archive. Reuse immutable ZIPs and publish one readable extraction per new member version. Use a local JSON inventory for this sample. | See D26 and D27 for the [year plan](#evidence-phase3c2_plan), index, overlap, competition routing and format rules. |
| D25 | Applied · 26 December 2026 | Derive event IDs from positions and keep revisions separate from schema numbers. Accept observed decimal text counts for miscounts with explicit warnings. Suppress ambiguous versions. Retain the initial report and version the corrected catalogue. | On unsupported schema, disputed identities, source changes or conflicting versions, inspect originals and revalidate before use. |

### Global history and source permissions

| ID | Status | Decision and reason | Revisit when |
| --- | --- | --- | --- |
| D26 | Applied · 27 December 2026 | Use [one private SQLite index](data.md#calendar-year-index) for Cricsheet memberships, versions, decisions and per-archive transactions. Keep ZIPs, pilot evidence and complete readable members separate. | Replaying every prior archive for every new year would multiply work. Recheck each input once per run. Restore from verified archives after interruption or a reviewed rule change. Keep MySQL for the later warehouse. |
| D27 | Applied · 27 December 2026 | Group international T20 and IT20 for browsing. Preserve source types and West Indies identifiers. Flag unnamed substitutes, zero leg-byes and conflicting roster assignments. | Preserve balanced events and hashes. Withhold disputed player attribution until reviewed. Interpret warnings and missing fields before analytics. |
| D28 | Applied · 27 December 2026 | [Recount annual members](data.md#scoring) against the read-only global index. Verify each generated key by array position. Separate scoring proxies, missing fielders and disputed IDs. | Avoid a second extraction or a set of millions of keys. On disagreement preserve evidence, review the version and rerun offline. Revisit identity holds only with authorised evidence. |
| D29 | Applied · 27 December 2026 | [3C.4](#evidence-phase3c4_acceptance) limits the next proposal to verified rights and separates multi-source acquisition and reconciliation from enrichment. Preserve four evidence levels and original attribution holds. | Recheck grants, actual reachability, overlap, storage and release definitions before each approved pilot. Stop on denial or changed terms. Keep the 15-phase roadmap and defer consolidation until Phase 15. D41 updates only that timing. |
| D30 | Applied · 27 December 2026 | Isolate [ten Wikidata items](#evidence-phase3c5a_acceptance) under a 16 MiB pilot cap. Count one corroborated L4 reference separately. | Context items establish relationships only. Hold the unexpected returned ID against its response digest. Resume from verified objects. No inferred identities or canonical additions. |
| D31 | Applied · 27 December 2026 | [3C.5B](#evidence-phase3c5b_acceptance) retains all 13 permission holds. No new acquisition rights established. | Prefer a narrow original export with separate use and publication terms. If unavailable at the next decision, cap review at three cached leads and retain unresolved status. No outreach without approval. |
| D32 | Applied · 28 December 2026 | [3C.5C](#evidence-phase3c5c_acceptance) reused all annual inputs and reviewed only the cached finals and tournament hold. | Matching headers gave no reason to download archives again. They cannot prove remote byte identity. Edition dates and shared citations cannot confirm match days. Reopen on a verified change or independent permitted evidence with separate approval. |
| D33 | Applied · 28 December 2026 | [3C.5D](#evidence-phase3c5d_acceptance) retains exact source labels alongside reviewed aliases and separate series and edition views. | One canonical ID can appear in several views. Count it once. Limit historical trophy aliases to specific Test IDs or dated scopes. Keep unmatched slots separate from missing fixture identities. Rebuild from pinned evidence after interruption. |
| D34 | Applied · 28 December 2026 | [3C.6](#evidence-phase3c6_acceptance) uses a private reproducible manifest over verified originals, the read-only index and three pinned reports. | Keep evidence levels exclusive, apply holds to affected credits and preserve each unassigned match. Nest slot leads within scope keys. Rebuild offline after interruption and stop on conflicting evidence. |

### File naming, photographs and documentation

| ID | Status | Decision and reason | Revisit when |
| --- | --- | --- | --- |
| D35 | Applied · 28 December 2026 | [Move data offline](testing.md#move-an-older-checkout) with a private reversible map. Keep original evidence and resolve stored keys to current paths. | Short names help browsing. Retain full object hashes and observation IDs for deduplication and provenance. Verify full contents, reject collisions and update both SQLite path fields together. |
| D36 | Applied · 29 December 2026 | [Player portraits](#evidence-phase3d_acceptance) require linked IDs, individual licence evidence and a visual decision tied to exact bytes. | Keep placeholders when evidence fails. Preserve the 12 approved files in place, deny removed bytes, retain private decisions and replay offline. Ubuntu Pillow runs separately from the locked project. |
| D37 | Applied · 29 December 2026 | [Expand portrait coverage](#evidence-phase3d1_acceptance) using cached article links, Commons categories and pinned visual decisions. | Keep the original snapshot immutable. Require an article item match and subject evidence. Count missing files, rights holds and busy searches separately. Restore only verified evidence and rebuild derived files offline. |
| D38 | Applied · 30 December 2026 | [Final coverage](sources.md#player-photo-coverage) uses observed, overlapping roster sets and a fixed associate comparison by represented team. | Keep unknown competition coverage distinct from zero. Resume private queues by stable player ID. Keep file rights and temporary search failures separate. |
| D39 | Pilot · 30 December 2026 | [Stadium samples](testing.md#stadium-samples-offline) use a fixed selection, Register ground keys and evidence from articles, Wikidata and Commons. | Verify original rights and subject separately. Reuse bounded transfers and isolated decoding. Keep samples pending and stop on changed evidence. |
| D40 | Accepted · 30 December 2026 | [Stadium coverage](#evidence-phase3e_acceptance) preserves the approved gallery and adds a separate pinned release after visual review. | Count multiple views once per Register ID. Hold ambiguous grounds, conflicting coordinates, unclear rights and unsuitable photos. Rebuild from private evidence only. |
| D41 | Superseded by D48 | Simplify the guides now. Keep historical evidence in [the archive](#audit-evidence). Use the [writing rules](../AGENTS.md#documentation-standard) for future updates. | Phase 15 still covers final handover. No change to acquisition, security or system design. |
| D42 | Applied · Phase 3D.2 | Keep the [current portrait review](sources.md#player-photo-coverage) separate from earlier snapshots. Use Cricinfo IDs only for identity checks. | Require fresh approval for acquisition. Hold files with unclear rights, failed decoding or similar visual hashes. Restore missing inputs from trusted evidence. |
| D43 | Applied · Phase 3F | [Check releases together](#phase-3f-final-collection-audit) after individual verification. Keep the reference outside match totals and report venue coverage against both populations. | Review changes in source evidence or preview hashes before accepting a new snapshot. Keep future processing subject to a separate decision. |
| D44 | Applied · Player previews | [Separate previews from data layers](architecture.md#medallion-storage). Keep approved originals in Bronze and thumbnails under `data/previews/`. | Verify the thumbnail hashes and full-image links before removing empty legacy folders. Keep stadium previews in memory until separately approved. |
| D45 | Applied · Phase 4 | [Reuse verified Bronze files](data.md#bronze-processing). Record small batches and write a complete list only after all checks pass. | Rehashing every input costs time on repeat runs. It catches changed files without storing extra copies. Review new revisions before changing the accepted snapshot. |
| D46 | Applied · Phase 4 corrections | [Check the inputs and generate the release ID](data.md#approval-and-revision-history). Verify the full archive inventory and recover interrupted publication under one worker lock. | Keep full image decoding until a separate cache can detect changes to bytes, transformations and decoder behaviour. Keep Phase 5 blocked pending approval. |
| D47 | Applied · Phase 4 release recovery | [Protect all published batches](data.md#approval-and-revision-history) and save profile metadata by checksum. Check inventory changes through reader completion. | Each changed metadata file needs storage. Replay depends on the trusted release hash and preserved bytes. External writers must stay stopped. |
| D48 | Applied · Project simplification | Use grouped commands and focused modules. Keep active guides together and preserve the full dated evidence in Git. | Revisit when a new workflow needs a separate boundary. |

The [source review](sources.md), [environment record](setup.md) and [verification record](progress.md) contain supporting observations.

### Interview notes

Explain the working system with [a verified release](testing.md#read-a-verified-release), [held records](data.md#analytical-eligibility) and [photo coverage](sources.md#player-photo-coverage). Show how duplicate memberships are counted and why a delivery identifier includes the event position. Report measured results. Label the [planned tools](architecture.md#extensions-after-the-historical-milestone) and their trade-offs separately. The earlier interview questions remain in Git.

## Audit evidence

Git retains the original guides and 26 archived files at `b1d9995dd9832e03952ab20272ede78f07af5a90`. Use the [current commands](testing.md) for new work. Old approvals do not renew access rights.

Read any entry without switching branches. Replace the filename with one from the table.

```bash
git show b1d9995:docs/archive/source_checks.md
git show b1d9995:docs/interview_preparation.md
```

| Record | File under `docs/archive/` at that commit |
| --- | --- |
| <a id="evidence-progress"></a>Project chronology, tests and publication checks | `progress.md` |
| <a id="evidence-vm_environment"></a>Original VM measurements and package choices | `vm_environment.md` |
| <a id="evidence-migration_readiness"></a>VM migration readiness | `migration_readiness.md` |
| <a id="evidence-ubuntu26_migration"></a>Original Ubuntu handoff | `ubuntu26_migration.md` |
| <a id="evidence-native_acceptance"></a>Native Ubuntu acceptance | `native_acceptance.md` |
| <a id="evidence-phase3_readiness"></a>Approval checklist and archive limits | `phase3_readiness.md` |
| <a id="evidence-source_checks"></a>Source checks and size estimates | `source_checks.md` |
| <a id="evidence-catalogue"></a>Earlier provider listings | `catalogue.md` |
| <a id="evidence-field_counts"></a>Pilot field counts | `field_counts.md` |
| <a id="evidence-phase3a_security"></a>3A · Download and ZIP security fixes | `phase3a_security.md` |
| <a id="evidence-phase3b_acceptance"></a>3B · WPL matches and the Register | `phase3b_acceptance.md` |
| <a id="evidence-phase3c1_acceptance"></a>3C.1 · Multi-format pilot | `phase3c1_acceptance.md` |
| <a id="evidence-phase3c2_plan"></a>3C.2 · Archive choices and estimates | `phase3c2_plan.md` |
| <a id="evidence-phase3c2_acceptance"></a>3C.2 · Calendar-year acquisition | `phase3c2_acceptance.md` |
| <a id="evidence-phase3c3_acceptance"></a>3C.3 · Scoring and identity restrictions | `phase3c3_acceptance.md` |
| <a id="evidence-phase3c4_acceptance"></a>3C.4 · Historical source research | `phase3c4_acceptance.md` |
| <a id="evidence-phase3c5a_acceptance"></a>3C.5A · Wikidata reference pilot | `phase3c5a_acceptance.md` |
| <a id="evidence-phase3c5b_acceptance"></a>3C.5B · Permissions and open datasets | `phase3c5b_acceptance.md` |
| <a id="evidence-phase3c5c_acceptance"></a>3C.5C · Additional source checks | `phase3c5c_acceptance.md` |
| <a id="evidence-phase3c5d_acceptance"></a>3C.5D · Competition and series inventory | `phase3c5d_acceptance.md` |
| <a id="evidence-phase3c6_acceptance"></a>3C.6 · Historical reconciliation | `phase3c6_acceptance.md` |
| <a id="evidence-phase3d_acceptance"></a>3D · Profiles and professional portraits | `phase3d_acceptance.md` |
| <a id="evidence-phase3d1_acceptance"></a>3D.1 · Portrait coverage | `phase3d1_acceptance.md` |
| <a id="evidence-photo_review"></a>3D.1 · Final player photo review | `photo_review.md` |
| <a id="evidence-phase3e_acceptance"></a>3E · Stadium profiles and photographs | `phase3e_acceptance.md` |

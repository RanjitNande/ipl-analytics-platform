# Project progress

## Phase 4 Bronze processing

The [offline processor](commands.md#process-bronze-offline) prepared 48 batches for the approved snapshot. The 24,138 memberships represent 23,661 match versions and 477 overlaps. All 11,904,372 delivery records stayed in their original files. The 1988 reference remains separate.

Verified all four Register files, 14,137 roster players, 60 other participants and 598 venues. Checked 29 portraits, 133 stadium views and 29 player previews. No image files entered Silver or Gold.

Compared every batch row with the historical manifest. All 4,955 warning records, 2,852 missing-field flags and [analytical restrictions](#phase-3f-final-collection-audit) matched. No inputs needed quarantine. The original processor pinned this release. The correction below supersedes its verification procedure. Phase 5 remains blocked.

### Original version 1 results

The [collection checks](commands.md#final-collection-audit) passed. All 25,091 pre-existing data files kept the same paths, file identities, sizes, modification times, permissions and SHA-256 checksums. The 49 new private manifest files used 17,449,513 bytes. No raw data was copied. The release checksum was `f5a93f24e544116671279c9687100614fad9e4625f6192bd3ace9d572a18866d`.

| Offline run | Seconds | CPU | Peak memory |
| --- | ---: | ---: | ---: |
| Full schema check | 122.63 | 90% | 172,136 KiB |
| Repeat | 48.34 | 84% | 172,216 KiB |
| Read-only verification | 49.82 | 83% | 171,876 KiB |

All three returned the same checksum. The last two left every manifest unchanged. The checkout used 4.74 GiB of 55 GiB. Free disk was 88.51 GiB. Available memory stayed above 3.02 GiB in one-second samples. Additional cost was ₹0.

All 34 package archives and installed builds passed verification. The [full suite](commands.md#test-the-environment) passed 538 tests in 13.26 seconds with both HTTPS checks enabled. The 23 new tests include recovery, corrupt files, competing revisions, identity restrictions and resource checks.

### Engineering corrections · 31 December 2026

Reproduced the audit failures on isolated fixtures at `2df7193`. [Version 2](manifests.md#approval-and-revision-history) fixes the processing checks. Phase 5 remains blocked.

| Finding | Evidence after correction |
| --- | --- |
| F1 · Recovery | Eight child processes exited at publication or cleanup boundaries. Each restart verified the stage and finished without stray links. The directory sync order passed. Hardware power loss was not tested. |
| F2 · Membership | New tables reject null keys. Read-only checks rejected missing, duplicate, extra, null and conflicting links in older tables. |
| F3 · Archive metadata | Verified counts, expanded sizes, Register references and notice hashes against the ZIPs. Rejected altered and oversized summaries. |
| F4 · Revisions | An unapproved input or validation version stopped before batch publication. A reviewed synthetic revision reused the unchanged batch and retained both releases. |
| F5 · Optional fields | Rejected malformed officials, missing-field declarations and nested values. All 23,661 real files passed the revised checks. |
| F6 · Concurrent changes | Rejected changes to content, file identity and presence. A [verified reader](commands.md#read-a-verified-release) detected a replacement before returning the affected bytes. Other writers must respect the lock. |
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
| F4.2 | Updating live profiles broke old references. All three releases replayed the same checked profiles from [immutable metadata](manifests.md#bronze-processing). A changed synthetic revision reused the unchanged portrait list. |
| F5 | Invalid teams, decisions, mixed margins and empty reviews passed. These cases now fail. All real matches passed, including six method-based wins without margins and two technical review failures. |
| F6 | Added receipts and substituted directories escaped final checks. Isolated changes now stop publication or reader completion. A further test caught a substituted cleanup folder. Cleanup now uses the verified directory handle and leaves unrelated files alone. |
| F7 | Image caching remains deferred. Every run still checks the full media. |

The full suite passed 637 tests in 17.11 seconds, including 47 new cases and both HTTPS checks. The first sandbox run could not resolve the two host names. The network-enabled run passed. All 34 installed builds and cached archives passed the lock checks.

The [verified reader](commands.md#read-a-verified-release) returned 23,661 distinct matches and 11,904,372 deliveries. All eligibility fields matched the historical manifest. The 4,955 warned matches and three scoring holds overlap once, leaving 4,957 distinct affected matches. The two disputed rosters and two over-level holds remain in place. All 48 batches in each of the three releases matched their checksums.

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

Updated 14 private manifests, reports and galleries. The current galleries display previews and link to the original files. The original approval gallery remains evidence. The [offline checks](commands.md#final-collection-audit) reproduced the historical records, both photo releases and the combined preview checksum. The migration took 0.75 seconds and used 112,016 KiB of peak memory. A repeat plan found no pending changes.

A synthetic test hit the disk reserve on the temporary filesystem. The fixture now isolates that check. Production limits are unchanged. All 515 tests passed with HTTPS in 9.13 seconds. No new downloads or phase changes.

## Phase 3F final collection audit

**Conditional pass · 30 December 2026.** The local snapshot passed the collection checks. Keep the original files private and carry every restriction forward.

- **History.** All 28 archives (26 calendar years plus WPL and The Hundred) and four Register files matched their receipts. The 24,138 archive memberships include 477 identical overlaps. The 23,661 distinct matches contain 11,904,372 deliveries with unique IDs. The 1988 final adds one reference only. Exclude it from score and delivery totals.
- **Players.** Of 14,137 roster IDs, 7,320 link to profiles, 220 await identity review and 6,597 lack a link. Keep 60 other participants and 1,493 officials without playing roles separate. The 29 portraits cover 0.205% of the roster. Use placeholders for 14,108 players.
- **Venues.** The 550 match venues include 280 linked profiles and 127 views of 85 grounds (15.45%). Across all 598 Register venues, 300 profiles link and 133 views cover 90 grounds (15.05%). Only 84 profiles have capacity claims and 44 have opening claims. Preserve unknown values.
- **Images.** All 162 photos have distinct source pages, file hashes and verified credits. We compared 29 saved player thumbnails and regenerated 133 stadium previews in memory. The combined preview checksum matched on repeat. Stadium galleries display the licensed files directly.
- **Limits.** Keep the 4,955 matches with warnings identifiable. Of all matches, 2,852 declare missing fields. Keep two roster disputes, three scoring cases, two over issues and the Register alias discrepancies open. Do not infer 499 unnamed substitutes or fielders for 4,018 run-outs. Keep official status under review. Apply the [record-level holds](archive/phase3c6_acceptance.md#analytical-eligibility).
- **Rights and coverage.** The released catalogue leaves gaps, including 388 withheld matches. Keep the combined archive, unreviewed formats, ESPNcricinfo photos and 13 permission-dependent sources blocked. This audit reused cached evidence and made no new access or licensing determination.

[Offline checks](commands.md#final-collection-audit) passed from `dd27425`. SQLite integrity, foreign keys, 1,026 mapped files, all 34 dependency builds and archive hashes, Git exclusions and local documentation links passed. All 505 tests passed in 8.33 seconds with HTTPS enabled, including eight new tests. The first network approval timed out before the suite ran. The retry passed.

The largest measured process used 273,676 KiB of memory during historical reconciliation (62.30 seconds, 89% of one CPU). The checkout used 4.72 GiB of 55 GiB. About 88.6 GiB disk and at least 3.5 GiB RAM were available at the five main verifier starts. The required reserves are 20 GiB disk and 2 GiB RAM. Additional cost was ₹0.

## Earlier checks

**[Phase 3D.2](photo_review.md) passed with limits.** Four new portraits bring coverage to 29 players. The offline check reproduced the manifest, report and gallery in 28.11 seconds at 77% of one CPU and 229,724 KiB peak memory. The four files and thumbnails added 852,682 bytes. The checkout used 4.72 GiB with 88.7 GiB free. Live peak memory was not measured.

The first build stopped because four older exclusions kept their URLs in transfer receipts. The reader now checks those receipts. A new test needed private directory permissions to reach the rejected-file check. With that fixture fixed, all 497 tests passed with HTTPS in 12.44 seconds. Dependency checks passed. The original 25 portraits, 133 stadium photos, 23,661 match hashes and four Register files verified offline. No spending or publication.

**Phase 3E passed with limits.** The local checks passed. Some records remain incomplete or restricted. The final collection audit above covers this snapshot.

## What works now

| Local evidence | Verified result | Limit |
| --- | --- | --- |
| [Cricsheet history](archive/phase3c2_acceptance.md) | 23,661 matches, 11,904,372 delivery attempts and 23,665 readable dataset files | Released catalogue only. The combined archive is blocked. |
| [Historical review](archive/phase3c6_acceptance.md) | One more match confirmed by a reference, giving 23,662 identities | No extra scorecard or deliveries. Exclude the reference from statistics. |
| [Players](photo_review.md) | 14,137 roster IDs, 7,320 linked profiles and 29 approved portraits | 14,108 players need placeholders. |
| [Grounds](archive/phase3e_acceptance.md) | 598 Register IDs, 300 linked profiles and 133 photos for 90 venues | 31 venues have several views. 508 have none. |

See the [verification commands](commands.md) and [dated test records](archive/progress.md). Git excludes private evidence.

## Historical sequence

These steps belong to Phase 3. An earlier pilot’s counts describe its own inputs. Do not add them to later totals.

| Step | Work and evidence | Result |
| --- | --- | --- |
| 3A | [Offline planner and security fixes](archive/phase3a_security.md) | Controlled transfers and archive tests |
| 3B | [WPL JSON and four Register CSVs](archive/phase3b_acceptance.md) | 88 matches and four CSVs |
| 3C.1 | [2001, 2003 and all-gender Hundred pilot](archive/phase3c1_acceptance.md) | 618 matches including WPL |
| 3C.2 | [26 calendar archives](archive/phase3c2_acceptance.md) | 477 identical overlaps counted once |
| 3C.3 | [Quality audit](archive/phase3c3_acceptance.md) | Accepted with scoring and identity restrictions |
| 3C.4 | [Historical source research](archive/phase3c4_acceptance.md) | Conditional pass. No blanket permission to download. |
| 3C.5A | [Wikidata pilot](archive/phase3c5a_acceptance.md) | Ten items, including one confirmed reference |
| 3C.5B | [Permissions](archive/phase3c5b_acceptance.md) | 13 sources still require permission |
| 3C.5C | [Additional acquisition review](archive/phase3c5c_acceptance.md) | No new imports |
| 3C.5D | [Competition and series checks](archive/phase3c5d_acceptance.md) | Reproducible inventory with provisional groups |
| 3C.6 | [Reconciliation](archive/phase3c6_acceptance.md) | Conditional pass. Keep record-level restrictions. |
| 3D and 3D.1 | [Profiles](archive/phase3d_acceptance.md), [portrait expansion](archive/phase3d1_acceptance.md) and [final review](photo_review.md) | Conditional pass. Coverage remains partial. |
| 3E | [Stadium profiles and photos](archive/phase3e_acceptance.md) | Conditional pass. All 12 approved samples preserved. |
| 3D.2 | [Four more jersey portraits](photo_review.md) | 29 licensed portraits. Earlier snapshots preserved. |
| 3F | [Final collection audit](#phase-3f-final-collection-audit) | Conditional pass. Keep scoring and identity holds. |

## Before expanding coverage

Review [permissions](historical_sources.md), [known gaps](global_coverage.md), [resource limits](environment_setup.md#native-resource-plan) and [the acquisition checks](archive/phase3_readiness.md).

Use the [calendar-year verifier](commands.md#calendar-year-history) before relying on counts. Keep the 2 GiB ZIP limit and all security controls. Never infer a new match from a count difference.

The [scoring restrictions](archive/phase3c3_acceptance.md#scoring) and [identity holds](archive/phase3c6_acceptance.md#identity-readiness) still apply.

Keep results with warnings separate from unrestricted results. A photo cannot resolve a disputed identity.

## Development roadmap

Phases 1 and 2 are complete. Phase 3 passed with limits. Phase 4 preserved those limits. Phases 5–15 are planned. Each phase requires approval and evidence before the next one can start.

| Phase | Objective | Exit evidence |
| --- | --- | --- |
| 1 · Complete | Requirements and feasibility | Clean starting state, VM audit, rights review, proposed architecture, working agreements and roadmap |
| 2 · Complete | Establish a reproducible local runtime | Native acceptance passed with pinned builds, offline rebuild, repeat setup and HTTPS tests |
| 3 · Conditional pass | Acquire licensed historical data | [Final audit](#phase-3f-final-collection-audit) verified history, provenance, identities and photographs. Keep all analytical restrictions and placeholders. |
| 4 · Complete | Preserve Bronze inputs | [Verified batches](#phase-4-bronze-processing), provenance, image manifests, repeat runs, interrupted jobs, duplicate and damaged-input tests |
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

See the [decision log](decision_log.md) and [archive](archive/README.md) for approvals and test evidence. Publication always requires separate approval.

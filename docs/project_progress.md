# Project progress

## Player preview migration

Moved 29 JPEG thumbnails (174,284 bytes) to `data/previews/players/`. Every filename, file identity and SHA-256 checksum matched. The 162 approved Bronze photos stayed in place. The stadium preview folder is empty. Removed 18 empty legacy folders and the unused Silver image path after verification.

Updated 14 private manifests, reports and galleries. The current galleries display previews and link to the original files. The original approval gallery remains evidence. The [offline checks](../README.md#final-collection-audit) reproduced the historical records, both photo releases and the combined preview checksum. The migration took 0.75 seconds and used 112,016 KiB of peak memory. A repeat plan found no pending changes.

A synthetic test hit the disk reserve on the temporary filesystem. The fixture now isolates that check. Production limits are unchanged. All 515 tests passed with HTTPS in 9.13 seconds. No new downloads or phase changes.

## Phase 3F final collection audit

**Conditional pass · 30 December 2026.** The verified local snapshot is ready for Phase 4 Bronze preservation once approved. Keep the original files private and carry every restriction forward. No Phase 4 work or publication has started.

- **History.** All 28 archives (26 calendar years plus WPL and The Hundred) and four Register files matched their receipts. The 24,138 archive memberships include 477 identical overlaps. The 23,661 distinct matches contain 11,904,372 deliveries with unique IDs. The 1988 final adds one reference only. Exclude it from score and delivery totals.
- **Players.** Of 14,137 roster IDs, 7,320 link to profiles, 220 await identity review and 6,597 lack a link. Keep 60 other participants and 1,493 officials without playing roles separate. The 29 portraits cover 0.205% of the roster. Use placeholders for 14,108 players.
- **Venues.** The 550 match venues include 280 linked profiles and 127 views of 85 grounds (15.45%). Across all 598 Register venues, 300 profiles link and 133 views cover 90 grounds (15.05%). Only 84 profiles have capacity claims and 44 have opening claims. Preserve unknown values.
- **Images.** All 162 photos have distinct source pages, file hashes and verified credits. We compared 29 saved player thumbnails and regenerated 133 stadium previews in memory. The combined preview checksum matched on repeat. Stadium galleries display the licensed files directly.
- **Limits.** Keep the 4,955 matches with warnings identifiable. Of all matches, 2,852 declare missing fields. Keep two roster disputes, three scoring cases, two over issues and the Register alias discrepancies open. Do not infer 499 unnamed substitutes or fielders for 4,018 run-outs. Keep official status under review. Apply the [record-level holds](phase3c6_acceptance.md#analytical-eligibility).
- **Rights and coverage.** The released catalogue leaves gaps, including 388 withheld matches. Keep the combined archive, unreviewed formats, ESPNcricinfo photos and 13 permission-dependent sources blocked. This audit reused cached evidence and made no new access or licensing determination.

[Offline checks](../README.md#final-collection-audit) passed from `dd27425`. SQLite integrity, foreign keys, 1,026 mapped files, all 34 dependency builds and archive hashes, Git exclusions and local documentation links passed. All 505 tests passed in 8.33 seconds with HTTPS enabled, including eight new tests. The first network approval timed out before the suite ran. The retry passed.

The largest measured process used 273,676 KiB of memory during historical reconciliation (62.30 seconds, 89% of one CPU). The checkout used 4.72 GiB of 55 GiB. About 88.6 GiB disk and at least 3.5 GiB RAM were available at the five main verifier starts. The required reserves are 20 GiB disk and 2 GiB RAM. Additional cost was ₹0.

## Earlier checks

**[Phase 3D.2](photo_review.md) passed with limits.** Four new portraits bring coverage to 29 players. The offline check reproduced the manifest, report and gallery in 28.11 seconds at 77% of one CPU and 229,724 KiB peak memory. The four files and thumbnails added 852,682 bytes. The checkout used 4.72 GiB with 88.7 GiB free. Live peak memory was not measured.

The first build stopped because four older exclusions kept their URLs in transfer receipts. The reader now checks those receipts. A new test needed private directory permissions to reach the rejected-file check. With that fixture fixed, all 497 tests passed with HTTPS in 12.44 seconds. Dependency checks passed. The original 25 portraits, 133 stadium photos, 23,661 match hashes and four Register files verified offline. No spending or publication.

**30 December 2026 · [Phase 3E conditional pass](phase3e_acceptance.md).** Resumed after approval of all 12 views on published `3b99cb0`. Screened all 598 venues, linked 300 profiles and verified 133 photographs for 90 grounds. Preserved 508 gaps. Offline replay and 485 tests including HTTPS passed. No publication or Phase 3F.

**30 December 2026 · Original Phase 3E pilot checkpoint.** [Gallery](../README.md#stadium-samples-offline) of 12 actual Commons photographs across eight countries. Clean starting commit `3b99cb0`, ahead four, 461 tests passed. Verified 550 match venues and 48 separate Register entries. Only the selected 12 have pilot profiles. A direct ground property lookup returned one link. After incomplete API responses, explicit coordinate limits and article revisions supplied the remaining ground references. The Melbourne rendition decoded at 960 × 637 against 960 × 638 reported. Preserved both values and resumed from receipts. The gallery retains the Mirpur watermark and labels the 2008 Bridgetown renovation. The private contact sheet is a one-time local export. No photos are assigned for downstream use.

Offline verification matched the gallery and 12 distinct image hashes in 1.49 s at 100% of one CPU and 151,816 KiB peak RSS. Stadium folders used 6,029,312 allocated bytes with about 90 GiB free. No installed packages or expenditure. The 25 player portraits, their thumbnails and backlog hashes matched. All 471 tests including HTTPS passed in 8.25 s. Bulk work awaits visual approval. No publication or Phase 3F.

**30 December 2026 · [Final player coverage review](photo_review.md).** Preserved 25 portraits, reconciled 1,354 titles and retained 368 rights holds and six busy searches. Verified all match and Register hashes. The private backlog covers 14,112 roster IDs. Offline replay and 461 tests including HTTPS passed. No acquisition, publication or Phase 3E work.

**29 December 2026 · [Phase 3D.1 conditional pass](phase3d1_acceptance.md).** Reconciled 768 prior candidates. Reused 6,760 article links and screened 1,265 new titles plus 89 regional leads. Five more portraits passed review, bringing the total to 25 of 14,137. Six Commons searches remain busy. Offline verification and 453 tests including HTTPS passed. Publication and Phase 3E await separate approval.

**29 December 2026 · [Phase 3D conditional pass](phase3d_acceptance.md).** Ranjit approved the 12 examples and professional jersey standard. All 60 Cricinfo batches were reused. Across 14,137 roster IDs the stricter join linked 7,320 profiles. Twenty portraits passed visual and licence checks. No removed binary returned. The [private gallery](../README.md#player-portraits-offline) includes citizenship, gender and cricket category coverage. Offline replay matched. All 441 tests passed, including HTTPS. The previous pause below is historical. No publication or Phase 3E work.

**29 December 2026 · Phase 3D paused for visual approval.** The old worker was idle. Retired 505 player images and 505 thumbnails after checking receipts, SHA-256 and single links. Kept licensing evidence and cached responses. All 60 Cricinfo batches replayed offline. The old bulk command is disabled. Review the local `data/reports/players/portraits.html` and `portraits.png` against `data/bronze/manifests/players/portraits.json` (SHA-256 `046169754249836fd69be8f4e4cec0489b2951c083d006b70f3f6399268fc42f`). Twelve review files, zero assignments. Recheck visual evidence before further use. The earlier candidate decisions are discovery evidence only.

The player tests passed 24 cases. The gallery check caught an incorrect relative path. After correction all 12 links, image decodes, checksums and Git exclusions passed. After approval reconcile stricter identity holds with the retained profile snapshot, implement the approved portrait batches, finish coverage, security and full-suite verification before any commit. No Phase 3E or publication approval.

**28 December 2026 · Local naming migration passed.** Started from published `64b0d98`. The [reversible move](../README.md#move-an-older-checkout) changed 1,026 file locations, including 821 domestic match paths and both corresponding SQLite fields. Map SHA-256 `17fcf799a61d6b985d6d848f976bb60f4cbb5ef24e2c558384eeecfc8ea2dd11`. All 23,870 other original data files retained hashes, inodes, modes and link counts. SQLite integrity, foreign keys and all non-path values matched. The [new manifest](phase3c6_acceptance.md#accepted-snapshot) differs only in 873 path values. No change to coverage, rights or eligibility.

- The move took 5.11 s and verification 1.01 s. Bronze verified 92 pilot files. Offline Wikidata replay reproduced the pinned report. The year runner verified 23,661 matches in 156.30 s and reproduced the coverage report. Historical reconciliation took 67.24 s and independent verification 67.50 s, peaking at 273,932 KiB RSS. Checkout 4.6 GiB, 90 GiB free. No new raw copies or dependencies.
- Fixed an early error-message mismatch and kept unverified Wikidata review items separate. Added recovery, collision, legacy path and rollback tests. All 398 tests passed in 14.36 s with `CRICINTEL_TEST_HTTPS=1 .conda/cricintel/bin/python -I -m pytest -q`. All 34 locked builds matched, `pip check` passed and all Python entry points loaded. Publication and Phase 3D remain separate decisions.

**28 December 2026 · Phase 3C.6 conditional pass locally.** [Historical reconciliation](phase3c6_acceptance.md) verified 23,661 L1 matches plus one L4 reference. The private manifest includes player and venue IDs, analytical holds and 2,302 open scopes. Worldwide completeness remains unknown. No additional acquisition. Publication and Phase 3D await separate approval.

**28 December 2026 · Phase 3C.5D conditional pass locally.** Built the [competition inventory](phase3c5d_acceptance.md) from 23,661 matches. Reconciled 2,598 previous groups and 1,724 two-side leads. All 368 tests passed with HTTPS. No imports or canonical identity changes. Phase 3C.5C and this phase remain local. GitHub publication and further development are separate decisions.

**28 December 2026 · Phase 3C.5C conditional pass locally.** Verified published `41c178b`. All 26 annual header comparisons matched. The [bounded review](phase3c5c_acceptance.md) kept three finals unresolved and the tournament ID on hold. Zero imports. Two offline replays agreed and 336 tests passed with HTTPS. Publication and Phase 3C.5D await separate approval.

**27 December 2026 · Phase 3C.5B conditional pass locally.** Verified published `4200e27`. [Screened nine more routes](phase3c5b_acceptance.md), retained 13 permission holds and prepared four unsent drafts. No new dataset authorized. All 336 HTTPS-enabled tests passed.

**27 December 2026 · Phase 3C.5A conditional pass locally.** Started at published `3bea372`. The [pilot](phase3c5a_acceptance.md) retained ten structured items, one corroborated L4 reference and three match leads. No canonical additions. All 336 tests passed with HTTPS. Publication and Phase 3C.5B await separate decisions.

**27 December 2026 · Phase 3C.4 research complete locally.** Confirmed published `8a0f96f`. The [research report](phase3c4_acceptance.md) covers 27 routes, [measured gaps](global_coverage.md#historical-gaps) and a restricted Wikidata feasibility pilot for separate approval. No match records were added. All 306 tests passed. The [revised order](phase3_readiness.md#historical-sequence) supersedes earlier enrichment sequencing.

**27 December 2026 · Phase 3C.3 verified locally.** Confirmed published `6fcec2f` and [audited all 23,661 matches](phase3c3_acceptance.md) offline. All 17 totals and 11,904,372 distinct event keys reconciled. The quality report adds three scoring holds to the review of 4,955 warning matches. Apply the documented identity and credit restrictions before analytics. All 306 HTTPS-enabled tests passed. No further acquisition or expenditure. Earlier checkpoints follow.

**27 December 2026 · Phase 3C.2 local verification.** Started from published `main` at `a409110`. The [year runner](../README.md#calendar-year-history) verified 26 calendar archives, reusing the prior 2001 and 2003 downloads. The selection has 23,661 matches and 11,904,372 recorded deliveries. All 477 competition overlaps matched existing versions. The original 622 pilot dataset files remain in place. No additional software or cost.

## Phase 3C.2 verification

The [acceptance report](phase3c2_acceptance.md) covers actual coverage, timing, interruptions, storage checks, independent reconciliation and open identity warnings. See [D26 and D27](decision_log.md) for design choices. The HTTPS-enabled suite passed 280 tests. The published checkpoint was confirmed before Phase 3C.3.

**26 December 2026 · Phase 3C.1 verified locally.** Started from clean `main` matching GitHub at `f08f6ea`, including the naming and physical Bronze changes. Phases 1 and 2, Phase 3A and the [WPL and Register pilot](phase3b_acceptance.md) remain complete.

## Phase 3C.1 verification

Added the [bounded history runner](../README.md#multi-format-history), format-aware checks, stable delivery keys, revision reconciliation and 530 readable matches from three official ZIPs. Independent counts now cover 618 unique matches and 204,420 recorded deliveries. All 201 pre-existing files under `data/` retained their hashes. The corrected inventory includes 51 matches with warnings. All 255 tests passed including HTTPS. The [acceptance report](phase3c1_acceptance.md) records commands, anomalies, recovery and resource measurements. See D24 and D25 in the [decision log](decision_log.md).

The [year plan](phase3c2_plan.md) is a proposal only. No other year, combined archive, photograph or new Register file was acquired. No Silver or Gold processing started. Earlier entries below describe their original checkpoints.

## Physical Bronze verification

Starting at local `dcc9ab1` with GitHub `main` at `f815067`, [D23](decision_log.md) adds direct [Explorer access](../README.md#browse-bronze-offline). The catalogue and acquisition paths are unchanged. Presentation copies are excluded from Git and remain independent of the sources.

- **Integrity.** Before and after, SHA-256 and filesystem checks matched the 108 acquisition files and the existing catalogue. Rechecked five objects, seven manifest outcomes, 90 ZIP members and cached reconciliation with HTTP blocked. Independent ZIP, JSON and CSV reads reproduced all 11 counts below. All 88 JSON files (22 per playing year) and four CSVs matched their originals byte for byte. Each is a separate read-only inode.
- **Resources.** Using the project interpreter, `scripts/bronze.py materialize` took 0.75 s at 77% CPU with 29,316 KiB peak RSS. The 0.46 s repeat preserved all file inodes and modification times. `scripts/bronze.py verify` passed. Payload bytes totalled 8,807,847. `du -sB1 data` grew from 9,629,696 to 18,653,184 bytes, adding 8.61 MiB allocated. Free disk was 92.09 GiB and available RAM 4.35 GiB afterward. Cost stayed ₹0.
- **Tests and recovery.** `CRICINTEL_TEST_HTTPS=1 .conda/cricintel/bin/python -I -m pytest -q` passed 223 tests in 3.65 s with no failures or skips, including all 211 previous tests. Lock integrity and `pip check` passed. Synthetic tests covered source and copy corruption, isolation and regeneration, interrupted publication, stale revisions, competing workers, storage limits and collisions before and during publication.
- **Limits.** Verification is explicit. A partial run can leave completed files. [Recovery](architecture.md#medallion-storage) preserves conflicting files before retrying. No additional retrieval, Phase 3C.1 work or publication occurred.

## Bronze naming and storage review

Started on clean `main` matching GitHub at `f815067`. [D22](decision_log.md) adds the [offline catalogue](../README.md#browse-bronze-offline) without changing existing module names, acquisition paths or licences. Shared pilot checks verify a snapshot without downloading, extracting or publishing source data. Only metadata was added to ignored storage. No Silver or Gold processing, new infrastructure or cost.

- **Recount.** Independent Python ZIP, JSON and CSV reads before and after matched [Phase 3B](phase3b_acceptance.md). The 88 matches had 178 innings, 3,362 over records, 20,656 deliveries, 20,000 legal deliveries and 27,378 delivery runs. All 136 roster players, 137 participants and six venues resolved against 19,066 people and 598 venues. Alias files still contain 7,578 and 299 rows.
- **Integrity.** Compared SHA-256, paths, inodes, modes and link counts for all 108 existing files. Unchanged. Verified five original objects, seven manifest outcomes, all 90 ZIP members and the saved inventory. Repeated cached acquisition and reconciliation with HTTP disabled. Checked all 92 catalogue references against original bytes and sampled the CLI with one match and all four CSVs.
- **Resources.** GNU time measured two `scripts/bronze.py build` runs using the project interpreter, each 0.55 s, 98–100% CPU, peak 29,372 KiB RSS. Same catalogue digest and inode. `du -sB1 data` increased from 9,584,640 to 9,629,696 bytes. The 36,739-byte catalogue and directories accounted for 44 KiB allocated. Afterward `df -B1 .` and `free -b` reported 92.45 GiB disk free and 4.11 GiB RAM available.
- **Tests.** An initial synthetic refresh test expected a missing inventory, but validation correctly rejected the absent extraction earlier. Corrected the assertion. All 27 [new tests](../tests/test_bronze.py) passed, including interrupted publication, restart, duplicate IDs, revisions, redirects through filesystem links and damaged evidence. `CRICINTEL_TEST_HTTPS=1 .conda/cricintel/bin/python -I -m pytest -q` passed all 211 tests in 3.11 s with zero skips. The 34-build lock checks and `pip check` passed.
- **Review.** Checked the naming changes, shared verification code and negative cases. All 278 local links across 19 Markdown files resolved. Checked the syntax of external links only. All 15 roadmap phases remain. `git check-ignore` covers the existing acquisition files, catalogue and future layers.
- **Limits.** This is a logical view of the current local snapshot. Each command revalidates the pilot. [Phase 3C.1](phase3_readiness.md#phase-3c-decision) remains unstarted. Future acquisition and GitHub publication need separate approvals.

## Phase 3B publication verification

The [independent recount](phase3b_acceptance.md#independent-publication-verification--25-december-2026) matched the five original inputs and all match totals. Corrected the handling of innings penalties, Super Over targets and post-completion deliveries. All 184 tests passed with HTTPS. Combined acquisition remains blocked. Phase 3C requires separate approval.

## Phase 3B verification

Started on clean published `3407235`. All 140 baseline tests passed. The original ZIP policy rejected the publisher’s root licence. A diagnostic retry identified the exact file, then six new archive tests covered the bounded correction. Five successful observations were verified against immutable originals. Rechecking the inventory reused cached bytes. The final HTTPS suite passed 179 tests with zero skips. Preserve the earlier dated records below as history. See the [acceptance report](phase3b_acceptance.md) for commands, resource use, counts and unresolved alias totals.

The [photograph workflow](architecture.md#photograph-enrichment) and [metadata tables](data_dictionary.md#photograph-metadata) are designs only. No image coverage has been measured. Implement the following steps only within approved scope. Missing photos must not delay the historical pilot.

## Phase 3A security correction

**25 December 2026.** The [targeted correction](phase3a_security.md) on published base `5628ec6` passed 140 tests including all 94 existing cases and both HTTPS checks. Only synthetic transfers and header checks ran. The framework is ready for a Phase 3B decision. The pilot and GitHub publication each require separate approval.

## Local deployment decision

**25 December 2026.** Phase 3A was published at `b311d90`. [D19](decision_log.md) updates the design only. [Native Ubuntu delivery](architecture.md#unified-local-website) is sufficient for completion. Superset compatibility, NGINX routing, offline operation and the complete [interview benchmark](environment_setup.md#interview-profiles) remain unverified. No deployment, installation or Phase 3B work occurred.

`CRICINTEL_TEST_HTTPS=1 .conda/cricintel/bin/python -I -m pytest -q` passed all 94 existing tests in 2.22 s including both HTTPS checks. These cover the current framework. Dashboard and deployment tests belong to later phases.

## Phase 3A verification

The [acquisition framework](architecture.md#historical-acquisition) provides a planning CLI and reusable library. [Nine reviewed sources](data_sources.md#phase-3a-source-configuration) cover five JSON archive views and four Register files. Only HTML and HTTP headers were checked against the provider. All simulated payloads stayed in temporary test directories. Additional spend was ₹0.

- **Plan.** `.conda/cricintel/bin/python -I scripts/plan_acquisition.py` printed nine plans. Selecting WPL and people as in the [README](../README.md#plan-historical-acquisition-offline) printed two in 0.06 s with 14,752 KiB peak RSS. No acquisition directory was created. `git check-ignore` confirmed that objects, extracted files, manifests and logs are excluded.
- **Tests.** `.conda/cricintel/bin/python -I -m pytest -q tests/test_download.py tests/test_archives.py` passed all 68 new cases. `CRICINTEL_TEST_HTTPS=1 .conda/cricintel/bin/python -I -m pytest -q --tb=short` passed **94 of 94 in 3.07 s**, including the unchanged 26 tests and both public HEAD checks. No skips. The existing tests verify 34 installed builds, lock integrity and available cached archives. `.conda/cricintel/bin/python -I -m pip --no-cache-dir check` found no broken requirements. No dependency changes.
- **Review and recovery.** Two negative regressions initially accepted an underreported ZIP member with a matching prefix CRC and reuse of a ZIP under tighter limits. Reading one byte past the claimed length and rechecking cached ZIPs fixed both. Verified interrupted transfers, low disk space during writing, a lost manifest after publication and restart from an independently rechecked object. In the synthetic repeat test, four successful retrieval records across two source IDs reconciled to two unique payloads. Cache hits added no observations. See the [manifest contract](data_dictionary.md#acquisition-manifest) and [decision D18](decision_log.md).
- **Measurements.** GNU time reported 3.30 s elapsed, 50% CPU and 43,232 KiB peak RSS for the full test command. Near the run, `free -b` and `df -B1 .` showed 3.63 GiB available RAM and 92.83 GiB free disk. No real dataset bytes were stored. These measurements apply to tests and planning only.
- **Remaining evidence.** Real CSV columns, JSON versions, match revisions, member counts, overlapping records, identity coverage and actual expansion still need the bounded pilot. No source digest was configured. Keep the [resource and recovery checks](phase3_readiness.md) in force and withhold worldwide expansion, photographs and publication pending their own approvals.

## Final audit

- Recover scope from [PROJECT_CONTEXT.md](../PROJECT_CONTEXT.md) and workflow from [AGENTS.md](../AGENTS.md). Keep dated status here. The [competition](global_coverage.md) and [microdata](microdata_availability.md) matrices are preliminary. They describe catalogue and schema evidence only.
- Resumed the 12-file checkpoint at `50adc0d` with its working changes preserved. Code commit `cd819d7` adds a [SHA-256 manifest](../conda-linux-64.sha256) covering the unchanged lock and all 34 archives. Standalone offline reconstruction, one cache miss, repeat setup, `conda doctor` and `pip check` passed. The [final audit record](native_acceptance.md#final-migration-review) includes the commands, failure cases and resource readings.
- The initial native suite had nine cases. The checkpoint had 17. The expanded suite passed **26 of 26 in 3.27 s** with both HTTPS checks. Offline, 24 passed and the two network cases skipped. System Python stayed unchanged. Additional expenditure remained ₹0.
- Review the [Phase 3 checklist](phase3_readiness.md) and approve or withhold a generic WPL and Register pilot only. No infrastructure was installed during the audit. Publication followed separate approval.

## Initial native acceptance

The clean, four-commit `main` checkout matched GitHub at `2df4e384c23b99f4734fb94cadb53afedb1503e8`. Ubuntu 26.04.1 LTS runs natively with 18 logical CPUs and a 137 GiB ext4 root filesystem. Miniconda 26.10.0 provisions the unchanged 34-package lock. The original six tests and the expanded nine-test suite passed with HTTPS. A clean offline rebuild and repeat setup also passed.

See the [acceptance report](native_acceptance.md) for the audit, channel error, fixes and disk measurements. Use the [native resource plan](environment_setup.md#native-resource-plan) before sizing workloads. Only migration and audit work was performed. No data acquisition or service installation occurred.

## Migration preparation on the original VM

The [readiness report](migration_readiness.md) covers the main-only Git review, file inventory, credential checks, dependency closure, fresh builds and Ubuntu 26.04 and 26.10 runtime tests. All six automated tests passed. This work preceded the [native handoff](ubuntu26_migration.md). The original VM and its files remain the recovery point.

## Phase 2 results

Ranjit approved Phase 2 on 20 December. The starting checkout was clean on `main`, with local HEAD, `origin/main` and the GitHub default branch all at `a8d1d64`. The objective was to obtain a reproducible local runtime with minimal dependencies while preserving the guest OS, system Python and existing Conda installation.

| Work | Evidence |
| --- | --- |
| Recheck the VM | Four logical CPUs, 6.1 GiB available RAM, approximately 14.5 GiB disk free at the start. The guest remains Ubuntu 18.04.6. |
| Isolate dependencies | [Direct pins](../environment.yml) and [34 exact builds](../conda-linux-64.lock) provide Python 3.12.16, pip 26.3.1 and pytest 9.2.0. SHA-256 checks matched the original index for every downloaded package. |
| Verify setup | [Setup script](../scripts/setup_environment.sh) passed syntax validation and dependency checks. [Smoke tests](../tests/test_environment.py) passed four local checks and two opt-in HTTPS checks. Both public endpoints returned HTTP 200. |
| Verify recovery | A fresh build from the full package cache passed. A repeat run preserved Conda history. A temporary lock mismatch and an incomplete prefix were rejected as expected. |
| Measure resource use | Project environment and cache occupied 334 MiB in total. About 14.2 GiB remained free. No system packages, services or shell startup files were changed. |

The [setup record](environment_setup.md) includes commands, the legacy Conda cache issues and the proposed OS migration checks. The isolated runtime is usable. The guest's maintenance status is unresolved. No match files, databases, service volumes or previous project assets were accessed. No GitHub push was performed in Phase 2.

## Starting state

Verified before the first workspace edit. Only current branch and default-branch metadata were needed. No backup ref was targeted, and no earlier source, data, database, volume or model was inspected or reused.

```text
$ git status --short --branch --untracked-files=all
## main...origin/main
$ git symbolic-ref --short HEAD
main
$ git symbolic-ref --short refs/remotes/origin/HEAD
origin/main
$ git remote -v
origin  https://github.com/RanjitNande/ipl-analytics-platform.git (fetch)
origin  https://github.com/RanjitNande/ipl-analytics-platform.git (push)
$ git rev-parse HEAD origin/main
edf268cb7af4b9136d26512f5a4f53e594c1d51a
edf268cb7af4b9136d26512f5a4f53e594c1d51a
$ git ls-files | wc -l
0
$ git status --porcelain=v1 -uall --ignored | wc -l
0
$ git ls-remote --symref origin HEAD refs/heads/main
ref: refs/heads/main    HEAD
edf268cb7af4b9136d26512f5a4f53e594c1d51a    HEAD
edf268cb7af4b9136d26512f5a4f53e594c1d51a    refs/heads/main
```

Git 2.17.1 lacked `git branch --show-current`, so the check used `git symbolic-ref`. The GitHub branch endpoint for [main](https://api.github.com/repos/RanjitNande/ipl-analytics-platform/branches/main) returned `{"name":"main","protected":false}` after filtering for those fields. The active branch was clean, empty and synchronized. No GitHub protection changes were made. The backup branch and its protection settings were deliberately outside inspection. Work stayed on `main` and existing history was preserved.

## Phase 1 outcomes

| Work | Observed result |
| --- | --- |
| Protect the workspace | First local commit `402b7b6` introduced [.gitignore](../.gitignore). [AGENTS.md](../AGENTS.md) records branch, approval, data and testing boundaries. No repository, branch or remote was created. |
| Audit the VM | [Command results and compatibility plan](environment_setup.md). Four vCPUs, 9.7 GiB RAM, 5.9 GiB available at inspection, about 13.1 GiB usable disk. Ubuntu 18.04.6, glibc 2.27, no attached Pro subscription. |
| Check source feasibility | [Source review](data_sources.md) documents 15 entries including separate league and franchise examples. Historical JSON and registers are viable with attribution. Free live delivery rights, auction reuse and complete global coverage remain unresolved. |
| Prioritize the deliverable | [Requirements](business_requirements.md) define the first team-season batting report and how to check it. [Architecture](architecture.md) and [dictionary](data_dictionary.md) define grain, correction handling, publication and failure recovery. |
| Record project choices | [Decision log](decision_log.md) distinguishes applied safeguards from proposals. [Interview notes](interview_preparation.md) explain trade-offs and evidence limits. |

### Verification and limitations

- **Ignore rules.** `git check-ignore --no-index` passed on 34 excluded and 21 trackable paths covering credentials, all data layers, models, logs, service state, source code, SQL, docs and CI. Git 2.17 also matched the negation pattern for `.env.example` in quiet mode. A separate check using `git ls-files --others --exclude-standard` on four temporary empty files showed only `.env.example`. The temporary directory was removed.
- **Connectivity.** Sandbox DNS, Docker socket and Git metadata writes were restricted. The read-only external checks and local commit succeeded with the required permissions. The [VM record](environment_setup.md) details command limitations and fallbacks. No packages were installed.
- **Documentation checks.** A local Python check passed for 10 Markdown files, 19 tables, 41 relative links and the syntax of 63 distinct HTTPS links. It also checked the sequence of 15 phases, 15 source entries, listed match totals, quota arithmetic and disk reserve. The link syntax check does not test third-party availability.
- **Scope.** Source catalogues, terms, archive headers and package metadata were checked. No training, benchmarks, dataset acquisition, ETL, SQL deployment, authenticated live tests or service startup occurred. No pipeline success figures can be reported yet.

## Development roadmap

Proceed one approved phase at a time. Test, document and review the exit evidence before the next phase.

| Phase | Objective | Exit evidence |
| --- | --- | --- |
| 1 · Complete | Requirements and feasibility | Clean starting state, VM audit, rights review, proposed architecture, working agreements and roadmap |
| 2 · Complete | Establish a reproducible local runtime | Native acceptance passed with pinned builds, offline rebuild, repeat setup and HTTPS tests |
| 3 · Conditional pass | Acquire licensed historical data | [Final audit](#phase-3f-final-collection-audit) verified history, provenance, identities and photographs. Keep all analytical restrictions and placeholders. |
| 4 | Preserve Bronze inputs | Repeatable retrieval, clear provenance, retry, duplicate and damaged-input tests. Record photo manifests and file hashes when in scope |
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

**Next decision.** Phase 4 needs separate approval. GitHub publication also requires explicit approval.

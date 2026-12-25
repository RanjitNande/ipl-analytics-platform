# Project progress

**25 December 2026 · Phase 3B pilot verified locally.** Phases 1 and 2 and published Phase 3A are complete. The [pilot report](phase3b_acceptance.md) covers the WPL archive, four Register files and 88 valid matches. No global archive or photographs acquired. [Phase 3C](phase3_readiness.md#phase-3c-decision) remains pending.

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
| 3 · Underway | Acquire licensed historical data | Generic WPL pilot and Register snapshot with notices, hashes, inventory and measured storage. Expand globally only with separate approval. Include photo discovery and rights checks when authorised |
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

**Next decision.** Ranjit may approve Phase 3C separately. GitHub publication also requires explicit approval.

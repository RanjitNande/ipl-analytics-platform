# Project progress

**19 December 2026 · Phase 1 delivered for review.** Phase 2 has not begun. Approval to advance, system changes and any push are distinct decisions.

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
| 1 · Review | Requirements and feasibility | Clean starting state, VM audit, rights review, proposed architecture, working agreements and roadmap |
| 2 · Pending | Establish a supported VM environment | Approved host plan, isolated runtime, pinned minimal dependencies, smoke tests and free-space baseline |
| 3 | Acquire licensed historical data | Fresh pilot archive and register snapshot with notices, hashes, inventory, coverage and measured storage |
| 4 | Preserve Bronze inputs | Repeatable retrieval, clear provenance, retry, duplicate and damaged-input tests |
| 5 | Validate Silver history | Local Spark and Delta read/write and correction tests, resolved identities and a quality report with quarantine counts |
| 6 | Publish Gold and MySQL reports | Reviewed grain, keys and indexes, transactional load, reconciled team-season report and repeat-run evidence |
| 7 | Stream real records | Isolated replay topic, KRaft and Structured Streaming restart, correction, duplicate and latency tests. Authorized feeds only if available |
| 8 | Schedule workflows | Resource-tested Airflow tasks with dependencies, retries, backfills and failure visibility |
| 9 | Analyze performance | Verified player, team, matchup, scouting and venue metrics with denominators and coverage filters |
| 10 | Evaluate models | Chronological baselines, held-out metrics, reproducible artifacts and documented unavailable targets |
| 11 | Support squad selection | Licensed costs and rules, feasibility checks, alternatives and baseline comparison, or explicit evidence of missing inputs |
| 12 | Serve FastAPI | Validated filters, pagination, mode labels, error cases and API timing tests |
| 13 | Deliver dashboards | Responsive Dash views, Grafana backed by measured events, Windows Power BI refresh and cross-checks |
| 14 | Verify and deploy | End-to-end tests, CI, measured resource and latency results, recovery drill and local deployment guide |
| 15 | Prepare handover | Reproducible walkthrough, updated diagrams and dictionary, interview examples and honest limitations |

**Next decision.** Review Phase 1 and the proposed supported-guest route. A Phase 2 approval permits environment planning and approved setup work. It does not authorize an OS migration, distribution upgrade, disk changes or a GitHub push.

# Working on CricIntel

CricIntel is Ranjit Nande's individual cricket data engineering and recruitment analytics project. At the start of every new Codex session, read this file, [PROJECT_CONTEXT.md](PROJECT_CONTEXT.md), [README.md](README.md), [project progress](docs/project_progress.md), [decisions](docs/decision_log.md) and the technical documentation for the active phase. Use the context for permanent requirements and progress for implementation status. Resolve material conflicts with Ranjit before changing approved requirements.

Develop on native dual-boot Ubuntu 26.04.1 LTS. See the [acceptance report](docs/native_acceptance.md) and [recovery guide](docs/ubuntu26_migration.md). Preserve the original VM and its files. Phase 3A covers the [offline plan and framework](README.md#plan-historical-acquisition-offline). [Phase 3B](docs/phase3b_acceptance.md) covers only WPL JSON and four Register CSVs. [Phase 3C.1](docs/phase3c1_acceptance.md) adds only the 2001, 2003 and all-gender Hundred JSON archives. [Phase 3C.2](docs/phase3c2_acceptance.md) uses the [reviewed calendar archives](configs/years.json) and existing pilot inputs. Run the [year verifier](README.md#calendar-year-history) offline to check all catalogues, versions, memberships and physical files. The combined archive remains blocked. Apply the [Phase 3C.3 identity and scoring restrictions](docs/phase3c3_acceptance.md) before using match data. Follow the [historical sequence](docs/phase3_readiness.md#historical-sequence) and [source decisions](docs/historical_sources.md). Verify [Wikidata](docs/phase3c5a_acceptance.md) offline. Use the [competition inventory](docs/phase3c5d_acceptance.md) offline and preserve its provisional classifications. Verify the [historical manifest](docs/phase3c6_acceptance.md) offline and apply its record-level holds before downstream use. Verify [Phase 3D](docs/phase3d_acceptance.md) and the [portrait expansion](docs/phase3d1_acceptance.md) offline with `scripts/expand_players.py`. Keep the removal register and pinned visual decisions. Verify the [stadium release](docs/phase3e_acceptance.md) offline with `scripts/stadiums.py`. Preserve the approved pilot and private coverage evidence. Require separate approval for refreshes, further enrichment, later phases and publication.

For Phase 3 checks, follow the [offline audit](README.md#final-collection-audit). Use the current portrait manifest for assignments. Earlier reports describe their own snapshots.

## Repository boundaries

- Work in this checkout on the existing default branch `main`, tracking `origin/main` in `RanjitNande/ipl-analytics-platform`. Check status, active branch and remote before edits. Preserve user changes and existing history.
- Start from the current CricIntel files. Do not inspect, check out, fetch or reuse the backup branch, past implementations, data, databases, service volumes or models. Use fresh, project-specific paths and storage.
- Keep commits local, focused and meaningful. Review the staged diff and check for secrets before committing. Obtain explicit approval before pushing. Never force-push. Leave the repository name, branches and default branch intact.
- Keep credentials in environment variables and local ignored files. Use placeholders only in examples. Store downloads and generated records under `data/`, trained artifacts in `models/` and runtime state in ignored paths. Check ignore rules before acquisition. Review notebook outputs and logs for leaks.

## Each phase

1. Confirm the approved phase, inspect the workspace and name the objective, dependencies, technical choices and plan.
2. Implement only that phase's deliverables. Explain important logic in simple English. Test each component before moving on. Record commands, observed results, errors, unknowns and any recovery steps.
3. Keep [requirements](docs/business_requirements.md), [architecture](docs/architecture.md), [sources](docs/data_sources.md), [dictionary](docs/data_dictionary.md), [decisions](docs/decision_log.md), [progress](docs/project_progress.md), [interview notes](docs/interview_preparation.md) and this guide current.
4. Summarize the results and stop for Ranjit's approval before the next phase. Phase approval and push approval are separate. Explain system changes and get authorization before applying them.

## Mandatory phase exit review

Complete each check before closing a phase. Record evidence or explain why a check does not apply. A skip is never a pass.

1. Verify the approved requirements and exit criteria.
2. Review every new and modified code file.
3. Audit the source, including failure paths, input validation and recovery.
4. Run applicable unit tests, including negative cases.
5. Run applicable integration tests, including repeat runs and restarts.
6. Validate data quality, provenance and reconciled counts at the same grain.
7. Validate security, permissions, licence terms and attribution.
8. Measure CPU, RAM and storage usage with the workload described.
9. Check dependency compatibility, locked builds and integrity.
10. Check branch, upstream, status and staging area.
11. Review the complete working and staged diffs and whitespace checks.
12. Scan for secrets, private data, generated files and unsafe logs before committing.
13. Update relevant documentation and the durable brief if approved requirements changed.
14. Update the data dictionary when fields, metrics, keys or rules change.
15. Record decisions, trade-offs and recovery steps in the decision log.
16. Update project progress with the actual implementation state.
17. Document issues, unknowns and limitations.
18. Report commands, observed results, failures and skips.
19. Report remaining blockers and the next proposed scope.
20. Stop for Ranjit's explicit approval. A phase approval never authorises publishing or global expansion after a pilot.

## Naming and storage rules for every session

- Follow the [naming conventions](PROJECT_CONTEXT.md#naming-conventions) and [Medallion layout](docs/architecture.md#medallion-storage). Create only what the approved work uses. Preserve existing meaningful names, provider identifiers and generated filenames.
- Keep `data/bronze/` for original evidence, `data/silver/` for validated standardised data and `data/gold/` for business summaries, followed by MySQL and analytics. Never rename Spark parts or Delta logs.
- Keep [physical pilot files](README.md#browse-bronze-offline) directly browsable. The catalogue maps names to authoritative inputs under `data/downloads/`. Verify copies against these inputs, never trust a presentation copy for acquisition or recovery, and never overwrite conflicts. Resolve historical paths with [current_path](src/data_collection/paths.py) and preserve the [migration map](README.md#move-an-older-checkout). Keep one readable extraction per distinct new match version and every archive membership. Hold revision conflicts out of downstream totals. Never substitute display names for identities or create writable aliases to original bytes. Verify hashes, counts, repeatability, recovery, ignores and resource limits before and after changes.

## Engineering principles

- Implement [photograph enrichment](docs/architecture.md#photograph-enrichment) only when in approved scope. Require professional individual player portraits in cricket jerseys, clear faces and upper bodies, at least 600 × 800 pixels and a 3:4 view. Verify the subject by stable ID and [rights per file](docs/data_sources.md#photograph-sources) before download or display. Preserve credits. Keep approved photos in `data/bronze/images/` and player thumbnails in `data/previews/players/`. Reserve `data/previews/stadiums/` for future venue thumbnails. Never store image files in Silver or Gold. Use neutral placeholders for uncertain or missing matches. Never guess an identity or fabricate attribution.
- For development on Linux x86-64, use `./scripts/setup_environment.sh` and the project interpreter at `.conda/cricintel/bin/python`. Run `.conda/cricintel/bin/python -I -m pytest` for the suite. Review [environment.yml](environment.yml), the [Linux lock](conda-linux-64.lock) and [SHA-256 manifest](conda-linux-64.sha256) together. Verify each new build against official channel metadata before changing pins. Do not modify base Conda or system Python.
- Keep incremental cost at ₹0. Reuse compatible, supported tools. Defer additional infrastructure until justified and approved. Use the [native resource plan](docs/environment_setup.md#native-resource-plan). Check available memory and disk before each workload. Keep Spark spill off the memory-backed `/tmp`.
- Build a working historical path first. Use local Spark, local Delta tables and MySQL Community for the cricket warehouse. Introduce one KRaft broker for streaming later. Use a resource-limited Airflow setup.
- Target an offline Ubuntu interview demo for historical analytics and labelled replay. Use Plotly Dash, Apache Superset and Grafana OSS through the [proposed local website](docs/architecture.md#unified-local-website). Test FastAPI, NGINX and Docker Compose together before claiming readiness. Preserve authentication and access controls. No Windows dependency, cloud provisioning, paid hosting or public exposure. Cloud work requires an explicit request and separate approval.
- Check the terms for acquisition, storage, transformation and display. Preserve source IDs, versions, attribution and notices. Never bypass access controls. Label historical replay throughout. No invented data, metrics, forecasts or savings. Restrict labelled synthetic fixtures to isolated tests or explicitly approved demonstrations. Keep them out of analytical data. Restrict recovery bundles and credentials to the owner.
- Use modular typed Python, parameterized SQL, explicit schemas, pinned dependencies, redacted logs and reproducible tests. Document grain, keys and incremental behavior before adding tables. Quarantine invalid input with a reason and provenance.
- Use chronological evaluation and only features available at prediction time. Publish limitations alongside measurements. Discuss changes to scope, architecture or stack with Ranjit before implementing them.

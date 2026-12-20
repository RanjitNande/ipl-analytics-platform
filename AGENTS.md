# Working on CricIntel

CricIntel is Ranjit Nande's individual cricket data engineering and recruitment analytics project. Read [progress](docs/project_progress.md) and [decisions](docs/decision_log.md) first.

Develop on native dual-boot Ubuntu 26.04.1 LTS. See the [acceptance report](docs/native_acceptance.md) and [recovery guide](docs/ubuntu26_migration.md). Preserve the original VM and its files. Phase 3 requires its own approval.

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

## Engineering principles

- For development on Linux x86-64, use `./scripts/setup_environment.sh` and the project interpreter at `.conda/cricintel/bin/python`. Run `.conda/cricintel/bin/python -I -m pytest` for the suite. Keep [environment.yml](environment.yml) and the [Linux lock](conda-linux-64.lock) in sync when changing dependencies. Do not modify base Conda or system Python.
- Keep incremental cost at ₹0. Reuse compatible, supported tools. Defer additional infrastructure until justified and approved. Use the [native resource plan](docs/environment_setup.md#native-resource-plan). Check available memory and disk before each workload. Keep Spark spill off the memory-backed `/tmp`.
- Build a working historical path first. Use local Spark, local Delta tables and MySQL Community for the cricket warehouse. Introduce one KRaft broker for streaming later. Use a resource-limited Airflow setup and [verified aggregate exports](docs/architecture.md#windows-power-bi-handoff) for Power BI Desktop after booting Windows.
- Check the terms for acquisition, storage, transformation and display. Preserve source IDs, versions, attribution and notices. Never bypass access controls. Label historical replay throughout. No invented data, metrics, forecasts or savings.
- Use modular typed Python, parameterized SQL, explicit schemas, pinned dependencies, redacted logs and reproducible tests. Document grain, keys and incremental behavior before adding tables. Quarantine invalid input with a reason and provenance.
- Use chronological evaluation and only features available at prediction time. Publish limitations alongside measurements. Discuss changes to scope, architecture or stack with Ranjit before implementing them.

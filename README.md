# CricIntel

**Real-Time Global Cricket Data Engineering & Business Intelligence Platform**

An individual portfolio project by Ranjit Nande.

CricIntel aims to help a scout compare players under similar conditions and help a recruitment lead build a squad within budget. Every recommendation should be traceable to the matches, rules and prices that supported it.

**Phases 1 and 2 complete · Native Ubuntu 26.04.1 LTS verified · Phase 3 on hold**

See the [native acceptance and audit report](docs/native_acceptance.md) for the host measurements, fixes and test results. Use the [migration guide](docs/ubuntu26_migration.md) for recovery. Retain the original Ubuntu VM.

This repository contains the design, host assessments and a reproducible Python environment. Data acquisition, pipelines, warehouse and models are future phases. The development branch is `main` in the existing [GitHub repository](https://github.com/RanjitNande/ipl-analytics-platform).

## Set up and check the environment

From the repository root on native Linux x86-64, use the single-user Conda installation for this terminal. Adjust the first line if Conda is already on PATH.

```bash
export PATH="$HOME/miniconda3/condabin:$PATH"
./scripts/setup_environment.sh
.conda/cricintel/bin/python -I -m pytest -q
```

The first run installs the [locked packages](conda-linux-64.lock) in the ignored `.conda/cricintel/` directory. Later runs check the existing installation. The script runs environment smoke tests. The separate pytest command includes setup regression tests. To run the complete suite with both public HTTPS header checks, use `CRICINTEL_TEST_HTTPS=1 .conda/cricintel/bin/python -I -m pytest -q`. No match files are fetched.

Select `.conda/cricintel/bin/python` as the project interpreter. See the [setup record](docs/environment_setup.md) for dependencies, troubleshooting and the original VM measurements. The Ubuntu 18.04 guest remains outside standard security maintenance.

## First milestone

Use one small, licensed Cricsheet competition to demonstrate a repeatable path from original match files through local Spark and Delta Lake into a MySQL player-performance report. Verify scores, reconcile counts and run the same input twice without duplicating results. Expand coverage based on observed quality and resource use.

The proposed pilot is the **Women's Premier League**. The [source review](docs/data_sources.md) explains attribution, missing coverage and why historical replay is the dependable ₹0 option for demonstrating streaming. Pricing and eligibility data remain open dependencies for budget optimization.

## Project guide

| Question | Start here |
| --- | --- |
| What decisions will the platform support? | [Business requirements and acceptance criteria](docs/business_requirements.md) |
| What does a record mean? | [Data dictionary and scoring rules](docs/data_dictionary.md) |
| How will the data move? | [Architecture and recovery](docs/architecture.md) |
| What fits on native Ubuntu? | [Resource plan](docs/environment_setup.md#native-resource-plan) · [Windows Power BI handoff](docs/architecture.md#windows-power-bi-handoff) |
| What is complete and what needs approval? | [Phase results and roadmap](docs/project_progress.md) · [Decision log](docs/decision_log.md) |
| How do I explain the design or contribute? | [Interview notes](docs/interview_preparation.md) · [Working instructions](AGENTS.md) |

No source datasets are bundled. The planned historical inputs are [Cricsheet match data and registers](https://cricsheet.org/) under the [Open Data Commons Attribution License 1.0](https://opendatacommons.org/licenses/by/1-0/).

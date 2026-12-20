# CricIntel

**Real-Time Global Cricket Data Engineering & Business Intelligence Platform**

An individual portfolio project by Ranjit Nande.

CricIntel aims to help a scout compare players under similar conditions and help a recruitment lead build a squad within budget. Every recommendation should be traceable to the matches, rules and prices that supported it.

**Phase 2 · Migration prepared for native Ubuntu 26 · Phase 3 on hold**

Start with the [migration readiness report](docs/migration_readiness.md) and [native Ubuntu 26 guide](docs/ubuntu26_migration.md). Keep the VM as the recovery point. The native machine still needs its own acceptance run.

This repository contains the design, VM assessment and a reproducible Python environment. Data acquisition, pipelines, warehouse and models are future phases. The development branch is `main` in the existing [GitHub repository](https://github.com/RanjitNande/ipl-analytics-platform).

## Set up and check the environment

From the repository root on Linux x86-64 with Conda on PATH, run the following command.

```bash
./scripts/setup_environment.sh
```

The first run installs the [locked packages](conda-linux-64.lock) in the ignored `.conda/cricintel/` directory. Later runs check the existing installation. The default tests work offline. To include public HTTPS header checks, run `CRICINTEL_TEST_HTTPS=1 ./scripts/setup_environment.sh`. No match files are fetched.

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
| What can this VM run? | [Diagnostics, version candidates and resource plan](docs/environment_setup.md) |
| What is complete and what needs approval? | [Phase results and roadmap](docs/project_progress.md) · [Decision log](docs/decision_log.md) |
| How do I explain the design or contribute? | [Interview notes](docs/interview_preparation.md) · [Working instructions](AGENTS.md) |

No source datasets are bundled. The planned historical inputs are [Cricsheet match data and registers](https://cricsheet.org/) under the [Open Data Commons Attribution License 1.0](https://opendatacommons.org/licenses/by/1-0/).

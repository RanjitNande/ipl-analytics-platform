# CricIntel

**Real-Time Global Cricket Data Engineering & Business Intelligence Platform**

An individual portfolio project by Ranjit Nande.

CricIntel aims to help a scout compare players under similar conditions and help a recruitment lead build a squad within budget. Every recommendation should be traceable to the matches, rules and prices that supported it.

**Phase 1 · Requirements and feasibility · Awaiting approval**

This repository currently contains the design and VM assessment. There is no running pipeline, live feed, warehouse or trained model yet. The development branch is `main` in the existing [GitHub repository](https://github.com/RanjitNande/ipl-analytics-platform).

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

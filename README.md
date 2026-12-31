# CricIntel

CricIntel is Ranjit Nande’s CDAC portfolio project. It collects cricket records and checks where each figure came from. The goal is to help scouts compare players and help recruitment teams build a squad within budget.

## What works today

The [local snapshot](docs/progress.md) includes 23,661 Cricsheet matches and 11,904,372 recorded deliveries. One additional historical reference confirms a match took place. It supplies no deliveries.

- Verify source files, match revisions, competition records and scoring restrictions offline.
- Review [29 licensed player portraits](docs/sources.md#player-photo-coverage) and 133 stadium photos across 90 venues.
- See [coverage gaps](docs/sources.md#historical-coverage) before comparing players or competitions.

The [Phase 3 audit](docs/progress.md#phase-3f-final-collection-audit) passed with limits. [Bronze processing](docs/testing.md#process-bronze-offline) checks the files and prepares a list of inputs for the next phase. Silver processing is blocked by [two open issues](docs/progress.md#open-engineering-issues) and needs separate approval. The SQL reports, live feeds, dashboards, predictions and squad recommendations are planned.

## Run the checks

Start in the project root on Linux x86-64. Follow the [Ubuntu setup guide](docs/setup.md) if you need Conda. Skip the first line if Conda is already on your PATH.

```bash
export PATH="$HOME/miniconda3/condabin:$PATH"
./scripts/setup.sh
.conda/cricintel/bin/python -I -m pytest -q
```

The first setup verifies and installs the locked packages in `.conda/cricintel/`. Later runs check that environment. See the [command guide](docs/testing.md) for HTTPS tests and recovery.

Git excludes datasets, photos and generated reports. A fresh checkout can run the tests and the [offline planner](docs/testing.md#plan-historical-acquisition-offline). The galleries and data checks require the private files.

## Explore the project

With the private snapshot, you can [open a match](docs/testing.md#browse-bronze-offline), [review portraits](docs/testing.md#player-portraits-offline) or [browse stadiums](docs/testing.md#stadium-samples-offline).

| Question | Guide |
| --- | --- |
| What has been verified? | [Progress and roadmap](docs/progress.md) · [Earlier audits](docs/progress.md#audit-evidence) |
| How does the data move? | [Architecture](docs/architecture.md) · [Data dictionary](docs/data.md) |
| Which sources can we use? | [Sources and licences](docs/sources.md) · [Permission register](docs/sources.md#historical-source-permissions) |
| What will the product do? | [Requirements](docs/architecture.md#what-the-project-must-deliver) · [Interview notes](docs/progress.md#interview-notes) |
| How do I contribute? | [Working rules](AGENTS.md) · [Project brief](PROJECT_CONTEXT.md) · [Decisions](docs/progress.md#decision-log) |

Match data and registers come from [Cricsheet](https://cricsheet.org/) under [ODC-By 1.0](https://opendatacommons.org/licenses/by/1-0/). Wikidata contributors supply structured facts under CC0. Each photograph has its own credit and licence.

# CricIntel

**Real-Time Global Cricket Data Engineering & Business Intelligence Platform**

An individual CDAC Big Data Analytics portfolio project by Ranjit Nande. Start with the [permanent project brief](PROJECT_CONTEXT.md) and [current progress](docs/project_progress.md).

CricIntel aims to help a scout compare players under similar conditions and help a recruitment lead build a squad within budget. Every recommendation should be traceable to the matches, rules and prices that supported it.

**Global scouting and squad optimisation** are the long-term goals. The [catalogue review](docs/global_coverage.md) and [microdata matrix](docs/microdata_availability.md) describe potential coverage. The [Phase 3B pilot](docs/phase3b_acceptance.md) verified 88 WPL matches and four Register CSVs locally.

See the [native acceptance and audit report](docs/native_acceptance.md) for the host measurements, fixes and test results. Use the [migration guide](docs/ubuntu26_migration.md) for recovery. Retain the original Ubuntu VM.

This repository contains the design, host assessments, reproducible Python environment and Phase 3A acquisition framework. [Phase 3C.1](docs/phase3c1_acceptance.md) covers 618 matches locally, including WPL, Tests, ODIs and The Hundred. [Phase 3C.2](docs/phase3c2_acceptance.md) extends the pilot across the reviewed calendar years. Further phases and GitHub publication need separate approval. The development branch is `main` in the existing [GitHub repository](https://github.com/RanjitNande/ipl-analytics-platform).

## Planned Ubuntu interview demonstration

The completed project will run locally on native Ubuntu at ₹0. Plotly Dash will provide the main interface, Apache Superset will query MySQL for historical BI, and Grafana OSS will show live or replay scores and system health. FastAPI will serve application requests. The [proposed routes](docs/architecture.md#unified-local-website) use NGINX and Docker Compose.

Historical analytics and clearly labelled replay must work offline once inputs, models, dependencies and web assets are local. Genuine live feeds and external updates may need connectivity. Local delivery is sufficient. Windows and cloud hosting are unnecessary. These services are planned for later phases.

## Set up and check the environment

From the repository root on native Linux x86-64, use the single-user Conda installation for this terminal. Adjust the first line if Conda is already on PATH.

```bash
export PATH="$HOME/miniconda3/condabin:$PATH"
./scripts/setup_environment.sh
.conda/cricintel/bin/python -I -m pytest -q
```

The first run verifies the [locked packages](conda-linux-64.lock) against the [SHA-256 manifest](conda-linux-64.sha256) before installing into the ignored `.conda/cricintel/` directory. Later runs check the existing installation. The script runs environment smoke tests. The separate pytest command includes setup regression tests. To run the complete suite with both public HTTPS header checks, use `CRICINTEL_TEST_HTTPS=1 .conda/cricintel/bin/python -I -m pytest -q`. No match files are fetched.

Select `.conda/cricintel/bin/python` as the project interpreter. See the [setup record](docs/environment_setup.md) for dependencies, troubleshooting and the original VM measurements. The Ubuntu 18.04 guest remains outside standard security maintenance.

## Move an older checkout

The [folder layout](docs/architecture.md#medallion-storage) uses `src/data_collection/` for Python and `data/downloads/` for source evidence. Open `data/bronze/` for readable matches, Register CSVs and Wikidata items. Use `data/reports/` for [verified reports](docs/phase3c6_acceptance.md#accepted-snapshot). Git excludes all local data.

For a pre-move copy of the approved snapshot, stop writers and run these commands in order. Skip the move on a fresh checkout. An already migrated checkout needs only `verify`.

```bash
.conda/cricintel/bin/python -I scripts/move_data.py plan
.conda/cricintel/bin/python -I scripts/move_data.py apply
.conda/cricintel/bin/python -I scripts/move_data.py verify
.conda/cricintel/bin/python -I scripts/reconcile_history.py
.conda/cricintel/bin/python -I scripts/reconcile_history.py --verify
```

Keep the private [path map](docs/data_dictionary.md#file-locations) with the data. The Linux mover checks for collisions, preserves file contents and updates both SQLite path fields in one transaction. After interruption, the marker blocks other collection jobs. Rerun `apply` to finish or run `.conda/cricintel/bin/python -I scripts/move_data.py undo` to restore the mapped files and index paths before using the original code. Undo leaves the map and later reports intact. Preserve conflicts for investigation. Never remove the marker manually or mix layouts.

## Final collection audit

Run these checks in order with the private snapshot. Stop on the first error. They read local evidence and need no provider access.

```bash
.conda/cricintel/bin/python -I scripts/move_data.py verify
.conda/cricintel/bin/python -I scripts/bronze.py verify
.conda/cricintel/bin/python -I scripts/acquire_years.py --verify
.conda/cricintel/bin/python -I scripts/reconcile_history.py --verify
.conda/cricintel/bin/python -I scripts/photo_review.py
.conda/cricintel/bin/python -I scripts/photo_review.py --jerseys
.conda/cricintel/bin/python -I scripts/stadiums.py
.conda/cricintel/bin/python -I scripts/audit_collection.py
```

The last command compares the verified releases. It checks participant roles, venue counts, missing photos, duplicate files and credits. It hashes the previews in Commons page order. If the checksum changes, inspect the source files and decoder before trusting any new output. Keep the earlier evidence intact.

## Plan historical acquisition offline

The [planner](scripts/plan_acquisition.py) prints one JSON object per selected source. Omit the filters to list the entire [catalogue](configs/sources.json). It has no download mode and creates no acquisition files.

```bash
.conda/cricintel/bin/python -I scripts/plan_acquisition.py --source cricsheet-wpl --source cricsheet-people
.conda/cricintel/bin/python -I -m pytest -q tests/test_download.py tests/test_archives.py
```

These tests use synthetic data and simulated HTTP. See the [acquisition design](docs/architecture.md#historical-acquisition) and [manifest fields](docs/data_dictionary.md#acquisition-manifest).

## WPL pilot

The [pilot CLI](scripts/acquire_pilot.py) allows WPL and the four Register files only. Use `--source pilot` for all five or repeat `--source` with individual IDs shown by `--help`. Partial selections only acquire inputs. Default mode prints a plan.

```bash
.conda/cricintel/bin/python -I scripts/acquire_pilot.py --source pilot --dry-run
.conda/cricintel/bin/python -I -m pytest -q tests/test_pilot.py
```

For an authorised run, use the first command below. It verifies existing observations locally and **downloads missing inputs**. The second command deliberately contacts the provider again. Use it only for an approved new snapshot after rechecking terms.

```bash
.conda/cricintel/bin/python -I scripts/acquire_pilot.py --source pilot --execute
.conda/cricintel/bin/python -I scripts/acquire_pilot.py --source pilot --execute --refresh
```

A full run prints the ignored inventory path. Inspect rejection and unresolved-ID counts before use. A cache hit makes no claim about provider freshness. See [recovery](docs/architecture.md#limits-and-recovery) and the [Phase 3C gate](docs/phase3_readiness.md#phase-3c-decision).

## Worldwide historical scope

The local calendar archives cover the released Cricsheet snapshot. See the [historical gaps](docs/global_coverage.md#historical-gaps), [rights matrix](docs/historical_sources.md) and [Phase 3C.4 decision](docs/phase3c4_acceptance.md). The [reconciliation report](docs/phase3c6_acceptance.md) sets the baseline for separately approved enrichment. The research catalogue enables no downloads.

### Verify Wikidata references offline

Run `.conda/cricintel/bin/python -I scripts/acquire_wikidata.py` with the private cache and Cricsheet inventory present. It checks ten items and prints the coverage report path. Read the [pilot record](docs/phase3c5a_acceptance.md) before recovery. The separate `--execute` switch can contact Wikidata for missing items and requires acquisition approval.

### Audit competitions offline

Run these in the private checkout with the accepted Cricsheet, quality and Wikidata snapshots present.

```bash
.conda/cricintel/bin/python -I scripts/audit_competitions.py
.conda/cricintel/bin/python -I scripts/audit_competitions.py --verify
```

The first command builds or checks a local `data/reports/competitions.json`. The second requires the identical report without writing. Use [sections and fixture IDs](docs/data_dictionary.md#competition-inventory) to navigate it. See [coverage and limits](docs/phase3c5d_acceptance.md) before using totals.

### Reconcile history offline

With the accepted private inputs and all three pinned reports present, run these sequentially.

```bash
.conda/cricintel/bin/python -I scripts/reconcile_history.py
.conda/cricintel/bin/python -I scripts/reconcile_history.py --verify
```

The first command creates or verifies the private [historical manifest](docs/data_dictionary.md#historical-manifest). The second requires the identical file. Neither fetches data. Use the [accepted digest and eligibility rules](docs/phase3c6_acceptance.md) before selecting records. A fresh Git checkout lacks the local evidence.

## Calendar-year history

The [year runner](scripts/acquire_years.py) uses the [reviewed endpoints](configs/years.json), the existing pilots and a private SQLite index. Start in the repository root. The default prints the remaining year routes relative to the pilots. Verification checks original archives, inventories and readable files offline. Reporting repeats verification and writes an immutable local summary under `data/reports/coverage.json`.

```bash
.conda/cricintel/bin/python -I scripts/acquire_years.py
.conda/cricintel/bin/python -I scripts/acquire_years.py --verify
.conda/cricintel/bin/python -I scripts/acquire_years.py --report
```

Use `--execute` only for authorised acquisition. It retrieves missing observations serially. `--through 2015`, for example, limits new retrieval to that year inclusive. Existing later observations still participate in verification. `--rebuild` restores missing outputs from local inputs. See [recovery](docs/architecture.md#year-checkpoints) before handling an interruption or damaged file. The authoritative global selection is in [global.sqlite](docs/data_dictionary.md#calendar-year-index). Every report and dataset stays outside Git.

Browse `data/bronze/matches/` directly in Ubuntu Files or VS Code. Select `international/`, `domestic/` or `leagues/`, then format or competition, gender and first playing year. The original WPL layout is unchanged. See [actual coverage and limitations](docs/phase3c2_acceptance.md).

### Offline quality audit

Run `.conda/cricintel/bin/python -I scripts/audit_history.py` on the complete Phase 3C.2 snapshot. The [audit](docs/phase3c3_acceptance.md) checks the global inventory and physical copies, then recounts annual members once under the acquisition lock. It writes the verified snapshot to `data/reports/quality.json`. A missing input, new revision, inconsistent index or changed warning decision stops the run. Preserve the evidence and investigate before retrying. Keep reports out of Git. Apply the [attribution holds](docs/phase3c3_acceptance.md#scoring) even for structurally valid matches.

## Multi-format history

The [history runner](scripts/acquire_history.py) uses the reconciled WPL and Register snapshot. From the repository root, the default command prints the three approved endpoints. Verification checks the local inputs, inventory and physical files without writing. Rebuild restores missing outputs from local archives. It stops on conflicting files.

```bash
.conda/cricintel/bin/python -I scripts/acquire_history.py
.conda/cricintel/bin/python -I scripts/acquire_history.py --verify
.conda/cricintel/bin/python -I scripts/acquire_history.py --rebuild
```

Only for an authorised retrieval, use `.conda/cricintel/bin/python -I scripts/acquire_history.py --execute`. This may download missing 2001, 2003 and Hundred inputs. It checks cached bytes locally. Once the global index exists, the history CLI delegates verification and rebuilding to the year runner. Its pilot-only `--execute` then checks cached history offline to avoid mixing catalogue scopes. Use its [calendar workflow](#calendar-year-history) for the wider selection.

In Explorer or Ubuntu Files, open `data/bronze/matches/international/test/`, `international/odi/` or `leagues/the_hundred/` under the matches folder, then select gender and first playing year. The pilot history catalogue links those 530 JSON files and the original WPL files to their source archives. For counting and revision selection use the [inventory](docs/data_dictionary.md#history-inventory).

## Browse Bronze offline

Open the CricIntel folder in VS Code. In Explorer, expand `data → bronze → matches → leagues → wpl`, choose a year and click a JSON file. Open `players` or `stadiums` under `bronze` for the CSVs. The same files open directly in Ubuntu Files. No command is required to browse them. If Explorer hides ignored files, use **File → Open File** to select a path directly.

The original 92 WPL and Register files are local read-only presentation copies. The commands below apply only to that pilot. Git excludes them. The original evidence remains under `data/downloads/`. On a checkout with the reconciled pilot already present, the optional [Bronze command](scripts/bronze.py) works entirely offline.

```bash
.conda/cricintel/bin/python -I scripts/bronze.py build
.conda/cricintel/bin/python -I scripts/bronze.py materialize
.conda/cricintel/bin/python -I scripts/bronze.py verify
.conda/cricintel/bin/python -I scripts/bronze.py list
.conda/cricintel/bin/python -I scripts/bronze.py read data/bronze/matches/leagues/wpl/2023/delhi_capitals_vs_gujarat_giants_2023-03-11_1358937.json
.conda/cricintel/bin/python -I scripts/bronze.py read data/bronze/players/players.csv
```

`build` checks or creates the catalogue in `data/bronze/manifests/`. `materialize` creates missing files and checks the complete set. `verify` checks without writing. Both stop on conflicts. Follow the recovery steps below before retrying. `list` and `read` use the catalogue and verified sources independently of the copies.

- `data/bronze/matches/leagues/wpl/` contains 22 JSON files in each playing year from 2023 through 2026. Split-season labels remain in the inventory.
- `data/bronze/players/players.csv` and `data/bronze/players/player_names.csv` expose the full People Register and its aliases. The master includes officials.
- `data/bronze/stadiums/stadiums.csv` and `data/bronze/stadiums/stadium_names.csv` expose venues and their aliases.

See the [storage layout and recovery steps](docs/architecture.md#medallion-storage) and [naming conventions](PROJECT_CONTEXT.md#naming-conventions). Silver, Gold and warehouse processing are planned.

## First milestone

Use one small, licensed Cricsheet competition to demonstrate a repeatable path from original match files through local Spark and Delta Lake into a MySQL player-performance report. Verify scores, reconcile counts and run the same input twice without duplicating results. After the pilot passes, obtain separate approval to expand to all authorised seasons and competitions.

The first [acquisition pilot](docs/phase3_readiness.md) covered the **Women's Premier League**. The [source review](docs/data_sources.md) explains attribution, missing coverage and why historical replay is the dependable ₹0 option for demonstrating streaming. Pricing and eligibility data remain open dependencies for budget optimization.

## Player portraits offline

### Move previews from an older checkout

Only use this migration with the private player snapshot from `378c9e4`. Run `.conda/cricintel/bin/python -I scripts/move_previews.py` to check the plan offline. Add `--apply` to move the 29 previews and update the linked manifests, reports and galleries.

The command uses same-filesystem renames and refuses conflicting files. After an interruption, rerun the plan and resume with `--apply`. Restore missing evidence from a trusted backup. Never overwrite a conflict. A completed plan shows zero pending changes. Then run the [final collection audit](#final-collection-audit).

Run `.conda/cricintel/bin/python -I scripts/photo_review.py --jerseys` for the current 29 portraits. Open `data/reports/players/jerseys.html` for credits and coverage. The commands below reproduce the earlier snapshots.

Run `.conda/cricintel/bin/python -I scripts/photo_review.py` for the [earlier coverage review](docs/photo_review.md), including the original verifiers. It checks match hashes, coverage by competition and the private backlog. Add `--batch check_category` to list a batch of missing player IDs offline. Resume with `--after` and the last completed ID.

[Phase 3D.1](docs/phase3d1_acceptance.md) covers 14,137 roster players. Open `data/reports/players/expanded.html` locally for all 25 reviewed jersey portraits, per-file credits and coverage by citizenship and gender. The [original 20](docs/phase3d_acceptance.md) remain in `players.html`. The private snapshot and its inputs are excluded from Git.

```bash
.conda/cricintel/bin/python -I scripts/expand_players.py
```

This compares both private snapshots offline. Use `--build` to create missing derived outputs from the same verified evidence. Conflicts stop the run. The original `scripts/players.py --pilot` checks only the early 14-person discovery sample. The decoder uses the existing Ubuntu Pillow installation in a separate process. Keep [venue work](docs/phase3_readiness.md) and future acquisition subject to separate approval.

## Stadium samples offline

Open `data/reports/stadiums/stadiums.html` locally for the [Phase 3E gallery](docs/phase3e_acceptance.md). It shows 133 licensed views across 90 grounds, including all 12 approved samples. Select a photo to see the full local rendition. Each card includes the source, author, licence and venue evidence. The original `gallery.html` and `gallery.jpg` remain the pilot record.

Run `.conda/cricintel/bin/python -I scripts/stadiums.py` to verify the [manifest](docs/data_dictionary.md#stadium-pilot), credits, files, gallery and coverage offline. Use `--pilot` for the original sample alone. Add `--build` only to restore missing derived files from the same private evidence. A Git clone alone cannot reproduce the gallery. No automatic downloads.

## Project guide

| Question | Start here |
| --- | --- |
| What decisions will the platform support? | [Business requirements and acceptance criteria](docs/business_requirements.md) |
| What does a record mean? | [Data dictionary and scoring rules](docs/data_dictionary.md) |
| How will the data move? | [Architecture and recovery](docs/architecture.md) |
| What fits on native Ubuntu? | [Resource plan](docs/environment_setup.md#native-resource-plan) · [Interview profiles](docs/environment_setup.md#interview-profiles) |
| What is complete and what needs approval? | [Phase results and roadmap](docs/project_progress.md) · [Decision log](docs/decision_log.md) |
| How do I explain the design or contribute? | [Interview notes](docs/interview_preparation.md) · [Working instructions](AGENTS.md) |

The planned historical inputs are [Cricsheet match data and registers](https://cricsheet.org/) under the [Open Data Commons Attribution License 1.0](https://opendatacommons.org/licenses/by/1-0/).

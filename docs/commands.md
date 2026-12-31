# Run CricIntel

Run one command at a time from the project root. Check [resources](environment_setup.md#native-resource-plan) first. Private evidence stays outside Git.

| Task | Needs |
| --- | --- |
| [Tests](#test-the-environment) and [planning](#plan-historical-acquisition-offline) | Configured project environment |
| [Browse files](#browse-bronze-offline) or check [years](#calendar-year-history), [players](#player-portraits-offline) and [stadiums](#stadium-samples-offline) | Existing private snapshot |
| Build a missing report | Its verified local inputs |
| Retrieve or refresh data | Separate approval and a fresh rights check |

`--verify` checks existing outputs. A build or rebuild can create missing files. Stop on any conflict. A cached copy proves what was stored at retrieval time. It cannot confirm that the provider still has the same data.

## Test the environment

See [setup](environment_setup.md#daily-development) for the full commands. The two optional HTTPS tests check headers. They do not fetch matches.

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

## Process Bronze offline

Use the private snapshot after the [collection checks](#final-collection-audit). Run the [processor](../scripts/process_bronze.py) from the project root. The first command builds or resumes the run. The second checks it without writing.

```bash
.conda/cricintel/bin/python -I scripts/process_bronze.py
.conda/cricintel/bin/python -I scripts/process_bronze.py --verify
```

Both commands must succeed and return the same path and full SHA-256. This checksum identifies one complete [input list](manifests.md#bronze-processing). Never select files by modification time or load all batches in the folder.

- **Interrupted run.** Check free space and memory. Repeat the first command. It checks every file again and reuses verified batches. A hidden `.part` file belongs to one output. The builder verifies its contents, completes an interrupted link or rebuilds a verified partial write. Verification alone never repairs files. Leave unknown files, old temporary names and conflicting links for review.
- **Interrupted revision.** A build checks all completed release lists before retiring an abandoned promotion. It keeps shared batches and saves interrupted files in `data/quarantine/bronze/interrupted/` before removing their unfinished names. A final batch without a trusted reference blocks recovery. Investigate the files before retrying.
- **Invalid input.** A build stops at the first failure. Inspect the private issue record in `data/quarantine/bronze/` if present. Leave the source and earlier runs intact. Follow [Bronze recovery](acquisition.md#recover-bronze-files) or restore verified evidence for the exact snapshot. Recheck the affected source before retrying.
- **Missing or conflicting output.** Rebuild a missing manifest from verified inputs. Preserve conflicting files for review. Never overwrite them or trust an earlier success after a failure. Changed source releases and competing revisions need a separate review.

### Read a verified release

Use [verified_matches](../src/data_collection/processing.py) from the project environment. Pass the absolute checkout path. It holds the worker lock, verifies the release, then yields each row and its checked JSON bytes. Read those bytes directly. For Register, profile or media inputs, check the current release and verify the exact bytes against its referenced checksums. Keep results provisional until the reader finishes successfully.

For historical profile replay, call [verified_profiles](../src/data_collection/releases.py) with the absolute checkout path and the full SHA-256 of a trusted release. It returns the checked JSON bytes for players, portraits and stadiums. Versions 1 and 2 resolve by checksum to the preserved snapshots. Missing or changed bytes block replay. Finish reading matches before opening this separate locked reader.

The lock coordinates CricIntel workers. The processor checks file and directory identities, receipt and object sets, and every match directory. It repeats checks around publication and when the reader finishes. These checks cannot freeze the filesystem. An external writer can still race individual operations or change a file after a check. Keep other writers stopped and use only the bytes each reader verified.

## Plan historical acquisition offline

The [planner](../scripts/plan_acquisition.py) prints one JSON object per selected source. Omit the filters to list the entire [catalogue](../configs/sources.json). It has no download mode and creates no acquisition files.

```bash
.conda/cricintel/bin/python -I scripts/plan_acquisition.py --source cricsheet-wpl --source cricsheet-people
.conda/cricintel/bin/python -I -m pytest -q tests/test_download.py tests/test_archives.py
```

These tests use synthetic data and simulated HTTP. See the [acquisition design](acquisition.md#historical-acquisition) and [manifest fields](manifests.md#acquisition-manifest).

## Browse Bronze offline

Open the CricIntel folder in VS Code. In Explorer, expand `data → bronze → matches → leagues → wpl`, choose a year and click a JSON file. Open `players` or `stadiums` under `bronze` for the CSVs. The same files open directly in Ubuntu Files.

No command is required to browse them. If Explorer hides ignored files, use **File → Open File** to select a path directly.

The 92 Women’s Premier League (WPL) and Register files are local read-only presentation copies. The commands in this section apply only to that pilot. Git excludes them. The original evidence remains under `data/downloads/`.

On a checkout with the reconciled pilot already present, the optional [Bronze command](../scripts/bronze.py) works entirely offline.

```bash
.conda/cricintel/bin/python -I scripts/bronze.py build
.conda/cricintel/bin/python -I scripts/bronze.py materialize
.conda/cricintel/bin/python -I scripts/bronze.py verify
.conda/cricintel/bin/python -I scripts/bronze.py list
.conda/cricintel/bin/python -I scripts/bronze.py read data/bronze/matches/leagues/wpl/2023/delhi_capitals_vs_gujarat_giants_2023-03-11_1358937.json
.conda/cricintel/bin/python -I scripts/bronze.py read data/bronze/players/players.csv
```

`build` checks or creates the catalogue in `data/bronze/manifests/`. `materialize` creates missing files and checks the complete set. `verify` checks without writing. Both stop on conflicts. Check the [recovery steps](architecture.md#medallion-storage) before retrying. `list` and `read` use the catalogue and verified sources independently of the copies.

- `data/bronze/matches/leagues/wpl/` contains 22 JSON files in each playing year from 2023 through 2026. Split-season labels remain in the inventory.
- `data/bronze/players/players.csv` and `data/bronze/players/player_names.csv` expose the full People Register and its aliases. The master includes officials.
- `data/bronze/stadiums/stadiums.csv` and `data/bronze/stadiums/stadium_names.csv` expose venues and their aliases.

See the [storage layout and recovery steps](architecture.md#medallion-storage) and [naming conventions](../PROJECT_CONTEXT.md#naming-conventions). Silver, Gold and warehouse processing are planned.

## Calendar-year history

The [year runner](../scripts/acquire_years.py) uses the [reviewed endpoints](../configs/years.json), the existing pilots and a private SQLite index. Start in the repository root. The default prints the remaining year routes relative to the pilots.

Verification checks original archives, inventories and readable files offline. Reporting repeats verification and writes an immutable local summary under `data/reports/coverage.json`.

```bash
.conda/cricintel/bin/python -I scripts/acquire_years.py
.conda/cricintel/bin/python -I scripts/acquire_years.py --verify
.conda/cricintel/bin/python -I scripts/acquire_years.py --report
```

Use `--execute` only for authorised acquisition. It retrieves missing observations serially. `--through 2015`, for example, limits new retrieval to that year inclusive.

Existing later observations still participate in verification. `--rebuild` restores missing outputs from local inputs. See [recovery](acquisition.md#year-checkpoints) before handling an interruption or damaged file.

The authoritative global selection is in [global.sqlite](manifests.md#calendar-year-index). Every report and dataset stays outside Git.

Browse `data/bronze/matches/` directly in Ubuntu Files or VS Code. Select `international/`, `domestic/` or `leagues/`, then format or competition, gender and first playing year. The original WPL layout is unchanged.

See [actual coverage and limitations](archive/phase3c2_acceptance.md).

## Offline quality audit

Run `.conda/cricintel/bin/python -I scripts/audit_history.py` on the complete Phase 3C.2 snapshot. The [audit](archive/phase3c3_acceptance.md) checks the global inventory and physical copies, then recounts annual members once under the acquisition lock.

It writes the verified snapshot to `data/reports/quality.json`. A missing input, new revision, inconsistent index or changed warning decision stops the run. Preserve the evidence and investigate before retrying. Keep reports out of Git.

Apply the [attribution holds](archive/phase3c3_acceptance.md#scoring) even for structurally valid matches.

## Verify Wikidata references offline

Run `.conda/cricintel/bin/python -I scripts/acquire_wikidata.py` with the private cache and Cricsheet inventory present. It checks ten items and prints the coverage report path. Read the [pilot record](archive/phase3c5a_acceptance.md) before recovery.

The separate `--execute` switch can contact Wikidata for missing items and requires acquisition approval.

## Audit competitions offline

Run these in the private checkout with the accepted Cricsheet, quality and Wikidata snapshots present.

```bash
.conda/cricintel/bin/python -I scripts/audit_competitions.py
.conda/cricintel/bin/python -I scripts/audit_competitions.py --verify
```

The first command builds or checks a local `data/reports/competitions.json`. The second requires the identical report without writing. Use [sections and fixture IDs](manifests.md#competition-inventory) to navigate it.

See [coverage and limits](archive/phase3c5d_acceptance.md) before using totals.

## Reconcile history offline

With the accepted private inputs and all three pinned reports present, run these sequentially.

```bash
.conda/cricintel/bin/python -I scripts/reconcile_history.py
.conda/cricintel/bin/python -I scripts/reconcile_history.py --verify
```

The first command creates or verifies the private [historical manifest](manifests.md#historical-manifest). The second requires the identical file. Neither fetches data.

Use the [accepted digest and eligibility rules](archive/phase3c6_acceptance.md) before selecting records. A fresh Git checkout lacks the local evidence.

## Player portraits offline

### Move previews from an older checkout

Only use this migration with the private player snapshot from `378c9e4`. Run `.conda/cricintel/bin/python -I scripts/move_previews.py` to check the plan offline. Add `--apply` to move the 29 previews and update the linked manifests, reports and galleries.

The command uses same-filesystem renames and refuses conflicting files. After an interruption, rerun the plan and resume with `--apply`. Restore missing evidence from a trusted backup. Never overwrite a conflict. A completed plan shows zero pending changes. Then run the [final collection audit](#final-collection-audit).

Run `.conda/cricintel/bin/python -I scripts/photo_review.py --jerseys` for the current 29 portraits. Open `data/reports/players/jerseys.html` for credits and coverage. The commands below reproduce the earlier snapshots.

Run `.conda/cricintel/bin/python -I scripts/photo_review.py` for the [earlier coverage review](photo_review.md), including the original verifiers. It checks match hashes, coverage by competition and the private backlog.

Add `--batch check_category` to list a batch of missing player IDs offline. Resume with `--after` and the last completed ID.

[Phase 3D.1](archive/phase3d1_acceptance.md) covers 14,137 roster players. Open `data/reports/players/expanded.html` locally for all 25 reviewed jersey portraits, per-file credits and coverage by citizenship and gender.

The [original 20](archive/phase3d_acceptance.md) remain in `players.html`. The private snapshot and its inputs are excluded from Git.

```bash
.conda/cricintel/bin/python -I scripts/expand_players.py
```

This compares both private snapshots offline. Use `--build` to create missing derived outputs from the same verified evidence. Conflicts stop the run. The original `scripts/players.py --pilot` checks only the early 14-person discovery sample.

The decoder uses the existing Ubuntu Pillow installation in a separate process. New acquisition requires separate approval.

## Stadium samples offline

Open `data/reports/stadiums/stadiums.html` locally for the [Phase 3E gallery](archive/phase3e_acceptance.md). It shows 133 licensed views across 90 grounds, including all 12 approved samples. Select a photo to see the full local rendition.

Each card includes the source, author, licence and venue evidence. The original `gallery.html` and `gallery.jpg` remain the pilot record.

Run `.conda/cricintel/bin/python -I scripts/stadiums.py` to verify the [manifest](manifests.md#stadium-pilot), credits, files, gallery and coverage offline. Use `--pilot` for the original sample alone.

Add `--build` only to restore missing derived files from the same private evidence. A Git clone alone cannot reproduce the gallery. No automatic downloads.

## WPL pilot

The WPL pilot is complete. Its default command only prints a plan.

The [pilot CLI](../scripts/acquire_pilot.py) allows WPL and the four Register files only. Use `--source pilot` for all five or repeat `--source` with individual IDs shown by `--help`. Partial selections only acquire inputs.

```bash
.conda/cricintel/bin/python -I scripts/acquire_pilot.py --source pilot --dry-run
.conda/cricintel/bin/python -I -m pytest -q tests/test_pilot.py
```

For an authorised run, use the first command below. It verifies existing observations locally and **downloads missing inputs**. The second command deliberately contacts the provider again. Use it only for an approved new snapshot after rechecking terms.

```bash
.conda/cricintel/bin/python -I scripts/acquire_pilot.py --source pilot --execute
.conda/cricintel/bin/python -I scripts/acquire_pilot.py --source pilot --execute --refresh
```

A full run prints the path of the private inventory. Inspect rejection and unresolved-ID counts before use. A cache hit makes no claim about provider freshness.

See [recovery](acquisition.md#limits-and-recovery) and the [Phase 3C gate](archive/phase3_readiness.md#phase-3c-decision).

## Multi-format history

Use the calendar-year verifier for the current snapshot.

The [history runner](../scripts/acquire_history.py) uses the reconciled WPL and Register snapshot. From the repository root, the default command prints the three approved endpoints.

Verification checks the local inputs, inventory and physical files without writing. Rebuild restores missing outputs from local archives. It stops on conflicting files.

```bash
.conda/cricintel/bin/python -I scripts/acquire_history.py
.conda/cricintel/bin/python -I scripts/acquire_history.py --verify
.conda/cricintel/bin/python -I scripts/acquire_history.py --rebuild
```

Only for an authorised retrieval, use `.conda/cricintel/bin/python -I scripts/acquire_history.py --execute`. This may download missing 2001, 2003 and Hundred inputs. It checks cached bytes locally.

Once the global index exists, the history CLI delegates verification and rebuilding to the year runner. Its pilot-only `--execute` then checks cached history offline to avoid mixing catalogue scopes.

Use its [calendar workflow](#calendar-year-history) for the wider selection.

In Explorer or Ubuntu Files, open `data/bronze/matches/international/test/`, `international/odi/` or `leagues/the_hundred/` under the matches folder, then select gender and first playing year.

The pilot history catalogue links those 530 JSON files and the original WPL files to their source archives. For counting and revision selection use the [inventory](manifests.md#history-inventory).

## Move an older checkout

The [folder layout](architecture.md#medallion-storage) uses `src/data_collection/` for Python and `data/downloads/` for source evidence. Open `data/bronze/` for readable matches, Register CSVs and Wikidata items.

Use `data/reports/` for [verified reports](archive/phase3c6_acceptance.md#accepted-snapshot). Git excludes all local data.

For a pre-move copy of the approved snapshot, stop writers and run these commands in order. Skip the move on a fresh checkout. An already migrated checkout needs only `verify`.

```bash
.conda/cricintel/bin/python -I scripts/move_data.py plan
.conda/cricintel/bin/python -I scripts/move_data.py apply
.conda/cricintel/bin/python -I scripts/move_data.py verify
.conda/cricintel/bin/python -I scripts/reconcile_history.py
.conda/cricintel/bin/python -I scripts/reconcile_history.py --verify
```

Keep the private [path map](manifests.md#file-locations) with the data. The Linux mover checks for collisions, preserves file contents and updates both SQLite path fields in one transaction. After interruption, the marker blocks other collection jobs.

Rerun `apply` to finish or run `.conda/cricintel/bin/python -I scripts/move_data.py undo` to restore the mapped files and index paths before using the original code. Undo leaves the map and later reports intact. Preserve conflicts for investigation.

Never remove the marker manually or mix layouts.

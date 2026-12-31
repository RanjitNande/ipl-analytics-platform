# Working on CricIntel

Start each session with this file, the [project brief](PROJECT_CONTEXT.md), [README](README.md), [progress](docs/project_progress.md), [decisions](docs/decision_log.md) and the active phase’s technical notes. The brief defines requirements.

Progress records results. Ask Ranjit Nande about material conflicts before changing approved requirements.

For Phase 3 checks, follow the [offline audit](docs/commands.md#final-collection-audit). Use the current portrait manifest for assignments. Earlier reports describe their own snapshots.

## Before work

- Check the branch, remote, working tree and staged changes. Use this checkout on `main`, tracking `origin/main` in `RanjitNande/ipl-analytics-platform`. Preserve user edits, history, repository name and branches.
- Leave the original VM intact. Never inspect, fetch, check out or reuse the backup branch or any earlier project's code, files, databases, service volumes or models. Use fresh project storage.
- Confirm the approved objective, dependencies, approach and plan. Test each component as you go. Get separate approval for system changes, scope or design changes, pilot expansion, refreshes, enrichment, later phases and publication. Explain system changes first.
- Keep cost at ₹0. Check current RAM and disk before each workload. Follow the [native limits](docs/environment_setup.md#native-resource-plan). Run one heavy job at a time. Keep Spark spill off memory-backed `/tmp`.

## Build and test

Use native dual-boot Ubuntu 26.04.1 LTS on x86-64. Run `./scripts/setup_environment.sh` and `.conda/cricintel/bin/python -I -m pytest`. See [setup and recovery](docs/environment_setup.md). Leave base Conda and system Python unchanged.

Review [environment.yml](environment.yml), the [Linux lock](conda-linux-64.lock) and [SHA-256 checksums](conda-linux-64.sha256) together. Check every new build against official channel metadata before changing pins. Reuse supported tools.

Install infrastructure only with justification and approval.

Use typed Python modules, explicit schemas, parameterised SQL, pinned dependencies and reproducible tests. Define what each row means, its keys and its update rules before adding a table. Quarantine invalid inputs with the source and reason.

## Protect data and identities

- Check permission for retrieval, storage, transformation and display. Keep versions, IDs, notices and credits. Never bypass controls. Check Git exclusions before retrieval. Store credentials in environment variables or ignored private files. Restrict credentials and recovery bundles to the owner. Use placeholders in examples and redact logs.
- Follow the [naming rules](PROJECT_CONTEXT.md#naming-conventions) and [storage layout](docs/architecture.md#medallion-storage). Keep downloads and generated records under `data/`, models under `models/` and runtime state in ignored paths. Never rename Spark parts or Delta logs.
- Verify readable Bronze files against their sources. Never recover from a presentation copy, create writable aliases or overwrite a conflict. Preserve the [migration map](docs/commands.md#move-an-older-checkout) and resolve old paths with [current_path](src/data_collection/paths.py). Keep each match version once and retain every archive membership. Exclude revision conflicts from totals.
- [Verify Bronze](docs/commands.md#process-bronze-offline) before using a processing manifest. Read matches through `verified_matches`. Replay profiles through `verified_profiles` with a trusted release hash. Verify all other inputs against the returned manifest at the point of use. Commit downstream results only after all checks finish. Never load a directory of batches or use a previous result after a failure.
- Follow the [Phase 3 sequence](docs/project_progress.md#historical-sequence) and [source restrictions](docs/historical_sources.md). The combined archive remains blocked. Verify [calendar archives](docs/commands.md#calendar-year-history), Wikidata, competitions and the historical manifest offline. Keep provisional classifications. Apply [record-level restrictions](docs/archive/phase3c6_acceptance.md#analytical-eligibility) and [scoring rules](docs/archive/phase3c3_acceptance.md#scoring) before analysis.
- Keep approved photos in `data/bronze/images/` and player thumbnails in `data/previews/players/`. Reserve `data/previews/stadiums/` for future venue thumbnails. Never store image files in Silver or Gold.
- Verify portraits with `scripts/expand_players.py` and stadiums with `scripts/stadiums.py` offline. Keep approved pilots, removal records, decisions and private evidence. Enforce [portrait and venue standards](PROJECT_CONTEXT.md#worldwide-photographs). Check stable IDs and [each file's rights](docs/data_sources.md#photograph-sources) before retrieval or display.
- Label replay throughout. Never invent observations, metrics, predictions or savings. Use labelled synthetic fixtures only in isolated tests or approved demos. Exclude them from analytics. Evaluate models in time order with information available at prediction time.
- Follow the [planned Ubuntu design](PROJECT_CONTEXT.md#architecture-and-tools-by-purpose). Test integration, authentication and access controls before claiming readiness. No paid hosting, Windows dependency or public exposure. Cloud work needs an explicit request and separate approval.

## Documentation standard

Write all future Markdown in plain English. Use short sentences, descriptive headings and consistent lists or tables. Explain technical terms on first use. Lead with what works, then label plans, assumptions and limits.

Keep each rule in one place and link to it. Put dated audits in [the archive](docs/archive/README.md). Preserve commands, dates, results, corrections, licences and security limits. Check links after every move.

## Required phase exit checks

Record evidence for each check. Explain any skip. A skipped check never counts as a pass.

1. Confirm scope and exit criteria. Review every changed source file, including input validation, failures and recovery.
2. Run unit and negative tests. Run integration, repeat and restart tests. Check dependencies, builds and hashes.
3. Compare counts at the same level of detail. Verify source history, identity, permissions, credits and security. Check hashes, recovery, ignore rules and resource limits before and after changes. Measure CPU, RAM and disk for the stated workload.
4. Check branch, upstream, status and staging. Review both diffs and whitespace. Inspect logs, notebooks and files for secrets, private data and generated output. Keep commits local and focused. Never force-push.
5. Update relevant requirements, design, sources, field definitions, decisions, trade-offs, recovery steps, progress, interview notes and working rules. Update the brief for approved changes.
6. Report commands, results, errors, skips, unknowns, blockers and proposed next steps. Stop for explicit approval. Phase approval never grants publication rights.

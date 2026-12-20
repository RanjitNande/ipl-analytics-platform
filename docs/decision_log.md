# Decision log

Started 19 December 2026, updated 20 December 2026. Decisions marked **proposed** require the relevant phase approval before implementation.

| ID | Status | Decision and reason | Revisit when |
| --- | --- | --- | --- |
| D01 | Applied | Develop on the existing empty `main`. The direct workspace instruction supersedes the earlier orphan-branch proposal. GitHub HEAD, local HEAD and the tracking ref agreed before edits. Preserve history and leave the backup alone. | Ranjit explicitly changes branch policy. |
| D02 | Applied | Commit locally after a scoped review. Keep all pushes approval-only. The GitHub branch metadata reported `protected: false` for main. No server-side policy was changed. | Before any approved push, check main again and stop on divergence. |
| D03 | Applied | Exclude private settings, source data, models, binary archives, checkpoints and service state from version control. Keep the repository focused on reproducible code and documentation. | New runtime directories or file formats appear. |
| D04 | Superseded by D11 | Ubuntu 24.04 LTS was the proposed replacement guest because Ubuntu 18.04 is outside standard maintenance. | Retained to explain the original Phase 1 recommendation. |
| D05 | Proposed | Use Cricsheet JSON and registers with attribution. Start with the WPL archive to validate several seasons at low compressed input size. Expand by competition and format. | A measured pilot shows its actual resource use, completeness and gaps. |
| D06 | Proposed | Keep original files immutable, use local Spark and Delta for validated rows, and publish compact summaries into MySQL Community. Run resource-heavy stages sequentially. | Query plans, observed resource use or recovery tests justify a change. |
| D07 | Proposed | Use clearly labeled historical replay for the first streaming demo. Free API evidence is insufficient for sustained delivery-level ingestion, archiving and display. | A provider confirms ₹0 access, permitted uses, coverage and a measured update cadence. |
| D08 | Proposed | Delay auction predictions and optimized recruitment until licensed prices, roles, eligibility and dated rules exist. Do not infer costs from performance. | Adequate data supports chronological evaluation and constraint checks. |
| D09 | Proposed | Introduce Airflow, streaming services, ML and dashboards after a reconciled historical report. Use scoped environments and service profiles. | Each phase demonstrates a need and fits the VM. |
| D10 | Applied, Phase 2 | Use the existing Miniconda executable to provision a local Python 3.12.16 environment from 34 pinned conda-forge builds. Package compatibility was verified on glibc 2.27. | Rebuild from the same lock on the native machine. Leave the guest's glibc and system Python unchanged. |
| D11 | Destination selected, transfer pending | Ranjit chose an existing native dual-boot Ubuntu 26 installation with a 120 GB partition. Move only CricIntel through Phase 2. Keep the VM and its files. Preserve the default branch and require separate approval for a push. | Verify the [native acceptance checks](ubuntu26_migration.md) on the actual partition. Phase 3 remains on hold. |

The [source review](data_sources.md), [VM audit](environment_setup.md) and [verification record](project_progress.md) contain supporting observations.

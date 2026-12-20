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
| D09 | Proposed | Introduce Airflow, streaming services, ML and dashboards after a reconciled historical report. Use scoped environments and service profiles. | Each phase fits the measured native workload budget. |
| D10 | Applied, Phase 2 | Use the existing Miniconda executable to provision a local Python 3.12.16 environment from 34 pinned conda-forge builds. Package compatibility was verified on glibc 2.27. | Native rebuild verified in D12. Preserve the original guest. |
| D11 | Applied | Use the existing native Ubuntu 26.04.1 LTS dual boot for development through Phase 2. Root measured 137 GiB. Preserve the VM and the original main-only handoff. | Phase 3 and publication each need approval. |
| D12 | Applied | Install checksum-verified Miniconda 26.10.0 per user approval. Use the unchanged lock and override default channels in the creation command. The unmodified client requested unrelated terms. | Recheck the [acceptance evidence](native_acceptance.md) after a dependency or host change. |
| D13 | Proposed | Size each stage against available memory on Ubuntu. Transfer permitted, verified aggregates to Windows for Power BI after shutdown. | Measure each [workload](environment_setup.md#native-resource-plan) and test the [export](architecture.md#windows-power-bi-handoff) in its approved phase. |

The [source review](data_sources.md), [environment record](environment_setup.md) and [verification record](project_progress.md) contain supporting observations.

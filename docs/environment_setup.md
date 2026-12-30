# Ubuntu setup and recovery

The tested host runs native Ubuntu 26.04.1 LTS on x86-64. It has a 137 GiB ext4 root filesystem. Keep the original Ubuntu 18.04 VM as a recovery point. It is outside standard security maintenance. Leave partitions, boot settings and Windows alone.

- **Existing checkout:** use [daily development](#daily-development). Skip installation if the environment works.
- **Missing Conda:** [check the host](#check-the-host), then [find or install Conda](#find-or-install-conda).
- **Missing environment:** [rebuild and verify](#rebuild-and-verify) using the Linux lock.
- **Planning a workload:** check [resource limits](#native-resource-plan) and [compatibility](#technology-compatibility).

See the [native audit](archive/native_acceptance.md) and [original handoff](archive/ubuntu26_migration.md). Do not repeat the clone or transfer during routine setup.

## Daily development

Run from the existing Linux checkout. The PATH change lasts for this terminal. VS Code can use `.conda/cricintel/bin/python` directly.

```bash
cd "$HOME/CricIntel"
export PATH="$HOME/miniconda3/condabin:$PATH"
./scripts/setup_environment.sh
.conda/cricintel/bin/python -I -m pytest -q
CRICINTEL_TEST_HTTPS=1 .conda/cricintel/bin/python -I -m pytest -q
```

The project’s private environment directory is called its prefix. The script creates or checks it, runs `pip check` and [environment checks](../tests/test_environment.py). The full pytest command also discovers [setup regression tests](../tests/test_setup.py). Two HTTPS checks are opt-in.

See the [latest results](project_progress.md). An intact prefix needs neither activation nor networking.

### Package integrity

Use a trusted checkout. The first line of [conda-linux-64.sha256](../conda-linux-64.sha256) covers the exact [lock](../conda-linux-64.lock). Each remaining line binds one archive filename to its published digest in lock order.

A digest is a checksum used to detect changed bytes. Keep the original MD5 fragments for Conda's explicit format. The stronger check runs independently before creation.

1. The script checks project paths, lock digest, row count, order and HTTPS origin. A fresh install requires 21 GiB free, including the 20 GiB reserve.
2. It copies regular archives from ignored `.conda/pkgs/` or downloads missing ones directly with curl, refusing redirects. For a strictly offline build use `CONDA_OFFLINE=true ./scripts/setup_environment.sh`. Supply all compressed packages in that checkout's own cache.
3. It verifies each archive with `sha256sum` in a private temporary directory before running Conda offline. Conda sees only checked archives and their source URLs. This avoids reusing previously extracted packages. The script removes its temporary directory on exit. On a mismatch preserve the suspect file for investigation. Never edit a digest to make a failure pass.
4. Repeat runs check the existing prefix, records and remaining cached archives without reinstalling. Run `conda doctor -p "$PWD/.conda/cricintel"` to check installed files. A digest does not authenticate an untrusted checkout or replace review.

For approved updates, match each exact subdirectory, filename, name, version, build, size and digests with the official [linux-64](https://conda.anaconda.org/conda-forge/linux-64/repodata.json.zst) or [noarch](https://conda.anaconda.org/conda-forge/noarch/repodata.json.zst) index.

Verify downloaded bytes independently. Review the YAML, explicit lock, checksums and tests in the same change. Retest cold creation, offline reconstruction, repeat setup and failure paths. This procedure was tested with the native Conda client.

## Check the host

Boot the existing Ubuntu installation and open a Bash terminal as the regular user. The home path may differ from the VM. Select a writable location on the Linux filesystem with executable files, symlink support and adequate space.

Keep the checkout off shared Windows filesystems.

```bash
cat /etc/os-release
uname -m
dpkg --print-architecture
getconf GNU_LIBC_VERSION
nproc
free -h
findmnt -T "$HOME" -o TARGET,SOURCE,FSTYPE,OPTIONS
df -h "$HOME" /tmp
df -i "$HOME"
for tool in git curl sha256sum bash awk conda; do command -v "$tool" || true; done
```

- Confirm Ubuntu 26.04 LTS or 26.10 and `x86_64` / `amd64`. The [Ubuntu support calendar](https://ubuntu.com/about/release-cycle) lists standard maintenance through May 2031 for 26.04 LTS and July 2027 for 26.10. Prefer 26.04 LTS if choosing between installations. The existing lock cannot be used on ARM.
- Confirm the mount containing the intended checkout has write and execute access and is on the intended partition. Measure available space directly. The script checks for 21 GiB free before creation to retain the 20 GiB native reserve. Allow additional space for the installer, base Conda and temporary files. Check again after installation.
- Use the native CPU, memory and disk readings for future sizing. VM figures are historical. No Spark, MySQL, Kafka, Docker or Airflow installation is needed for this move.

If Git, curl or trusted system certificates are missing, their installation changes the native OS. Obtain approval for those changes first. On an approved Ubuntu system, the following installs only prerequisites. Skip this block when the tools are present.

```bash
sudo apt-get update
sudo apt-get install git curl ca-certificates
```

## Find or install Conda

If a compatible Conda is already installed, run `type -P conda` and `conda --version`. Reuse it when available. The tested client versions are 4.10.3 and 26.10.0. If only the Miniconda PATH entry is missing, use the export below for this terminal.

For a fresh installation, obtain approval before writing outside the checkout and review the [official installer index](https://repo.anaconda.com/miniconda/) and [Miniconda license](https://www.anaconda.com/legal/terms/miniconda) first.

This example pins the Linux x86-64 installer and checks its published SHA-256 before execution. It is an interactive, single-user installation.

Choose `$HOME/miniconda3` at the prefix prompt, using the expanded absolute path, and decline automatic shell initialization. Review the prompts and terms yourself. Do not run the installer with sudo or overwrite an existing Conda prefix.

```bash
(
  set -euo pipefail
  [[ ! -e "$HOME/miniconda3" && ! -L "$HOME/miniconda3" ]]
  work=$(mktemp -d)
  cd "$work"
  file=Miniconda3-py312_26.10.0-0-Linux-x86_64.sh
  curl --fail --show-error --location --proto '=https' --proto-redir '=https' \
    "https://repo.anaconda.com/miniconda/$file" -o "$file"
  printf '%s  %s\n' 51e619f0facac44e9c51a5dff6c93d28724addbddf45564a02868af93fe33a67 "$file" \
    | sha256sum --check -
  bash "$file"
)
```

In each new terminal that needs this Conda installation, run the following. For an existing installation elsewhere, use its actual `condabin` path.

```bash
export PATH="$HOME/miniconda3/condabin:$PATH"
type -P conda
conda --version
```

The [installer requires glibc 2.28 or newer](https://www.anaconda.com/docs/getting-started/miniconda/system-requirements). If the hash, certificate checks or architecture differ, stop and verify the source and platform.

Keep TLS verification enabled. A prompt asking to accept additional channel terms requires your review.

## Rebuild and verify

Use the repository's [setup script](../scripts/setup_environment.sh) and [explicit Linux lock](../conda-linux-64.lock). The [manifest](../environment.yml) lists direct versions. The lock identifies all exact builds.

Preserve its [SHA-256 manifest](../conda-linux-64.sha256) and follow the [integrity procedure](#package-integrity). Do not copy the old prefix, mix in system packages, or install anything from a different project.

```bash
cd "$HOME/CricIntel"
bash -n scripts/setup_environment.sh
./scripts/setup_environment.sh
.conda/cricintel/bin/python -I -c 'import sys, ssl; print(sys.executable, sys.version, ssl.OPENSSL_VERSION)'
.conda/cricintel/bin/python -I -m pip --no-cache-dir check
.conda/cricintel/bin/python -I -m pytest -q
CRICINTEL_TEST_HTTPS=1 .conda/cricintel/bin/python -I -m pytest -q
./scripts/setup_environment.sh
git status --short --branch --untracked-files=all
du -sh .conda
df -h . /tmp
```

Check every command's result before continuing. Expected results follow.

| Check | Required evidence |
| --- | --- |
| Interpreter | The new checkout's `.conda/cricintel/bin/python`, Python 3.12.16, pip 26.3.1, pytest 9.2.0 |
| Package set | All 34 locked builds agree with Conda metadata. pip reports no broken requirements. |
| Local tests | Setup runs environment checks. Full offline pytest adds installation regression cases and skips only the two network checks. |
| Complete suite | Use the [current run record](project_progress.md) for counts. The original handoff had six tests. The network checks require direct HEAD responses from the Cricsheet catalogue and PyPI. |
| Repeat setup | Reports the existing environment and passes without reinstalling. |
| Repository | Confirm the recorded handoff before edits. Keep later reviewed commits on `main` tracking `origin/main`. The prefix, caches and credentials stay out of Git. |

In VS Code, select **Python: Select Interpreter** and the new checkout's `.conda/cricintel/bin/python`. Using the explicit interpreter works without activation. For an interactive Bash session with this Miniconda installation, activation is optional.

```bash
source "$HOME/miniconda3/etc/profile.d/conda.sh"
conda activate "$HOME/CricIntel/.conda/cricintel"
python --version
conda deactivate
```

## Troubleshooting

- **Channel terms prompt.** Use the reviewed setup script with `--override-channels` and the explicit conda-forge channel. Check the URLs and active Conda version. The lock needs no defaults. Do not accept unrelated channel terms or disable TLS to recover.
- **Manifest or checksum failure.** Stop. Verify the reviewed commit, index entry and corresponding archive. Preserve failed files separately and recover from a trusted source. Never bypass verification.
- **Setup interrupted or build mismatch.** Preserve the failed prefix for diagnosis. Retry from a fresh destination with the verified commit and lock. Avoid `conda update --all`, force flags and deleting the old environment. The audited native script can reconstruct offline from all verified compressed archives. Legacy VM Conda needed extracted packages. Leave the VM intact.
- **Permission or storage error.** Check the filesystem mount, available space, owner and executable bit. Move the proposed destination to a suitable native Linux location. Avoid recursive permission changes or running project setup with sudo.
- **Only the network checks fail.** Confirm system time, DNS, certificate trust, proxy policy and outbound HTTPS. Re-run the full suite after resolving the error. Record the problem separately from local runtime results.
- **Handoff incomplete.** Leave the native checkout untouched for investigation. Resume from the unchanged VM and recorded commit. Keep one active writer to avoid divergent changes. Preserve both copies if new work exists. Never reset or force-push to reconcile them.
- **Dual boot.** Preserve the host boot configuration. The [local Ubuntu demonstration](architecture.md#unified-local-website) requires no reboot or reporting handoff.

Record the native OS version, architecture, filesystem, free disk, memory, installed Conda version, full Git tip and test summary. Retain the VM and recovery copy after verification. New acquisition needs approval.

## Technology compatibility

| Stage | Evidence and gate before use |
| --- | --- |
| Native runtime | Ubuntu 26.04.1 x86-64, glibc 2.43, Conda 26.10.0, Python 3.12.16, pip 26.3.1, pytest 9.2.0 and OpenSSL 3.6.5 verified. Git, Bash, curl and SHA-256 tooling exercised. VS Code version checked. |
| Acquisition | Standard JSON, CSV and ZIP libraries available. Prove Requests and Pydantic pins against Python and TLS if needed. BeautifulSoup only for permitted HTML. |
| Processing and streaming | Check supported OpenJDK, PySpark, Scala, Delta, Parquet and Kafka connector versions together. Test local batch and KRaft restart with real checkpoints. |
| Warehouse and scheduling | Verify MySQL Community, Connector/Python, optional Connector/J or SQLAlchemy and transactions. Use separate Airflow constraints and a supported isolated metadata database. Check scheduler memory. |
| Analysis and optimisation | Resolve NumPy, pandas, SciPy, scikit-learn, Joblib and OR-Tools together. Test CPU wheels and reload. Confirm plotting libraries and Jupyter only when needed. |
| Presentation and deployment | Verify FastAPI, Uvicorn, Dash, Plotly, Bootstrap, Grafana OSS, Docker Engine and Compose before use. Exercise CI separately. Evaluate Superset and NGINX in the [interview profiles](#interview-profiles). |

Except for observed runtime evidence, these are future compatibility checks. The [original VM candidate versions](archive/vm_environment.md) are not approved pins.

## Native resource plan

The machine exposes 18 logical CPUs, about 14 GiB usable memory and 6.8 GiB swap. The planning snapshot allowed 6.6 GiB available RAM and 99 GiB free disk. During acceptance the host reported 4.8 GiB available and 97 GiB free before installation.

Available RAM later fell below 4 GiB. Plan around the current reading, especially while a desktop and IDE are open.

**Proposed limits for later approved trials.** Run one row at a time. Reserve 2 GiB of currently available memory for variation and cap the entire trial at the smaller of 4.5 GiB and `MemAvailable minus 2 GiB`. At 6.6 GiB available that allows 4.5 GiB.

At 4.8 GiB it allows 2.8 GiB. Defer a row that exceeds the allowance, or retest a smaller workload. Count all workers, Python processes, JVM overhead, services and any container runtime. Swap is a warning signal, never extra capacity.

None of these targets has been benchmarked.

| Phase and workload | Starting CPU and total incremental memory target | Execution and storage |
| --- | --- | --- |
| 3–4 · Retrieve and inspect | One Python process, 0.5 GiB | Stream one approved archive and register snapshot. Check expanded sizes before writing. |
| 5 · Spark and Delta | `local[2]`, four shuffle partitions, 2 GiB driver heap within 3.5 GiB total | Use one writer and bounded batches. Set Spark local scratch under ignored `tmp/spark/` on ext4. Stop Spark before loading MySQL. Try four threads only after measuring. |
| 6 · MySQL Community | One or two CPUs, 1.5 GiB server target including a 512 MiB buffer pool plus 0.5 GiB loader | Load compact Gold batches. Use fresh private storage, loopback access and few connections. Stop serving before the next heavy job. |
| 7 · Historical replay | One combined KRaft broker/controller with 512 MiB heap and Spark `local[1]` with 1.5 GiB heap. Target 4 GiB total including producer and overhead. | Start at one partition and a bounded input rate. Limit retention by time and bytes, checkpoint on disk, then stop both before MySQL publication. |
| 8 · Airflow | Two CPUs, 4 GiB initial allowance for orchestration and a light task | [Airflow recommends at least 4 GB](https://airflow.apache.org/docs/apache-airflow/stable/installation/prerequisites.html). Profile its metadata store and processes together. Disable sample DAGs, allow one active run and one task slot. Keep heavy jobs directly runnable until combined measurements fit. |
| 9–11 · Analytics and training | One or two workers, 3 GiB combined | Limit numerical library threads and in-memory columns. Fit one model or solver at a time. Save versioned outputs under `models/`. |
| 12–13 · Serving and monitoring | MySQL plus **one** of Grafana OSS, FastAPI or Dash, two CPUs and 2.5 GiB combined | One web worker, read-only queries, bounded pages and refresh intervals. Use recorded operational events. Test additional consumers only after measuring the combination. |
| 13–14 · BI and integration | Measure each service alone before combining profiles | Include Superset metadata, proxy, browser and container costs in the same memory ceiling. |

**Disk budget.** Keep at least 20 GiB free on the shared root filesystem. At 99 GiB free this leaves 79 GiB, and at 95 GiB free it leaves 75 GiB. Recalculate from `df -B1 .` before each stage.

As a first trial, cap additional use at 55 GiB total across the following categories. No space has been allocated in advance.

| Additional storage | GiB |
| --- | ---: |
| Environments, caches and any later approved images | 10 |
| Bronze, registers and quarantine | 5 |
| Silver, Gold and retained Delta versions | 10 |
| Downloads in progress, extraction, shuffle and temporary copies | 12 |
| MySQL data, staging and indexes | 5 |
| Kafka retention and checkpoints | 3 |
| Airflow and Superset metadata, Grafana and logs | 2 |
| Model artifacts and approved exports | 8 |

Check `free -h`, `vmstat 1`, `df -h . /tmp` and targeted `du -sh` readings before and during a run. The native `/tmp` is tmpfs and consumes memory. Keep large temporary files on project disk.

Record peak process memory, swap activity, time, rows and disk high-water marks. Stop if sustained swapping starts or projected writes would break the disk reserve. Reduce the batch, retention or concurrency and measure again.

Preserve original data and unrelated storage. No new infrastructure is authorised by this plan.

### Interview profiles

With 14.55 GiB usable RAM, size each profile from current available memory using the ceiling above. Keep at least 2 GiB available and 20 GiB disk free.

Include local dependencies, images, metadata and logs inside the existing 55 GiB additional budget at ₹0. Stop training, batch Spark and Airflow during presentation.

1. **Application.** Start MySQL, FastAPI, Dash and the proposed NGINX entry point with bounded queries and one web worker per application. Load models on demand. Measure browser and model costs.
2. **Historical BI.** Trial Superset separately against read-only MySQL views. In Phase 13 check the selected release, isolated runtime, SQL driver, authentication and URL prefix. Evaluate a supported persistent metadata database for users, charts and settings with distinct credentials, migrations, backup and restore. Estimate worker, query and database memory before starting. Measure idle and peak use with representative filters before combining it with Dash.
3. **Replay.** Pause BI. Test the bounded Kafka and Spark streaming path with Grafana, adding the match view only within measured headroom. Reduce replay speed and batch size when needed. Document any required service switches.

In Phase 14 benchmark the [whole offline demo](architecture.md#offline-demonstration-and-deployment), including cold start, profile transitions, page and query latency, replay lag, restart and shutdown.

Record peak CPU, resident memory, minimum available RAM, swap and disk growth. If the flow cannot fit, report the blocker and retest a smaller combination. No simultaneous-service capacity or Superset footprint has been verified.

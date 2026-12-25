# Development environment

**Native Ubuntu 26.04.1 LTS · 20 December 2026.** The [acceptance report](native_acceptance.md) records the completed rebuild and audit. Keep the VM as a recovery point. Use the [setup and recovery guide](ubuntu26_migration.md) if Conda or the project prefix is missing.

## Daily development

Run from the existing Linux checkout. The PATH change lasts for this terminal. VS Code can use `.conda/cricintel/bin/python` directly.

```bash
cd "$HOME/CricIntel"
export PATH="$HOME/miniconda3/condabin:$PATH"
./scripts/setup_environment.sh
.conda/cricintel/bin/python -I -m pytest -q
CRICINTEL_TEST_HTTPS=1 .conda/cricintel/bin/python -I -m pytest -q
```

The script creates or checks the prefix, runs `pip check` and [environment checks](../tests/test_environment.py). The full pytest command also discovers [setup regression tests](../tests/test_setup.py). Two HTTPS checks are opt-in. See the [latest results](project_progress.md). An intact prefix needs neither activation nor networking.

### Package integrity

Use a trusted checkout. The first line of [conda-linux-64.sha256](../conda-linux-64.sha256) covers the exact [lock](../conda-linux-64.lock). Each remaining line binds one archive filename to its published digest in lock order. Keep the original MD5 fragments for Conda's explicit format. The stronger check runs independently before creation.

1. The script checks project paths, lock digest, row count, order and HTTPS origin. A fresh install requires 21 GiB free, including the 20 GiB reserve.
2. It copies regular archives from ignored `.conda/pkgs/` or downloads missing ones directly with curl, refusing redirects. For a strictly offline build use `CONDA_OFFLINE=true ./scripts/setup_environment.sh`. Supply all compressed packages in that checkout's own cache.
3. It verifies each archive with `sha256sum` in a private temporary directory before running Conda offline. Conda sees only checked archives and their source URLs. This avoids reusing previously extracted packages. The script removes its temporary directory on exit. On a mismatch preserve the suspect file for investigation. Never edit a digest to make a failure pass.
4. Repeat runs check the existing prefix, records and remaining cached archives without reinstalling. Run `conda doctor -p "$PWD/.conda/cricintel"` to check installed files. A digest does not authenticate an untrusted checkout or replace review.

For approved updates, match each exact subdirectory, filename, name, version, build, size and digests with the official [linux-64](https://conda.anaconda.org/conda-forge/linux-64/repodata.json.zst) or [noarch](https://conda.anaconda.org/conda-forge/noarch/repodata.json.zst) index. Verify downloaded bytes independently. Review the YAML, explicit lock, checksums and tests in the same change. Retest cold creation, offline reconstruction, repeat setup and failure paths. Only the native client below was tested with this procedure.

## Technology compatibility

| Stage | Evidence and gate before use |
| --- | --- |
| Native runtime | Ubuntu 26.04.1 x86-64, glibc 2.43, Conda 26.10.0, Python 3.12.16, pip 26.3.1, pytest 9.2.0 and OpenSSL 3.6.5 verified. Git, Bash, curl and SHA-256 tooling exercised. VS Code version checked. |
| Acquisition | Standard JSON, CSV and ZIP libraries available. Prove Requests and Pydantic pins against Python and TLS if needed. BeautifulSoup only for permitted HTML. |
| Processing and streaming | Check supported OpenJDK, PySpark, Scala, Delta, Parquet and Kafka connector versions together. Test local batch and KRaft restart with real checkpoints. |
| Warehouse and scheduling | Verify MySQL Community, Connector/Python, optional Connector/J or SQLAlchemy and transactions. Use separate Airflow constraints and a supported isolated metadata database. Check scheduler memory. |
| Analysis and optimisation | Resolve NumPy, pandas, SciPy, scikit-learn, Joblib and OR-Tools together. Test CPU wheels and reload. Confirm plotting libraries and Jupyter only when needed. |
| Presentation and deployment | Verify FastAPI, Uvicorn, Dash, Plotly, Bootstrap, Grafana OSS, Docker Engine and Compose before use. Exercise CI separately. Evaluate Superset and NGINX in the [interview profiles](#interview-profiles). |

Except for observed runtime evidence, these are future compatibility checks. The historical candidate versions below are not approved pins.

## Native resource plan

The machine exposes 18 logical CPUs, about 14 GiB usable memory and 6.8 GiB swap. The planning snapshot allowed 6.6 GiB available RAM and 99 GiB free disk. During acceptance the host reported 4.8 GiB available and 97 GiB free before installation. Available RAM later fell below 4 GiB. Plan around the current reading, especially while a desktop and IDE are open.

**Proposed limits for later approved trials.** Run one row at a time. Reserve 2 GiB of currently available memory for variation and cap the entire trial at the smaller of 4.5 GiB and `MemAvailable minus 2 GiB`. At 6.6 GiB available that allows 4.5 GiB. At 4.8 GiB it allows 2.8 GiB. Defer a row that exceeds the allowance, or retest a smaller workload. Count all workers, Python processes, JVM overhead, services and any container runtime. Swap is a warning signal, never extra capacity. None of these targets has been benchmarked.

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

**Disk budget.** Keep at least 20 GiB free on the shared root filesystem. At 99 GiB free this leaves 79 GiB, and at 95 GiB free it leaves 75 GiB. Recalculate from `df -B1 .` before each stage. As a first trial, cap additional use at 55 GiB total across the following categories. No space has been allocated in advance.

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

Check `free -h`, `vmstat 1`, `df -h . /tmp` and targeted `du -sh` readings before and during a run. The native `/tmp` is tmpfs and consumes memory. Keep large temporary files on project disk. Record peak process memory, swap activity, time, rows and disk high-water marks. Stop if sustained swapping starts or projected writes would break the disk reserve. Reduce the batch, retention or concurrency and measure again. Preserve original data and unrelated storage. No new infrastructure is authorized by this plan.

### Interview profiles

With 14.55 GiB usable RAM, size each profile from current available memory using the ceiling above. Keep at least 2 GiB available and 20 GiB disk free. Include local dependencies, images, metadata and logs inside the existing 55 GiB additional budget at ₹0. Stop training, batch Spark and Airflow during presentation.

1. **Application.** Start MySQL, FastAPI, Dash and the proposed NGINX entry point with bounded queries and one web worker per application. Load models on demand. Measure browser and model costs.
2. **Historical BI.** Trial Superset separately against read-only MySQL views. In Phase 13 check the selected release, isolated runtime, SQL driver, authentication and URL prefix. Evaluate a supported persistent metadata database for users, charts and settings with distinct credentials, migrations, backup and restore. Estimate worker, query and database memory before starting. Measure idle and peak use with representative filters before combining it with Dash.
3. **Replay.** Pause BI. Test the bounded Kafka and Spark streaming path with Grafana, adding the match view only within measured headroom. Reduce replay speed and batch size when needed. Document any required service switches.

In Phase 14 benchmark the [whole offline demo](architecture.md#offline-demonstration-and-deployment), including cold start, profile transitions, page and query latency, replay lag, restart and shutdown. Record peak CPU, resident memory, minimum available RAM, swap and disk growth. If the flow cannot fit, report the blocker and retest a smaller combination. No simultaneous-service capacity or Superset footprint has been verified.

---

## Historical VM records

The rest of this document preserves the original measurements, troubleshooting and candidate versions. The native plan above supersedes guest sizing, OS proposals and historical Windows reporting suggestions. Revalidate candidate software in its approved phase.

### VM Phase 2 setup · 20 December 2026

The tested local environment uses Python 3.12.16, pip 26.3.1 and pytest 9.2.0. It runs on the existing x86-64 guest with Miniconda's Conda 4.10.3. The VM is still Ubuntu 18.04.6 with glibc 2.27. This setup supports local project development while the operating system plan remains open.

### Original VM commands

Use a Linux x86-64 shell with Bash, Conda on PATH, a writable checkout and HTTPS access to conda-forge for first installation. The script checks for 7 GiB free before a fresh install to allow 1 GiB for setup above the original 6 GiB reserve. A repeat check can run offline.

```bash
cd /home/talentum/CricIntel
./scripts/setup_environment.sh
.conda/cricintel/bin/python -I -m pytest -q
```

For a checkout elsewhere, start in its root directory. In VS Code, select the interpreter at `.conda/cricintel/bin/python`. Neither a global shell initialization nor activation is required. In a Conda-enabled interactive terminal, optional activation uses `conda activate "$PWD/.conda/cricintel"`. Use `conda deactivate` to return to your previous environment.

| File | Purpose |
| --- | --- |
| [environment.yml](../environment.yml) | Direct dependencies, pinned to the tested versions, from conda-forge only. Python supplies the runtime, pip checks Python package requirements and pytest runs the tests. |
| [conda-linux-64.lock](../conda-linux-64.lock) | All 34 resolved Linux and noarch builds. Conda's [explicit format](https://docs.conda.io/projects/conda/en/latest/user-guide/tasks/manage-environments.html) lets the installer skip dependency solving. The trailing MD5 values support this legacy Conda client. All 34 downloaded archives were also checked against the SHA-256 values from the original index during setup. |
| [scripts/setup_environment.sh](../scripts/setup_environment.sh) | Scopes Conda's home, package cache and prefixes to the ignored `.conda/` directory. Uses the absolute project interpreter with Python's isolated mode (`-I`) to avoid importing user-site packages. Existing prefixes are checked without reinstalling. |
| [tests/test_environment.py](../tests/test_environment.py) | Checks the active interpreter and direct versions, installed Conda records against the lock, compressed file I/O and certificate trust. Two optional tests request public headers. |

To include network checks, run the command below. It reads the response headers of the Cricsheet catalogue and PyPI's pytest index. It requires working DNS and certificate verification. No credentials or match archive are needed.

```bash
CRICINTEL_TEST_HTTPS=1 ./scripts/setup_environment.sh
```

### Verification record

| Check | Observed result |
| --- | --- |
| Host before setup | Ubuntu 18.04.6, kernel 5.4.0-150-generic, glibc 2.27, four vCPUs, 9.7 GiB total RAM and 6.1 GiB available. OpenJDK 17.0.7 and Docker 24.0.2 remain unused. |
| `df -B1 .` | 15,607,296,000 bytes available before setup and 15,246,700,544 afterward, about 14.2 GiB remaining. This is a shared disk, so differences can include unrelated activity. |
| `du -sh .conda/cricintel` and `du -sh .conda` | 205 MiB for the prefix, 334 MiB for the complete local directory including the prefix and package cache. Do not add the two figures. |
| Python and TLS | Python 3.12.16, OpenSSL 3.6.5. Both HTTPS HEAD requests returned 200 with certificate checks enabled. |
| `bash -n scripts/setup_environment.sh`, `pip check` | Valid Bash syntax and no broken Python dependencies. |
| Offline and online test runs | Four passed and two optional tests skipped offline. Six passed with HTTPS enabled. |
| Clean rebuild and rerun | A temporary prefix built from the project's complete package cache. A second invocation left its Conda history unchanged. A changed lock failed verification as intended. An incomplete prefix was preserved and rejected. |
| Base interpreters | `python3 --version` still reported 3.6.9, `~/miniconda3/bin/python --version` still reported 3.7.10 and Conda remained 4.10.3. |

### Recovery and future dependency changes

- The initial `conda env create --use-index-cache` attempt could not resolve the three pins. The previous `conda create --dry-run` had already identified compatible packages. Installing those exact builds from the lock succeeded. With the package cache populated, an offline YAML dry run returned the same 34 builds.
- The old client could not reconstruct a fresh environment offline from compressed archives alone. Keep the extracted project cache for offline rebuilds or use the public channel with networking enabled. A project-scoped index-cache dry run on Conda 4.10.3 removed the temporary index directory. The package cache and installed environment remained intact.
- If the lock mismatches or setup was interrupted, inspect the prefix and the Git changes first. Preserve any needed work. For a clean rebuild, move only the project prefix aside with adequate space and run the script again. Avoid deleting unrelated environments, using sudo or disabling TLS verification.
- When adding tools in an approved phase, resolve the proposed versions in a fresh project prefix. Review all changed packages and URLs, test that environment and regenerate the Linux lock with `conda list --prefix PATH_TO_TESTED_PREFIX --explicit --md5`. Retain only public conda-forge URLs. Review the manifest and lock together. A different platform needs its own resolution.

### Operating system plan

The [current Miniconda installer](https://www.anaconda.com/docs/getting-started/miniconda/system-requirements) needs newer glibc than this guest provides. The installed Conda executable can still obtain compatible [conda-forge builds](https://conda-forge.org/docs/maintainer/knowledge_base/). The selected Python build declares glibc 2.17 or newer within the 2.x line. Passing the smoke tests does not extend [Ubuntu's standard maintenance](https://ubuntu.com/about/release-cycle).

Preserve the guest as a recovery point. Rebuild from the lock on native Ubuntu 26. Confirm the native disk layout, available capacity, exact release and test results there. The Phase 1 replacement guest proposal below was superseded by [decision D11](decision_log.md).

## Historical VM Phase 1 baseline

**Assessment on 19 December 2026, before installation.** No packages, project environments, services, databases, datasets or operating system settings were created or changed. Versions below are either observed or proposed. Runtime compatibility still requires testing.

## Observed command output

Selected lines from the VM, with host identifiers omitted. Memory and disk counters vary with other activity.

```text
$ cat /etc/os-release
PRETTY_NAME="Ubuntu 18.04.6 LTS"
VERSION_CODENAME=bionic
$ uname -a
Linux [host] 5.4.0-150-generic #167~18.04.1-Ubuntu SMP Wed May 24 00:51:42 UTC 2023 x86_64 x86_64 x86_64 GNU/Linux
$ nproc
4
$ lscpu
Architecture:        x86_64
CPU(s):              4
Thread(s) per core:  1
Core(s) per socket:  4
Model name:          Intel(R) Core(TM) Ultra 5 125H
Hypervisor vendor:   KVM
Virtualization type: full
$ systemd-detect-virt
oracle
$ free -h
              total        used        free      shared  buff/cache   available
Mem:           9.7G        3.4G        242M        150M        6.1G        5.9G
Swap:          2.0G        1.0M        2.0G
$ df -h / /tmp .
Filesystem      Size  Used Avail Use% Mounted on
/dev/sda1        59G   43G   14G  77% /
/dev/sda1        59G   43G   14G  77% /tmp
/dev/sda1        59G   43G   14G  77% /home/talentum/CricIntel
$ df -B1 .
Filesystem       1B-blocks        Used   Available Use% Mounted on
/dev/sda1      63088406528 45792153600 14058356736  77% /home/talentum/CricIntel
$ ldd --version
ldd (Ubuntu GLIBC 2.27-3ubuntu1.6) 2.27
```

The VM exposed four logical CPUs to this shell. The virtualization detectors returned different labels, so the plan relies only on guest-visible resources. The second disk sample gives about 13.1 GiB available. Count this once across the checkout, home directory and temporary storage. Ubuntu Pro's JSON status returned `attached=false`. Individual ESM service status fields were unavailable.

| Diagnostic | Observed result |
| --- | --- |
| `python3 --version`, `python --version` | Python 3.6.9 and Python 2.7.17 |
| `python3 -m pip --version`, selected `pip list` entries | pip 9.0.1, requests 2.18.4, NumPy 1.19.4, pandas 1.1.4, notebook 6.4.10 |
| `conda --version`, `~/miniconda3/bin/python --version` | conda 4.10.3, base Python 3.7.10 |
| `java -version`, `javac -version` | OpenJDK 17.0.7, javac 17.0.7. Package inventory also shows OpenJDK 8u372 |
| `git --version`, `curl --version` | git 2.17.1, curl 7.58.0 |
| `docker --version`, `docker version --format '{{.Server.Version}}'` | Client 24.0.2 build cb74dfc, server 24.0.2 |
| `docker compose version`, `docker-compose --version` | Compose plugin v2.18.1, standalone command absent |
| `mysql --version`, `mysqld --version` | Neither executable on PATH, no MySQL server or client in the package query. Existing databases and volumes were left untouched. |
| `kafka-topics.sh --version` | Sandbox denied the Java management socket. Installed library names showed `kafka_2.12-2.6.1.jar` and `kafka-clients-2.6.1.jar`. No broker was started. |
| `code --version`, `jupyter --version` | Snap launcher reported a privilege error. On-disk VS Code metadata said 1.146.0. Jupyter reported IPython 7.16.3 and ipykernel 5.5.6. |
| `command -v` checks and `python3 -m pytest --version` | Spark submit, PySpark, Airflow, Grafana, MySQL Workbench, Uvicorn and pytest absent from PATH. System Python reported no pytest module. |

These checks cover PATH, selected runtime locations and package metadata only. They do not establish what may be inside other projects, containers or environments.

### Connectivity

The restricted shell returned DNS errors and blocked access to the Docker socket. Read-only checks with network access established the Docker server version, the [GitHub default branch](project_progress.md) and HTTPS reachability. The following endpoints returned HTTP 200 to `curl -sSI` on the VM.

```text
https://cricsheet.org/downloads/        HTTP 200
https://cricketdata.org/               HTTP 200
https://pypi.org/simple/               HTTP 200
https://repo.anaconda.com/             HTTP 200
https://repo.maven.apache.org/maven2/  HTTP 200
```

A public page response does not establish authenticated feed access, registry pull success or sustained download speed. See [archive header results](data_sources.md).

## Original compatibility proposal (superseded)

1. **Address the operating system first.** [Canonical's lifecycle](https://ubuntu.com/about/release-cycle) lists the end of standard security maintenance for 18.04 in May 2023 and for 24.04 LTS in May 2029. Pro was unattached. Recommend a supported Ubuntu 24.04 LTS guest on the existing host, after checking host capacity, snapshot space and recovery options. Preserve the checkout and commits. A migration or stepwise upgrade needs a separate plan and approval. No direct distribution jump is proposed.
2. **Protect the base runtimes.** Current [Miniconda installers](https://www.anaconda.com/docs/getting-started/miniconda/system-requirements) and [VS Code Linux requirements](https://code.visualstudio.com/docs/supporting/requirements) need glibc 2.28 or newer. This guest has 2.27. Both observed Python 3 versions are [end of life](https://devguide.python.org/versions/). Avoid changing system Python, replacing glibc by hand or updating the existing base Conda environment in place.
3. **Keep services isolated.** Bionic is outside the [current Docker Engine Ubuntu support list](https://docs.docker.com/engine/install/ubuntu/). An accessible Docker daemon does not address host patching. Use a supported Engine and Compose plugin on the approved host. Reuse the Java 17 major line with current security fixes. Keep obsolete Kafka 2.6.1 and all pre-existing storage out of the design.

## Phase 1 candidate versions by phase

These proposed stable versions still need integration testing. The public [PyPI JSON API](https://pypi.org/pypi/requests/json) supplied version and Python requirement metadata. Each proposed Python package below admits Python 3.12 by its declared interpreter range. Recheck security updates, platform wheels, transitive constraints and disk requirements before pinning each environment. No dependency resolution or stack runtime tests were run in Phase 1.

| Phase | Candidate | Why and how to verify |
| --- | --- | --- |
| 2 | Python 3.12 with current patches, isolated Miniconda environment, pytest 9.2.0 | Maintained Python line shared by the proposed tools. Verify executable paths, environment isolation, HTTPS and one test. Reuse Git for local work. |
| 3–4 | Requests 2.34.2, Pydantic 2.14.4 | Controlled HTTP and typed input checks. Use standard library ZIP, JSON, CSV, logging and checksums. Test schema failures and safe extraction. |
| 5 | OpenJDK 17, [PySpark 4.1.4](https://spark.apache.org/downloads.html), Scala 2.13, [Delta Lake 4.5.0](https://github.com/delta-io/delta/releases/tag/v4.5.0) | [Spark 4.1 requirements](https://spark.apache.org/docs/4.1.0/) fit this runtime. Use the Spark 4.1-specific Delta artifact below. Test local write, read, merge and restart. |
| 6 | [MySQL Community 8.4 LTS](https://dev.mysql.com/doc/relnotes/mysql/8.4/en/), [Connector/Python 26.10.0](https://dev.mysql.com/doc/connector-python/en/connector-python-versions.html) | Pick a supported patched 8.4 build and pin its digest. Test transactions, rollback, Unicode and duplicate keys. Evaluate [Connector/J 26.10.0](https://dev.mysql.com/doc/connector-j/en/connector-j-versions.html) only for Spark JDBC. |
| 7 | [Kafka 4.3.2](https://kafka.apache.org/43/getting-started/quickstart/), confluent-kafka 2.16.2, [Spark Kafka integration](https://spark.apache.org/docs/4.1.0/streaming/structured-streaming-kafka-integration.html) 4.1.4 | Java 17+, [combined KRaft mode](https://kafka.apache.org/43/operations/kraft/) for local development. Check message order, checkpoints, redelivery and recovery. |
| 8 | [Airflow 3.4.1](https://airflow.apache.org/docs/apache-airflow/stable/installation/prerequisites.html) | Isolated Python 3.12 environment with matching official constraints. One task slot and one active run. Verify the scheduler footprint before running ETL alongside it. |
| 9–11 | NumPy 2.5.5, pandas 3.1.2, SciPy 1.18.1, scikit-learn 1.10.0, Joblib 1.6.0, OR-Tools 9.15.6755 | Separate analytical environment. Test binary wheels, deterministic fitting, saved-model reload and constraint verification. |
| 12–13 | FastAPI 0.168.3, Uvicorn 0.58.0, Dash 4.5.2, Plotly 7.2.0, Dash Bootstrap Components 2.0.4 | Validate API contracts and UI compatibility separately. See the current [Ubuntu reporting plan](#interview-profiles) for dashboard selection. |

Maven Central returned HTTP 200 for the POMs of [Delta for Spark 4.1](https://repo.maven.apache.org/maven2/io/delta/delta-spark_4.1_2.13/4.5.0/delta-spark_4.1_2.13-4.5.0.pom), [Spark Kafka](https://repo.maven.apache.org/maven2/org/apache/spark/spark-sql-kafka-0-10_2.13/4.1.4/spark-sql-kafka-0-10_2.13-4.1.4.pom) and [Connector/J](https://repo.maven.apache.org/maven2/com/mysql/mysql-connector-j/26.10.0/mysql-connector-j-26.10.0.pom). For Delta 4.5.0 use `io.delta:delta-spark_4.1_2.13:4.5.0`. The unsuffixed Spark variant defaults to Spark 4.3. A POM check confirms publication only.

Defer BeautifulSoup until an allowed page requires parsing, WebSockets until a provider supports them, and RapidFuzz until exact registry matching leaves candidates to review. SQLAlchemy, Workbench, Bruno, notebooks, plotting libraries and Draw.io can be evaluated when their tasks arise. Avoid adding a cluster, message cache, second warehouse engine or paid services.

## Historical VM resource plan (superseded)

Treat these numbers as initial limits to test. They are engineering estimates. With 5.9 GiB available at inspection, reserve about 1.9 GiB for other work and target at most 4 GiB of incremental memory. Recheck available RAM before each job and reduce the workload if it falls. A JVM heap setting excludes native buffers, Python workers and filesystem cache.

| Run separately | CPU and memory proposal | Disk and operating practice |
| --- | --- | --- |
| Acquire and inspect | One Python process, aim below 512 MiB | One competition archive and register snapshot. Stream input and check expanded sizes before writing. |
| Transform and summarize | Spark `local[2]`, 2 GiB driver heap, start with 4 shuffle partitions. Budget about 1.5 GiB more for overhead and Python. | One writer, bounded input, local shuffle directory. Stop Spark before starting warehouse publication. |
| Publish and query | MySQL container target 1.5 GiB and one CPU, initial 512 MiB buffer pool. Allow up to 1 GiB for a small loader or reader. | Read compact Gold outputs in batches. Use a fresh named volume, limited connections and loopback access. |
| Replay trial | One KRaft process with a 512 MiB heap and one Spark `local[1]` stream with a 1.5 GiB heap. Monitor total process memory. | Limit Kafka retention and event rate. Checkpoint locally. First sink to Delta and publish to MySQL after stopping the replay. Test simultaneous serving only if measurements allow it. |
| Orchestrate | Airflow recommends at least 4 GB. Profile it separately first, with one task slot, one active DAG run and sample DAGs disabled. | No full demo Compose stack. Start with a light task. If scheduler and ETL cannot fit together, keep batch jobs directly runnable and report automation as constrained. |
| Train or present | At most two CPU workers for offline training. Run dashboards separately from training and heavy ETL. | Read selected columns and date windows. Keep versioned artifacts local. The original export proposal was retired in D19. |

**Disk guard.** Reserve 6 GiB free as an initial safety margin. The precise sample leaves about 7.1 GiB above that floor for all environments, caches, container images, raw data, derived tables and scratch space combined. This is too little to assume a full installation fits. Check `df -h . /tmp` and project-specific `du -sh` before each addition. Pause expansion if projected peak use would breach the reserve. Plan extra host-backed space with approval if needed. Never prune unrelated images, environments, volumes or files.

**Measure before scaling.** Capture elapsed time, input and output rows, memory, swap activity and disk peaks using `free -h`, `vmstat 1`, process monitoring and `docker stats --no-stream` for containers. Stop the trial if memory pressure causes sustained swapping or the disk reserve is threatened. Reduce parallelism or batch size and record the result. No throughput or capacity benchmark is available yet.

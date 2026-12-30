# Native Ubuntu acceptance and audit

[Audit archive](README.md) · [Current status](../project_progress.md)

## Final migration review

**20 December 2026 · Passed with scope limits.** The project moved from migration acceptance to a documented global design. The [permanent brief](../../PROJECT_CONTEXT.md) and [progress record](../project_progress.md) separate requirements from completed work.

The original four-commit handoff and the two initial migration commits below remain intact. The resumed audit started at `50adc0dfd88f7de1b0b0473ba99e995d25151082`. Read-only checks found GitHub HEAD and main at `2df4e384c23b99f4734fb94cadb53afedb1503e8`.

| Severity in this review | Finding and resolution |
| --- | --- |
| Critical | None identified within the reviewed project files. This is a scoped review, without a guarantee of absence. |
| High | Fresh creation previously relied on the MD5 lock after a one-time SHA-256 comparison. Committed [checksums](../../conda-linux-64.sha256) now bind every build before installation. The trusted checkout and published channel metadata remain trust assumptions. |
| Medium | Isolated probes showed linked lock and history files were accepted, an inherited false TLS setting reached Conda, and incomplete or duplicated lock lists reached creation. Guard file types, bind the list to the original lock digest, reject unexpected origins and redirects, and run Conda offline after byte verification. |
| Medium | The old 7 GiB creation check did not maintain the native reserve. Creation now checks for 21 GiB free. Existing-prefix validation works below this limit. |
| Low | Added ignore rules for loose Conda archives and Git bundles. Clarified pilot versus global scope, evidence dates, delivery grain and the three separate approval decisions. |

**Verification.** Compared all 20 linux-64 and 14 noarch entries against fresh official metadata by filename, name, version, build, size, MD5 and SHA-256.

Recomputed cached archive hashes, checked installed records, repeated the dependency walk and ran `conda doctor` and `pip check`. All 34 builds, 12 Python distributions, 91 dependencies and one applicable constraint matched. No pins changed.

**Reconstruction.** In temporary project directories, `CONDA_OFFLINE=true ./scripts/setup_environment.sh` created an environment with only the 34 compressed archives. A second trial with 33 cached packages obtained the remaining colorama package directly over HTTPS.

Both passed repeat setup, retained their Conda history digest and passed health checks after temporary extraction cleanup. The mixed-cache run took 10.53 s at 83% CPU and 262,100 KiB maximum RSS. The working prefix was never replaced.

An exploratory standalone noarch Python package lacked an interpreter. A standalone native library worked. A SHA-only explicit URL missed the compressed cache offline, so the original lock and independent checks were retained.

**Regression evidence.** Run the [daily commands](../environment_setup.md#daily-development). `bash -n scripts/setup_environment.sh` passed. The original nine tests grew to 17 at the checkpoint.

Nine further cases cover the real manifest, lock drift, name and digest errors, altered and linked archives, failed downloads, offline misses and low space. One fixture initially tried to recreate an existing directory.

Removing the redundant call resolved it. Final local pytest had 24 passes and two opt-in skips. With `CRICINTEL_TEST_HTTPS=1`, 26 passed, zero failed or skipped in 3.27 s. Both direct HEAD requests returned 200.

GNU time reported 30% CPU and 40,936 KiB maximum RSS for this run.

**Host snapshot at 21:06 IST.** Lenovo Yoga Slim 7, Core Ultra 5 125H, 18 logical CPUs, Ubuntu 26.04.1 x86-64, glibc 2.43. `free -b` showed 14.55 GiB RAM with 10.61 used and 3.94 available, and 1.80 of 6.79 GiB swap in use. `df -B1 .` showed 36.59 GiB used and 92.85 available. `du -sB1` still measured 354.11 MiB for project Conda storage including its 205.07 MiB prefix, and 1.07 GiB for Miniconda.

These host readings include unrelated activity. No supported claim about future service capacity follows from them.

**Limits.** No cricket dataset, new service, Windows refresh, historical completeness, tracking feed, model or auction rights were tested. The existing recovery copy was left untouched.

Follow [Phase 3 readiness](../project_progress.md) only after approval.

---

## Initial native acceptance record

The remainder records the original migration at `50adc0d`. Counts, setup behaviour and Git state below are historical. The final review above supersedes them.

**20 December 2026 · Passed.** The existing CricIntel checkout and locked runtime work on native Ubuntu. All 34 builds and both public HTTPS checks passed. The isolated environment can support the Phase 3 pilot **after Ranjit's approval**.

No cricket archive was acquired. No infrastructure, model or Windows workflow was installed or tested. Incremental spend was ₹0.

## Repository and host

The working directory was `~/CricIntel`. The starting index and tree were clean with 17 tracked files. The expected commit, local `main`, its upstream `origin/main`, GitHub HEAD and GitHub main all agreed at `2df4e384c23b99f4734fb94cadb53afedb1503e8`.

The fetch and push URLs both named [RanjitNande/ipl-analytics-platform](https://github.com/RanjitNande/ipl-analytics-platform). The shallow checkout contained four commits beginning with `402b7b6` and a main-only refspec with tag fetching disabled.

The audit adds two local commits on `main`. GitHub publication awaits separate approval.

```bash
git status --short --branch --untracked-files=all
git branch --show-current
git rev-parse HEAD origin/main
git rev-parse --abbrev-ref --symbolic-full-name '@{upstream}'
git rev-parse --is-shallow-repository
git rev-list --count HEAD
git config --get remote.origin.fetch
git ls-remote --symref origin HEAD refs/heads/main
```

The local `origin/HEAD` symbolic ref was absent. Sandbox DNS initially failed. A read-only network check confirmed GitHub's default branch as `main` and a second check confirmed the same remote ID after code review.

No fetch, branch change or remote write was needed. The sandbox reported a container. Running both `systemd-detect-virt` and `systemd-detect-virt --vm` on the host returned `none`.

| Check | Native observation |
| --- | --- |
| `cat /etc/os-release`, `uname -mr`, `dpkg --print-architecture` | Ubuntu 26.04.1 LTS, kernel 7.0.0-38-generic, x86_64 / amd64 |
| `nproc`, `lscpu`, `getconf GNU_LIBC_VERSION` | 18 logical CPUs, Intel Core Ultra 5 125H, glibc 2.43 |
| `git --version`, `code --version` | Git 2.53.0, VS Code 1.141.0 x64 |
| `findmnt -T .`, `df -h . /tmp` | Writable ext4 root on NVMe, displayed as 137 GiB. The checkout shares this space. The separate 7.3 GiB tmpfs uses memory. |
| `/usr/bin/python3 --version` | 3.14.4 before and after. SHA-256 values of the executable, `~/.bashrc` and `~/.profile` were unchanged. |

### Usage during acceptance

| Host measure | Before setup at 12:42 IST | After cleanup at 12:54 IST |
| --- | ---: | ---: |
| Root used / available, GiB | 32.72 / 96.72 | 34.19 / 95.26 |
| RAM used / available, GiB | 9.59 / 4.96 | 10.48 / 4.06 |
| Swap used, KiB | 388 | 384 |

Readings use `free -b` and `df -B1 .` with 2³⁰ bytes per GiB. Usable RAM was 14.55 GiB and swap was 6.79 GiB. The host's 4.8 GiB available sample and later readings below 4 GiB differ from the 6.6 GiB planning snapshot.

Host totals include unrelated activity. They cannot isolate project memory use. The [native resource plan](../environment_setup.md#native-resource-plan) accounts for this variation.

Separate `du -sB1` readings found **1.07 GiB** in `~/miniconda3` and **354.11 MiB** in the ignored project `.conda/` including **205.07 MiB** for the prefix. Do not add the prefix twice. The temporary installer and audit checkout were removed.

GNU time reported 266,164 KiB maximum resident set size for the successful online setup command and 40,828 KiB for the final test command. These per-command readings do not measure simultaneous process-tree peaks.

## Restoration and verification

1. Checked PATH, shell configuration references, package registrations, common home and local prefixes, `/opt` and `/usr/local`. No usable Conda, Anaconda or Miniconda installation was found. The target prefix was unused. Verified ignore rules for temporary downloads, environment and caches.
2. Matched the [official installer listing](https://repo.anaconda.com/miniconda/) to the [migration guide](../environment_setup.md). Downloaded `Miniconda3-py312_26.10.0-0-Linux-x86_64.sh` using HTTPS. `sha256sum --check -` verified `51e619f0facac44e9c51a5dff6c93d28724addbddf45564a02868af93fe33a67` twice, including immediately before execution. With approval for the [license](https://www.anaconda.com/legal/terms/miniconda) and single-user installation, installed to `~/miniconda3` and declined shell initialization. Conda reported 26.10.0. No sudo, OS or partition changes.
3. The first setup stopped with `CondaToSNonInteractiveError` for default channels main and r, even with `CONDA_CHANNELS=conda-forge`. There was no partial prefix. The command now [overrides configured channels](https://docs.conda.io/projects/conda/en/stable/commands/create.html) to honor the manifest's `nodefaults`. No additional channel terms were accepted. The same lock installed in `.conda/cricintel/`.
4. Confirmed the project interpreter path, Python **3.12.16**, pip **26.3.1**, pytest **9.2.0**, OpenSSL **3.6.5** and active glibc **2.43**. Both the [manifest](../../environment.yml) and [lock](../../conda-linux-64.lock) are unchanged from the handoff.

### Commands for repeat checks

```bash
export PATH="$HOME/miniconda3/condabin:$PATH"
type -P conda
conda --version
bash -n scripts/setup_environment.sh
./scripts/setup_environment.sh
p=.conda/cricintel/bin/python
"$p" -I -c 'import sys, ssl; print(sys.executable, sys.version, ssl.OPENSSL_VERSION)'
"$p" -I -m pip --version
"$p" -I -m pytest --version
"$p" -I -m pip --no-cache-dir check
"$p" -I -m pytest -q
CRICINTEL_TEST_HTTPS=1 "$p" -I -m pytest -q
(
  export HOME="$PWD/.conda/home" CONDA_PKGS_DIRS="$PWD/.conda/pkgs"
  export CONDA_ENVS_PATH="$PWD/.conda/envs" CONDA_OFFLINE=true
  conda doctor -p "$PWD/.conda/cricintel"
  diff -u <(grep '^https' conda-linux-64.lock | sort) \
    <(conda list -p "$PWD/.conda/cricintel" --explicit --md5 | grep '^https' | sort)
)
sha256sum .conda/cricintel/conda-meta/history
./scripts/setup_environment.sh
sha256sum .conda/cricintel/conda-meta/history
```

| Test or comparison | Evidence |
| --- | --- |
| Package set | All 34 distinct URLs and MD5 values matched Conda records and the explicit export, with 20 linux-64 and 14 noarch builds. No extra or missing records. All 12 installed Python distributions matched package versions. |
| Independent archive verification | Recomputed digests for all cached archives. Streamed conda-forge [linux-64](https://conda.anaconda.org/conda-forge/linux-64/repodata.json.zst) and [noarch](https://conda.anaconda.org/conda-forge/noarch/repodata.json.zst) metadata through the project Zstandard executable. All 34 matched published filename, name, version, build, byte count, MD5 and SHA-256. Only matching records were retained in ignored `.conda/native-*.json`. |
| Dependencies | The three direct pins matched. Conda MatchSpec checks against installed and published metadata each satisfied 91 dependencies and one applicable constraint, including platform requirements. Ten optional constraints concerned absent packages. `pip check` found no broken requirements. `conda doctor` found consistent metadata and no missing, altered or external packages. |
| Original six checks | Four local passes and two skips by default. All six passed online in 0.93 s after the channel fix and before test edits. |
| Expanded suite | Seven local passes and two optional skips. **Nine passed** online in 0.83 s. The Cricsheet catalogue and PyPI pytest index each returned 200 to a direct HTTPS HEAD request. |
| Recovery | A new disposable checkout built offline from a copy of the complete native package cache. Repeat setup preserved the history digest. Incomplete prefixes, extra manifest pins and changed lock checksums failed as expected without reinstalling. |

An auxiliary Conda platform probe launched from standard input logged a multiprocessing error. Repeating the dependency walk with GPU discovery disabled for that check succeeded.

The lock requires no GPU. A temporary duplicate test file also caused a pytest collection conflict. Isolating the audit copy and cleaning it up resolved the conflict. The final suite ran from the repository root.

## Technical audit

**Phase 1.** Reviewed the working agreement, ignore rules, requirements, 15-stage roadmap, source review, logical keys, scoring and correction rules, architecture, decision record and interview notes.

The first report now consistently retains gender in its player-season grouping. The export proposal reviewed then was superseded by the [local website design](../architecture.md#unified-local-website) on 25 December.

Historical VM figures remain labeled for recovery. Git ignore probes covered 45 excluded and 12 trackable paths, including the environment, credentials, data layers, service state and code. Added protection for `.condarc` and `.pypirc`.

No operational pipeline exists to validate scoring, corrections, live rights or performance yet.

**Phase 2.** Reviewed every executable and configuration file in the handoff. The following changes are local to the project.

| Finding | Fix and evidence |
| --- | --- |
| Default channels interrupted clean installation | Override channels for the creation command and check explicit HTTPS origins, platform paths and checksum format before downloading. A fresh installation succeeded. A non-HTTPS lock entry was rejected before Conda ran. |
| A symlink to the main prefix passed in a disposable checkout | Reject linked project Conda directories and require the interpreter to resolve inside the project prefix's bin directory. The linked-prefix regression test passed. |
| An extra manifest pin passed unnoticed | Check the entire flat list of exact dependencies. An altered disposable manifest failed. Extend the test when intentionally changing the direct dependency set or manifest format. |
| A simulated redirect changed HEAD into an HTTP GET | Use a direct HTTPS connection with certificate verification, a timeout and no redirect following. Both current endpoints passed. A future redirect will require review. |

At initial acceptance the lock used MD5 and SHA-256 was a separate check. The [current setup](../environment_setup.md#package-integrity) now enforces SHA-256 before installation.

The regression tests use temporary stand-ins for Conda and free-space reporting. They complement the actual online install and offline rebuild.

## Review checks

A project-interpreter check validated 13 Markdown files, 32 tables, 106 local links including anchors and the syntax of 74 distinct HTTPS links.

It ran `bash -n` on 16 documented Bash blocks and checked the 15 phases, 15 source entries and 55 GiB proposed storage total. URL syntax does not establish third-party availability. Review the index for credentials and generated files before every commit.

## Delivery and remaining work

Code commit `2755e62` changed [ignore rules](../../.gitignore), [setup](../../scripts/setup_environment.sh) and [environment tests](../../tests/test_environment.py), and added [setup tests](../../tests/test_setup.py).

The documentation commit updates `AGENTS.md`, `README.md`, all ten existing files under `docs/` and this report. Review the local changes with `git diff --stat origin/main..HEAD`, `git diff --check origin/main..HEAD` and `git status -sb`.

No push was performed.

- Preserve the original VM and its recovery files. The previous project, backup branch and earlier service storage were outside the review.
- No Spark, Delta, Kafka, MySQL, Docker, Airflow or Grafana deployment was attempted. Resource limits are proposals. Windows import, encrypted transfer availability and later service compatibility remain unverified.
- The pilot is technically ready for review. Recheck [source terms](../data_sources.md) and free resources when Phase 3 is approved. No extra spending, phase transition or GitHub publication is implied.

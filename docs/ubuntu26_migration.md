# Native Ubuntu 26 setup and recovery

**Transfer complete.** The [native acceptance report](native_acceptance.md) records the verified Ubuntu 26.04.1 LTS checkout on a 137 GiB ext4 root filesystem. The earlier 120 GB planning figure is obsolete. Keep the Ubuntu 18.04 VM, its checkout and environment intact as the recovery point. Leave partitioning, boot configuration and Windows untouched.

For routine verification in the existing checkout, use the commands below. Steps 1 and 3 document the original four-commit handoff only. Do not repeat a clone, installation or push on a working checkout. The [VM readiness report](migration_readiness.md) is historical. A push and Phase 3 each require separate approval.

```bash
cd "$HOME/CricIntel"
git status --short --branch --untracked-files=all
git rev-parse HEAD origin/main
export PATH="$HOME/miniconda3/condabin:$PATH"
conda --version
./scripts/setup_environment.sh
.conda/cricintel/bin/python -I -m pytest -q
CRICINTEL_TEST_HTTPS=1 .conda/cricintel/bin/python -I -m pytest -q
```

The original GitHub handoff was `2df4e384c23b99f4734fb94cadb53afedb1503e8`. Preserve later local commits. Check only the current branch and remote main before any new work.

## 1. Original VM handoff record

The working directory on the VM is `/home/talentum/CricIntel`. Run the following in Bash. Save the full commit ID and commit count with the handoff notes. The starting reference is the verified empty tree commit immediately before CricIntel.

```bash
cd /home/talentum/CricIntel
git status --short --branch --untracked-files=all
git symbolic-ref --short HEAD
git rev-parse refs/heads/main
git rev-list --count edf268cb7af4b9136d26512f5a4f53e594c1d51a..refs/heads/main
git ls-remote --symref origin HEAD refs/heads/main
```

Expect `main`, no pending paths and four CricIntel commits including the migration documentation. If anything changes, recheck the handoff. The [local recovery files](migration_readiness.md#local-recovery-copy) can be copied to private removable storage with their checksum file. The VM and these files on its disk share a failure risk.

**Wait for explicit push approval.** Once approved, send only the reviewed `main` tip to `refs/heads/main` using a normal fast-forward. Confirm the GitHub HEAD is still `main` and its full ID matches the recorded local ID. If the remote moved in the meantime, stop and review. Never use a force push, mirror or all-branches operation. The following steps assume this verification succeeded.

## 2. Check the native installation

Boot the existing Ubuntu installation and open a Bash terminal as the regular user. The home path may differ from the VM. Select a writable location on the Linux filesystem with executable files, symlink support and adequate space. Keep the checkout off shared Windows filesystems.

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

## 3. Original main-only checkout procedure

Use the recorded VM commit ID, independently of what GitHub reports. The following block targets only `main`, disables tag fetching and limits the local history to the four CricIntel commits. It leaves the remote history intact. Keep the original repository name. Never copy an existing `.git` directory. For a private repository, use GitHub authentication on the new machine and keep credentials out of commands and URLs.

Run this block in Bash **after** the verified push. The block refuses to overwrite an existing destination. If you choose a different native Linux path, change `dest` and use that path in subsequent steps.

```bash
(
  set -euo pipefail
  repo=https://github.com/RanjitNande/ipl-analytics-platform.git
  dest="$HOME/CricIntel"
  read -r -p 'Paste the approved 40-character VM commit ID: ' expected
  [[ "$expected" =~ ^[0-9a-f]{40}$ ]]
  [[ ! -e "$dest" && ! -L "$dest" ]]
  remote=$(git ls-remote --exit-code "$repo" refs/heads/main | awk '{print $1}')
  [[ "$remote" == "$expected" ]] || { echo "Remote main differs. Stop."; exit 1; }
  git clone --branch main --single-branch --no-tags --depth 4 "$repo" "$dest"
  cd "$dest"
  [[ "$(git rev-parse HEAD)" == "$expected" ]]
  [[ "$(git rev-parse origin/main)" == "$expected" ]]
  [[ "$(git rev-list --count HEAD)" == 4 ]]
  [[ "$(git rev-parse HEAD~3)" == 402b7b68a798c80fdec3a1004e3c36c361d983d0 ]]
  git log -4 --format='%h %s'
  git status --short --branch
  git config --get remote.origin.fetch
  echo "Verified the approved CricIntel history."
)
```

Continue only if the verification message appears. The tracking refspec should name `refs/heads/main` alone. This is intentionally a shallow checkout. Do not unshallow it or fetch other branches for migration. If the target already exists, inspect it separately. Preserve any local changes and use an empty sibling destination for a fresh attempt.

## 4. Provide Conda without changing system Python

If a compatible Conda is already installed, run `type -P conda` and `conda --version`. Reuse it when available. The tested client versions are 4.10.3 and 26.10.0. If only the Miniconda PATH entry is missing, use the export below for this terminal.

For a fresh installation, obtain approval before writing outside the checkout and review the [official installer index](https://repo.anaconda.com/miniconda/) and [Miniconda license](https://www.anaconda.com/legal/terms/miniconda) first. This example pins the Linux x86-64 installer and checks its published SHA-256 before execution. It is an interactive, single-user installation. Choose `$HOME/miniconda3` at the prefix prompt, using the expanded absolute path, and decline automatic shell initialization. Review the prompts and terms yourself. Do not run the installer with sudo or overwrite an existing Conda prefix.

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

The [installer requires glibc 2.28 or newer](https://www.anaconda.com/docs/getting-started/miniconda/system-requirements). If the hash, certificate checks or architecture differ, stop and verify the source and platform. Keep TLS verification enabled. A prompt asking to accept additional channel terms requires your review.

## 5. Recreate the exact environment

Use the repository's [setup script](../scripts/setup_environment.sh) and [explicit Linux lock](../conda-linux-64.lock). The [manifest](../environment.yml) lists direct versions. The lock identifies all exact builds. Preserve its [SHA-256 manifest](../conda-linux-64.sha256) and follow the [integrity procedure](environment_setup.md#package-integrity). Do not copy the old prefix, mix in system packages, or install anything from a different project.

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

## 6. Recovery and acceptance

- **Channel terms prompt.** Use the reviewed setup script with `--override-channels` and the explicit conda-forge channel. Check the URLs and active Conda version. The lock needs no defaults. Do not accept unrelated channel terms or disable TLS to recover.
- **Manifest or checksum failure.** Stop. Verify the reviewed commit, index entry and corresponding archive. Preserve failed files separately and recover from a trusted source. Never bypass verification.
- **Setup interrupted or build mismatch.** Preserve the failed prefix for diagnosis. Retry from a fresh destination with the verified commit and lock. Avoid `conda update --all`, force flags and deleting the old environment. The audited native script can reconstruct offline from all verified compressed archives. Legacy VM Conda needed extracted packages. Leave the VM intact.
- **Permission or storage error.** Check the filesystem mount, available space, owner and executable bit. Move the proposed destination to a suitable native Linux location. Avoid recursive permission changes or running project setup with sudo.
- **Only the network checks fail.** Confirm system time, DNS, certificate trust, proxy policy and outbound HTTPS. Re-run the full suite after resolving the error. Record the problem separately from local runtime results.
- **Handoff incomplete.** Leave the native checkout untouched for investigation. Resume from the unchanged VM and recorded commit. Keep one active writer to avoid divergent changes. Preserve both copies if new work exists. Never reset or force-push to reconcile them.
- **Dual boot.** Windows and Ubuntu run at different times on this machine. Use the [Windows Power BI handoff](architecture.md#windows-power-bi-handoff) to verify each authorized aggregate export in Windows. A direct connection to a stopped local Ubuntu database cannot work.

Record the native OS version, architecture, filesystem, free disk, memory, installed Conda version, full Git tip and test summary. Retain the VM and recovery copy after verification. Stop for review before acquiring data or starting Phase 3.

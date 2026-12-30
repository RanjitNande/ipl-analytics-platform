# Ubuntu handoff and original checkout

[Audit archive](README.md) · [Current status](../project_progress.md)

**Transfer complete.** The [native acceptance report](native_acceptance.md) records the verified Ubuntu 26.04.1 LTS checkout on a 137 GiB ext4 root filesystem. The earlier 120 GB planning figure is obsolete.

Keep the Ubuntu 18.04 VM, its checkout and environment intact as the recovery point. Leave partitioning, boot configuration and Windows untouched.

The commands below record the original four-commit handoff. Use [current setup and recovery](../environment_setup.md) for routine checks. Do not repeat a clone, installation or push on a working checkout.

The [VM readiness report](migration_readiness.md) is historical. A push and Phase 3 each require separate approval.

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

Expect `main`, no pending paths and four CricIntel commits including the migration documentation. If anything changes, recheck the handoff.

The [local recovery files](migration_readiness.md#local-recovery-copy) can be copied to private removable storage with their checksum file. The VM and these files on its disk share a failure risk.

**Wait for explicit push approval.** Once approved, send only the reviewed `main` tip to `refs/heads/main` using a normal fast-forward. Confirm the GitHub HEAD is still `main` and its full ID matches the recorded local ID.

If the remote moved in the meantime, stop and review. Never use a force push, mirror or all-branches operation. The following steps assume this verification succeeded.

## 3. Original main-only checkout procedure

Use the recorded VM commit ID, independently of what GitHub reports. The following block targets only `main`, disables tag fetching and limits the local history to the four CricIntel commits. It leaves the remote history intact.

Keep the original repository name. Never copy an existing `.git` directory. For a private repository, use GitHub authentication on the new machine and keep credentials out of commands and URLs.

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

Continue only if the verification message appears. The tracking refspec should name `refs/heads/main` alone. This is intentionally a shallow checkout. Do not unshallow it or fetch other branches for migration.

If the target already exists, inspect it separately. Preserve any local changes and use an empty sibling destination for a fresh attempt.

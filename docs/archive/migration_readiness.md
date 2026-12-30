# VM state before the move

[Audit archive](README.md) · [Current status](../project_progress.md)

**Archived pre-transfer assessment.** The following Git state, pending decisions and test boundaries describe the VM before the move. The [native acceptance report](native_acceptance.md) supersedes these instructions for current work.

Preserve the VM and its files.

## Git and scope

The initial working tree and index were clean. The active branch was `main`, tracking `origin/main` at [RanjitNande/ipl-analytics-platform](https://github.com/RanjitNande/ipl-analytics-platform). GitHub's HEAD and main both returned `a8d1d64dbdba070dee766fde2737c37178e0bd9f`.

The VM was one commit ahead before migration preparation. The preparation commit adds one more local commit.

| Commit before migration preparation | Content | Remote status at inspection |
| --- | --- | --- |
| `402b7b6` | Phase 1 ignore rules | On main |
| `a8d1d64` | Phase 1 requirements, architecture and feasibility | Remote main tip |
| `46c130d` | Phase 2 environment, reproducible setup and tests | Local only |

The migration guide and this record form the fourth CricIntel commit. Obtain its exact ID with `git rev-parse HEAD`. The intended push contains the Phase 2 and migration commits. Git history remains intact.

Inspection was limited to the active checkout, the CricIntel commits after the empty starting point, and the remote default and main references. The previous project's branch and contents were excluded.

### Publication review

- Checked file modes, sizes, Git object IDs, parent relationships, file contents and commit messages. Pattern checks covered common provider tokens, private keys, credential assignments and credentials in URLs. No matches requiring remediation were found. This is a scoped audit, with no guarantee against every possible secret.
- The Git author and committer use a regular email address. This is visible in commit metadata, including the already published Phase 1 commits. Review that visibility before approval. No identity or history was rewritten.
- The starting index contained 15 files, all source, documentation or configuration. The guide and report bring this to 17. No generated environments, private settings, archives, data, models or binary outputs belong in the push.
- Before an approved push, compare the remote main ID with the recorded base again. Confirm `git status -sb` is clean apart from the two commits ahead and `git diff --check origin/main..HEAD` passes. If either branch has moved, reassess the outgoing commits. Push only the reviewed tip to `refs/heads/main` with no force, tags or other refs. Verify GitHub's exact main ID afterward. Write access has not been exercised.

## Files to preserve

**No required untracked project file was found.** A fresh rebuild used a Git archive with no VM configuration or existing package cache. The original ignored paths remain on the VM.

| Path | Handling |
| --- | --- |
| `.conda/cricintel/` | Recreate at the native checkout's own absolute path. Installed scripts can embed paths. |
| `.conda/pkgs/`, `.conda/home/`, `.conda/*.json` | Generated package cache, local registry and resolution records. An online rebuild needs none of these. Keep the current VM as the original record. |
| `.pytest_cache/`, `tests/__pycache__/` | Recreated by the test runner and interpreter. |
| Git credentials and personal settings | Configure separately on the native machine as needed. Never transfer credentials through Git or the recovery archive. |

### Local recovery copy

After committing, the handoff directory on the VM is `artifacts/migration-20261220/`. It is ignored by Git. The source archive contains the tracked files at the reviewed tip, including this guide.

The incremental Git bundle carries only the two outgoing commits and depends on the Phase 1 commit `a8d1d64` already on GitHub. The bundle alone cannot initialize an empty repository. The source archive can be read independently of Git.

The recorded commit IDs and checksums allow comparison after copying these files to a private backup location.

```bash
cd /home/talentum/CricIntel/artifacts/migration-20261220
sha256sum --check SHA256SUMS
cat main.txt
tar -tzf cricintel-source.tar.gz
git bundle list-heads cricintel-outgoing.bundle
```

Keep the original checkout intact. In a recovery situation, inspect the archive in a new directory. For Git recovery, use a checkout already containing the required Phase 1 commit and verify the bundle before applying any changes.

The normal [native transfer](../environment_setup.md) uses GitHub after approval. A copy on the same VM disk does not protect against loss of that disk.

## Environment and compatibility evidence

- [environment.yml](../../environment.yml) pins Python 3.12.16, pip 26.3.1 and pytest 9.2.0. [conda-linux-64.lock](../../conda-linux-64.lock) resolves all 34 conda-forge builds, 20 for `linux-64` and 14 for `noarch`. The dependency walk checked 95 direct, transitive, platform and applicable constraint specifications. All builds were reachable. All 12 installed Python distributions matched the lock. No pip-only requirements were missing.
- Compared all 34 archive SHA-256 digests against the original conda-forge resolution record, including fresh downloads. Conda's [explicit specification format](https://docs.conda.io/projects/conda/en/stable/user-guide/tasks/manage-environments.html) pins the builds. Retain both files when moving.
- Each Linux build declared glibc at least 2.17 and below 3.0. Both [Ubuntu 26 libc6 releases](https://ubuntu.com/security/notices/USN-9730-1) satisfy this. The [Miniconda installer](https://www.anaconda.com/docs/getting-started/miniconda/system-requirements) requires glibc 2.28 or newer. Confirm the actual target architecture and glibc during setup.

| Rehearsal | Result |
| --- | --- |
| Original VM, Ubuntu 18.04.6 | All six tests passed, including HTTPS. `pip check` passed. |
| Fresh archive, existing Conda 4.10.3, empty cache | Recreated from public locked packages. Six tests passed. |
| Fresh archive, standalone Conda 26.10.0 | Rebuilt offline from a complete package cache and online from an empty cache. Four local tests passed offline and all six passed online. |
| Rebuilt Python with Ubuntu 26.04 glibc 2.43-2ubuntu2.8 | Six tests and `pip check` passed. |
| Rebuilt Python with Ubuntu 26.10 glibc 2.44-1ubuntu2.2 | Six tests and `pip check` passed. |

**Test boundary.** The Ubuntu packages came from signed Ubuntu archive indexes verified with the Ubuntu keyring and package checksums. The extracted dynamic loaders ran the rebuilt Python in temporary directories on the VM kernel.

The runtime confirmed the loaded libc path and version. These are library compatibility checks. The dual-boot machine, its actual release, kernel, storage, internet access and interactive Miniconda installer remain untested.

Later engineering services were outside this check.

**Issue resolved during rehearsal.** Resolving a separate modern Conda test client with the legacy solver reached the test process memory cap. A checksum-verified standalone Conda 26.10.0 client worked.

The project lock installed without a fresh dependency solve. The VM's base Conda and original project prefix were preserved.

The [migration guide](../environment_setup.md) includes acceptance criteria, a main-only checkout and recovery steps. The next decision is approval for the named GitHub push. Starting Phase 3 is a separate decision.

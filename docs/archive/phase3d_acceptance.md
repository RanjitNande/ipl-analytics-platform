# 3D · Profiles and professional portraits

[Audit archive](README.md) · [Current status](../project_progress.md)

**Conditional pass · 29 December 2026.** Started on clean local `73dd5ad`. The [historical input](phase3c6_acceptance.md) is intact. The measured coverage is partial and limited to this roster and reviewed sources.

Phase 3E, refreshes and publication require separate approval.

## Population and evidence

| Scope | People | Linked profiles | Portraits | Placeholders |
| --- | ---: | ---: | ---: | ---: |
| Roster | 14,137 | 7,320 | 20 | 14,117 |
| Substitute only | 60 | 13 | 0 | 60 |
| All participants | 14,197 | 7,333 | 20 | 14,177 |

Exclude 1,493 officials without playing appearances. Count the 86 overlapping officials once in the roster. Keep the [scoring and identity restrictions](phase3c3_acceptance.md), including two disputed assignments and 396 match-level label holds.

No match credit changes. The pre-migration inventory included SQLite. Its deliberate path updates explain the difference between 23,871 files and 23,870 byte-identical originals.

Reused 60 Cricinfo and ten CricketArchive query batches, including secondary Register keys. Resolve human items by unique external IDs in both directions, including conflicts with non-player owners.

Require a consistent revision and hold conflicting secondary keys. A lone key with a conflicting English label needs review. This conservative last-token check moved another 54 tentative links to review. There are 220 held and 6,597 unlinked roster IDs.

Alternate name orders and missing translations can reduce recall. Never join by name alone.

## Portrait decisions

All 12 approved portraits remain in place. Eight additional photos passed inspection. Sixteen selected files have a direct P18 link. Four additional links use the Register, Wikidata revision, verified team roster and Commons evidence.

Check the linked article for Graham Napier and Lokesh Bam, the Kent club description for Mitchell Claydon and the same Mizoram photographer, date, kit and exact full subject for Lalhruaimawia Ralte.

Keep these individual decisions pinned. A different Faizan Khan, an unidentified Singapore file and other ambiguous links remain excluded from assignment.

Reused 57 full-scope Commons metadata batches covering 1,403 titles, then checked additional file, team and licence evidence. Screened candidates visually and checked the retained 3:4 crops.

Of ten additional high-resolution files inspected, two failed the final portrait or kit check. Rejected binaries were removed after retaining their evidence. The former 505 files and 505 thumbnails remain absent by hash.

Eight approved examples share a Commons source page with an earlier file but use separately approved renditions. No bytes from the deleted files were restored.

Require a clear face, upper body and individual cricket jersey at minimum 600 × 800 resolution. Prefer studio and media-day backgrounds. The evidence does not establish official media-day status for every image.

Reject blurred, group, casual and match-action shots. Require adult capture evidence, no conflicting restrictions and [individual reusable terms](../data_sources.md#photograph-sources).

The retained licences comprise 16 CC BY-SA 4.0 and one each of CC BY-SA 3.0, CC BY 4.0, CC BY 2.0 and CC0. Include credits and change notices in each display. The local inventory confers no endorsement or public release permission.

Roster photo coverage is **0.141%**. There are 311 distinct restricted files and 568 review outcomes. The current release has no duplicate assets or failed transfers. The earlier failed candidate remains in its separate receipt.

Cricket appearances include 18 portraits among 10,589 men's-category participants and two among 3,558 women's-category participants. The groups overlap. See the local gallery for the separate citizenship and gender tables. Missing claims stay unknown.

The open sources are incomplete and some Commons searches returned busy errors. Keep neutral placeholders and never use image availability in selection.

## Replay and recovery

Run the [offline commands](../commands.md#player-portraits-offline) with the private evidence available. The [dictionary](../manifests.md#player-snapshot) identifies the current outputs.

Earlier `players_profiles.json` and `players_images.json` records are discovery history only. The accepted coverage SHA-256 is `1ca788576bee7d073839ca17115fec60802383999fec7d04ef2e98dd89b32219`. It references the exact profile and image manifests.

The verifier also compares `data/reports/players/players.html`, all retained photos and the 120 × 160 thumbnails. Use original file paths from the manifest, including the unchanged `review/` folder.

The CLI stays offline. Future approved batches use the serial Wikimedia client and the candidate collector under the checkout lock.

Screen before retrieval and record the final visual decision against the exact retrieved SHA-256 before changing the review pins. Preserve the removal and rejection lists. Do not promote a discovery response automatically.

Recover missing original evidence from a trusted private copy. Restart interrupted requests from byte zero and reuse complete receipts. Rebuild missing derived files with `--build`. Stop on conflicting bytes.

Fresh clones alone cannot reproduce private files.

## Verification and resources

- `CRICINTEL_TEST_HTTPS=1 .conda/cricintel/bin/python -I -m pytest -q` passed 441 tests in 11.79 s, including 398 existing and 43 player tests. Tests cover retries, damaged evidence, collisions, unsigned decisions, changed licences, redirects or foreign hosts, frame bounds, recovery and untrusted display text. An initial missing size-constant import was corrected before the successful builds.
- `python -I -m pip --no-cache-dir check` in the project environment passed. All 34 installed build records and cached archives matched the lock and SHA-256 list. The pre-existing Ubuntu Pillow 12.1.1 decoder runs under isolated `/usr/bin/python3 -I -B` outside that lock. Decoder or JPEG library changes may affect thumbnail bytes. No installs, host changes or spending.
- One worker, at least 1.1 seconds between request starts, three attempts with backoff, bounded Retry-After, HTTPS host and path checks, no redirects, 4 MiB metadata, 2 MiB per image and two million pixels. Verify originals against Commons SHA-1 where applicable and every local file against SHA-256. Private owner-only, single-link files and create-only publication. Check 2.5 GiB memory headroom, 20 GiB disk reserve and 55 GiB project cap.
- The final offline build took 6.15 s at 99% CPU with 211,952 KiB peak RSS. Verification took 5.95 s at 100% of one CPU and 212,444 KiB peak RSS with zero requests. Live peak across the interrupted sessions is unknown. Retained photos and thumbnails total 5,512,495 bytes. Player folders including earlier evidence and reports used about 44.8 MiB allocated, checkout 4.7 GiB, disk free about 88 GiB.
- Independent verification matched 23,870 baseline hashes, permissions, inodes and link counts plus the post-migration SQLite digest. Integrity and foreign keys passed for 23,661 distinct matches and 24,138 memberships. All 141 cached response bodies matched their receipts. All 20 gallery links, source and licence links, thumbnail crops and assignment hashes were checked.

# 3C.1 · Multi-format pilot

[Audit archive](README.md) · [Current status](../project_progress.md)

**26 December 2026 · Pass for the bounded pilot.** Started on clean `main` matching GitHub at `f08f6ea9c48fa6591061a4e09e6c6af0c2c3137b`.

The review found no outstanding critical or high-severity issue in this scope. Publication, Phase 3C.2, photographs and later phases require separate approval.

## Source evidence

Contains data from [Cricsheet](https://cricsheet.org/downloads/) under [ODC-By 1.0](https://opendatacommons.org/licenses/by/1-0/). CricIntel calculated the counts and local SHA-256 values.

See the [source and rights review](source_checks.md#phase-3c1-retrieval). Checked the six official pages at 07:13 UTC and the [77 listed archive endpoints](phase3c2_plan.md#verified-archive-menu) by HEAD.

Three sequential GETs returned 200 on the first attempt. Both README.txt and LICENSE.txt remain in each ZIP. Expanded bytes include notices.

| Source ID and route | Completed UTC | Matches | ZIP bytes | Expanded bytes | SHA-256 |
| --- | --- | ---: | ---: | ---: | --- |
| [cricsheet-2001](https://cricsheet.org/downloads/2001_json.zip) | 07:19:56 | 1 | 20,715 | 475,042 | `39a810be0ad5fe1bb6f6ed2252979560905590534478df490fceb3b706da9353` |
| [cricsheet-2003](https://cricsheet.org/downloads/2003_json.zip) | 07:19:59 | 140 | 1,197,537 | 36,294,642 | `fd85ae0432e695bf75a0120c6590ffa6d6eb395b618a13ee7aa851e9ad721488` |
| [cricsheet-hnd](https://cricsheet.org/downloads/hnd_json.zip) | 07:20:04 | 389 | 1,474,297 | 27,590,904 | `abfbcfc711d0db49e2abd3c97b222792b9027157587f850500200f5f515b954f` |

## Independent reconciliation

Read the four ZIPs and CSVs directly using Python's standard library, independently of ingestion code. Compared archive hashes, CRCs, member bytes, original names, IDs, revisions, event positions, counts, references and physical files against the manifests and inventory.

The 2001 ZIP contained one Test. The 2003 ZIP contained 21 Tests and 119 ODIs. The Hundred is labelled T20 by the provider and separated by event here. The 530 new matches contained 1,090 innings, 32,336 overs or sets and 183,764 recorded deliveries.

| Format | Women | Men | Matches | Innings | Overs or sets | Deliveries | Legal balls | Delivery runs | Wicket entries |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Test | 1 | 21 | 22 | 82 | 7,599 | 45,984 | 45,415 | 24,072 | 692 |
| ODI | 0 | 119 | 119 | 234 | 10,050 | 62,144 | 59,945 | 46,529 | 1,637 |
| The Hundred | 188 | 201 | 389 | 774 | 14,687 | 75,636 | 72,898 | 101,028 | 4,569 |
| WPL T20 | 88 | 0 | 88 | 178 | 3,362 | 20,656 | 20,000 | 27,378 | 1,079 |
| Total | 277 | 341 | 618 | 1,268 | 35,698 | 204,420 | 198,258 | 199,007 | 7,977 |

Counts include four Super Over innings. Legal balls exclude wides and no-balls. These are acquisition totals. Official scores and bowler credits require additional rules. All 204,420 delivery keys were distinct.

All 925 distinct roster IDs and 67 venue IDs resolved. The original WPL recount matched 136 roster players, 137 participants and six venues.

All 201 previous files under `data/`, including five objects, seven manifest outcomes and 92 presentation files, retained their SHA-256 values. The Register has 19,066 people and 598 venues.

The [alias-count gap](phase3b_acceptance.md#identity-and-remaining-gaps) remains open. No Register refresh occurred.

## Validation and recovery

- Reproduced the WPL restrictions on seasons, format, over size, schedule, miscounts and innings structure, rejection of repeated IDs and fixed CSV headers. Kept the original WPL rules scoped to that pilot. Added named Register fields, [format-aware checks](../../src/data_collection/formats.py) and [revision selection](../manifests.md#history-inventory). Only the highest eligible source revision can be selected. Never fall back from an ineligible newest version. Incomparable versions or conflicting hashes at one revision block selection.
- All real JSON was 1.3.0. We found 618 memberships, 618 distinct IDs, no duplicate payloads or competing revisions. Revisions 2, 3, 4 and 5 occurred 481, 114, 19 and 4 times. Synthetic tests cover overlapping memberships, higher and lower revisions, same-revision conflicts, missing revisions, 1.2.0, multi-day domestic, domestic one-day, IT20, eight-ball overs, forfeitures and innings penalties. Unknown schemas and unreviewed types such as T10 are preserved by reference and excluded. The parser holds JSON over 2 MiB for review.
- Initially 20 matches failed the integer check for miscounts. The original records used decimal text. Added a narrow conversion for validation only and regression tests. All 27 recorded miscounts agreed with independently counted legal deliveries. Rebuilt offline without modifying any source byte. The unversioned `history_*` report remains as superseded evidence. Use only the `history_v2_*` path returned by verification. Its SHA-256 was `68343ec58940152d0c4eeea994fa97ee218d4350dd29906a909c3d44ccb2e068`.
- Final counts were **567 valid and 51 valid with warnings**, including 479 valid additions. Warning groups overlap across 25 matches with miscounts (20 with text counts), 14 with adjusted results and 14 incomplete or without a result. Unsupported, structurally invalid, conflicting and quarantined counts were all zero. Review warnings before affected analytics.

## Execution and resources

Used `.conda/cricintel/bin/python -I` with `scripts/acquire_history.py`. The three source ZIPs totalled 2,692,549 bytes. Their JSON totalled 64,255,754 bytes.

One read-only extraction per new match under `data/bronze/matches/` uses `international/test/{men,women}/`, `international/odi/men/` or `leagues/the_hundred/{men,women}/` and first playing year.

Existing `leagues/wpl/`, players and stadiums remain unchanged. See [paths and recovery](../architecture.md#medallion-storage).

| GNU time workload | Elapsed | CPU | Peak RSS |
| --- | ---: | ---: | ---: |
| First --execute | 12.40 s | 23% | 37,472 KiB |
| Corrected offline --rebuild | 3.02 s | 79% | 34,412 KiB |
| Offline --verify | 2.34 s | 99% | 34,360 KiB |

Allocated storage from `du -sB1 data` grew from 18,653,184 to 88,313,856 bytes (+66.43 MiB), including both history reports. After rebuilding, 91.92 GiB disk and 3.41 GiB RAM were available.

One worker, 55 GiB project budget, 20 GiB disk reserve, 2 GiB RAM reserve, 2 GiB ZIP expansion cap and ₹0 cost were maintained. No dependencies or services added.

- Reviewed the runner, format and history modules, changes to Bronze, Register and manifest handling, and regression tests. Retained exact HTTPS routes, TLS checks, bounded transfers, ZIP controls, private storage and locking. Tested corruption, traversal, collisions, storage exhaustion, unsafe links, interruption and restart with isolated fixtures.
- `CRICINTEL_TEST_HTTPS=1 .conda/cricintel/bin/python -I -m pytest -q` passed 255 tests in 3.95 s, including all 223 prior tests, 32 new tests and HTTPS checks. No failures or skips. Pinned environment checks and `-m pip --no-cache-dir check` passed.
- `scripts/bronze.py verify` confirmed the original 92 readable files. A cached history run with HTTPS blocked made no request. Paths, inodes, sizes, modes, link counts and modification times stayed unchanged across 739 local files.

## Next decision

The [year plan](phase3c2_plan.md) distinguishes estimates from verified local coverage. It requires approval, bounded indexing, batch recovery tests and renewed source review before wider acquisition. The combined archive remains blocked.

No Phase 3C.2 or Phase 4 work has started.

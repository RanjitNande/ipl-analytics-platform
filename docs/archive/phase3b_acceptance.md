# 3B · WPL matches and the Register

[Audit archive](README.md) · [Current status](../project_progress.md)

**25 December 2026 · Passed for the five approved sources.** Native Ubuntu, Python 3.12.16, incremental cost ₹0. Global coverage, independent scorecard validation, photographs and downstream processing remain unverified.

Phase 3C and publication require separate approval.

Contains information from [Cricsheet](https://cricsheet.org/) under [ODC-By 1.0](https://opendatacommons.org/licenses/by/1-0/). CricIntel calculated the summaries. Preserve the original README, licence and notices.

See [rights and source checks](source_checks.md#phase-3b-retrieval).

## Verified inputs

Each direct HTTPS GET returned 200. All five successful observations completed between 16:14:30 and 16:14:36 UTC. The local inventory records exact UTC times, URLs, rights, validators, hashes, member names and revisions. SHA-256 values below are local integrity checks.

No independent publisher digest was available.

| Original filename | Bytes | SHA-256 |
| --- | ---: | --- |
| wpl_json.zip | 373,336 | `69e46f069f83f4e54a8a04915f3346a7f1d2aa7b4acc7fbcd076e754d4e98c60` |
| people.csv | 1,209,075 | `a2436a60116a77927499940667120a3df2f5cd99ec39416cc30e5f86532182fb` |
| names.csv | 163,069 | `46290b5534838e599ab4d0485f16d2b9f7f31d7ec11dda7f51beb5b7182fd452` |
| venues.csv | 49,292 | `2f549ce658cafa3d9cb0518253de239aa1fa8cbec40c4896988f9d2dddc29938` |
| venue_names.csv | 12,619 | `8253ac7e743b7d0213de25243dc531dc3b1390a6badb7610be2b1e4d8f69b76e` |

The accepted payloads total **1,807,391 bytes**. Two earlier WPL responses were rejected before publication, bringing total dataset response bytes to **2,554,063**.

The original rule allowed JSON and README only. A diagnostic retry confirmed a root `LICENSE.txt`. The correction admits only that additional exact filename as bounded, nonempty UTF-8 licence text.

Existing path, type, size, ratio, CRC and complete stream constraints still apply. Both failure manifests remain available.

All 90 members used Deflate, ZIP extraction version 2.0. No ZIP64 requirement. Compressed member data totalled 364,320 bytes. Output was **7,402,191 bytes** comprising 7,373,792 bytes across 88 JSON files, README.txt at 8,422 and LICENSE.txt at 19,977.

Expansion was 19.83× relative to the ZIP, with individual ratios 3.05×–21.76×. All CRCs, raw streams and extracted SHA-256 values passed. A separate `ZipFile.testzip()` and byte comparison of all 90 files agreed.

## Match evidence

The [catalogue](https://cricsheet.org/downloads/) and archived README both listed 88 WPL matches. All **88** passed the pilot checks, with zero duplicate IDs, rejected members or unknown keys in the inspected structures.

Every match used [JSON 1.3.0](https://cricsheet.org/format/json/). Revision 2 occurred 68 times, revision 3 sixteen times and revision 4 four times. These are current member versions, not a complete history of corrections.

| Scope | Innings | Over records | Deliveries | Derived legal | Delivery runs | Wicket entries |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Regulation | 176 | 3,360 | 20,642 | 19,988 | 27,366 | 1,078 |
| Super Over | 2 | 2 | 14 | 12 | 12 | 1 |
| Combined inventory | 178 | 3,362 | 20,656 | 20,000 | 27,378 | 1,079 |

From 4 March 2023 through 5 February 2026, seasons 2022/23 through 2025/26 each contributed 22 matches. Six source team labels represent five franchises after accounting for the [RCB rename](https://www.royalchallengers.com/rcb-cricket-news/news/rcb-renamed-as-royal-challengers-bengaluru-at-rcb-unbox-2024).

Raw labels remain unchanged. See [microdata observations](field_counts.md#wpl-observations) and [counting rules](../manifests.md#pilot-inventory). Do not mix tiebreaker runs into regulation results.

## Identity and remaining gaps

| File | Columns | Data rows | Distinct master IDs referenced | IDs with multiple aliases in file |
| --- | ---: | ---: | ---: | ---: |
| people.csv | 22 | 19,066 | 19,066 | — |
| names.csv | 2 | 7,578 | 5,606 | 1,821 |
| venues.csv | 5 | 598 | 598 | — |
| venue_names.csv | 2 | 299 | 194 | 63 |

Strict UTF-8 decoding and CSV structure passed. No blank required IDs, malformed rows, duplicate master IDs, repeated ID and alias pairs or dangling aliases.

All **136/136 roster players**, **137/137 distinct people across rosters and play roles** and **6/6 venue IDs** matched directly. Zero unresolved IDs in each set. One additional fielder ID accounts for the difference from the roster count.

Officials are outside the player denominator.

The [Register page](https://cricsheet.org/register/) agrees on both master counts and the 28,990 person and 599 venue external ID values.

It reports 8,846 and 302 name variations, respectively, exceeding alias CSV rows by 1,268 and 3. A provider variation count is not established as the same measure as exported alias pairs. The precise cause remains unresolved.

Retain actual rows and verify counting definitions before expansion. Identifiers support future entity linking. They confer no photographic rights or guarantee of image coverage.

## Verification and recovery

- GitHub HEAD and main matched the clean local base `3407235`. Reviewed the six requested source/configuration files. Verified TLS, exact scope, redirects, HTTP framing, timers, process exclusion, resource checks, symlink and archive rejection, immutable object reuse, manifest validation and forced-stop recovery. All 140 baseline tests passed in 2.85 s before acquisition. No unresolved high or critical issue was identified.
- Use the [CLI commands](../commands.md#wpl-pilot) from the repository root. The five initial GETs ran with `--source pilot --execute --refresh`. After inspecting the real headers and JSON structure, the complete runner used `--source pilot --execute` on those cached objects for extraction and measurement. Avoid unnecessary refreshes. Inspect any failed manifests and follow [recovery guidance](../acquisition.md#limits-and-recovery).
- The accepted inventory is under ignored `data/downloads/pilot/wpl_b47c79a031d7d1d2/`. Inventory SHA-256 is `dfe010c7216b43617a5cd053bc62b3d09833912eed8854926fb99fb82a43f714`. All five input records matched their manifests, object digests, sizes and original-name hard links. Repeated runs preserved the exact inventory and five objects. Changed and failed refreshes were exercised with synthetic data. A regression also checks that reconciliation applies the current ZIP limits to a previously extracted set.
- `CRICINTEL_TEST_HTTPS=1 .conda/cricintel/bin/python -I -m pytest -q` passed 179 tests in 3.28 s, including 39 new cases. No skips. `.conda/cricintel/bin/python -I -m pip --no-cache-dir check` reported no broken requirements. The existing suite checks 34 installed builds, lock integrity and available cached package archives.

## Independent publication verification · 25 December 2026

A separate standard-library read of all ZIP members and Register rows, without the inventory code, matched all eight per-match counts and their aggregate totals above. The 592 wides and 64 no-balls explain 656 nonlegal events.

Two wides occurred in the Super Over pair. Wicket entries include 76 run outs, two retired out and one retired hurt. They are not bowler wicket totals. No innings-level penalties were recorded.

Delivery runs remain distinct from independently verified scorecards.

The [Register documentation](https://cricsheet.org/register/) describes alternate names and site rebuilds without specifying a formula for variation totals.

Adding distinct master `unique_name` differences to exported ID and alias pairs produces 7,944 person and 300 venue pairs, still short of 8,846 and 302.

HTTP Last-Modified dates in UTC were 19 December 2026 for both people files, 12 December for venues and 2 December for venue aliases. These dates cannot establish a common catalogue snapshot or explain either gap. Preserve the discrepancy.

No dataset was downloaded again.

Four of five new synthetic cases failed before correction. The validator now checks each chase against its own pair, includes pre/post penalties only in the comparison score and flags attempts after six legal balls for review.

With HTTP blocked, all five local objects, seven manifest outcomes, 90 members and the entire existing inventory reconciled unchanged. The complete HTTPS suite passed 184 tests in 3.31 s with zero skips. Dependency checks passed.

## Resource measurements

| Workload | Elapsed | CPU | Peak RSS |
| --- | ---: | ---: | ---: |
| Successful five-source transfer | 8.84 s | 7% | 27,580 KiB |
| Cached validation and extraction | 1.73 s | 96% | 30,068 KiB |
| Final cached recheck | 1.47 s | 99% | 29,172 KiB |

GNU time measured separate runs. Extraction took 0.2624 s within the second run. Five successful manifests used 6,662 bytes and two rejected attempts used 2,480. Inventory used 125,992 bytes.

Distinct files totalled 9,344,716 bytes, with 9,580,544 bytes allocated per `du -sB1`. End readings were 4.16 GiB available RAM and 91.20 GiB free disk. See [Phase 3C constraints](phase3_readiness.md#phase-3c-decision) before considering a larger workload.

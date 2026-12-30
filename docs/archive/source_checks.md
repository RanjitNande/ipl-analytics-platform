# Source checks and transfer estimates

[Audit archive](README.md) · [Current status](../project_progress.md)

Reviewed **19–20 December 2026** for an individual, zero-budget portfolio. The public sources below were assessed on 20 December for the final review. Retain original observation dates where noted.

The evidence comes from provider documentation, release listings and HTTP metadata. During that initial review no match archive was downloaded, account created, API key used or live latency measured.

Counts are provider listings that can change between snapshots.

## Calendar-year acquisition

The [year catalogue](../../configs/years.json) records the exact [Cricsheet URLs](https://cricsheet.org/downloads/), counts, compressed byte ceilings, Last-Modified values and UTC HEAD times on 26 December 2026.

The downloads page was identical on 27 December. The [licence](https://cricsheet.org/licensing/) for this JSON and Register snapshot is ODC-By 1.0. Retain attribution, URLs, licence and notices with all derived outputs.

Preserve the original [JSON fields](https://cricsheet.org/format/json/). Reuse the unchanged 2001, 2003 and competition pilots and existing [Register](https://cricsheet.org/register/). Do not request withheld records.

Use the [acquisition evidence](phase3c2_acceptance.md) for observed totals. [Coverage periods](https://cricsheet.org/coverage/) and [known omissions](https://cricsheet.org/missing/) limit completeness.

The [planning views](phase3c2_plan.md) overlap, including gender, competition and format subsets.

## Phase 3C.1 retrieval

On 26 December 2026, rechecked the [official catalogue](https://cricsheet.org/downloads/), [JSON specification](https://cricsheet.org/format/json/), [Register](https://cricsheet.org/register/), [licensing](https://cricsheet.org/licensing/), [coverage periods](https://cricsheet.org/coverage/) and [known gaps](https://cricsheet.org/missing/).

The [archive menu](phase3c2_plan.md#verified-archive-menu) records the listed URLs, categories, counts, timestamps and direct HEAD sizes. The all-gender [Hundred ZIP](https://cricsheet.org/downloads/hnd_json.zip) covers both categories.

Its gender subsets would duplicate this request. Only that ZIP and the [2001](https://cricsheet.org/downloads/2001_json.zip) and [2003](https://cricsheet.org/downloads/2003_json.zip) year ZIPs were newly acquired. No withheld data was sought.

The [allowlist](../../src/data_collection/history.py) reuses reviewed Cricsheet metadata with explicit routes and compressed ceilings. No redirects or user URLs.

All three archives retain README.txt and LICENSE.txt and the [existing attribution obligations](../data_sources.md#cricsheet-data). See [actual byte counts and local hashes](phase3c1_acceptance.md).

Keep register snapshot dates distinct from match dates. No new Register transfer was needed.

## Phase 3B retrieval

On 25 December 2026 the [downloads catalogue](https://cricsheet.org/downloads/) and [Register](https://cricsheet.org/register/) contained all five configured URLs.

Direct HEAD and successful GET responses returned 200 for [WPL JSON](https://cricsheet.org/downloads/wpl_json.zip), [people](https://cricsheet.org/register/people.csv), [names](https://cricsheet.org/register/names.csv), [venues](https://cricsheet.org/register/venues.csv) and [venue names](https://cricsheet.org/register/venue_names.csv).

No trusted provider SHA-256 was supplied. The [licensing page](https://cricsheet.org/licensing/), [ODC-By 1.0 terms](https://opendatacommons.org/licenses/by/1-0/) and enclosed README and licence support this use with the notices below.

See [measured sizes, mapping gaps and hashes](phase3b_acceptance.md). No other competition or global archive was retrieved.

The [Bronze catalogue](../commands.md#browse-bronze-offline) presents `people.csv` as `players/players.csv`, `names.csv` as `players/player_names.csv`, `venues.csv` as `stadiums/stadiums.csv` and `venue_names.csv` as `stadiums/stadium_names.csv`.

All rows remain unchanged, including non-playing people and grounds of every type. The physical files copy those CSVs and the JSON members of `wpl_json.zip` byte for byte. Creating a copy adds no observation or rights.

Use the linked inventory and acquisition manifests for the original names, exact URLs, source observations and rights. Keep README.txt and LICENSE.txt with the evidence.

**Original pilot proposal.** Use the Women's Premier League JSON archive, selected for a small, multi-season trial. It exercises multiple seasons and player identities with a small input.

For acquisition, record the actual archive digest, member count, schema versions, date range, corrections and omissions. Expand by competition after measuring resource use. Include different formats and men's competitions to exercise additional rules.

After native acceptance, the final audit checked these public HEAD responses on 20 December. The bodies were never requested. Compressed size cannot predict the space for extracted files, Spark shuffle, Delta versions or MySQL indexes.

| HEAD request | HTTP | Content type | Bytes | Last modified, UTC |
| --- | --- | --- | ---: | --- |
| [WPL JSON](https://cricsheet.org/downloads/wpl_json.zip) | 200 | application/zip | 373,336 | 2026-11-03 18:11:40 |
| [All JSON](https://cricsheet.org/downloads/all_json.zip) | 200 | application/zip | 151,236,042 | 2026-12-19 22:51:44 |
| [People](https://cricsheet.org/register/people.csv) | 200 | text/csv | 1,209,075 | 2026-12-19 22:51:13 |
| [Person aliases](https://cricsheet.org/register/names.csv) | 200 | text/csv | 163,069 | 2026-12-19 22:51:13 |
| [Venues](https://cricsheet.org/register/venues.csv) | 200 | text/csv | 49,292 | 2026-12-12 22:53:02 |
| [Venue aliases](https://cricsheet.org/register/venue_names.csv) | 200 | text/csv | 12,619 | 2026-12-02 18:59:32 |

## Phase 3A source configuration

On 20 December 2026 the official [downloads](https://cricsheet.org/downloads/) and [Register](https://cricsheet.org/register/) HTML listings contained the nine exact URLs in [sources.json](../../configs/sources.json).

Direct HEAD checks returned 200 with `application/zip` or `text/csv`. No dataset body was requested. In addition to the six sizes above, the [Tests](https://cricsheet.org/downloads/tests_json.zip), [Sheffield Shield](https://cricsheet.org/downloads/ssh_json.zip) and [IPL](https://cricsheet.org/downloads/ipl_json.zip) ZIPs reported 17,567,151, 3,999,612 and 5,214,168 bytes respectively.

None of these nine responses supplied a Digest or Content-Digest header. A local hash detects change but provides no independent proof of origin.

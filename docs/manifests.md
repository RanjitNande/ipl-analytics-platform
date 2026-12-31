# Files and reports

A manifest records what a run collected and how to verify it. Match a file to its full checksum before using it. A recent filename can still point to a diagnostic run.

| Question | Record |
| --- | --- |
| Where did the bytes come from? | [Download manifest](#acquisition-manifest) and [path map](#file-locations) |
| Which Cricsheet version counts? | [Calendar-year index](#calendar-year-index) and [revision rules](#history-inventory) |
| Which files may the next stage read? | [Bronze processing](#bronze-processing) |
| Which records have restrictions? | [Quality report](#quality-report) and [historical manifest](#historical-manifest) |
| What do the other reports measure? | [Wikidata](#wikidata-reference-inventory), [competitions](#competition-inventory), [players](#player-snapshot) and [venues](#stadium-pilot) |

Use [the offline commands](commands.md) to verify private files. The [dictionary](data_dictionary.md) defines evidence levels and scoring rules.

## File locations

The owner-only `data/path_map.json` lists each move. It records project-relative paths (`old` and `new`) and the original `sha256`.

- The [resolver](../src/data_collection/paths.py) calculates the current location independently. Resolve old keys before opening files. Keep them unchanged in existing manifests, pilot inventories and pinned reports.
- New downloads use `data/downloads/`. SQLite records the current Bronze path in both `versions.path` and the JSON details.
- For later processing, use the [current historical manifest](archive/phase3c6_acceptance.md#accepted-snapshot).

The 16-digit suffixes distinguish snapshots, including alternative reports. Verify full hashes or complete payloads on read and refuse collisions. The unsuffixed reports are reserved for explicitly pinned digests.

The old and current historical manifests have different hashes because their path fields differ.

## Bronze processing

[Run the offline checks](commands.md#process-bronze-offline) before reading any output. Version 3 writes private metadata under `data/bronze/manifests/processing/`. It leaves the originals in place. A successful run records the following files.

| File or field | Meaning |
| --- | --- |
| `ready_<key>.json` | Written last. Lists all batch paths, sizes, row counts and hashes. Includes version, totals, historical levels and input pointers. The full hash identifies the generated release. Compare it with the value returned by successful verification. |
| `matches/batch_<key>.jsonl` | Up to 500 matches in provider ID order. Each line is one JSON object. The batch key depends on the validation version, Register metadata and exact rows. Bump the version when validation rules change. |
| `evidence` | Paths and hashes for [history](#historical-manifest), quality, competitions and Wikidata coverage. Join archive IDs to `originals.receipts` in history for the original source, time, licence and checksum. Keep all memberships. |
| `registers` | Four CSV paths with their acquisition IDs, hashes, column names and counts. Read as UTF-8 strings. Keep leading zeros and empty values. |
| `profiles/<kind>_<key>.json` | One immutable metadata file per kind and checksum. Read the player file’s `profiles` map and the stadium file’s `venues` map by Register ID. Use the same release’s portrait list and stadium credits. Preserve roles, placeholders and identity holds. |
| `data/quarantine/bronze/issue_<key>.json` | One distinct input failure by source, snapshot, version, expected hash when known and reason. Repeated identical failures share a record. No source bytes move. |

### Approval and revision history

[The processor](../src/data_collection/processing.py) requires an approved history checksum and validation version. Together they select the expected checksum of the ordered SQLite version records. Review those inputs before adding a new approval. Never copy a checksum from a failed run to make it pass.

The [index check](../src/data_collection/bronze_index.py) verifies the original ZIP entries, expanded byte counts, notice hashes and all membership links. It checks older databases without changing them. New tables also reject null membership keys. Every membership must resolve to one archive and one version. A match belongs to exactly one calendar year. Multiple observations of that year and competition overlaps are allowed. The SQLite archive record uses a UTC detection time with six fractional digits and a `+00:00` offset. The source and summary limits are 128 and 16,384 bytes.

`versions_sha256` covers the complete version history. `all_memberships` includes earlier revisions. `superseded_versions` counts older versions held outside current totals. Only the selected version of each match enters a batch. A reviewed revision can reuse unchanged batches. Preserve older releases and original files.

### Reader fields

For a future PySpark reader, use string IDs, integer revisions and delivery counts, a Boolean `missing_fields` and string arrays for `archives`, `warnings` and `schema_warnings`. Other batch fields are strings. Read the original match as one JSON document. Preserve nested arrays and source order.

Each row identifies one selected Cricsheet `match_id`, `revision`, `sha256` and project-relative `path`. The index keeps the version details checked by `details_sha256`. The original member is `<match_id>.json`. Count it once even if several archives contain it. Unreviewed revisions block the run.

Keep both warning lists. Parse `holds_json` as the exact record-level restrictions before analysis. Apply the [historical rules](archive/phase3c6_acceptance.md#analytical-eligibility) and the pinned policy even when the lists are empty. A ready file grants no analytical clearance. The historical reference stays outside the match batches.

## Acquisition manifest

[One JSON file](../src/data_collection/manifest.py) per new acquisition outcome at `data/downloads/manifests/<acquisition_id>.json`. Schema 3A.2 checks exact fields, types, status and UTC order before publication and reuse.

Hold older schemas for review. A cached rerun returns the original record and logs a separate `cache_hit` with reuse time, zero attempts and null HTTP status. A refresh creates a new ID. Null means unknown or inapplicable.

No payload or credentials belong here.

| Keys | Meaning |
| --- | --- |
| `pipeline_version`, `acquisition_id` | Implementation version and unique UUID hex string |
| `provider`, `source_id`, `dataset_name`, `competition_id`, `entity_id` | Catalogue strings. Optional project competition key and future entity key. Combined or format archives have no single competition |
| `source_url`, `final_url` | Approved HTTPS origin and last approved responding URL. Never store a rejected redirect target |
| `started_at_utc`, `completed_at_utc` | UTC start and outcome time for every record, including failures. Use ISO 8601 with microseconds and +00:00 offset |
| `acquired_at_utc`, `reused_at_utc` | Successful retrieval only and verified local reuse only, respectively. Both null on failure. Event time lies within the acquisition interval |
| `license_id`, `license_url`, `attribution` | Reviewed terms and notice obligations. Retain original notices with the source |
| `attempts`, `http_status`, `content_type` | Integer transfer attempts including retries, last HTTP status and normalized response MIME type when observed |
| `source_revision`, `etag`, `last_modified` | Optional reviewed source version and response validators. Match revisions are separate member facts |
| `file_size`, `sha256`, `expected_sha256`, `checksum_verified` | Complete byte count and local lowercase hex digest when available. Boolean true only for agreement with a separately trusted expected digest |
| `local_path`, `status`, `error` | Project-relative object path on success or reuse. `success` records transfer, `reused` records verified local bytes with zero attempts and null HTTP fields, `failed` records a safe reason without a published path |

Only successful or verified reuse records can feed later inspection. Map provider, acquisition ID and successful retrieval time to source, run and retrieval fields below. Retain original retrieval provenance on reuse.

Link each member to its archive and contemporaneous Register acquisitions during the pilot.

## Pilot inventory

`data/downloads/pilot/wpl_<key>/inventory.json` links five input manifests by source ID. Member keys preserve the original relative name, SHA-256, expanded and compressed bytes, compression method and extraction version. Accepted matches retain the filename stem as text, dates, season, team labels, venue ID, version, creation date, revision and metrics. Rejections reference the member and reason. Compare archives on provider plus match ID, then revision and digest.

Identify each event within a member version by match ID and zero-based innings, over and delivery array positions. Preserve the source `actual_delivery` string. A wide or no-ball repeats the label on the following delivery.

Count each attempted delivery once, exclude wides and no-balls from derived legal totals, verify label progression and six legal balls per completed nonfinal over. Hold miscounts for review.

These are recorded-data calculations with no inference about unseen dead balls. Sum delivery runs separately from innings penalties.

Compare a chase with the preceding score in its own regulation or Super Over pair, including only pre/post innings adjustments beyond delivery runs. Preserve supplied targets. Flag unexpected adjustments for review.

Reject additional attempts after six legal balls pending review. Count all wicket entries, including retirements, without assigning bowler credit.

See [delivery format](https://cricsheet.org/format/json/) and [MCC Law 17](https://www.lords.org/getattachment/8c96a135-beff-4a46-b5c6-2a02a7245386/Laws-of-Cricket-2017-Code-4th-Edition-%282026#page=50).

The [validator](../src/data_collection/inventory.py) finds required CSV fields by name and records the actual ordered header. Masters require `identifier`, `name`, `unique_name`. Aliases require `identifier`, `name`.

Reject duplicate or missing headers, invalid IDs, inconsistent row widths, repeated master IDs, conflicting unique names, repeated alias pairs and dangling references. Extra columns remain in the original.

The pilot People file has 19 external key columns and venues two. Empty external keys are allowed. Alias files use identifier plus name as a pair. IDs are eight lowercase hexadecimal characters, retaining leading zeros.

Map rosters and venues through the match registry to Register master IDs. Divide distinct matched IDs by distinct referenced IDs separately for roster players, broader participants and venues. Preserve unresolved IDs separately.

Count fields at their containing object grain and retain unknown keys in the original.

## Bronze catalogue

One read-only JSON catalogue per observation set under `data/bronze/manifests/`. The filename stem matches the inventory's parent key. `inventory` is its project-relative path. `files` maps each unique logical name to `source_id`, `original` (member name or Register filename), `path` (internal verified file), `sha256` (that file's bytes) and `revision` (member revision or nullable Register source revision).

Join `source_id` to inventory inputs for URL, timestamps, acquisition ID, licence, attribution and archive checksum. A new observation set gets a separate catalogue even when a display name repeats.

For the pilot, the catalogue key also names a real, read-only presentation file relative to the checkout. The catalogue reader resolves the stored `path` to the verified download. Compare both byte length and SHA-256.

Only the original contributes to acquisition counts.

Use `matches/leagues/<competition>/<year>/<team1>_vs_<team2>_<YYYY-MM-DD>_<match_id>.json` below `data/bronze/`. Preserve inventory team ordering by source label. Both reviewed WPL Royal Challengers labels display as `rcb`.

Lowercase and separate words with underscores. Reject unsafe, empty, ambiguous or overlong names. Use the first playing date for multi-day matches and preserve all dates and the source season. Same-day matches retain distinct provider IDs. A name implies neither batting order nor identity.

Reject repeated IDs within the pilot. Keep revisions separate by observation set.

## Calendar year index

The owner-private `data/bronze/manifests/global.sqlite` is the authoritative global inventory after successful verification. The provider namespace is Cricsheet throughout.

See [index code](../src/data_collection/year_index.py) and [checkpoints](acquisition.md#year-checkpoints).

| Table | Grain and meaning |
| --- | --- |
| `archives` | One acquisition ID. Source ID, detection time in UTC and summary with ZIP digest, expanded size, member count and notice digests. Join the acquisition ID to the original manifest. The pilot summaries also identify Register observations. |
| `members` | One original filename per archive observation. Links the provider match ID and member SHA-256 to a version, including every overlap. |
| `versions` | One provider match ID and content digest. Revision, validation status, nullable unique path and validation details including warnings or failure reason. A held member remains in its source ZIP. |
| `matches` | One logical match ID. Status and nullable canonical digest. Join on both match ID and digest for eligible counts. Review all memberships for provenance and detection times. |

The [pilot revision rules](#history-inventory) also govern global selection. Preserve numeric and text season values in the version details.

Convert to text only when grouping display labels. `repeat_memberships` is the member count minus the number of distinct ID and digest pairs. `extra_versions` is the version count minus the number of distinct IDs.

Reports group canonical matches by first playing year and original season independently. International T20 and IT20 share a routing group and retain separate source types.

MDM and ODM describe multi-day and one-day cricket. A folder alone cannot establish official playing status. The competition is the exact event name when present. Counts by team include both sides.

International team labels may represent territories or composite teams.

Roster, participant, official and venue counts use distinct registry IDs within each group. Participants include rosters, supersubs, delivery roles, dismissals, named fielders, reviews and replacements. Officials use named roles and review umpires.

Missing names on substitute fielding events are counted separately. Repeated roster labels or IDs raise `roster_conflict`. Withhold the match-specific `ambiguous_roster_ids` from attribution.

The `resolved_outside_conflicts` field counts distinct IDs resolved in at least one undisputed match. A disputed ID can have legitimate appearances elsewhere. A missing ID counts once per match and label within each role.

Shared labels across IDs are ambiguous for name-only joins. Never merge IDs based on labels. The report counts missing optional fields by match and dismissals and fielders by entry.

Counts of targets in matches with a result method and targets shorter than the nominal schedule can overlap. Neither proves a revised target by itself. Keep the original target, limit and method.

## Quality report

Check the SHA-256 of `quality.json` against the [accepted digest](archive/phase3c3_acceptance.md). Use the fixed global SQLite path to select matches. Never choose a report by modification time.

| Field | How to read it |
| --- | --- |
| `inventory`, `counts.global` | Source hashes and distinct accepted matches. Repeated archive memberships count separately. The `pilot` and `wpl` sets overlap with the global set. |
| `warning_matches`, `occurrences` | Each match ID appears once per reason. Count pairs of matches and reasons. |
| `warnings` | Distinct affected matches and reason counts. Severity groups can overlap. Season labels are text. Missing competition displays as `(unlisted)`. |
| `over_issues` | Positions start at zero. Keep unmatched source annotations. |
| `penalty_events`, `review_events` | Use delivery keys. Withhold flagged credits. Preserve `held_batter_runs` and `held_dismissals` in raw totals. |
| `matches_with_warnings_or_scoring_holds` | Count each affected match once. Exclude separate label checks. |
| `legal`, `bowler_kind` | The ball estimate excludes only wides and no-balls. Dismissal types still need rule checks. |
| `no_fielders` | Wicket entries with no fielding list. Count unnamed entries separately. |
| `identities`, `shared` | Provider IDs by role and all IDs sharing a label. |
| `unlisted_pairs`, `disputed` | Keep the ID, unmatched spelling, affected matches and other IDs using the label. Retain both disputed roster assignments by match and ID. Withhold attribution. |
| `similar_venue_names` | Possible matches for review only. |

## Competition inventory

The [offline report](commands.md#audit-competitions-offline) describes one accepted snapshot. IDs for competitions, edition views and old groups use the first 24 hex digits of SHA-256 over JSON arrays of the following ordered strings.

Check collisions before publication. These are local grouping keys. Preserve all provider keys.

### Find the original match

`fixtures` uses one accepted Cricsheet ID per match. Keep the SHA-256, revision, acquisition IDs and full event object, including group, stage, sub-name and match number. Preserve the season type, dates, sides, venue label, source format and number, delivery count and warnings.

Use ID and digest to find the Bronze path in SQLite versions and the original filename in members. `archives` links observations to sources. Check the pinned `quality` and `pilot` reports for restrictions and evidence.

### Read the groupings

| Field | Meaning |
| --- | --- |
| `groups` | Exact event label or unlisted bucket, then the original season/gender/team-type/format string. `two_sides` repeats the earlier two-team check. |
| `competitions` | Display family and gender. Keep historical spellings. One tour label may refer to several families. |
| `editions` | Family, gender and period. Use the original season, start year for selected ICC events or a reviewed cycle. Give unlisted games separate placeholders. |
| `matches`, `references` | L1 match IDs and pointers to cached evidence, respectively. |
| `acquired`, `ambiguous` | Distinct accepted records across exclusive levels. Keep unaccepted reference IDs separate. |
| `missing_fields`, `observed_play` | Count provider flags. Include partial records in coverage. At least one delivery proves play. A no-result alone cannot establish cancellation, abandonment or fixture totals. |
| `sections`, `backlog` | Edition keys by view and the next check for each incomplete or unbenchmarked key. |
| `unlocated_labels`, `same_day_review` | Unmatched searches and separate IDs with the same start date, unordered labels, gender and format. Never merge on these fields. |

Dates show observed bounds. Region describes competition jurisdiction or participants. It cannot establish host country. Never add views together or add earlier groups to editions.

### Calculate coverage

`percentage` is 100 times accepted L1 matches divided by the documented scheduled or played count. Round to two decimals. Use only [reviewed schedule and series comparisons](archive/phase3c5d_acceptance.md#denominator-evidence).

Null means unknown. An empty list means no gap in the numbering checked. Exclude knockouts from league slots. Restart series numbers by format. Separate provider-numbered internationals, non-official IT20, unknown status and explicit warm-ups. These labels cannot establish career eligibility.

## Historical manifest

The [private report](archive/phase3c6_acceptance.md) is keyed by its SHA-256. The `quality`, `pilot` and `coverage` digests select the exact reports used. Treat missing evidence as a failed check. All paths are relative to the checkout.

| Key | Meaning and checks |
| --- | --- |
| `matches` | Provider ID to `cricsheet:<id>`, revision, Bronze path, digest, archive observations, venue, format, scope, status and match number. |
| `originals.receipts` | Join each observation for source and licence. Check the SQLite member `<id>.json` and the pinned fixture for event fields and dates. |
| `references` | Returned item ID with requested ID, revision, observation, source path, claims, outcome and hold. A null canonical key means no accepted identity. Exclude all references from statistics. |
| `levels` | Count each accepted identity at its strongest evidence level. |
| `provider_group` | Original grouping. Join `competition` and `edition_or_series` to the [competition inventory](#competition-inventory). |
| `competitions.editions` | Classifications and comparison counts. Unassigned keys are placeholders. |
| `competitions.backlog` | One key per open scope. Units and numbered slots are optional. Absent slots make no claim about positions. |
| `separate_comparisons` | Other numbering windows and prior published counts. |
| `readiness.people`, `readiness.venues` | Separate Register IDs for people and venues. Keep observed labels and city spellings. |

Classify a person by roster first, participant second and official only last. Count distinct matches per role. Roles can overlap. `clear_roster` requires one undisputed side assignment. It cannot clear another appearance. `substitute` covers named substitute fielders and supersubs. Replacement counts include both directions.

Apply `policy`, `restrictions` and match `eligibility` together. Check missing fields, warnings and holds. Include the revision in scoring and penalty keys. Preserve over indices and annotations.

For unnamed and missing credits, count positions from zero for innings, over, event, wicket and any fielder. Keep ID and sides or spelling for identity holds. Apply the [metric rules](archive/phase3c6_acceptance.md#analytical-eligibility).

## History inventory

One immutable `data/bronze/manifests/history_v2_<key>.json` per verified input set. The key shows the first 16 hexadecimal digits of the SHA-256 of sorted acquisition IDs. `registers` links the four current Register observations. `archives` maps each archive observation to its source ID, object SHA-256, expanded bytes, JSON member count and notice digests.

Join the observation ID to its [acquisition manifest](#acquisition-manifest) for rights, timestamp, original URL, object path and size. The pre-correction unversioned history report is retained for diagnosis only. Use the exact path printed by `--verify`.

Within `provider`, `matches` keys are provider filename stems as text. Each `versions` key is a member SHA-256. Its `members` pairs list every observation ID and original relative filename.

Preserve schema, revision, original season, ordered dates, sorted team labels, event, gender, team type, match type, schedule, balls per over, roster IDs, venue ID, unresolved IDs, warnings, counts and readable path when available. A missing path leaves the original recoverable by archive and member.

Invalid IDs enter review only.

Select by provider and match ID. Identical bytes share one version. A unique highest positive revision wins regardless of retrieval order or schema version, provided it is readable.

Hold the entire match if any revision has competing hashes or if multiple versions lack comparable revision evidence. Do not fall back to an older valid version when the newest is ineligible. A null `canonical` digest excludes the match.

Resolve conflicts from the evidence before downstream use.

| Status | Meaning and eligibility |
| --- | --- |
| `valid` | Supported structure. Canonical version eligible for inventory counts. |
| `valid_with_warnings` | Count recorded events, retain caveats and review affected identities or scoring before analytics. |
| `unsupported` | Unreviewed format, schema or category. Preserve by archive reference and exclude. |
| `structurally_invalid` | Malformed JSON, missing essential structure or failed invariant. Preserve reason and exclude. |
| `conflicting_revision` | Ambiguous selection across versions. Retain all memberships and withhold the logical match. |
| `quarantined` | Missing revision, unsafe display name, invalid member ID or over the 2 MiB per-JSON parsing allowance. Hold by reference for review. |

The internal delivery key is `cricsheet:<match_id>:<revision>:<innings_index>:<over_index>:<event_index>`. The three zero-based positions come from array order.

Use [delivery_ids](../src/data_collection/formats.py) on the selected version's nested `event_counts` (attempts per over in each innings). Do not use decimal ball labels as keys. A recorded delivery is one array entry.

Derive legal balls by excluding wide and no-ball events. Wicket entries include non-bowler events. Sum delivery runs separately from pre/post innings penalties. Include tiebreaker innings in acquisition counts only.

No official score reconstruction or chase adjustment is implied.

## Wikidata reference inventory

One observation per requested QID in the [pilot](archive/phase3c5a_acceptance.md). Join `observation` to acquisition ID and verify `sha256`. Retain requested and returned IDs, revision, UTC retrieval, path and identity hold.

Raw JSON preserves labels, statement IDs, ranks, qualifiers, references and all supplied fields including any match numbers, results or scores. A score alone cannot establish L2.

In `coverage.json`, `entities` uses returned IDs. Active claims project type and sport (P31, P641), category (P2094), sides and winner (P1923, P1346), time (P585, P580, P582, P571), location (P276, P17), hierarchy and edition (P361, P3450, P527, P3967, P393).

Empty arrays indicate no active statement. Null marks explicit unknown or no value, distinguished in raw evidence. Preserve deprecated statements there. Gregorian period retains year, month or day precision.

`kind` separates match, tournament, edition, series and review. `outcome`, `reason`, `date_candidates` and `level` describe decisions. Groups include unaccepted candidates. Gender, ODI context, edition and final stage reflect reviewed event identities. Official status and match series stay unknown.

## Player snapshot

[Phase 3D](archive/phase3d_acceptance.md) pins the historical input, API responses and private review decisions. Keep these baseline outputs unchanged. Use the [Phase 3D.2 review](photo_review.md) for current portrait assignments.

Keep the earlier pilot, removal and candidate records for evidence.

| Local file under `data/` | Grain and meaning |
| --- | --- |
| `bronze/profiles/players.json` | One `profiles` entry per Register ID, with roster or other participant group, source role counts, match holds, external keys and identity status. Only `linked` entries receive a Wikidata ID and profile claims. Keep conflicting candidates in `identity_review`. Missing links remain `unlinked`. |
| `bronze/manifests/players/images.json` | One outcome per subject and candidate, or one gap when there is no candidate. Use only `available` rows. Match SHA-256 to the profile's `primary_image`. The same digest serves as `image_id`. `frame` gives percent zoom and vertical anchor for a 3:4 crop. Keep creator, licence, revision, exact evidence, transfer, thumbnail hash and subject checks. Excluded or review rows may describe discovery sizes only. |
| `reports/players/coverage.json` | Distinct roster IDs, separate substitute-only totals, candidate outcomes and retained bytes. Count linked claims by citizenship and gender with unknown buckets. Category, decade and provisional competition IDs reflect observed cricket appearances and can overlap. Never sum overlapping buckets. |
| `bronze/manifests/players/portraits_current.json` | One primary portrait per covered player. Join on `player_id`. Use `missing` for placeholders. The credited gallery is `reports/players/jerseys.html`. |
| `bronze/manifests/players/expansion.json` | Earlier 25-portrait `images` list, one verified primary per covered Register ID. Join on `player_id` and override only baseline photo availability and primary image. Use placeholders for all other IDs. `prior` reconciles the 768 original Commons pages. `candidates` maps each new title to its route, potential owners, evidence and exclusive outcome. `discovery` holds article owners, response receipts and outstanding searches. |
| `bronze/manifests/players/article_review.json` | Pinned decisions on exact candidate receipts, crop settings and subject evidence. Separate page lists for visual rejections and rights holds. Only positive decisions can add an image. |
| `reports/players/expanded.json` | Player counts, coverage groups, retained bytes, licences and counts by route. `restricted_files` covers new titles on rights hold. `pending` counts search terms separately from image outcomes. `expanded.html` is the local credited gallery. |
| `reports/players/photo_review.json` | [Observed cohorts](photo_review.md) keyed by scope or event. Distinct match IDs and roster players, linked profiles and approved photos. Both rates use roster IDs in that group. Empty observed groups have null rates. The report pins the expansion and backlog hashes. |
| `reports/players/backlog.json` | Historical queue. Filter against the current missing IDs. One record per previously uncovered roster ID, with next action, category claims and screened title keys into the expansion. Resume by action and ascending ID within this snapshot. Rights reasons and unavailable titles are keyed by title, pending searches by exact term. A lead never authorises assignment. |

Citizenship is the source's P27 label. Gender is P21. Position claims can relate to another sport. Neither cricket roles nor team representation can be inferred from these claims. Keep all source values and revisions for later review.

The position, birth year, identity resolution and photo data are independent of match eligibility. Hold unconfirmed facts. Replace a snapshot only after review of changed sources, terms and decisions.

## Stadium pilot

Under ignored `data/bronze/manifests/stadiums/`, `venues.json` separates 550 match venues from 48 Register-only IDs. Preserve the 299 alias rows and [historical identity holds](archive/phase3c6_acceptance.md).

Do not merge sites by city or display name. `selection.json` pins the 12 review choices and cached response references. `samples.json` contains one pending view per venue in this pilot.

Keep venue ID, Cricinfo ground ID, article and Wikidata revisions, coordinates, Commons file ID, page and file revisions, licence, credit, content hash and local path together. Multiple views can share a venue key.

Preserve reported and decoded height when a resized file differs by one pixel. The original pending status records the pilot as captured. The [release](archive/phase3e_acceptance.md) records approval separately.

- `review.json` pins request envelopes and decisions by Commons page ID. `stadiums.json` joins one row per Register ID to zero or more reviewed views. Only linked profiles have article and item revisions and coordinates. Capacity, opening and country arrays retain source claims. Empty arrays mean unknown. Do not infer former capacities or historical locations.
- The release keeps one outcome per Commons title. Image records use Commons page ID, source revision and SHA-256. `approved` marks pilot photos and `reviewed` marks later visual checks. Prefer the approved pilot as primary, otherwise use the first reviewed page ID in ascending order. Never rank venues using coverage.
- Under `data/reports/stadiums/`, `coverage.json` counts venues, views, outcomes, licences and display file bytes. `groups.json` breaks coverage down by provisional competition ID, source folder category, format, gender and decade. Group denominators overlap. The WPL pilot predates the gender subfolder. `backlog.json` gives one neutral placeholder and identity status per uncovered Register ID. Compare it to the title outcomes before any authorised refresh.

# Data dictionary and quality rules

The acquisition manifest and SQLite inventory are implemented. Downstream warehouse relations are proposed. Validate names and optionality against the [Cricsheet JSON specification](https://cricsheet.org/format/json/) and [Register](https://cricsheet.org/register/) at acquisition. The reviewed JSON documentation lists version 1.3.0. Route unknown schemas to review.

## Historical evidence

Proposed for [multi-source reconciliation](architecture.md#cross-source-reconciliation). No change to the Cricsheet index. Store the deepest **observed** level by source version and component. One surviving innings fragment cannot certify complete match coverage.

| Level | Evidence preserved when supplied | Limits |
| --- | --- | --- |
| L1 ball-by-ball | Source order, innings, overs or sets, attempts, players, runs, extras, wickets, fielders, reviews, replacements, powerplays, targets and every additional key | Record partial sequences. No event reconstruction from totals |
| L2 scorecard | Innings totals, penalties, batting lines, bowling figures, dismissals, fall of wickets, partnerships, extras and match context | Keep cumulative figures separate from events |
| L3 summary | Teams, dates, venue, scores, tournament, result and method | No inferred player appearances |
| L4 reference | Identifier, dated evidence, sides, citation and match existence after corroboration | A schedule alone remains a proposed fixture. Exclude unconfirmed play from match totals |

Keep raw nulls and explicit zero distinct. Record absent, unknown, withheld, not applicable, partial and disputed separately. Keep source dates with precision and local calendar, raw gender and team class, format, status authority, effective dates and rules edition. Retain provider player, team, competition and ground IDs, raw names and dated aliases.

One observation identifies a retrieval, licence evidence, revision, immutable hash and member through the [existing manifest](#acquisition-manifest). One link connects a provider match ID and version to an internal match ID with decision, evidence, reviewer, timestamp and rule version. Missing IDs need stable source locators and review. Each selected field retains its original record pointer, value, granularity and restrictions. Decisions are append-only and reversible.

Report unique accepted matches once by deepest confirmed level. Report source memberships, fragments, revisions, scheduled, abandoned without play, cancelled, contested and unresolved records separately. Group by start year, season, competition edition, gender, format, official status and host geography independently of team appearances. Keep unknown buckets. A denominator must match the same cutoff, scope and treatment of no-play fixtures.

## Wikidata reference inventory

One observation per requested QID in the [pilot](phase3c5a_acceptance.md). Join `observation` to acquisition ID and verify `sha256`. Retain requested and returned IDs, revision, UTC retrieval, path and identity hold. Raw JSON preserves labels, statement IDs, ranks, qualifiers, references and all supplied fields including any match numbers, results or scores. A score alone cannot establish L2.

In `coverage.json`, `entities` uses returned IDs. Active claims project type and sport (P31, P641), category (P2094), sides and winner (P1923, P1346), time (P585, P580, P582, P571), location (P276, P17), hierarchy and edition (P361, P3450, P527, P3967, P393). Empty arrays indicate no active statement. Null marks explicit unknown or no value, distinguished in raw evidence. Preserve deprecated statements there. Gregorian period retains year, month or day precision.

`kind` separates match, tournament, edition, series and review. `outcome`, `reason`, `date_candidates` and `level` describe decisions. Groups include unaccepted candidates. Gender, ODI context, edition and final stage reflect reviewed event identities. Official status and match series stay unknown.

## File locations

`data/path_map.json` is an owner-only list of changed files. Each entry holds the old and new project-relative paths (`old`, `new`) and the original `sha256`. The [resolver](../src/data_collection/paths.py) derives locations independently. Existing manifests, pilot inventories and pinned reports retain old evidence keys verbatim. Resolve them before opening files. New download records use `data/downloads/`. SQLite stores the current Bronze path in both `versions.path` and the JSON details. Use the [current historical manifest](phase3c6_acceptance.md#accepted-snapshot) for downstream locations.

The 16-digit suffixes distinguish snapshots, including alternative reports. Verify full hashes or complete payloads on read and refuse collisions. The unsuffixed reports are reserved for explicitly pinned digests. The old and current historical manifests have different hashes because their path fields differ.

## Acquisition manifest

[One JSON file](../src/data_collection/manifest.py) per new acquisition outcome at `data/downloads/manifests/<acquisition_id>.json`. Schema 3A.2 checks exact fields, types, status and UTC order before publication and reuse. Hold older schemas for review. A cached rerun returns the original record and logs a separate `cache_hit` with reuse time, zero attempts and null HTTP status. A refresh creates a new ID. Null means unknown or inapplicable. No payload or credentials belong here.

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

Only successful or verified reuse records can feed later inspection. Map provider, acquisition ID and successful retrieval time to source, run and retrieval fields below. Retain original retrieval provenance on reuse. Link each member to its archive and contemporaneous Register acquisitions during the pilot.

## Pilot inventory

`data/downloads/pilot/wpl_<key>/inventory.json` links five input manifests by source ID. Member keys preserve the original relative name, SHA-256, expanded and compressed bytes, compression method and extraction version. Accepted matches retain the filename stem as text, dates, season, team labels, venue ID, version, creation date, revision and metrics. Rejections reference the member and reason. Compare archives on provider plus match ID, then revision and digest.

Identify each event within a member version by match ID and zero-based innings, over and delivery array positions. Preserve the source `actual_delivery` string. A wide or no-ball repeats the label on the following delivery. Count each attempted delivery once, exclude wides and no-balls from derived legal totals, verify label progression and six legal balls per completed nonfinal over. Hold miscounts for review. These are recorded-data calculations with no inference about unseen dead balls. Sum delivery runs separately from innings penalties. Compare a chase with the preceding score in its own regulation or Super Over pair, including only pre/post innings adjustments beyond delivery runs. Preserve supplied targets. Flag unexpected adjustments for review. Reject additional attempts after six legal balls pending review. Count all wicket entries, including retirements, without assigning bowler credit. See [delivery format](https://cricsheet.org/format/json/) and [MCC Law 17](https://www.lords.org/getattachment/8c96a135-beff-4a46-b5c6-2a02a7245386/Laws-of-Cricket-2017-Code-4th-Edition-%282026#page=50).

The [validator](../src/data_collection/inventory.py) finds required CSV fields by name and records the actual ordered header. Masters require `identifier`, `name`, `unique_name`. Aliases require `identifier`, `name`. Reject duplicate or missing headers, invalid IDs, inconsistent row widths, repeated master IDs, conflicting unique names, repeated alias pairs and dangling references. Extra columns remain in the original. The pilot People file has 19 external key columns and venues two. Empty external keys are allowed. Alias files use identifier plus name as a pair. IDs are eight lowercase hexadecimal characters, retaining leading zeros. Map rosters and venues through the match registry to Register master IDs. Divide distinct matched IDs by distinct referenced IDs separately for roster players, broader participants and venues. Preserve unresolved IDs separately. Count fields at their containing object grain and retain unknown keys in the original.

## Bronze catalogue

One read-only JSON catalogue per observation set under `data/bronze/manifests/`. The filename stem matches the inventory's parent key. `inventory` is its project-relative path. `files` maps each unique logical name to `source_id`, `original` (member name or Register filename), `path` (internal verified file), `sha256` (that file's bytes) and `revision` (member revision or nullable Register source revision). Join `source_id` to inventory inputs for URL, timestamps, acquisition ID, licence, attribution and archive checksum. A new observation set gets a separate catalogue even when a display name repeats.

For the pilot, the catalogue key also names a real, read-only presentation file relative to the checkout. The catalogue reader resolves the stored `path` to the verified download. Compare both byte length and SHA-256. Only the original contributes to acquisition counts.

Use `matches/leagues/<competition>/<year>/<team1>_vs_<team2>_<YYYY-MM-DD>_<match_id>.json` below `data/bronze/`. Preserve inventory team ordering by source label. Both reviewed WPL Royal Challengers labels display as `rcb`. Lowercase and separate words with underscores. Reject unsafe, empty, ambiguous or overlong names. Use the first playing date for multi-day matches and preserve all dates and the source season. Same-day matches retain distinct provider IDs. A name implies neither batting order nor identity. Reject repeated IDs within the pilot. Keep revisions separate by observation set.

## Calendar year index

The owner-private `data/bronze/manifests/global.sqlite` is the authoritative global inventory after successful verification. The provider namespace is Cricsheet throughout. See [index code](../src/data_collection/year_index.py) and [checkpoints](architecture.md#year-checkpoints).

| Table | Grain and meaning |
| --- | --- |
| `archives` | One acquisition ID. Source ID, detection time in UTC and summary with ZIP digest, expanded size, member count and notice digests. Join the acquisition ID to the original manifest. The pilot summaries also identify Register observations. |
| `members` | One original filename per archive observation. Links the provider match ID and member SHA-256 to a version, including every overlap. |
| `versions` | One provider match ID and content digest. Revision, validation status, nullable unique path and validation details including warnings or failure reason. A held member remains in its source ZIP. |
| `matches` | One logical match ID. Status and nullable canonical digest. Join on both match ID and digest for eligible counts. Review all memberships for provenance and detection times. |

The [pilot revision rules](#history-inventory) also govern global selection. Preserve numeric and text season values in the version details. Convert to text only when grouping display labels. `repeat_memberships` is the member count minus the number of distinct ID and digest pairs. `extra_versions` is the version count minus the number of distinct IDs. Reports group canonical matches by first playing year and original season independently. International T20 and IT20 share a routing group and retain separate source types. MDM and ODM describe multi-day and one-day cricket. A folder alone cannot establish official playing status. The competition is the exact event name when present. Counts by team include both sides. International team labels may represent territories or composite teams.

Roster, participant, official and venue counts use distinct registry IDs within each group. Participants include rosters, supersubs, delivery roles, dismissals, named fielders, reviews and replacements. Officials use named roles and review umpires. Missing names on substitute fielding events are counted separately. Repeated roster labels or IDs raise `roster_conflict`. Withhold the match-specific `ambiguous_roster_ids` from attribution. The `resolved_outside_conflicts` field counts distinct IDs resolved in at least one undisputed match. A disputed ID can have legitimate appearances elsewhere. A missing ID counts once per match and label within each role. Shared labels across IDs are ambiguous for name-only joins. Never merge IDs based on labels. The report counts missing optional fields by match and dismissals and fielders by entry. Counts of targets in matches with a result method and targets shorter than the nominal schedule can overlap. Neither proves a revised target by itself. Keep the original target, limit and method.

## Quality report

The [offline audit](phase3c3_acceptance.md) produces `quality.json` for a single verified snapshot. Verify its full SHA-256 against the [accepted digest](phase3c3_acceptance.md). Only the fixed global SQLite path selects matches. Never choose a report by modification time.

- `inventory` binds the analysis to source hashes and counts repeated memberships separately. `counts.global` counts each canonical match once. `pilot` and `wpl` overlap with it. Never sum these populations.
- `warning_matches` lists IDs once per reason. `occurrences` counts match and reason pairs. Each `warnings` group reports distinct affected matches and per-reason counts. Season labels use text for display. Missing competition is `(unlisted)`. Severity groups can overlap.
- `over_issues` uses zero-based positions or an unmatched source annotation. `penalty_events` and `review_events` use delivery keys. Withhold the indicated credits in `review_events`. `held_batter_runs` and `held_dismissals` remain in raw totals. `matches_with_warnings_or_scoring_holds` counts the union, excluding separate label checks. `legal` excludes wides and no-balls only. `bowler_kind` counts candidate types before rule checks. `no_fielders` counts wicket entries without a fielding list, separately from unnamed entries.
- `identities` uses provider ID sets per role. `shared` retains all IDs per colliding label. `unlisted_pairs` identifies the ID, unmatched label, affected matches and any other IDs carrying the label. `disputed` lists both roster assignments by match and ID. Hold these attributions. `similar_venue_names` groups candidate labels for review only.

## Competition inventory

The [offline report](../README.md#audit-competitions-offline) describes one accepted snapshot. IDs for competitions, edition views and old groups use the first 24 hex digits of SHA-256 over JSON arrays of the following ordered strings. Check collisions before publication. These are local grouping keys. Preserve all provider keys.

- `fixtures` maps one canonical Cricsheet ID to its SHA-256, revision, acquisition IDs, original event object (including group, stage, sub-name and match number), season type, dates, sides, venue label, provider format and number, delivery count and warning labels. Join ID and digest to SQLite versions for the Bronze path and to members for the original member name. `archives` maps observations to source IDs. Use the pinned `quality` and `pilot` reports for record-level restrictions and source evidence.
- `groups` uses exact event label or the unlisted bucket plus the original season/gender/team-type/format partition string. `two_sides` reproduces the earlier two-team test. `competitions` uses display family and gender. Historical labels are observed spellings. A tour label can apply to multiple families. `editions` adds period to the family and gender. Period is source season, calendar start year for selected ICC events, or reviewed cycle. Dates are observed bounds. Region is competition jurisdiction or participant scope, never proof of host country. Unlisted games receive separate placeholders.
- `matches` contains L1 IDs only. `references` identifies cached evidence. `acquired` counts distinct accepted records across exclusive levels. `ambiguous` holds unaccepted reference IDs. `missing_fields` counts provider missing-data flags. Keep partial records in source coverage. `observed_play` requires a delivery. A no-result can include play. Never infer cancellations, abandonment or fixture totals from it. Null means unknown, including missing-slot lists without a verified comparison. Empty lists mean no gap found within a reviewed numbering scope.
- `percentage` is 100 times acquired L1 divided by the documented scheduled or played comparison count, rounded to two decimals. Only [reviewed comparisons](phase3c5d_acceptance.md#denominator-evidence) qualify. The league slot checks exclude knockouts. Series numbering restarts by format. Provider-numbered internationals, non-official IT20, unknown status and explicit warm-ups stay distinct. No independent career eligibility is inferred.
- `sections` lists edition keys for each view. `backlog` maps incomplete or unbenchmarked keys to the next check. `unlocated_labels` lists selected searches without a matching label. `same_day_review` preserves separate IDs with the same start date, unordered labels, gender and format. Never sum sections, add old groups to editions or merge by that key.

## Historical manifest

The [private report](phase3c6_acceptance.md) is keyed by its SHA-256. The `quality`, `pilot` and `coverage` digests select the exact reports used. Treat missing evidence as a failed check. All paths are relative to the checkout.

- `matches` maps each provider ID to a canonical `cricsheet:<id>`, revision, Bronze path, digest, archive observations, venue, format, scope, status and match number. Join each observation to `originals.receipts` for source and licence, and the SQLite member named `<id>.json`. Use the same provider ID in the pinned fixture table for event fields and dates.
- `references` uses returned item IDs. Preserve requested ID, revision, observation, source path, claims, outcome and hold. A null canonical key carries no accepted identity. All references exclude statistical use. `levels` counts unique accepted identities at their strongest level here.
- `provider_group` identifies the legacy partition. `competition` and `edition_or_series` join to the [competition inventory](#competition-inventory). `competitions.editions` carries classification and denominators. An unassigned key is a storage placeholder. `competitions.backlog` uses one key per open scope, with optional unit and numbered slots. Absent slots imply no asserted positions. `separate_comparisons` keeps other number windows and prior published counts separate.
- `readiness.people` and `readiness.venues` use separate Register ID namespaces. Labels and cities are observed spellings. Person groups use roster first, then participant, then official only. Role counts are distinct matches per role and can overlap. `clear_roster` requires at least one undisputed side assignment. It cannot clear a specific held appearance. `substitute` includes named substitute fielders and supersubs. Replacement counts include either direction.
- Apply `policy` and `restrictions` together with each match's `eligibility`, missing fields, warnings and holds. Scoring and penalty keys include the revision. Over exceptions preserve source indices and annotations. Unnamed and missing credits use zero-based innings, over, event, wicket and, when present, fielder positions. Identity holds retain ID and sides or spelling. See the [metric rules](phase3c6_acceptance.md#analytical-eligibility).

## History inventory

One immutable `data/bronze/manifests/history_v2_<key>.json` per verified input set. The key shows the first 16 hexadecimal digits of the SHA-256 of sorted acquisition IDs. `registers` links the four current Register observations. `archives` maps each archive observation to its source ID, object SHA-256, expanded bytes, JSON member count and notice digests. Join the observation ID to its [acquisition manifest](#acquisition-manifest) for rights, timestamp, original URL, object path and size. The pre-correction unversioned history report is retained for diagnosis only. Use the exact path printed by `--verify`.

Within `provider`, `matches` keys are provider filename stems as text. Each `versions` key is a member SHA-256. Its `members` pairs list every observation ID and original relative filename. Preserve schema, revision, original season, ordered dates, sorted team labels, event, gender, team type, match type, schedule, balls per over, roster IDs, venue ID, unresolved IDs, warnings, counts and readable path when available. A missing path leaves the original recoverable by archive and member. Invalid IDs enter review only.

Select by provider and match ID. Identical bytes share one version. A unique highest positive revision wins regardless of retrieval order or schema version, provided it is readable. Hold the entire match if any revision has competing hashes or if multiple versions lack comparable revision evidence. Do not fall back to an older valid version when the newest is ineligible. A null `canonical` digest excludes the match. Resolve conflicts from the evidence before downstream use.

| Status | Meaning and eligibility |
| --- | --- |
| `valid` | Supported structure. Canonical version eligible for inventory counts. |
| `valid_with_warnings` | Count recorded events, retain caveats and review affected identities or scoring before analytics. |
| `unsupported` | Unreviewed format, schema or category. Preserve by archive reference and exclude. |
| `structurally_invalid` | Malformed JSON, missing essential structure or failed invariant. Preserve reason and exclude. |
| `conflicting_revision` | Ambiguous selection across versions. Retain all memberships and withhold the logical match. |
| `quarantined` | Missing revision, unsafe display name, invalid member ID or over the 2 MiB per-JSON parsing allowance. Hold by reference for review. |

The internal delivery key is `cricsheet:<match_id>:<revision>:<innings_index>:<over_index>:<event_index>`. The three zero-based positions come from array order. Use [delivery_ids](../src/data_collection/formats.py) on the selected version's nested `event_counts` (attempts per over in each innings). Do not use decimal ball labels as keys. A recorded delivery is one array entry. Derive legal balls by excluding wide and no-ball events. Wicket entries include non-bowler events. Sum delivery runs separately from pre/post innings penalties. Include tiebreaker innings in acquisition counts only. No official score reconstruction or chase adjustment is implied.

## Source and normalized fields

| Field or source path | Type and meaning | Validation or transformation |
| --- | --- | --- |
| `source`, `source_url`, `fetched_at_utc`, `run_id` | Provider, sanitized location, UTC timestamp, run reference | Required per retrieval. Keep license URL, notices, archive size, digest and member name. Strip credentials and query tokens. |
| `match_id` | Provider plus match filename stem, stored as text | Unique within provider across overlapping downloads. Preserve original filename. |
| `meta.data_version`, `meta.revision`, `meta.created` | Format string, integer revision, source creation date | Pair with member SHA-256. The creation date is distinct from the match date and retrieval time. |
| `info.dates`, `season`, `match_type`, `gender`, `event.name` | Ordered playing dates, season label, format, recorded category, optional competition | Retain all dates and season text including split years. Missing event does not imply a known league. |
| `info.teams`, `players`, `officials`, `venue` | Participants, playing lists, officials and ground | Resolve against versioned mappings. Do not infer nationality or eligibility from a team name. |
| `info.registry.people`, `info.registry.venues` | Source IDs keyed by match-local name | Keep eight-character hexadecimal strings including leading zeros when present. Preserve aliases and flag ambiguous or missing matches. |
| `info.outcome`, `info.toss`, `info.missing` | Result and method, toss decision, provider-declared omissions | Preserve draw, tie, no result and missing-data details separately. |
| `innings_index`, `over_index`, `delivery_index` | Zero-based source array positions within parent | Use positions for event keys. Preserve the source over number separately. Wides and no-balls still occupy positions. |
| `innings[].team`, `super_over`, `target`, `penalty_runs` | Batting side, tie-break flag, revised target and innings-level penalties | Keep multiple innings per side and Super Overs distinct. Preserve declared, forfeited and miscounted-over indicators. |
| `batter`, `non_striker`, `bowler` | Person references per delivery | Resolve through the match's registry. Confirm participation and account for documented replacements. |
| `runs.batter`, `runs.extras`, `runs.total`, `extras` | Nonnegative integer amounts and component breakdown | Reconcile batter and extras against total. Check listed extras components. Keep the optional `runs.non_boundary` marker. |
| `wickets[]` | Ordered dismissal or retirement records | Preserve each entry with its own index, player, kind and optional fielders. A delivery may have multiple entries. |
| `mode`, `event_id`, `revision`, `event_time`, `ingested_at` | Later streaming envelope | Include source, match, event kind, replay run if applicable, version and UTC arrival. Keep actual event time unknown when absent. |
| `price`, `currency`, `transaction_type`, `effective_date` | Conditional recruitment data | Use exact decimal or integer minor units. Require source, competition and season. Keep unsold, missing and zero distinct. |

## Grain and keys

Grain means what a single row represents. Use the following natural uniqueness rules for current accepted data, with revision history kept separately. The physical MySQL design is due before phase 6 DDL.

| Proposed relation | One row per | Key and references |
| --- | --- | --- |
| Bronze member manifest | Observed member in one retrieval | Run + archive + member, with digest and processing status |
| Match | Source match | `match_id`, links to date, format, teams, competition and venue when available |
| Innings | Innings in a match | Match + innings position, references batting team |
| Delivery | Recorded delivery event | Innings key + over position + delivery position, references batter, non-striker and bowler |
| Wicket event | Entry on a delivery | Delivery key + wicket position. Keep fielders in child rows to prevent multiplying runs |
| Player match | Player representing a team in a match | Match + team + player, include verified playing members who did not bat |
| Player season | Player for one team in a competition, season, format and category | Player + team + competition + season + format + gender, recompute affected groups on a correction |
| Team season | Team in the same comparison group | Same grouping without player, aggregate team measures from team or match records |

Use a MySQL star schema where it benefits reporting. Candidate dimensions are player, team, venue, competition, season, calendar date and match format. Give each a primary key and enforce uniqueness of its resolved business ID. A name alone cannot identify a person. Retain effective dates for changes that affect historical meaning.

Start with supported player and team facts. Enforce foreign keys, nonnegative count constraints and grain uniqueness. Index common competition–season and player–date lookups where the fact contains those columns. Validate with query plans. Keep detailed facts in Silver unless MySQL consumers need them. Add country, official and role dimensions and auction, rankings, weather, partnership, squad and live facts only with verified supporting inputs and a defined grain.

## Additional analytical grains

Use the existing match, innings and delivery keys for candidate `fact_match`, `fact_innings` and `fact_delivery`. Leave detailed data in Silver unless warehouse queries justify a copy. A fact is a measurement at one stated level of detail. Use stable dimension keys for player, team, competition, season, format, venue, date and verified country. Keep dated alias history, evidence, match method and confidence. Never merge by name alone or manufacture an external ID.

| Candidate fact | Unique grain within a release | Correction scope |
| --- | --- | --- |
| Batting | Innings × team × batter, including all returns in that innings | Recompute affected innings. Preserve separate spells for ordering. |
| Bowling | Innings × fielding team × bowler | Aggregate delivery charges once. |
| Fielding | Wicket event × fielder position | Preserve absence, substitute and role uncertainty. |
| Player season | Existing player-season key above | Rebuild old and new groups on transfer or correction. |
| Player matchup | Batter × bowler × competition × season × format × gender × phase × observation window | Recompute intersecting windows and publish denominators. |
| Auction | Source auction edition × lot × transaction sequence | Retain sale status, effective terms and prior revisions. |
| Squad | Scenario version × team × selected player | Link scenario to one ruleset, as-of inputs, solver status and budget. |

Enforce unique business keys and dimension foreign keys. Avoid nullable columns in uniqueness rules by resolving unknown members explicitly or holding invalid facts. Validate competition-season and player-date indexes with real plans. Publish corrected slices transactionally.

## Metric definitions

Proposed definitions for validation against licensed evidence. Freeze playing rules and group by comparable format, category, competition, role, window and phase. Publish sample counts and a reviewed minimum before ranking. A zero or unknown denominator yields unavailable. Separate Super Overs. Keep source array order under [The Hundred's rules](https://www.thehundred.com/info/competition-rules) and check the edition. Never force a six-ball conversion onto a set.

| Measure | Numerator, denominator and exclusions |
| --- | --- |
| Matches and innings batted | Distinct verified appearances and distinct innings where the batter appeared at either end. Check replacements, zero-ball dismissals, returns and retirements. |
| Runs, batting average and strike rate | Sum batter runs once. Average = batter runs / confirmed dismissals, excluding not-outs and retired hurt. Strike rate = 100 × runs / balls faced. Use documented scoring rules for balls faced including no-balls, exclude wides and review exceptions. Never substitute legal balls for balls faced. |
| Boundary, dot and dismissal rates | Batter boundaries are credited fours or sixes excluding `non_boundary`. Divide boundary events or zero-batter-run balls faced by balls faced × 100 for percentages. Dismissal frequency = innings dismissed / innings batted. |
| Bowling charges and average | Credit batter runs, wides and no-ball extras to bowler under applicable rules. Exclude byes, leg-byes and separate penalties. Average = charges / bowler wickets. Strike rate = legal balls / bowler wickets. |
| Economy, dots, boundaries and maidens | Economy = charges × rule-defined balls per unit / legal balls, labelled per over or set. Bowling dot percentage = 100 × zero-total legal balls / legal balls. Boundary concession percentage = 100 × batter boundaries / recorded attempts. Count a maiden only for a complete qualifying single-bowler unit with zero bowler charges. |
| Matchups and phases | Restrict the above inputs by striker, bowler, documented styles, target state or phase. Use source powerplays where supplied. Define middle, death and pressure cutoffs per format and edition before analysis. Never use the eventual result to label pressure. |
| Partnerships, position and rotation | Partnership runs sum delivery totals during a continuous pair spell. Keep batter contributions separate from extras. Position is order of first entry where known. Rotation rate = verified strike changes through running / eligible observable attempts, excluding end changes, replacements and dismissals. |
| Form, consistency and context | Form = mean of a named metric over the preceding N qualifying innings. Consistency = sample standard deviation over the same window with at least two observations. Report N, role, age cutoff, opposition, venue and home classification evidence. Use dated team combinations and compare only like opportunities. |
| In-play rates | Current rate = runs × balls per unit / legal deliveries. Required rate = remaining runs × balls per unit / remaining legal deliveries under the then-known target and limit. Withhold when the chase is over or state is uncertain. |

## Release quality checks

At each grain report source totals, required-field completeness, field validity, uniqueness, format-rule consistency, reference matches, schema versions, identity match method and unresolved count, freshness, provenance coverage and independent accuracy sample. See [measurement definitions](business_requirements.md#how-success-will-be-measured). Every accepted fact must trace to its original member and parser version.

Check duplicate matches and deliveries, required types, player and team membership, match and innings relationships, sequence gaps, score equations, wicket counts, competition mappings and schema changes. Separate invalid records from optional gaps. Preserve rain revisions, miscounts, retirements, substitutions, forfeits, multiple wickets and unusual but legal events. Quarantine unresolvable critical errors with a rule, safe pointer and reason. Reconcile Bronze observations to distinct dispositions, accepted Silver totals to Gold at matched grain and Gold to MySQL. Hold publication on unexplained differences.

## Player snapshot

[Phase 3D](phase3d_acceptance.md) pins the historical input, API responses and private review decisions. Keep these baseline outputs unchanged. Use the [Phase 3D.2 review](photo_review.md) for current portrait assignments. Keep the earlier pilot, removal and candidate records for evidence.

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

Citizenship is the source's P27 label. Gender is P21. Position claims can relate to another sport. Neither cricket roles nor team representation can be inferred from these claims. Keep all source values and revisions for later review. The position, birth year, identity resolution and photo data are independent of match eligibility. Hold unconfirmed facts. Replace a snapshot only after review of changed sources, terms and decisions.

## Stadium pilot

Under ignored `data/bronze/manifests/stadiums/`, `venues.json` separates 550 match venues from 48 Register-only IDs. Preserve the 299 alias rows and [historical identity holds](phase3c6_acceptance.md). Do not merge sites by city or display name. `selection.json` pins the 12 review choices and cached response references. `samples.json` contains one pending view per venue in this pilot. Keep venue ID, Cricinfo ground ID, article and Wikidata revisions, coordinates, Commons file ID, page and file revisions, licence, credit, content hash and local path together. Multiple views can share a venue key. Preserve reported and decoded height when a resized file differs by one pixel. The original pending status records the pilot as captured. The [release](phase3e_acceptance.md) records approval separately.

- `review.json` pins request envelopes and decisions by Commons page ID. `stadiums.json` joins one row per Register ID to zero or more reviewed views. Only linked profiles have article and item revisions and coordinates. Capacity, opening and country arrays retain source claims. Empty arrays mean unknown. Do not infer former capacities or historical locations.
- The release keeps one outcome per Commons title. Image records use Commons page ID, source revision and SHA-256. `approved` marks pilot photos and `reviewed` marks later visual checks. Prefer the approved pilot as primary, otherwise use the first reviewed page ID in ascending order. Never rank venues using coverage.
- Under `data/reports/stadiums/`, `coverage.json` counts venues, views, outcomes, licences and display file bytes. `groups.json` breaks coverage down by provisional competition ID, source folder category, format, gender and decade. Group denominators overlap. The WPL pilot predates the gender subfolder. `backlog.json` gives one neutral placeholder and identity status per uncovered Register ID. Compare it to the title outcomes before any authorised refresh.

## Photograph metadata

`local_path` points to the unchanged Bronze photo. For players, `thumbnail_path` points to `data/previews/players/<original_stem>.jpg`. Check `thumbnail_sha256` against that 120 × 160 JPEG. Stadium previews are generated in memory. Reserve `data/previews/stadiums/` for future files.

The [current player review](photo_review.md) stores one approved portrait per Register ID in `data/bronze/manifests/players/portraits_current.json`. Its `missing` list identifies players who need placeholders. The private `jerseys.json` review in the same folder records one decision per candidate page.

SHA-256 checks the exact bytes. The 64-bit `dhash` compares brightness across the full image. Hold pairs that differ in five or fewer bits for review. A similar image cannot prove identity. Check player IDs, original and resized URLs, page IDs and checksums separately.

Proposed MySQL design for Phase 6. Store only metadata and relative paths in MySQL. Keep all image bytes on disk. Separate the file from its source and subject so identical bytes can retain different provenance without duplicating storage.

| Table and grain | Keys and fields |
| --- | --- |
| `image_asset` · one validated file | Primary key `image_id`, unique `sha256` (64 hex characters), `local_path`, `thumbnail_path`, detected `mime_type`, positive `width_px`, `height_px` and `size_bytes`. These describe the stored rendition. |
| `image_source` · one source file revision | Primary key `source_image_id`, unique source name + source file ID + revision. Record `source_page_url`, `original_image_url`, `creator`, `copyright_holder`, `license_name`, `license_url`, `attribution_text`, permission evidence, review time, `retrieved_at_utc`, `availability_status` and nullable foreign key `image_id`. |
| `player_image` · one player and source revision | Composite primary key and foreign keys `player_id` → player dimension and `source_image_id` → image source. Store category, match confidence, evidence, review status and `is_primary`. |
| `venue_image` · one venue and source revision | Composite primary key and foreign keys `venue_id` → venue dimension and `source_image_id` → image source. Same link fields, with categories including exterior, interior, playing ground and aerial. |

Use evidence-based confidence labels (verified, uncertain, rejected). Leave unknown fields null. Only current, verified links to available, permitted files with complete required credits may be shown. Allow many links but at most one primary per entity. Enforce this with a unique nullable generated key equal to the entity ID for primary rows and null otherwise. Change primary links transactionally. Index source lookups and status for rechecks. Never join all photos directly to scoring facts.

Keep an ignored image download manifest under `data/bronze/manifests/` with one outcome per run, subject and candidate. Include UTC time, source revision, requested rendition, attempt count, result, failure reason and checksum or reused image ID when available. Distinguish missing, pending review, restricted, failed, duplicate and available outcomes. Record a missing search without inventing a source or image. Update links idempotently and retire superseded revisions.

## Aggregate export manifest

Optional for separately approved aggregate exports. Local Superset reporting reads MySQL directly. One manifest describes one committed release with a unique entry per `run_id` and relative filename. Record the schema version, grain, column types, UTC as-of time, source versions, coverage, display notices, row count, control totals with rounding rules, byte count and SHA-256 of each file. Keep IDs as text. Issue a new complete snapshot for a correction and retain the previous verified release until reconciliation succeeds. A refresh replaces the previous snapshot to avoid double counting.

## Scoring and rejection policy

- Reconcile each delivery using `batter + extras = total` and the extras breakdown using wides, no-balls, byes, leg-byes and penalties. Sum delivery totals once, then add only pre- and post-innings penalties. A chase target or victory margin is not an innings total.
- Count a legal ball only when allowed under the applicable playing conditions. Wides and no-balls do not count. Byes and leg-byes alone do not invalidate a ball. Use `info.balls_per_over`, respect documented miscounts and exceptional events, and store overs as legal-ball counts rather than decimal fractions.
- Count dismissals separately from bowler credits. Exclude retired hurt from wickets lost and run-outs from bowler wickets. Check dismissal type against the delivery and rules in force. Use [MCC Laws 17, 21, 22 and 25](https://www.lords.org/getmedia/a4ef9f77-2a25-4f5b-a286-4601f08e6334/Laws-of-Cricket-2017-Code-4th-Edition-%282026%29_5.pdf) with the relevant historical competition rules.
- Keep supplied DLS methods, revised targets and rain reductions. Avoid inferring the winner from raw totals. Exclude Super Overs from ordinary season totals by default and publish the policy. A Test can have more than one innings per team.
- Reconcile input, accepted, duplicate, superseded and quarantined counts at the same grain. Treat noncritical optional gaps as explicit unknowns. Quarantine malformed keys, conflicting revisions, invalid sequences or irreconcilable figures. If no independent score is available, record that check as unverified. See [recovery](architecture.md).

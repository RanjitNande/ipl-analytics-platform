# Data dictionary and quality rules

Use this guide to interpret match records and planned calculations. For fields saved by the current tools, see [files and reports](manifests.md).

| Term | Meaning |
| --- | --- |
| Grain | What one row represents, such as one delivery or one dismissal |
| Key | The fields that identify a row |
| Revision | A provider’s update to the same match |
| Schema | The structure and types a file uses |
| Provenance | The source and history of a value |
| Hold | A restriction on a specific record until someone resolves a question |
| Quarantine | Isolated evidence of an invalid record, with its source and reason |

Check names and optional fields against [Cricsheet JSON](https://cricsheet.org/format/json/) and the [Register](https://cricsheet.org/register/). The reviewed schema is 1.3.0. Hold unknown versions for review.

The [match validator](../src/data_collection/formats.py) checks the recorded toss and result against the participating teams. Keep wins by runs, wickets or an innings and runs separate. A tie can have a bowl-out or eliminator. Keep method-based results without a margin and technical review failures as recorded. Never infer a score, convert a missing review into a decision or discard a scoring hold.

## Historical evidence

Use these levels in [cross-source checks](acquisition.md#cross-source-reconciliation). Keep the Cricsheet index separate. Store the deepest **observed** level by source version and component.

One surviving innings fragment cannot certify complete match coverage.

| Level | Evidence preserved when supplied | Limits |
| --- | --- | --- |
| L1 ball-by-ball | Source order, innings, overs or sets, attempts, players, runs, extras, wickets, fielders, reviews, replacements, powerplays, targets and every additional key | Record partial sequences. No event reconstruction from totals |
| L2 scorecard | Innings totals, penalties, batting lines, bowling figures, dismissals, fall of wickets, partnerships, extras and match context | Keep cumulative figures separate from events |
| L3 summary | Teams, dates, venue, scores, tournament, result and method | No inferred player appearances |
| L4 reference | Identifier, dated evidence, sides, citation and match existence after corroboration | A schedule alone remains a proposed fixture. Exclude unconfirmed play from match totals |

Keep raw nulls and explicit zero distinct. Record absent, unknown, withheld, not applicable, partial and disputed separately. Keep source dates with precision and local calendar, raw gender and team class, format, status authority, effective dates and rules edition.

Retain provider player, team, competition and ground IDs, raw names and dated aliases.

One observation identifies a retrieval, licence evidence, revision, immutable hash and member through the [existing manifest](manifests.md#acquisition-manifest).

One link connects a provider match ID and version to an internal match ID with decision, evidence, reviewer, timestamp and rule version. Missing IDs need stable source locators and review.

Each selected field retains its original record pointer, value, granularity and restrictions. Decisions are append-only and reversible.

Report unique accepted matches once by deepest confirmed level. Report source memberships, fragments, revisions, scheduled, abandoned without play, cancelled, contested and unresolved records separately.

Group by start year, season, competition edition, gender, format, official status and host geography independently of team appearances. Keep unknown buckets. A denominator must match the same cutoff, scope and treatment of no-play fixtures.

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

## Scoring and rejection policy

- Reconcile each delivery using `batter + extras = total` and the extras breakdown using wides, no-balls, byes, leg-byes and penalties. Sum delivery totals once, then add only pre- and post-innings penalties. A chase target or victory margin is not an innings total.
- Count a legal ball only when allowed under the applicable playing conditions. Wides and no-balls do not count. Byes and leg-byes alone do not invalidate a ball. Use `info.balls_per_over`, respect documented miscounts and exceptional events, and store overs as legal-ball counts rather than decimal fractions.
- Count dismissals separately from bowler credits. Exclude retired hurt from wickets lost and run-outs from bowler wickets. Check dismissal type against the delivery and rules in force. Use [MCC Laws 17, 21, 22 and 25](https://www.lords.org/getmedia/a4ef9f77-2a25-4f5b-a286-4601f08e6334/Laws-of-Cricket-2017-Code-4th-Edition-%282026%29_5.pdf) with the relevant historical competition rules.
- Keep supplied DLS methods, revised targets and rain reductions. Avoid inferring the winner from raw totals. Exclude Super Overs from ordinary season totals by default and publish the policy. A Test can have more than one innings per team.
- Reconcile input, accepted, duplicate, superseded and quarantined counts at the same grain. Treat gaps in optional fields as explicit unknowns. Quarantine malformed keys, conflicting revisions, invalid sequences or irreconcilable figures. If no independent score is available, record that check as unverified. See [recovery](architecture.md).

## Bronze inputs

The [processing manifest](manifests.md#bronze-processing) selects one verified version per Cricsheet match ID. Join its archive IDs to the historical receipts to recover every source. Preserve all Register keys as text. A profile row may still lack a verified identity link or photograph.

## Planned warehouse and metrics

The following tables and calculations describe future releases. Apply the [historical restrictions](archive/phase3c6_acceptance.md#analytical-eligibility) first.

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

Use a MySQL star schema where it benefits reporting. Candidate dimensions are player, team, venue, competition, season, calendar date and match format.

Give each a primary key and enforce uniqueness of its resolved business ID. A name alone cannot identify a person. Retain effective dates for changes that affect historical meaning.

Start with supported player and team facts. Enforce foreign keys, nonnegative count constraints and grain uniqueness. Index common competition–season and player–date lookups where the fact contains those columns. Validate with query plans.

Keep detailed facts in Silver unless MySQL consumers need them. Add country, official and role dimensions and auction, rankings, weather, partnership, squad and live facts only with verified supporting inputs and a defined grain.

## Additional analytical grains

Use the existing match, innings and delivery keys for candidate `fact_match`, `fact_innings` and `fact_delivery`. Leave detailed data in Silver unless warehouse queries justify a copy. A fact is a measurement at one stated level of detail.

Use stable dimension keys for player, team, competition, season, format, venue, date and verified country. Keep dated alias history, evidence, match method and confidence. Never merge by name alone or manufacture an external ID.

| Candidate fact | Unique grain within a release | Correction scope |
| --- | --- | --- |
| Batting | Innings × team × batter, including all returns in that innings | Recompute affected innings. Preserve separate spells for ordering. |
| Bowling | Innings × fielding team × bowler | Aggregate delivery charges once. |
| Fielding | Wicket event × fielder position | Preserve absence, substitute and role uncertainty. |
| Player season | Existing player-season key above | Rebuild old and new groups on transfer or correction. |
| Player matchup | Batter × bowler × competition × season × format × gender × phase × observation window | Recompute intersecting windows and publish denominators. |
| Auction | Source auction edition × lot × transaction sequence | Retain sale status, effective terms and prior revisions. |
| Squad | Scenario version × team × selected player | Link scenario to one ruleset, as-of inputs, solver status and budget. |

Enforce unique business keys and dimension foreign keys. Avoid nullable columns in uniqueness rules by resolving unknown members explicitly or holding invalid facts. Validate competition-season and player-date indexes with real plans.

Publish corrected slices transactionally.

## Metric definitions

Proposed definitions for validation against licensed evidence. Freeze playing rules and group by comparable format, category, competition, role, window and phase.

Publish sample counts and a reviewed minimum before ranking. A zero or unknown denominator yields unavailable. Separate Super Overs.

Keep source array order under [The Hundred's rules](https://www.thehundred.com/info/competition-rules) and check the edition. Never force a six-ball conversion onto a set.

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

At each grain report source totals, required-field completeness, field validity, uniqueness, format-rule consistency, reference matches, schema versions, identity match method and unresolved count, freshness, provenance coverage and independent accuracy sample.

See [measurement definitions](business_requirements.md#how-success-will-be-measured). Every accepted fact must trace to its original member and parser version.

Check duplicate matches and deliveries, required types, player and team membership, match and innings relationships, sequence gaps, score equations, wicket counts, competition mappings and schema changes. Separate invalid records from optional gaps.

Preserve rain revisions, miscounts, retirements, substitutions, forfeits, multiple wickets and unusual but legal events. Quarantine unresolvable critical errors with a rule, safe pointer and reason.

Reconcile Bronze observations to distinct dispositions, accepted Silver totals to Gold at matched grain and Gold to MySQL. Hold publication on unexplained differences.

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

Use evidence-based confidence labels (verified, uncertain, rejected). Leave unknown fields null. Only current, verified links to available, permitted files with complete required credits may be shown. Allow many links but at most one primary per entity.

Enforce this with a unique nullable generated key equal to the entity ID for primary rows and null otherwise. Change primary links transactionally. Index source lookups and status for rechecks. Never join all photos directly to scoring facts.

Keep an ignored image download manifest under `data/bronze/manifests/` with one outcome per run, subject and candidate. Include UTC time, source revision, requested rendition, attempt count, result, failure reason and checksum or reused image ID when available.

Distinguish missing, pending review, restricted, failed, duplicate and available outcomes. Record a missing search without inventing a source or image. Update links idempotently and retire superseded revisions.

## Aggregate export manifest

Optional for separately approved aggregate exports. Local Superset reporting reads MySQL directly. One manifest describes one committed release with a unique entry per `run_id` and relative filename.

Record the schema version, grain, column types, UTC as-of time, source versions, coverage, display notices, row count, control totals with rounding rules, byte count and SHA-256 of each file. Keep IDs as text.

Issue a new complete snapshot for a correction and retain the previous verified release until reconciliation succeeds. A refresh replaces the previous snapshot to avoid double counting.

# Data dictionary and quality rules

[Evidence levels](#historical-evidence) · [Analytical restrictions](#analytical-eligibility) · [Metrics](#metric-definitions) · [Available fields](#fields-available-for-analysis) · [Manifests](#files-and-reports) · [Bronze releases](#bronze-processing)

Use this guide to interpret match records and planned calculations. For fields saved by the current tools, see [files and reports](#files-and-reports).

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

The [match validator](../src/bronze/schema.py) checks the recorded toss and result against the participating teams. Keep wins by runs, wickets or an innings and runs separate. A tie can have a bowl-out or eliminator. Keep method-based results without a margin and technical review failures as recorded. Never infer a score, convert a missing review into a decision or discard a scoring hold.

## Historical evidence

Use these levels in [cross-source checks](architecture.md#cross-source-reconciliation). Keep the Cricsheet index separate. Store the deepest **observed** level by source version and component.

One surviving innings fragment cannot certify complete match coverage.

| Level | Evidence preserved when supplied | Limits |
| --- | --- | --- |
| L1 ball-by-ball | Source order, innings, overs or sets, attempts, players, runs, extras, wickets, fielders, reviews, replacements, powerplays, targets and every additional key | Record partial sequences. No event reconstruction from totals |
| L2 scorecard | Innings totals, penalties, batting lines, bowling figures, dismissals, fall of wickets, partnerships, extras and match context | Keep cumulative figures separate from events |
| L3 summary | Teams, dates, venue, scores, tournament, result and method | No inferred player appearances |
| L4 reference | Identifier, dated evidence, sides, citation and match existence after corroboration | A schedule alone remains a proposed fixture. Exclude unconfirmed play from match totals |

Keep raw nulls and explicit zero distinct. Record absent, unknown, withheld, not applicable, partial and disputed separately. Keep source dates with precision and local calendar, raw gender and team class, format, status authority, effective dates and rules edition.

Retain provider player, team, competition and ground IDs, raw names and dated aliases.

One observation identifies a retrieval, licence evidence, revision, immutable hash and member through the [existing manifest](#acquisition-manifest).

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

## Scoring

All run equations balance. [JSON definitions](https://cricsheet.org/format/json/) distinguish wides (254,634 runs), no-balls (78,655), byes (80,864), leg-byes (158,970) and delivery penalties (1,004). Separate innings adjustments total 164.

Never equate delivery runs with official totals. The 198 delivery penalties include 190 fives, seven sixes and one twelve. The last two values occur in T20 Blast records. Keep their source amounts without guessing causes.

- **1127633** has a first-innings annotation for over 102 despite only 67 overs. The second innings separately records five balls at 102 and agrees with play. Preserve both. Exclude the unmatched annotation from over analysis.
- **1298152** ends its first innings with labels 8.1–8.7, no wide, no no-ball and no miscount annotation. At 8.3 one batter run accompanies five penalties. [ICC clause 17](https://www.icc-cricket.com/news/mens-t20i-match-clause-17-the-over) allows other exclusions such as illegal fielding. The reason is absent. Retain seven events and withhold the official denominator and dependent rates. Neither anomaly arose from indexing.
- **Additional correction.** Balanced runs alone missed three incompatible wide records under [clause 22](https://www.icc-cricket.com/news/mens-t20i-match-clause-22-wide-ball). Hold the split of one batter run plus one wide in 423788 (Super Over), the bowled credit in 1157195 and the caught and fielding credits in 1167285. Repeated ball labels are distinct attempts. Only 1157195 already had a warning. The union covers **4,957 matches** with an indexed warning or scoring hold. Preserve the structural inventory, all original values and their keys. No independent scorecard was acquired.

Of 365,151 entries, 340,858 are candidate bowler kinds before holds. The other 24,293 include 23,594 run-outs, 473 retired hurt, 46 retired not out and 134 retired out. Check the applicable dismissal rules. Of 245,965 fielding entries, 245,466 are named.

All 499 unnamed entries are substitutes (480 catches, 14 run-outs and five stumpings). There are 3,985 substitute entries in total. Another 4,018 run-outs have no fielder listed. Bowled and lbw typically need none.

Count confirmed named contributions, distinguish caught and bowled and avoid assigning unknown assists or inferring direct hits.

The 1,052 method labels comprise 1,039 D/L (including 64820), seven VJD, five awarded and one fewer-wickets decision. Of all targets, 1,000 occur in adjusted matches and 1,590 are shorter than scheduled. These overlap.

Neither establishes the original target, revision time or reason for interruption.

## Identities

All 14,137 roster IDs, 14,197 participants, 1,579 officials and 550 venue IDs resolve in the [Register](https://cricsheet.org/register/). Roles overlap.

Stable IDs preserve 211 shared person labels (174 within rosters) and 52 IDs with multiple observed labels. Across undisputed assignments 3,564 people have multiple team labels. Preserve historical sides. Never infer a transfer or a merge from names.

- **1130677** lists 119678fd for Vidarbha and Railways. The ID bats on both sides and bowls in the second innings. **1229824** lists efcb778e for Isle of Man and Guernsey, batting and bowling in the same chase. Withhold both match and ID pairs. Both IDs still have undisputed appearances.
- Twelve person ID and label pairs in 391 matches lack that spelling among the ID's primary, unique and alternate names. Three labels match other Register IDs. Keep provider links and hold uncertain attribution for review. No automatic reassignment.
- All 582 observed venue labels map to one ID each. Twenty-six venues have multiple labels, including three Wellington stadium names on 23d8819f. Eleven simplified Register name groups span IDs, including Lord's in London and Bermuda. Thirty-five IDs have multiple city labels. Keep separate IDs even within a city. The full historical Delhi label in 116 matches is absent from the Register variants for eef26f35. Retain the ID and review the label.
- The saved Register page reports 8,846 person and 302 venue variations. CSVs have 7,578 and 299 distinct alias pairs. Even adding 366 and one differing master display names leaves 7,944 and 300. The provider gives no matching formula. The gaps remain unexplained.

## Classification

The [provider listing](https://cricsheet.org/downloads/) and match metadata agree on 934 Tests, 2,263 MDM, 3,289 ODIs, 2,097 ODM, 6,274 international T20, 8,415 other club T20 and 389 Hundred matches. The Hundred uses five-ball sets.

All others specify six balls.

International T20 splits into 5,954 numbered T20 records in the standard provider category and 320 unnumbered IT20 in its non-official category. All ODI records are numbered. Keep 506 unnumbered international ODM separate from ODIs and 1,591 club ODM.

MDM includes 17 internationals. A number alone cannot prove official status. Independent ratification remains unknown.

The disjoint totals are 11,020 international, 7,507 domestic and 5,134 league. Club T20 outside the Hundred splits into 3,670 domestic and 4,745 reviewed league paths. Preserve event names and unknown franchise status.

The 388 withheld matches remain outside coverage. T10, unreviewed formats and combined archive acquisition remain blocked.

## Analytical use

Use the [metric definitions](#metric-definitions) with the holds above. Batting average needs confirmed dismissals and strike rate needs balls faced.

Bowling average, economy and strike rate require chargeable runs, credited wickets and verified units. Exclude 1,336 flagged non-boundary batter fours or sixes and 25,256 extras-only totals of four or six from batter boundaries.

Distinguish batter dots from team dots.

Reconstruct partnerships by continuous pair spells, matchups by verified IDs and venue performance by stable venue ID. Segment by rules, competition, substitutions, team and era. Separate Super Overs, incomplete games and adjusted results.

Use prior qualifying innings only for recent form. Prediction inputs must exist at the cutoff. Withhold missing phases, timing, target history, tracking and uncertain attributions. No Silver, Gold or model work was performed.

## Identity readiness

All 15,690 person IDs resolve to the Register. Of 14,197 participants, 14,137 have an undisputed roster appearance somewhere and 60 appear outside rosters, all with a substitute role. Of 1,579 officials, 86 overlap participants and 1,493 are official only.

Across roles, 1,869 people have a named substitute or supersub appearance and 2,416 appear in replacement records. Never infer playing eligibility from a role count.

Use stable IDs for later review. Hold the disputed assignments in 1130677 and 1229824 and the 12 unlisted person ID–label pairs across 391 matches. Preserve 211 shared labels. All 550 venue IDs resolve.

Keep 11 similar-name groups separate and review the Delhi label for eef26f35 in 116 matches. The [alias discrepancies](#identities) remain unexplained.

The saved page lists 8,846 person and 302 venue variations against 7,578 and 299 CSV pairs.

## Analytical eligibility

Keep original values immutable. Derived facts must retain source coordinates, rule version and hold reasons. Use null for unsupported measures. Apply the full [quality restrictions](#scoring) even where the summary below is shorter.

The 4,955 matches with warnings and three scoring holds overlap in one match, giving 4,957 affected matches by this measure. Identity and missing-credit reviews can extend beyond it.

| Use | Conditions for downstream processing |
| --- | --- |
| Match statistics | Count recorded L1 facts once. Isolate Super Overs, adjusted outcomes, incomplete fields and interruptions. Preserve valid team totals where individual splits are held. |
| Batting | Require confirmed participants. Withhold the 423788 wide and batter split and affected rates. Review dismissals and balls faced separately under the applicable historical format rules. |
| Bowling | Hold the 1157195 bowled and 1167285 caught credits. Exclude the unmatched 1127633 annotation. Hold the 1298152 legal denominator and dependent rates. Wide and no-ball filtering gives only a proxy. Check penalties, miscounts and set lengths against contemporary competition rules. |
| Fielding | Hold 1167285's disputed catch. Never allocate 499 unnamed substitutes or infer fielders for 4,018 run-outs. Retain confirmed named contributions without assuming direct hits. |
| Official careers | Review sanction and dated eligibility for 10,177 provider-numbered matches. Exclude 320 non-official IT20 and 13,164 unknown classifications from automatic career totals. Separate warm-ups. |
| Competitions and series | Use only the reviewed scope and denominator for comparisons. Label provisional counts, keep unassigned matches visible and disclose gaps. |
| Machine learning | Require verified targets, known pre-cutoff features, chronological splits and one identity per example at its declared grain. Exclude affected features or examples and disclose coverage bias. |
| Squad optimisation | Require confirmed player and team role, dated availability, rules, costs and constraints. Hold uncertain assignments and unsupported inputs. |

## Bronze inputs

The [processing manifest](#bronze-processing) selects one verified version per Cricsheet match ID. Join its archive IDs to the historical receipts to recover every source. Preserve all Register keys as text. A profile row may still lack a verified identity link or photograph.

## Planned warehouse and metrics

The following tables and calculations describe future releases. Apply the [historical restrictions](#analytical-eligibility) first.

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

See [measurement definitions](architecture.md#how-success-will-be-measured). Every accepted fact must trace to its original member and parser version.

Check duplicate matches and deliveries, required types, player and team membership, match and innings relationships, sequence gaps, score equations, wicket counts, competition mappings and schema changes. Separate invalid records from optional gaps.

Preserve rain revisions, miscounts, retirements, substitutions, forfeits, multiple wickets and unusual but legal events. Quarantine unresolvable critical errors with a rule, safe pointer and reason.

Reconcile Bronze observations to distinct dispositions, accepted Silver totals to Gold at matched grain and Gold to MySQL. Hold publication on unexplained differences.

## Photograph metadata

`local_path` points to the unchanged Bronze photo. For players, `thumbnail_path` points to `data/previews/players/<original_stem>.jpg`. Check `thumbnail_sha256` against that 120 × 160 JPEG. Stadium previews are generated in memory. Reserve `data/previews/stadiums/` for future files.

The [current player review](sources.md#player-photo-coverage) stores one approved portrait per Register ID in `data/bronze/manifests/players/portraits_current.json`. Its `missing` list identifies players who need placeholders. The private `jerseys.json` review in the same folder records one decision per candidate page.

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

## Fields available for analysis

Use the first table for measured counts. The [field codes](#field-codes) below describe which values a source can provide. A field can be allowed by the format and missing in a particular match.

See the [earlier pilots](progress.md#evidence-field_counts), [record definitions](data.md) and [scoring restrictions](#scoring).

### Phase 3C.2 observations

The [global snapshot](progress.md#evidence-phase3c2_acceptance) retains the full original JSON. All 23,661 matches have source schema 1.3.0. The 389 Hundred records use five-ball sets and the remaining 23,272 specify six balls. Counts include 234 Super Over innings.

| Grain | Recorded or calculated totals |
| --- | --- |
| Innings | 52,328 including 1,758 declarations and 14 forfeitures. Pre/post innings penalties total 164 runs. |
| Overs and sets | 1,953,501 entries. The source records 641 miscounts. |
| Delivery events | 11,904,372 attempts. Excluding wides and no-balls yields a [legal-ball estimate](#scoring) of 11,635,520. Other exclusions can apply. |
| Delivery runs | 9,061,427 off the bat plus 574,127 extras equals 9,635,554. Innings penalties are separate. |
| Wickets | 365,151 entries across 14 recorded kinds, including retirements. Do not credit all entries to bowlers. |
| Fielding | 245,965 fielder entries, including 3,985 substitute appearances. Of these, 499 lack names. No identity was assigned to those 499 entries. Another 4,018 run-outs have no fielder entry. Preserve unknown credit. |
| Reviews and changes | 17,664 reviews, 54,186 powerplay intervals and 3,053 replacement entries. |
| Targets | 18,933 recorded targets. Of these, 1,000 occur in matches with a result method (993 D/L, four VJD, two awarded and one decided on fewer wickets lost). 1,590 targets have a limit below the scheduled length. These groups can overlap. |

Do not infer a revision from a short chase alone. The data does not consistently identify an original and a revised target together. Keep recorded targets and method labels.

Missing optional fields include city in 1,649 matches, event in 89, officials in 1,069 and player of the match in 6,447. Source-declared omissions and field absence are different measures.

The [local report](testing.md#calendar-year-history) includes counts by season, team label, event, dismissal kind and missing field.

### Field codes

**20 December 2026 · Documentation evidence only.** The [JSON 1.3.0 specification](https://cricsheet.org/format/json/), [Register](https://cricsheet.org/register/) and [source review](sources.md) inform this plan.

At that date no population rates or match statistics had been measured. Keep every authorised original field, even one omitted below. Version the mapping by provider and schema.

| Code | Meaning |
| --- | --- |
| D | Directly recorded under the specified contract. Confirm actual presence and type. |
| C | Calculable from recorded evidence and a documented rule. Retain inputs and formula. |
| E | Authorised enrichment route exists subject to its terms, identity and date checks. Coverage varies. |
| P | Partial, optional, ambiguous or dependent on additional evidence. Retain omissions explicitly. |
| U | Unavailable in the reviewed sources. No reliable derivation identified. |
| R | Restricted, commercial or lacking proven reuse rights. Exclude until authorised. |

### Match and delivery detail

| Grain and fields | Code | Evidence or limit |
| --- | --- | --- |
| Format, season text, gender category, playing dates, named teams, balls per over | D | Match `info`. Retain original case, date list, split seasons and provider match type. |
| Competition name, edition, participating sides, stage, group, match number, qualification context | P | Optional event fields. Observed teams do not establish a complete participant list or qualification rules. |
| Competition ID, country or region and competition class | P | No universal key. Resolve dated identities using verified metadata. Flag unresolved editions. |
| Source match ID, schema version, revision and creation date | D | Filename stem plus `meta`. Use provider namespace in the internal key. |
| Venue, city, country, player of match, officials, scheduled overs, status, method and margin | P | Preserve venue, officials, award lists, `missing`, toss and outcome details when present. Venue country needs a verified mapping. Margin only applies to certain results. |
| Toss winner and decision, result object | D | Preserve objects as supplied, including exceptional outcomes. No assumption of a winning team. |
| Match, innings, over or set and delivery keys and sequence | C | Namespace match ID and use integer array positions within revision. Preserve source over values separately. |
| Batting team, over number and delivery array | D | Preserve the original order. A forfeited innings can lack overs. |
| Bowling team, innings sequence, totals, wickets, attempts, legal balls, completed overs or sets and innings outcome | C | Apply the relevant rules and reconcile penalties, exceptional endings and targets. Withhold ambiguous results. |
| Targets, revisions, rain adjustments, penalties, declarations, forfeitures, Super Overs, powerplays, miscounts | P | Optional innings and result fields. A final target cannot reconstruct the time of a change. |
| Batter, bowler, non-striker, batter runs, extras total and delivery total | D | Each recorded delivery. Resolve names within the match registry. |
| Wides, no-balls, byes, leg-byes, penalties and non-boundary marker | P | Preserve component amounts and flags. Apply absent-component semantics only for a validated schema. |
| Legal sequence, boundaries, dots, extras, runs conceded, wickets, maiden and phase by over or set | C | Count actual attempts separately. A change of bowler can occur within an over. Use player-level charges and rule-specific units. |
| Wickets, dismissed player, kind, fielders, substitutions, assisted dismissals | P | Store every indexed wicket and fielder. Keep unknown roles, attribution and substitute status explicit. |
| DRS review, team, batter, outcome, umpire and umpire's call | P | Optional delivery review. No review entry need not prove that no review took place. |
| Role changes, match replacements, concussion substitutes, other unusual events | P | Preserve original reasons, source-specific metadata and before-delivery timing. Preserve unknown event types for review. |
| Partnerships, strike changes, batting order and phase splits | C | Reconstruct ordered participation only where both ends and change points are supported. Mark incomplete spells. |

#### Player, team and ground context

| Fields | Code | Evidence or limit |
| --- | --- | --- |
| Player portraits and venue photographs | E | [File-specific enrichment](sources.md#photograph-sources) after identity and rights verification. Multiple venue views may qualify. No verified coverage rate yet. |
| Photograph references and gaps | P | An image reference may be absent, outdated or depict a different subject. Mark restricted files R and withhold unresolved matches. Track [coverage by entity](architecture.md#photograph-coverage). |
| Person and venue identifiers, preferred display names and cross-source mappings | D | Cricsheet Register entries. Alternative names and outside IDs are partial and can collide. |
| Full name, aliases, birth date, nationality, role, batting or bowling style | P | Register names are not complete biographies. Verify additional claims against permitted dated sources. Never infer nationality from team. |
| Known birth or location statements, coordinates, alternate names | E | [Wikidata structured claims](https://www.wikidata.org/wiki/Wikidata:Licensing) and permitted [OpenStreetMap](https://www.openstreetmap.org/copyright) lookups. Audit identity and references before joining. |
| Age on a date, observed team associations, career progression, player, team and ground summaries | C | Completed years at the match date using a verified full birth date. Career figures cover the observed window only. |
| International, domestic and franchise histories, team IDs, old names, franchise succession, squads and season participation | P | Match participants establish appearances, not full contracts or roster histories. Use stable internal IDs and dated alias mappings, never name-only merges. |
| Ground ID, city, country, historical names and aliases | P | Use register IDs where supported. Disambiguate city, region, renames and shared names. Assign an internal ID if necessary. |
| Historical weather | E | [Open-Meteo archive](https://open-meteo.com/en/docs/historical-weather-api) under its [free-use terms](https://open-meteo.com/en/terms). Gridded estimates require coordinates, time zone and model version. |
| Pitch condition and exact on-field weather | U | No verified measurement in the reviewed schema. A rain rule does not describe a pitch. |
| Rankings, auction history, actual prices, salaries, contract values and eligibility | R | No reusable complete history established. Require a licensed, dated source with currency, units and transaction status. |
| Availability and publicly reported injuries | P | Only permitted, dated availability evidence necessary for selection. A substitution is insufficient to infer a diagnosis or future fitness. |

#### Analytical fields

- **C · Batting.** Runs, balls faced, fours, sixes, strike rate, dots, boundaries, dismissal frequency, batting position, partnerships, recent form and consistency. Use the [metric rules](#metric-definitions) and minimum observations.
- **C · Bowling.** Legal balls, charges, credited wickets, economy, average, strike rate, dots, boundary concessions, extras, maidens, dismissal mix and matchups. Split by powerplay, middle, death and pressure only under versioned rules.
- **C · Fielding.** Count attributed catches, stumpings and run-out involvements from events. Separate caught-and-bowled. Count each dismissal once. **P** for keeper or assisted credits where the evidence cannot identify roles. **U** for dropped-catch rate and runs saved because opportunities and counterfactual runs are absent.
- **P · Comparisons.** Style, verified age, home or away, availability and competition strength need approved mappings. Win probability, predicted scores, expected contribution and prices are future model outputs, never observations.

### Advanced tracking

[Hawk-Eye](https://www.hawkeyeinnovations.com/data) describes tracking products. A [secondary collection](https://github.com/alittlefitness/HawkeyeStats) reports data from another provider.

Neither establishes permission for this project to retain and redistribute those measurements. [ICC terms](https://www.icc-cricket.com/about/the-icc/legal-notices/website-terms-of-use) restrict reuse.

No authorised free source with reliable delivery joins was verified. These gaps do not block historical scoring.

| Requested observations | Code | Reason |
| --- | --- | --- |
| Bowling speed, release speed, trajectory, pitch coordinates, bowling line and length, swing, seam movement and spin rate | R | Require calibrated tracking and licensed measurements. No spatial or speed observations in the core schema. |
| Hawk-Eye or equivalent feeds, player movement, running speed, fielding positions and tracking-based fielding metrics | R | Require licensed player or ball tracking with identity, clock and coordinate references. |
| Shot type, direction, wagon-wheel coordinates, bat-ball contact and batting impact coordinates | U | No verified shot annotations or sensor data. Identical scores can arise from different shots. |
| Catch probability | U | Missing positions, flight, opportunities and validated model. A catch outcome alone cannot supply a probability. |
| Video-linked events | R | No approved footage, event timecodes or rights to retain and show linked clips. |

If authorised later, add a child observation keyed by delivery revision, provider, observation type and sample index. Record the source event ID, participant, time offset, unit, coordinate system, calibration, confidence, permitted uses and raw pointer.

Keep an explicit match-quality flag. A new feed should leave scoring facts unchanged. Do not invent clock alignment or substitute generated tracking.

## Files and reports

A manifest records what a run collected and how to verify it. Match a file to its full checksum before using it. A recent filename can still point to a diagnostic run.

| Question | Record |
| --- | --- |
| Where did the bytes come from? | [Download manifest](#acquisition-manifest) and [path map](#file-locations) |
| Which Cricsheet version counts? | [Calendar-year index](#calendar-year-index) and [revision rules](#history-inventory) |
| Which files may the next stage read? | [Bronze processing](#bronze-processing) |
| Which records have restrictions? | [Quality report](#quality-report) and [historical manifest](#historical-manifest) |
| What do the other reports measure? | [Wikidata](#wikidata-reference-inventory), [competitions](#competition-inventory), [players](#player-snapshot) and [venues](#stadium-pilot) |

Use [the offline commands](testing.md) to verify private files. The [dictionary](data.md) defines evidence levels and scoring rules.

### File locations

The owner-only `data/path_map.json` lists each move. It records project-relative paths (`old` and `new`) and the original `sha256`.

- The [resolver](../src/common/storage.py) calculates the current location independently. Resolve old keys before opening files. Keep them unchanged in existing manifests, pilot inventories and pinned reports.
- New downloads use `data/downloads/`. SQLite records the current Bronze path in both `versions.path` and the JSON details.
- For later processing, use the [current historical manifest](progress.md#evidence-phase3c6_acceptance).

The 16-digit suffixes distinguish snapshots, including alternative reports. Verify full hashes or complete payloads on read and refuse collisions. The unsuffixed reports are reserved for explicitly pinned digests.

The old and current historical manifests have different hashes because their path fields differ.

### Bronze processing

[Run the offline checks](testing.md#process-bronze-offline) before reading any output. Version 3 writes private metadata under `data/bronze/manifests/processing/`. It leaves the originals in place. A successful run records the following files.

| File or field | Meaning |
| --- | --- |
| `ready_<key>.json` | Written last. Lists all batch paths, sizes, row counts and hashes. Includes version, totals, historical levels and input pointers. The full hash identifies the generated release. Compare it with the value returned by successful verification. |
| `matches/batch_<key>.jsonl` | Up to 500 matches in provider ID order. Each line is one JSON object. The batch key depends on the validation version, Register metadata and exact rows. Bump the version when validation rules change. |
| `evidence` | Paths and hashes for [history](#historical-manifest), quality, competitions and Wikidata coverage. Join archive IDs to `originals.receipts` in history for the original source, time, licence and checksum. Keep all memberships. |
| `registers` | Four CSV paths with their acquisition IDs, hashes, column names and counts. Read as UTF-8 strings. Keep leading zeros and empty values. |
| `profiles/<kind>_<key>.json` | One immutable metadata file per kind and checksum. Read the player file’s `profiles` map and the stadium file’s `venues` map by Register ID. Use the same release’s portrait list and stadium credits. Preserve roles, placeholders and identity holds. |
| `data/quarantine/bronze/issue_<key>.json` | One distinct input failure by source, snapshot, version, expected hash when known and reason. Repeated identical failures share a record. No source bytes move. |

#### Approval and revision history

[The processor](../src/bronze/processing.py) requires an approved history checksum and validation version. Together they select the expected checksum of the ordered SQLite version records. Review those inputs before adding a new approval. Never copy a checksum from a failed run to make it pass.

The [index check](../src/bronze/validation.py) verifies the original ZIP entries, expanded byte counts, notice hashes and all membership links. It checks older databases without changing them. New tables also reject null membership keys. Every membership must resolve to one archive and one version. A match belongs to exactly one calendar year. Multiple observations of that year and competition overlaps are allowed. The SQLite archive record uses a UTC detection time with six fractional digits and a `+00:00` offset. The source and summary limits are 128 and 16,384 bytes.

`versions_sha256` covers the complete version history. `all_memberships` includes earlier revisions. `superseded_versions` counts older versions held outside current totals. Only the selected version of each match enters a batch. A reviewed revision can reuse unchanged batches. Preserve older releases and original files.

#### Reader fields

For a future PySpark reader, use string IDs, integer revisions and delivery counts, a Boolean `missing_fields` and string arrays for `archives`, `warnings` and `schema_warnings`. Other batch fields are strings. Read the original match as one JSON document. Preserve nested arrays and source order.

Each row identifies one selected Cricsheet `match_id`, `revision`, `sha256` and project-relative `path`. The index keeps the version details checked by `details_sha256`. The original member is `<match_id>.json`. Count it once even if several archives contain it. Unreviewed revisions block the run.

Keep both warning lists. Parse `holds_json` as the exact record-level restrictions before analysis. Apply the [historical rules](#analytical-eligibility) and the pinned policy even when the lists are empty. A ready file grants no analytical clearance. The historical reference stays outside the match batches.

### Acquisition manifest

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

### Pilot inventory

`data/downloads/pilot/wpl_<key>/inventory.json` links five input manifests by source ID. Member keys preserve the original relative name, SHA-256, expanded and compressed bytes, compression method and extraction version. Accepted matches retain the filename stem as text, dates, season, team labels, venue ID, version, creation date, revision and metrics. Rejections reference the member and reason. Compare archives on provider plus match ID, then revision and digest.

Identify each event within a member version by match ID and zero-based innings, over and delivery array positions. Preserve the source `actual_delivery` string. A wide or no-ball repeats the label on the following delivery.

Count each attempted delivery once, exclude wides and no-balls from derived legal totals, verify label progression and six legal balls per completed nonfinal over. Hold miscounts for review.

These are recorded-data calculations with no inference about unseen dead balls. Sum delivery runs separately from innings penalties.

Compare a chase with the preceding score in its own regulation or Super Over pair, including only pre/post innings adjustments beyond delivery runs. Preserve supplied targets. Flag unexpected adjustments for review.

Reject additional attempts after six legal balls pending review. Count all wicket entries, including retirements, without assigning bowler credit.

See [delivery format](https://cricsheet.org/format/json/) and [MCC Law 17](https://www.lords.org/getattachment/8c96a135-beff-4a46-b5c6-2a02a7245386/Laws-of-Cricket-2017-Code-4th-Edition-%282026#page=50).

The [validator](../src/data_collection/validation.py) finds required CSV fields by name and records the actual ordered header. Masters require `identifier`, `name`, `unique_name`. Aliases require `identifier`, `name`.

Reject duplicate or missing headers, invalid IDs, inconsistent row widths, repeated master IDs, conflicting unique names, repeated alias pairs and dangling references. Extra columns remain in the original.

The pilot People file has 19 external key columns and venues two. Empty external keys are allowed. Alias files use identifier plus name as a pair. IDs are eight lowercase hexadecimal characters, retaining leading zeros.

Map rosters and venues through the match registry to Register master IDs. Divide distinct matched IDs by distinct referenced IDs separately for roster players, broader participants and venues. Preserve unresolved IDs separately.

Count fields at their containing object grain and retain unknown keys in the original.

### Bronze catalogue

One read-only JSON catalogue per observation set under `data/bronze/manifests/`. The filename stem matches the inventory's parent key. `inventory` is its project-relative path. `files` maps each unique logical name to `source_id`, `original` (member name or Register filename), `path` (internal verified file), `sha256` (that file's bytes) and `revision` (member revision or nullable Register source revision).

Join `source_id` to inventory inputs for URL, timestamps, acquisition ID, licence, attribution and archive checksum. A new observation set gets a separate catalogue even when a display name repeats.

For the pilot, the catalogue key also names a real, read-only presentation file relative to the checkout. The catalogue reader resolves the stored `path` to the verified download. Compare both byte length and SHA-256.

Only the original contributes to acquisition counts.

Use `matches/leagues/<competition>/<year>/<team1>_vs_<team2>_<YYYY-MM-DD>_<match_id>.json` below `data/bronze/`. Preserve inventory team ordering by source label. Both reviewed WPL Royal Challengers labels display as `rcb`.

Lowercase and separate words with underscores. Reject unsafe, empty, ambiguous or overlong names. Use the first playing date for multi-day matches and preserve all dates and the source season. Same-day matches retain distinct provider IDs. A name implies neither batting order nor identity.

Reject repeated IDs within the pilot. Keep revisions separate by observation set.

### Calendar year index

The owner-private `data/bronze/manifests/global.sqlite` is the authoritative global inventory after successful verification. The provider namespace is Cricsheet throughout.

See [index code](../src/bronze/validation.py) and [checkpoints](architecture.md#year-checkpoints).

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

### Quality report

Check the SHA-256 of `quality.json` against the [accepted digest](#scoring). Use the fixed global SQLite path to select matches. Never choose a report by modification time.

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

### Competition inventory

The [offline report](testing.md#audit-competitions-offline) describes one accepted snapshot. IDs for competitions, edition views and old groups use the first 24 hex digits of SHA-256 over JSON arrays of the following ordered strings.

Check collisions before publication. These are local grouping keys. Preserve all provider keys.

#### Find the original match

`fixtures` uses one accepted Cricsheet ID per match. Keep the SHA-256, revision, acquisition IDs and full event object, including group, stage, sub-name and match number. Preserve the season type, dates, sides, venue label, source format and number, delivery count and warnings.

Use ID and digest to find the Bronze path in SQLite versions and the original filename in members. `archives` links observations to sources. Check the pinned `quality` and `pilot` reports for restrictions and evidence.

#### Read the groupings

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

#### Calculate coverage

`percentage` is 100 times accepted L1 matches divided by the documented scheduled or played count. Round to two decimals. Use only [reviewed schedule and series comparisons](sources.md#denominator-evidence).

Null means unknown. An empty list means no gap in the numbering checked. Exclude knockouts from league slots. Restart series numbers by format. Separate provider-numbered internationals, non-official IT20, unknown status and explicit warm-ups. These labels cannot establish career eligibility.

### Historical manifest

The [private report](progress.md#evidence-phase3c6_acceptance) is keyed by its SHA-256. The `quality`, `pilot` and `coverage` digests select the exact reports used. Treat missing evidence as a failed check. All paths are relative to the checkout.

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

For unnamed and missing credits, count positions from zero for innings, over, event, wicket and any fielder. Keep ID and sides or spelling for identity holds. Apply the [metric rules](#analytical-eligibility).

### History inventory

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

Use [delivery_ids](../src/bronze/schema.py) on the selected version's nested `event_counts` (attempts per over in each innings). Do not use decimal ball labels as keys. A recorded delivery is one array entry.

Derive legal balls by excluding wide and no-ball events. Wicket entries include non-bowler events. Sum delivery runs separately from pre/post innings penalties. Include tiebreaker innings in acquisition counts only.

No official score reconstruction or chase adjustment is implied.

### Wikidata reference inventory

One observation per requested QID in the [pilot](progress.md#evidence-phase3c5a_acceptance). Join `observation` to acquisition ID and verify `sha256`. Retain requested and returned IDs, revision, UTC retrieval, path and identity hold.

Raw JSON preserves labels, statement IDs, ranks, qualifiers, references and all supplied fields including any match numbers, results or scores. A score alone cannot establish L2.

In `coverage.json`, `entities` uses returned IDs. Active claims project type and sport (P31, P641), category (P2094), sides and winner (P1923, P1346), time (P585, P580, P582, P571), location (P276, P17), hierarchy and edition (P361, P3450, P527, P3967, P393).

Empty arrays indicate no active statement. Null marks explicit unknown or no value, distinguished in raw evidence. Preserve deprecated statements there. Gregorian period retains year, month or day precision.

`kind` separates match, tournament, edition, series and review. `outcome`, `reason`, `date_candidates` and `level` describe decisions. Groups include unaccepted candidates. Gender, ODI context, edition and final stage reflect reviewed event identities. Official status and match series stay unknown.

### Player snapshot

[Phase 3D](progress.md#evidence-phase3d_acceptance) pins the historical input, API responses and private review decisions. Keep these baseline outputs unchanged. Use the [Phase 3D.2 review](sources.md#player-photo-coverage) for current portrait assignments.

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
| `reports/players/photo_review.json` | [Observed cohorts](sources.md#player-photo-coverage) keyed by scope or event. Distinct match IDs and roster players, linked profiles and approved photos. Both rates use roster IDs in that group. Empty observed groups have null rates. The report pins the expansion and backlog hashes. |
| `reports/players/backlog.json` | Historical queue. Filter against the current missing IDs. One record per previously uncovered roster ID, with next action, category claims and screened title keys into the expansion. Resume by action and ascending ID within this snapshot. Rights reasons and unavailable titles are keyed by title, pending searches by exact term. A lead never authorises assignment. |

Citizenship is the source's P27 label. Gender is P21. Position claims can relate to another sport. Neither cricket roles nor team representation can be inferred from these claims. Keep all source values and revisions for later review.

The position, birth year, identity resolution and photo data are independent of match eligibility. Hold unconfirmed facts. Replace a snapshot only after review of changed sources, terms and decisions.

### Stadium pilot

Under ignored `data/bronze/manifests/stadiums/`, `venues.json` separates 550 match venues from 48 Register-only IDs. Preserve the 299 alias rows and [historical identity holds](progress.md#evidence-phase3c6_acceptance).

Do not merge sites by city or display name. `selection.json` pins the 12 review choices and cached response references. `samples.json` contains one pending view per venue in this pilot.

Keep venue ID, Cricinfo ground ID, article and Wikidata revisions, coordinates, Commons file ID, page and file revisions, licence, credit, content hash and local path together. Multiple views can share a venue key.

Preserve reported and decoded height when a resized file differs by one pixel. The original pending status records the pilot as captured. The [release](progress.md#evidence-phase3e_acceptance) records approval separately.

- `review.json` pins request envelopes and decisions by Commons page ID. `stadiums.json` joins one row per Register ID to zero or more reviewed views. Only linked profiles have article and item revisions and coordinates. Capacity, opening and country arrays retain source claims. Empty arrays mean unknown. Do not infer former capacities or historical locations.
- The release keeps one outcome per Commons title. Image records use Commons page ID, source revision and SHA-256. `approved` marks pilot photos and `reviewed` marks later visual checks. Prefer the approved pilot as primary, otherwise use the first reviewed page ID in ascending order. Never rank venues using coverage.
- Under `data/reports/stadiums/`, `coverage.json` counts venues, views, outcomes, licences and display file bytes. `groups.json` breaks coverage down by provisional competition ID, source folder category, format, gender and decade. Group denominators overlap. The WPL pilot predates the gender subfolder. `backlog.json` gives one neutral placeholder and identity status per uncovered Register ID. Compare it to the title outcomes before any authorised refresh.

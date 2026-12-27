# Microdata availability

## Phase 3C.2 observations

The [global snapshot](phase3c2_acceptance.md) retains the full original JSON. All 23,661 matches have source schema 1.3.0. The 389 Hundred records use five-ball sets and the remaining 23,272 specify six balls. Counts include 234 Super Over innings.

| Grain | Recorded or calculated totals |
| --- | --- |
| Innings | 52,328 including 1,758 declarations and 14 forfeitures. Pre/post innings penalties total 164 runs. |
| Overs and sets | 1,953,501 entries. The source records 641 miscounts. |
| Delivery events | 11,904,372 attempts. Excluding wides and no-balls yields a [legal-ball estimate](phase3c3_acceptance.md#scoring) of 11,635,520. Other exclusions can apply. |
| Delivery runs | 9,061,427 off the bat plus 574,127 extras equals 9,635,554. Innings penalties are separate. |
| Wickets | 365,151 entries across 14 recorded kinds, including retirements. Do not credit all entries to bowlers. |
| Fielding | 245,965 fielder entries, including 3,985 substitute appearances. Of these, 499 lack names. No identity was assigned to those 499 entries. Another 4,018 run-outs have no fielder entry. Preserve unknown credit. |
| Reviews and changes | 17,664 reviews, 54,186 powerplay intervals and 3,053 replacement entries. |
| Targets | 18,933 recorded targets. Of these, 1,000 occur in matches with a result method (993 D/L, four VJD, two awarded and one decided on fewer wickets lost). 1,590 targets have a limit below the scheduled length. These groups can overlap. |

Do not infer a revision from a short chase alone. The data does not consistently identify an original and a revised target together. Keep recorded targets and method labels. Missing optional fields include city in 1,649 matches, event in 89, officials in 1,069 and player of the match in 6,447. Source-declared omissions and field absence are different measures. The [local report](../README.md#calendar-year-history) includes counts by season, team label, event, dismissal kind and missing field.

## Phase 3C.1 observations

The [combined local inventory](phase3c1_acceptance.md) retains complete Cricsheet JSON 1.3.0 members with all arrays, unknown fields and original order. Across 618 matches it recorded 680 reviews, 25 replacement entries, 14 declarations, four Super Over innings and 27 miscounted overs or sets. Five-ball sets in The Hundred appear in the source `overs` array. Twenty matches supplied numeric text for miscounts. No forfeiture or innings-level penalty was observed. Synthetic tests cover both. An absent tracking field is unavailable, never an inferred observation.

Provider labels, dismissals, runs, target adjustments and original identifiers remain distinct from calculated event positions and legal-ball counts. See [eligibility and delivery keys](data_dictionary.md#history-inventory).

## WPL observations

**25 December 2026.** Derived from [Cricsheet](https://cricsheet.org/) under [ODC-By 1.0](https://opendatacommons.org/licenses/by/1-0/). The [pilot](phase3b_acceptance.md) measured these occurrences in JSON 1.3.0. Missing optional keys indicate no recorded value. Absence does not establish a universal zero.

| Grain | Direct observations |
| --- | --- |
| Match | All 88 have version, creation date, revision, dates, season, event, teams, venue, rosters, registry, toss, officials and outcome. Event match number appears 80 times and stage eight times |
| Innings | All 178 have team and overs. Powerplays in 176. Two Super Over flags. All 88 targets specify 20 overs and first-innings runs plus one. No changed-target candidate, recorded adjustment method or innings penalty key |
| Delivery | All 20,656 have actual label, batter, non-striker, bowler and runs breakdown. One non-boundary flag. 914 have extras. Categories can coincide |
| Extras | Wide events 592 for 787 runs, no-balls 64 for 64, byes 75 for 165, leg-byes 185 for 281. No penalty category observed |
| Wicket | 1,079 events with kind and player out. Caught 589, bowled 219, lbw 88, run out 76, stumped 68, caught and bowled 36, retired out 2, retired hurt 1. Fielders on 733 events, 796 name entries and five substitute flags |
| Review and replacement | 204 review records with team, umpire, batter and decision. 141 struck down, 63 upheld. Type present 155 times and umpire’s call flag 31 times. One match replacement with incoming and outgoing people, reason and team |

Derived delivery runs reconcile to 26,081 batter runs plus 1,297 extras. Count [legal balls and events](data_dictionary.md#pilot-inventory) separately from scorecard wickets and bowler credit. Review records do not establish access to tracking coordinates or DRS footage.

## Earlier field matrix

**20 December 2026 · Documentation evidence only.** The [JSON 1.3.0 specification](https://cricsheet.org/format/json/), [Register](https://cricsheet.org/register/) and [source review](data_sources.md) inform this plan. At that date no population rates or match statistics had been measured. Keep every authorised original field, even one omitted below. Version the mapping by provider and schema.

| Code | Meaning |
| --- | --- |
| D | Directly recorded under the specified contract. Confirm actual presence and type. |
| C | Calculable from recorded evidence and a documented rule. Retain inputs and formula. |
| E | Authorised enrichment route exists subject to its terms, identity and date checks. Coverage varies. |
| P | Partial, optional, ambiguous or dependent on additional evidence. Retain omissions explicitly. |
| U | Unavailable in the reviewed sources. No reliable derivation identified. |
| R | Restricted, commercial or lacking proven reuse rights. Exclude until authorised. |

## Match and delivery detail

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

### Player, team and ground context

| Fields | Code | Evidence or limit |
| --- | --- | --- |
| Player portraits and venue photographs | E | [File-specific enrichment](data_sources.md#photograph-sources) after identity and rights verification. Multiple venue views may qualify. No verified coverage rate yet. |
| Photograph references and gaps | P | An image reference may be absent, outdated or depict a different subject. Mark restricted files R and withhold unresolved matches. Track [coverage by entity](business_requirements.md#photograph-coverage). |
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

### Analytical fields

- **C · Batting.** Runs, balls faced, fours, sixes, strike rate, dots, boundaries, dismissal frequency, batting position, partnerships, recent form and consistency. Use the [metric rules](data_dictionary.md#metric-definitions) and minimum observations.
- **C · Bowling.** Legal balls, charges, credited wickets, economy, average, strike rate, dots, boundary concessions, extras, maidens, dismissal mix and matchups. Split by powerplay, middle, death and pressure only under versioned rules.
- **C · Fielding.** Count attributed catches, stumpings and run-out involvements from events. Separate caught-and-bowled. Count each dismissal once. **P** for keeper or assisted credits where the evidence cannot identify roles. **U** for dropped-catch rate and runs saved because opportunities and counterfactual runs are absent.
- **P · Comparisons.** Style, verified age, home or away, availability and competition strength need approved mappings. Win probability, predicted scores, expected contribution and prices are future model outputs, never observations.

## Advanced tracking

[Hawk-Eye](https://www.hawkeyeinnovations.com/data) describes tracking products. A [secondary collection](https://github.com/alittlefitness/HawkeyeStats) reports data from another provider. Neither establishes permission for this project to retain and redistribute those measurements. [ICC terms](https://www.icc-cricket.com/about/the-icc/legal-notices/website-terms-of-use) restrict reuse. No authorised free source with reliable delivery joins was verified. These gaps do not block historical scoring.

| Requested observations | Code | Reason |
| --- | --- | --- |
| Bowling speed, release speed, trajectory, pitch coordinates, bowling line and length, swing, seam movement and spin rate | R | Require calibrated tracking and licensed measurements. No spatial or speed observations in the core schema. |
| Hawk-Eye or equivalent feeds, player movement, running speed, fielding positions and tracking-based fielding metrics | R | Require licensed player or ball tracking with identity, clock and coordinate references. |
| Shot type, direction, wagon-wheel coordinates, bat-ball contact and batting impact coordinates | U | No verified shot annotations or sensor data. Identical scores can arise from different shots. |
| Catch probability | U | Missing positions, flight, opportunities and validated model. A catch outcome alone cannot supply a probability. |
| Video-linked events | R | No approved footage, event timecodes or rights to retain and show linked clips. |

If authorised later, add a child observation keyed by delivery revision, provider, observation type and sample index. Record the source event ID, participant, time offset, unit, coordinate system, calibration, confidence, permitted uses and raw pointer. Keep an explicit match-quality flag. A new feed should leave scoring facts unchanged. Do not invent clock alignment or substitute generated tracking.

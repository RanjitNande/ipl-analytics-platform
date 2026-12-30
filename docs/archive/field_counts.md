# Earlier field counts

[Audit archive](README.md) · [Current status](../project_progress.md)

## Phase 3C.1 observations

The [combined local inventory](phase3c1_acceptance.md) retains complete Cricsheet JSON 1.3.0 members with all arrays, unknown fields and original order.

Across 618 matches it recorded 680 reviews, 25 replacement entries, 14 declarations, four Super Over innings and 27 miscounted overs or sets. Five-ball sets in The Hundred appear in the source `overs` array.

Twenty matches supplied numeric text for miscounts. No forfeiture or innings-level penalty was observed. Synthetic tests cover both. An absent tracking field is unavailable, never an inferred observation.

Provider labels, dismissals, runs, target adjustments and original identifiers remain distinct from calculated event positions and legal-ball counts. See [eligibility and delivery keys](../manifests.md#history-inventory).

## WPL observations

**25 December 2026.** Derived from [Cricsheet](https://cricsheet.org/) under [ODC-By 1.0](https://opendatacommons.org/licenses/by/1-0/). The [pilot](phase3b_acceptance.md) measured these occurrences in JSON 1.3.0.

Missing optional keys indicate no recorded value. Absence does not establish a universal zero.

| Grain | Direct observations |
| --- | --- |
| Match | All 88 have version, creation date, revision, dates, season, event, teams, venue, rosters, registry, toss, officials and outcome. Event match number appears 80 times and stage eight times |
| Innings | All 178 have team and overs. Powerplays in 176. Two Super Over flags. All 88 targets specify 20 overs and first-innings runs plus one. No changed-target candidate, recorded adjustment method or innings penalty key |
| Delivery | All 20,656 have actual label, batter, non-striker, bowler and runs breakdown. One non-boundary flag. 914 have extras. Categories can coincide |
| Extras | Wide events 592 for 787 runs, no-balls 64 for 64, byes 75 for 165, leg-byes 185 for 281. No penalty category observed |
| Wicket | 1,079 events with kind and player out. Caught 589, bowled 219, lbw 88, run out 76, stumped 68, caught and bowled 36, retired out 2, retired hurt 1. Fielders on 733 events, 796 name entries and five substitute flags |
| Review and replacement | 204 review records with team, umpire, batter and decision. 141 struck down, 63 upheld. Type present 155 times and umpire’s call flag 31 times. One match replacement with incoming and outgoing people, reason and team |

Derived delivery runs reconcile to 26,081 batter runs plus 1,297 extras. Count [legal balls and events](../manifests.md#pilot-inventory) separately from scorecard wickets and bowler credit.

Review records do not establish access to tracking coordinates or DRS footage.

# 3C.3 · Scoring and identity restrictions

[Audit archive](README.md) · [Current status](../project_progress.md)

**27 December 2026 · Accepted for ID-based enrichment with restrictions.** Clean local main, origin/main and live GitHub HEAD agreed at `6fcec2f3a45a47794aec1275e77a76f7ea7bbace` before work.

Contains data from [Cricsheet](https://cricsheet.org/) under [ODC-By 1.0](https://opendatacommons.org/licenses/by/1-0/). These are CricIntel calculations.

## Independent reconciliation

The [offline command](../commands.md#offline-quality-audit) validates the pilot evidence and opens only `data/bronze/manifests/global.sqlite` read-only.

It reads each annual member directly, checks physical SHA-256 and compares independently counted arrays, warnings and roles to the index. Each generated delivery key must match its unique match, revision and three zero-based source positions in order.

The prior coverage report supplies no counts.

| Grain | Recount |
| --- | --- |
| Population | 23,661 matches, 52,328 innings, 1,953,501 overs or sets |
| Delivery records | 11,904,372 events and distinct keys. Excluding 209,312 wide and 59,540 no-ball events gives 11,635,520 provisionally legal deliveries |
| Runs | 9,061,427 batter + 574,127 extras = 9,635,554 delivery runs |
| Recorded entries | 365,151 wickets or retirements, 245,965 fielders, 17,664 reviews, 54,186 powerplay intervals |
| Context | 18,933 targets, 3,053 replacements (1,475 match and 1,578 role), 234 Super Over innings, 1,758 declarations and 14 forfeitures |

All 17 requested totals match. SQLite integrity, quick and foreign key checks passed. All 28 ZIPs, notices, acquisition records and four Register files reconciled. Each ID has one annual membership, revision, unique digest and readable path.

Of 24,138 memberships, 88 WPL and 389 Hundred entries repeat identical annual bytes. No competing revisions, duplicate keys or extractions from retries. All 23,665 physical dataset files verified.

The five original pilot object links and separate readable copies are intentional. Two failed WPL observations have no stored payload. All 32 objects are accounted for.

Superseded SQLite files outside the managed tree and old diagnostic JSON cannot select global records.

The [pilot](phase3c1_acceptance.md) reproduced 618 matches, 1,268 innings, 35,698 overs, 204,420 events, 198,258 provisionally legal balls, 199,007 delivery runs, 7,977 wicket entries, 925 roster IDs and 67 venues.

Within it, [WPL](phase3b_acceptance.md) retained 88 matches, 178 innings, 3,362 overs, 20,656 events, 20,000 provisionally legal balls, 27,378 runs, 136 roster IDs, 137 participants and six venues.

## Warnings

The recount reproduced 18,706 structurally valid matches and 4,955 with warnings. **5,735 occurrences** count one per match and reason. Severity groups overlap.

The [local report](../manifests.md#quality-report) groups by 11 format and category combinations, 49 season labels and 707 competition groups with warnings.

| Severity and unique matches | Reasons and affected matches | Review |
| --- | --- | --- |
| Context · 1,612 | Adjusted result 1,052, recorded miscount 579, text count 347, zero leg-byes 4 | Preserve 641 annotations including numeric strings as in 64012. Explicit zero adds nothing in 665525, 665553, 1051857 and 1234926. |
| Partial · 3,633 | Declared gaps 2,852, incomplete or no result 502, unnamed substitute 393 | Examples include missing powerplays in 216271, no result in 65249 and unnamed fielding in 383288. Missing is unknown. |
| Restrict · 4 | Roster conflict 2, role conflict 2, unmatched annotation 1, unexpected length 1 | Both roster reasons concern the same two matches. Hold affected credits and rates. |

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

Use the [metric definitions](../data_dictionary.md#metric-definitions) with the holds above. Batting average needs confirmed dismissals and strike rate needs balls faced.

Bowling average, economy and strike rate require chargeable runs, credited wickets and verified units. Exclude 1,336 flagged non-boundary batter fours or sixes and 25,256 extras-only totals of four or six from batter boundaries.

Distinguish batter dots from team dots.

Reconstruct partnerships by continuous pair spells, matchups by verified IDs and venue performance by stable venue ID. Segment by rules, competition, substitutions, team and era. Separate Super Overs, incomplete games and adjusted results.

Use prior qualifying innings only for recent form. Prediction inputs must exist at the cutoff. Withhold missing phases, timing, target history, tracking and uncertain attributions. No Silver, Gold or model work was performed.

## Verification and decision

- Final local report at `data/reports/quality.json` (SHA-256 `e67998cf1d6a6648850c4653ae1331ae5581ae9a68d6c0e8d910366575ff0c3a`) (258,357 bytes, owner read-only). Two smaller development reports are superseded. No report or source data is tracked.
- Timed `.conda/cricintel/bin/python -I scripts/audit_history.py` took 101.33 s at 91% CPU with 78,524 KiB peak RSS. One worker held the acquisition lock and processed one ZIP and one match at a time within existing limits. Allocated data grew by 782,336 bytes across report iterations to 4.065 GiB. Checkout 4.48 GiB, free disk 90.02 GiB, available memory 4.51 GiB at the final check. The difference from the earlier 50.39 GiB free reading remains unattributed. Cost ₹0.
- A sorted SHA-256 listing of every file under acquisition and Bronze produced the same digest before and after the audit, `4ee54dc56d50eddc83813f90960ca7d7e443f456aa6d86399f17846b937b848b`. All 739 earlier pilot files were accounted for. Both pilot inventory hashes matched the recorded baselines.
- `CRICINTEL_TEST_HTTPS=1 .conda/cricintel/bin/python -I -m pytest -q` passed 306 tests in 7.41 s with zero skips, including both HTTPS checks, all 280 originals and [26 focused cases](../../tests/test_quality.py). Synthetic replay preserved original bytes, reproduced the report and refused an orphan object. Locked builds passed and `pip check` reported no broken requirements. No dependencies changed.
- **Phase 3D requires approval.** Begin with verified IDs only. Keep uncertain labels and assignments pending evidence. The audit establishes internal consistency and scoped exclusions. It cannot independently certify historical scorecards, identities or official status. Publication and any new data access require separate approval.

# 3C.6 · Historical reconciliation

[Audit archive](README.md) · [Current status](../project_progress.md)

**28 December 2026 · CONDITIONAL PASS locally.** The reviewed snapshot reconciles. Worldwide history remains incomplete and individual credits remain restricted.

No acquisition, permission requests, photographs, infrastructure changes or GitHub publication. Additional cost ₹0.

Started on clean `main` at `e6be0cfad6ed89ed298eef608b13570c29cc3ec1`, preserving `dbcef03` and `e6be0cf`. Confirmed `origin/main` and GitHub at `41c178b8f3d6d91a393418de30b155feb108eeca`, two ahead and zero behind before this work.

## Accepted snapshot

[Build and verify offline](../commands.md#reconcile-history-offline). Use `data/reports/historical_manifest_f3627ae7cba99bda.json` after the [folder move](../commands.md#move-an-older-checkout).

Its SHA-256 is `f3627ae7cba99bda93bb56eb69d65a9f2ae4741f04a97110f44a15f8866b7872`. The original `historical_manifest_bb000e929efa9e68.json` remains evidence for the pre-move layout (SHA-256 `bb000e929efa9e6832d1305a804d6818cb1fa251a356ae7a92899f33043fad04`).

Exactly 873 path values changed. All other fields agree. The [manifest](../manifests.md#historical-manifest) contains the backlog, role inventories and holds.

Its inputs are the pinned [quality report](phase3c3_acceptance.md), [Wikidata evidence](phase3c5a_acceptance.md) and [competition inventory](phase3c5d_acceptance.md). On interruption rerun offline. Preserve mismatches for review.

Never select a report by timestamp.

- **23,662 verified match identities.** L1 covers 23,661 matches. L2 and L3 add zero independent scorecards or summaries. L4 adds only the 18 December 1988 women's World Cup final, Q96365120, earlier than any L1 date. Exclude all ten Wikidata items from statistics. Keep the 1987, 1992 and 1996 men's final candidates unresolved. Six context records include the Q10761906 request that returned Q192202 under an identity hold.
- **23,665 physical Cricsheet datasets.** The match files plus four Register CSVs trace to 32 inputs. The 26 year archives plus WPL and Hundred contain 24,138 match memberships. Exactly one annual membership per ID, 477 identical overlaps, no competing revisions. Preserve both observations. The 140 same-day comparison keys with two IDs each remain distinct.
- **52,328 innings, 1,953,501 overs or sets, 11,904,372 deliveries.** Each generated key agreed with its unique provider ID, revision and three source array positions. No duplicate keys. The same physical match appeared exactly once in each grouping view.

Contains data from [Cricsheet](https://cricsheet.org/) under [ODC-By 1.0](https://opendatacommons.org/licenses/by/1-0/). Credit Wikidata contributors for CC0 structured facts and ICC for [schedule comparisons](../phase3c5d_acceptance.md#denominator-evidence).

Preserve source notices and attribution on reuse.

## Competition and backlog

Replayed the exact provider labels, reviewed aliases, period rules and [series ID links](../phase3c5d_acceptance.md#denominator-evidence). Of 2,598 original event partitions, 1,724 are two-side leads. These can include tournament fragments.

The 45 unlisted buckets split into 89 singleton placeholders. The 1,204 family keys include 1,113 with observed labels, two youth families without linked matches and those 89 placeholders.

| Exclusive edition or series status | Entries | L1 matches |
| --- | ---: | ---: |
| Independently reviewed series | 14 | 57 |
| Benchmarked editions | 2 | 70 |
| Provisional | 2,159 | 23,445 |
| Unassigned | 89 | 89 |
| Reference scope without accepted match | 48 | 0 |
| L4 only | 1 | 0 |
| Total | 2,313 | 23,661 |

Recounted every [World Cup edition](../global_coverage.md#world-cups-and-icc-events) from the L1 links. Men's and women's ODI totals are 265 and 102 across 13 editions each. T20 totals are 334 and 189 across ten each. All 18 youth editions lack linked L1.

Seven men's 1975–99 programmes total 202 entries without L1. These schedules cannot establish played counts. The 2022 women's benchmark is 31/31 and the 2023 men's benchmark is 39/48 (81.25%).

They compare counts and positions, without independent identification of each missing game. All L1 records show play. The 502 no-results do not establish abandonment, and warm-up coverage and cancellations remain unknown.

**2,302 open scopes** equal 2,297 without comparable denominators plus five partial comparisons. Eleven other counts match their benchmarks. Next checks cover 2,199 schedules, 92 identity reviews, six programme reconciliations and five fixture checks.

The last five contain **17 leads** keyed by scope, unit and ordinal.

| Scope | Absent positions |
| --- | --- |
| Men's 2023 ODI World Cup league | 3, 9, 13, 16, 22, 30, 34, 39, 42 |
| Ashes Tests 2002–03 and 2005 | 1, 2, 3 and separately 3 |
| Border-Gavaskar Tests 2003–04 and 2004–05 | 2, 3 and separately 1, 3 |

Independently recovered 273 of the first 2,000 men's Test numbers and 84 of the first 999 women's ODI numbers. The gaps of 1,727 and 915 are separate number comparisons.

Retain the [prior observations](../global_coverage.md#historical-gaps) of 2,934 omission entries, 2,932 comparison keys and 388 withheld matches.

These are documented counts carried forward without a fresh enumeration. Domestic, associate, youth and earlier records remain open. The populations can overlap. No summed missing-match estimate.

Resume only with permission and approved evidence. Look up the scope key in the pinned inventory, compare candidate IDs, dates, sides, stage and format, then check existing links and revisions before accepting any new identity.

Preserve the previous decision and recalculate affected scopes. Keep all 13 [permission holds](../historical_sources.md) and the combined archive block.

## Identity readiness

All 15,690 person IDs resolve to the Register. Of 14,197 participants, 14,137 have an undisputed roster appearance somewhere and 60 appear outside rosters, all with a substitute role. Of 1,579 officials, 86 overlap participants and 1,493 are official only.

Across roles, 1,869 people have a named substitute or supersub appearance and 2,416 appear in replacement records. Never infer playing eligibility from a role count.

Use stable IDs for later review. Hold the disputed assignments in 1130677 and 1229824 and the 12 unlisted person ID–label pairs across 391 matches. Preserve 211 shared labels. All 550 venue IDs resolve.

Keep 11 similar-name groups separate and review the Delhi label for eef26f35 in 116 matches. The [alias discrepancies](phase3c3_acceptance.md#identities) remain unexplained.

The saved page lists 8,846 person and 302 venue variations against 7,578 and 299 CSV pairs.

## Analytical eligibility

Keep original values immutable. Derived facts must retain source coordinates, rule version and hold reasons. Use null for unsupported measures. Apply the full [quality restrictions](phase3c3_acceptance.md) even where the summary below is shorter.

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

## Verification and recovery

- Verified all archive CRCs and member digests against manifests, SQLite and physical Bronze files. Read-only SQLite quick, integrity and foreign-key checks passed. Sorted SHA-256 listings of acquisition and Bronze files retained `4ee54dc56d50eddc83813f90960ca7d7e443f456aa6d86399f17846b937b848b` for Cricsheet and `06f27dc40bfbeff11e998da59abbe1d7713ac283856de079b9d5495dbb9bb0b3` for Wikidata including pilot reports.
- One worker, 82.88 s build, 274,320 KiB peak RSS. Independent process verification took 82.93 s and 272,732 KiB. Both used 91% CPU. Identical digest, inode and modification time. Output 19,474,949 bytes, 19,476,480 allocated. Checkout 4.6 GiB of 55 GiB, 90 GiB free and 4.2–4.3 GiB available RAM before runs. Disk and RAM reserves of 20 and 2 GiB held at checks. Wikidata used 1,089,536 bytes within 16 MiB.
- Initial runs stopped on unknown slot lists and a year plan that omitted two existing pilot years. Preserved unknown comparisons and counted all retained years from the reviewed catalogue. The synthetic publication test now expects a missing parent on first verification and isolates temporary disk checks. Real runs retain the production limits.
- Baseline 368 tests. All 18 new regression cases passed. `CRICINTEL_TEST_HTTPS=1 .conda/cricintel/bin/python -I -m pytest -q` passed all 386 in 9.99 s. The 34 installed build records matched the SHA-256 list and lock digest. `pip check` found no broken requirements.
- Reviewed the CLI, reconciliation, restrictions, negative tests and staged diff. Git whitespace checks passed. The staged path and secret scan found no unexpected artifacts or credentials in 81 tracked files. Git ignored all 23,871 local data files. Checked 512 local links and 275 distinct HTTPS URL forms across 30 Markdown files. External links were checked for syntax only.

Phase 3D can begin with verified IDs only after separate approval and rights checks. Venue readiness is for later Phase 3E. All 15 phases remain in place. Experimental Decision Intelligence remains on hold and documentation consolidation stays in Phase 15.

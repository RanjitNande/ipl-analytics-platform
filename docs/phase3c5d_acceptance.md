# Phase 3C.5D · Competition and series coverage

**28 December 2026 · CONDITIONAL PASS.** The inventory is reproducible for the accepted snapshot. Global completeness remains unknown. No new records at any evidence level. No changes to original files or identities.

Started clean on main at local `dbcef03c1b7bfd08fca23d2ce7b7c36aa536c929`, one ahead of published `41c178b8f3d6d91a393418de30b155feb108eeca` and zero behind. Confirmed the 336-test baseline and [3C.5C source decision](phase3c5c_acceptance.md). Used cached Cricsheet and Wikidata evidence plus limited ICC reference checks under [route 05](historical_sources.md). No source scraping, new feeds, permission requests or downloads of match data. All 13 permission holds remain.

## Accepted inventory

[Build and verify offline](../README.md#audit-competitions-offline). The accepted private report is `data/reports/a1aa127332edd3bd6a1999f783c8791f4e85c4713b890ad4cf9ceb16f45a75a1/competitions.json`. The directory name is the SHA-256. Earlier diagnostic outputs starting `3328d4c2` and `72a6df8a` lack final alias decisions. Never select by timestamp. Use the [field definitions](data_dictionary.md#competition-inventory) and [edition tables](global_coverage.md#phase-3c5d-competition-inventory).

- Contains data from [Cricsheet](https://cricsheet.org/) under [ODC-By 1.0](https://opendatacommons.org/licenses/by/1-0/). Credit Wikidata contributors for CC0 structured facts and ICC for the linked historical comparisons. CricIntel calculated all local counts.
- One canonical fixture per provider ID. 24,138 memberships include 477 identical overlaps. Each of the 23,661 matches appears once in the original group partition and once in the edition partition. All have recorded play. 2,852 flag missing fields, 502 have no result and 501 have an explicit Final stage. Keep 6,665 group tags and 1,651 stage tags, which can overlap. No verified count of cancellations, abandoned fixtures or warm-ups. Retain 140 same-day comparison keys with two distinct IDs each.
- Exact replay matched all 2,598 earlier partitions, including 45 unlisted buckets and all 1,724 two-side leads. The family index has 1,113 keys with observed labels, two youth families without linked records and 89 unlabelled singleton placeholders. These are local keys. No claim of 1,204 independently established competitions.
- The 2,313 edition and series entries comprise 14 reviewed series, two benchmarked editions, 2,159 provisional groupings, 89 unassigned items, 48 reference scopes without accepted matches and one L4-only edition. The 14 reviewed series contain 51 Tests, three ODIs and three T20 internationals. Broader two-team views may contain tournament fragments. No automatic promotion to a verified bilateral.
- The [1988 women's final and three men's leads](phase3c5c_acceptance.md#offline-identity-review) remain one L4 and three unresolved candidates. The Q10761906 to Q192202 identity hold and six context items persist. Zero independent L2 or L3. Apply all [3C.3 restrictions](phase3c3_acceptance.md), including the scoring holds, disputed identities, unidentified fielders and incomplete records. Keep IT20 separate and never infer ratification from numbering.

## Denominator evidence

Counts compare unique source matches with ICC fixture scopes. A benchmark verifies the indicated scope and count only. It cannot establish complete scorecards, complete deliveries or a roster of official career appearances. No independent enumeration of all worldwide fixtures exists.

| Reviewed edition | Observed / scheduled | Evidence and disposition |
| --- | --- | --- |
| [Women's ODI World Cup 2022](https://www.icc-cricket.com/media-releases/full-match-schedule-for-icc-womens-cricket-world-cup-2022-announced) | 31/31, 100% | 28 distinct league pairings and ordinals plus two semi-finals and a final. All 31 show play |
| [Men's ODI World Cup 2023](https://www.icc-cricket.com/media-releases/icc-mens-cricket-world-cup-2023-schedule-announced) | 39/48, 81.25% | 36 of 45 distinct league slots plus both semi-finals and final. Absent league ordinals 3, 9, 13, 16, 22, 30, 34, 39, 42. No new IDs assigned. Do not seek withheld data |

The [seven men's 1975–99 programmes](global_coverage.md#independent-benchmarks) sum to 202 entries and zero L1. Keep the historical 0% strictly as a programme comparison. The report leaves played-match percentages null because programme entries can include unplayed fixtures. The earlier 2023 broadcast link did not resolve during review. The ICC schedule above supplies the round-robin definition instead.

| Reviewed series | Observed / series length | Unrepresented positions and scope |
| --- | --- | --- |
| [Ashes 2002–03](https://images.icc-cricket.com/image/upload/prd/cgef9bt0m7weyu6wiktn.pdf#page=23) | 2/5, 40% | Tests 1–3. Held 64012 and 64013 |
| [Ashes 2005](https://www.icc-cricket.com/news/the-ultimate-test-series-the-windies-whitewash-of-england-vs-the-2005-ashes) | 4/5, 80% | Test 3. Held ordinals 1, 2, 4 and 5 |
| Ashes [2006–07](https://www.icc-cricket.com/news/steve-waugh-favours-australia-for-upcoming-ashes), [2017–18](https://www.icc-cricket.com/news/australia-coast-to-4-0-ashes-win) and [2023](https://www.icc-cricket.com/news/stokes-cummins-reflect-after-compelling-ashes-series-comes-to-thrilling-climax) | Each 5/5 | Confirmed positions 1–5 for each reviewed scope |
| [Women's Ashes 2023](https://www.icc-cricket.com/news/england-announce-squad-for-womens-ashes-t20i-series-x9867) | 7/7 | One Test plus three ODIs and three T20Is. Restart numbering by format. Keep [2019](https://www.icc-cricket.com/news/the-ashes-ultimate-guide-how-to-watch-on-icctv) provisional |
| Border-Gavaskar [2003–04](https://www.icc-cricket.com/news/australia-v-india-the-classics) and [2004–05](https://www.icc-cricket.com/news/all-the-numbers-ahead-of-the-crucial-india-australia-tests) | Each 2/4, 50% | Tests 2 and 3 in the first, 1 and 3 in the second |
| Border-Gavaskar [2007–08](https://www.icc-cricket.com/news/indian-test-team-to-be-selected-on-november-14), [2016–17, 2018–19, 2020–21 and 2022–23](https://www.icc-cricket.com/news/border-gavaskar-trophy-the-five-recent-test-series-between-india-and-australia) | Each 4/4 | IDs 291351 and 1062573 explain two apparent first-Test gaps under trophy-only labels. Exclude World Test Championship final 1358412 |
| [Border-Gavaskar 2024–25](https://www.icc-cricket.com/media-releases/australia-secure-world-test-championship-final-2025-qualification-with-series-win-over-india) | 5/5 | Five Test positions only. Keep limited-overs records outside the trophy |

The four incomplete historical series use played lengths. Original scheduled totals are unknown there. For complete series the observed and documented length agree. Count the 17 absent numbered slots across five disjoint reviewed scopes once. They remain leads for fixture reconciliation. No invented source IDs, no assumption of availability and no addition to the 2,934 omission rows or historical match-number estimates.

## Other edition evidence

- Use [men's](https://www.icc-cricket.com/news/icc-t20-world-cup-about) and [women's](https://www.icc-cricket.com/news/the-story-of-every-women-s-t20-world-cup-so-far) T20 histories for naming context, [Champions Trophy history](https://www.icc-cricket.com/news/icc-champions-trophy-history) for the early KnockOut name and [WTC history](https://www.icc-cricket.com/media-releases/the-icc-world-test-championship-the-story-so-far) for cycles. Final-only labels do not measure all WTC Tests.
- [Men's U19 history](https://www.icc-cricket.com/about/events/icc-events/icc-u19-cricket-world-cup) and [2026 schedule](https://www.icc-cricket.com/news/schedule-for-u19-men-s-cricket-world-cup-2026-unveiled), [women's U19 2025](https://www.icc-cricket.com/media-releases/broadcast-details-of-the-icc-u19-women-s-t20-world-cup-2025-announced). Each of those two schedules lists 41 games. No accepted local mapping. Leave percentages unknown.
- Check [men's qualifier history](https://www.icc-cricket.com/news/ten-teams-to-compete-at-the-10th-edition-of-the-icc-cwcq), [women's qualifiers](https://www.icc-cricket.com/news/a-look-back-at-previous-womens-cricket-world-cup-qualifiers), [2018 T20 qualifier](https://www.icc-cricket.com/media-releases/bangladesh-win-icc-womens-world-t20-qualifier-2018), [early Intercontinental Cup](https://www.icc-cricket.com/news/icc-intercontinental-cup-to-be-expanded-to-two-divisions-for-2009-10) and [later league cycles](https://www.icc-cricket.com/news/icc-world-cricket-league-and-intercontinental-cup-fixtures-announced). These support scope discovery. All unbenchmarked assignments remain provisional.

## Verification

- Used the [offline commands](../README.md#audit-competitions-offline). Build 48.39 s, 252,312 KiB peak RSS. Independent process replay with `--verify` 47.68 s, 252,532 KiB peak RSS. Both 87% CPU and identical report digest. Accepted report 21,506,770 bytes, 21,508,096 allocated. Including the two diagnostics, 64,393,216 allocated file bytes. No additional Bronze copies. Wikidata remains at 1,089,536 allocated bytes inside 16 MiB.
- Checkout about 4.6 GiB within 55 GiB. Available disk 90 GiB and RAM 4.4 GiB before the final run, above 20 and 2 GiB reserves. One worker, native Conda, ₹0.
- Verified 23,665 physical Cricsheet datasets, per-match digests, manifest associations, SQLite integrity, foreign keys and 11,904,372 deliveries. Sorted original acquisition and Bronze checksum listing retained SHA-256 `4ee54dc56d50eddc83813f90960ca7d7e443f456aa6d86399f17846b937b848b`. Wikidata offline verification reproduced the accepted digest.
- The first read exposed an innings without overs. Permit this only for a forfeited innings, count no inferred balls and check against indexed deliveries. A synthetic replay test hit the small temporary filesystem reserve and then a missing-directory exception. Simulate resources only in the fixture and assert refusal before initial publication. Production checks are unchanged.
- `CRICINTEL_TEST_HTTPS=1 .conda/cricintel/bin/python -I -m pytest -q` passed 368 tests in 14.54 s including 32 new cases. Pip check passed. All 34 installed Conda metadata hashes matched the manifest and the lock checksum matched.

## Remaining work

Only 16 of 2,313 scopes have a justified percentage. The 2,302 backlog keys cover the five incomplete comparisons and 2,297 scopes without a comparable denominator. Start from the edition key, follow the ID list and manifest links, then obtain permitted evidence for schedule changes, cancellations, actual play, team aliases and missing ordinals. Check [unlocated labels and permission holds](global_coverage.md#phase-3c5c-acquisition-backlog) separately. Confirming 100% by count does not release analytical holds. Phase 3C.6 requires separate approval. Publication is independent.

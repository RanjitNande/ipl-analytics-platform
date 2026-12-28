# Global coverage targets and catalogue evidence

## Calendar years acquired

**27 December 2026.** [Phase 3C.2](phase3c2_acceptance.md) retained 23,661 unique Cricsheet matches from 19 December 2001 through 21 December 2026. All 26 annual counts matched the [verified list](../configs/years.json). Each ID occurred in exactly one annual ZIP. Competition ZIPs contributed 477 identical repeats. The following figures group by first playing date, independent of the 51 displayed season labels. Fourteen years appear both as JSON numbers and strings, giving 65 distinct typed source values. Original types remain in the inventory.

| Year | Matches | Year | Matches | Year | Matches |
| --- | ---: | --- | ---: | --- | ---: |
| 2001 | 1 | 2010 | 288 | 2019 | 1,652 |
| 2002 | 5 | 2011 | 292 | 2020 | 728 |
| 2003 | 140 | 2012 | 431 | 2021 | 1,640 |
| 2004 | 96 | 2013 | 526 | 2022 | 2,012 |
| 2005 | 95 | 2014 | 863 | 2023 | 2,009 |
| 2006 | 168 | 2015 | 883 | 2024 | 2,441 |
| 2007 | 222 | 2016 | 1,032 | 2025 | 2,546 |
| 2008 | 221 | 2017 | 1,075 | 2026 | 2,714 |
| 2009 | 271 | 2018 | 1,310 | Total | 23,661 |

The 18,845 men's matches and 4,816 women's matches include 11,020 international and 12,641 club matches. The latter group has 7,507 domestic and 5,134 league paths. There are 406 distinct team labels including 113 international labels. Count composite teams, territorial sides, renames and aliases carefully. No country classification was inferred.

The [independent recount](phase3c3_acceptance.md#classification) separates 5,954 provider T20 internationals from 320 non-official internationals and 3,289 ODIs from 506 international ODM records. Retain the raw type alongside the browsing group. League paths reflect the reviewed event list. Other domestic paths can include competitions whose franchise status remains unknown.

### League paths

| League | Matches | League | Matches | League | Matches |
| --- | ---: | --- | ---: | --- | ---: |
| IPL | 1,243 | BBL | 670 | WBBL | 562 |
| BPL | 469 | CPL | 445 | The Hundred | 389 |
| PSL | 357 | ILT20 | 168 | LPL | 143 |
| SA20 | 130 | MLC | 109 | Women's Cricket Super League | 95 |
| Nepal Premier League | 94 | WPL | 88 | Mzansi Super League | 56 |
| FairBreak | 39 | Women's CPL | 33 | European T20 Premier League | 31 |
| Women's T20 Challenge | 13 | Total | 5,134 | | |

The 1,134 distinct event labels include tours, bilateral series, tournaments and sponsors. Another 89 matches lack an event name. Examples include 90 matches labelled ICC Champions Trophy and 80 labelled Asia Cup. There are 1,729 matches with “qualif” in the event label, case-insensitive. These searches cannot establish total qualifier coverage. Men's and women's World Cups and T20 World Cups have multiple source labels. Do not infer formal country status or merge competitions from similar spelling. Use the local report for the full label counts.

The [published coverage](https://cricsheet.org/coverage/) and [omissions](https://cricsheet.org/missing/) are incomplete. The snapshot does not include the 388 withheld matches. No independent complete fixture universe was available. See [acquisition methods](phase3c2_acceptance.md) for the count-based comparison.

## Historical gaps

**27 December 2026 · Phase 3C.4.** The [annual table](#calendar-years-acquired) measures the released Cricsheet snapshot. Its 23,661 canonical L1 records cover 100% of the listed annual count. No independent L2, L3 or L4 dataset has been imported. All 388 withheld matches stay outside scope. No worldwide denominator is known. See the [source matrix](historical_sources.md) for rights and access.

### Independent benchmarks

Use start dates and source match numbers within gender and format. Each counted number is distinct in its slice. Missing = expected minus held. Percentage = 100 × held / expected. Historical numbering is evidence for comparison, subject to corrections. Count differences do not identify every missing fixture or confer download rights.

| Scope | Expected | Held | Gap | Coverage |
| --- | ---: | ---: | ---: | ---: |
| Men's [first 2,000 Tests](https://www.icc-cricket.com/news/tests-take-fresh-guard-at-2000-not-out), through England–India at Lord's starting 21 July 2011 | 2,000 | 273 | 1,727 | 13.65% |
| [Women's ODIs through 12 October 2016](https://www.icc-cricket.com/news/south-africa-and-new-zealand-to-feature-in-1000th-womens-odi) | 999 | 84 | 915 | 8.41% |
| England women in that ODI window | 305 | 31 | 274 | 10.16% |
| New Zealand women in that window | 298 | 14 | 284 | 4.70% |
| Australia women in that window | 292 | 28 | 264 | 9.59% |
| Men's World Cup editions 1975–99, ICC programme totals below | 202 | 0 | 202 | 0% |
| [2022 women's World Cup](https://www.icc-cricket.com/media-releases/full-match-schedule-for-icc-womens-cricket-world-cup-2022-announced), New Zealand | 31 | 31 | 0 | 100% by count |
| [2023 men's World Cup](https://www.icc-cricket.com/media-releases/broadcast-details-for-the-icc-mens-cricket-world-cup-2023), India | 48 | 39 | 9 | 81.25% |

The first two disjoint windows yield **2,642 missing match numbers by count**. Local ranges are 1578–2000 and 589–999 with gaps. This is a research target. No additional unique match is guaranteed available for import. Never add team rows, a second provider's totals or missing lists to that target. For 2022 and 2023 use the exact ODI event labels `ICC Women's World Cup` and `ICC Cricket World Cup` respectively. Numbers span 1244–1274 and 4658–4705. The nine-record difference could overlap withholding. No attempt to recover withheld content is authorised.

ICC programme counts by edition are [1975](https://www.icc-cricket.com/tournaments/cricketworldcup/news/mens-cricket-world-cup-1975-overview) (15), [1979](https://www.icc-cricket.com/tournaments/cricketworldcup/news/mens-cricket-world-cup-1979-overview) (15), [1983](https://www.icc-cricket.com/tournaments/cricketworldcup/news/mens-cricket-world-cup-1983-overview) (27), [1987](https://www.icc-cricket.com/tournaments/cricketworldcup/news/mens-cricket-world-cup-1987-overview) (27), [1992](https://www.icc-cricket.com/tournaments/cricketworldcup/news/mens-cricket-world-cup-1992-overview) (39), [1996](https://www.icc-cricket.com/tournaments/cricketworldcup/news/mens-cricket-world-cup-1996-overview) (37), [1999](https://www.icc-cricket.com/tournaments/cricketworldcup/news/mens-cricket-world-cup-1999-overview) (42). Entire editions predate Bronze. Keep fixture slots separate from games played, including walkovers, abandonments and cancellations.

### Eras and identifiable omissions

- **Before 1877.** [Lincoln College Archive](https://lincoln.ox.ac.uk/blog/an-early-history-of-cricket-rediscovered-in-the-college-archive/) describes a 1598 legal record recalling schoolboys playing around 1550 in Guildford. Preserve the distinction between document date and approximate play date. [ICC history](https://www.icc-cricket.com/about/cricket/history-of-cricket/early-cricket) reports adult play in 1611, county names in 1709 and a women's match in Surrey in 1745. A reference to play does not establish a specific fixture. The [US–Canada game in 1844](https://www.icc-cricket.com/about/cricket/history-of-cricket/19th-century) and the [1859 Hoboken reference](https://www.loc.gov/item/99472667/) are early L4 leads. Never backdate official Test status.
- **1877–2000.** Zero local matches. Both [1877 Tests](https://www.icc-cricket.com/about/cricket/history-of-cricket/19th-century), the [first three women's Ashes Tests starting in 1934](https://www.cricket.com.au/womens-ashes/history), the [first ODI in Melbourne in 1971](https://www.icc-cricket.com/news/remembering-40-years-of-odi-cricket) and the [1973 women's World Cup](https://www.icc-cricket.com/media-releases/history-of-the-icc-women-s-cricket-world-cup) are absent. The [1,500th men's Test in 2000](https://www.icc-cricket.com/news/celebrating-test-crickets-history-with-interesting-facts) gives a lower bound within the first benchmark.
- **2001–09, 2010–19, 2020–26.** Held men/women respectively 1,199/20, 7,297/1,055 and 10,349/3,741. The [Cricsheet missing list](https://cricsheet.org/missing/) contains 756, 1,574 and 604 rows for those periods. Its tracking windows differ by competition. The catalogue cutoff is 21 December 2026.

Read each dated omission under its gender heading and compare the exact unordered team labels and start date to canonical matches. Of 2,934 rows, 2,932 distinct keys and zero exact local hits, two keys repeat (England–India women on 28 February 2007 and Central Districts–Wellington women on 27 December 2019). Treat these as leads. Aliases, date precision and doubleheaders can change the result. The page lists 98 men's and 15 women's Test rows and 322 men's and 561 women's ODI rows. These are separate from the independent benchmarks. T20I omissions are not comprehensively enumerated.

Annual omission rows, ordered within each interval, allow comparison with the annual acquisitions above.

| Years | Listed rows by start year |
| --- | --- |
| 2001–09 | 3, 28, 99, 127, 120, 89, 89, 97, 104 |
| 2010–19 | 127, 61, 106, 106, 119, 207, 244, 185, 213, 206 |
| 2020–26 | 5, 40, 96, 97, 184, 177, 5 |

### Formats and geography

| Source group | Men / women held | First year men / women | Main research gap |
| --- | ---: | --- | --- |
| Test | 909 / 25 | 2001 / 2003 | Earlier Tests and intermittent women's coverage |
| ODI | 2,660 / 629 | 2002 / 2007 | 1971 onward men, 1973 onward women |
| International T20 standard provider group | 3,697 / 2,257 | 2005 / 2009 | [England–New Zealand women in 2004](https://www.icc-cricket.com/news/the-world-cup-that-pioneered-womens-cricket), early associate tournaments |
| Non-official international IT20 | 240 / 80 | 2010 / 2013 | Separate from numbered T20. No promotion by team alone |
| International MDM and ODM | 17 / 0 and 476 / 30 | 2006 / unknown and 2010 / 2016 | Other representative cricket. Keep distinct from Test and ODI |
| Club MDM | 2,246 / 0 | 2012 / unknown | First-class lists, county, state and women's multi-day games |
| Club ODM | 1,264 / 327 | 2014 / 2020 | List A, domestic cups and historical lengths |
| Club T20 excluding Hundred | 7,135 / 1,280 | 2008 / 2015 | Domestic, discontinued leagues, local and emerging competitions |
| Hundred | 201 / 188 | 2021 / 2021 | Follow future seasons separately using five-ball sets |

The [ICC status change](https://www.icc-cricket.com/news/t20-international-cricket-drives-significant-growth-in-2019) matters for associate matches. Check both sides, date and applicable playing conditions. Keep official status unknown without sufficient evidence. First-class and List A similarly require evidence beyond duration.

Use team representation for country comparisons, separately from host country. Exact international appearances across genders include India 1,378, Australia 1,260, Canada 242, Brazil 64, Argentina 62, Nigeria 164, Rwanda 212, Uganda 299, Japan 130, Thailand 259, Nepal 389, Jersey 138, Vanuatu 114, Samoa 62 and Cook Islands 35. Each match contributes two appearances. The 113 team labels include territories and composites such as West Indies. Do not manufacture a country total, assume the home venue or infer associate status from today's membership. National denominators outside the named windows remain unknown.

### Competition priorities

Use the [league table](#league-paths) and [Cricsheet coverage windows](https://cricsheet.org/coverage/) together. IPL 1,243/1,243 and Hundred 389/389 leave no count gap in those windows. BBL 670/686, BPL 469/499, CPL 445/454 and PSL 357/359 show 16, 30, 9 and 2 potential gaps. Separate exact event labels from provider competition families. For example the exact County Championship label gives 750 while the provider groups 1,483. Resolve sponsor and division history before subtraction.

Prioritise leads from the missing list for Syed Mushtaq Ali Trophy (511), men's and women's Super Smash (298 and 160), CSA T20 Challenge (126), Sheffield Shield (99), County Championship (75), Plunket Shield (18) and Irish interprovincial T20 (13). T20 Blaze shows 11 missing rows despite a displayed 17/17. Keep the discrepancy open. For discontinued competitions retain original names including Mzansi Super League and Women's Cricket Super League.

No explicit U19 event label was identified. Verify [41 scheduled 2025 women's U19 fixtures](https://www.icc-cricket.com/media-releases/broadcast-details-of-the-icc-u19-women-s-t20-world-cup-2025-announced) separately. One Asian Cricket Council Women's Emerging Teams Cup record and 58 ICC Women's Emerging Nations Trophy records do not establish development coverage. T10, historical sides larger than eleven and unreviewed formats require their own rules. Discover every further franchise, qualifier and regional season by board, gender and era. The current league list is open-ended.

## Earlier catalogue snapshots

**26 December 2026 · [Multi-format pilot](phase3c1_acceptance.md).** The [official listing](https://cricsheet.org/downloads/) showed 23,661 released matches (4,816 women and 18,845 men), with 388 withheld. We verified 618 distinct local matches (277 women and 341 men). See the [complete year plan and overlapping views](phase3c2_plan.md) for the 26 years, six format groups, 41 club competitions and four events reviewed. These are planning views over overlapping data. Earlier figures below are dated observations.

**25 December 2026 · [Measured WPL pilot](phase3b_acceptance.md).** The [catalogue](https://cricsheet.org/downloads/) listed 23,661 released matches, up 15 from the earlier listing. Only the 88 WPL records were acquired. All four observed seasons had 22 matches. No inference about completeness outside this archive follows. The historical matrix below preserves its observation date.

**Public catalogue snapshot · 20 December 2026.** These are Cricsheet listings, not acquired records or verified season totals. No match or register file was downloaded. [Downloads](https://cricsheet.org/downloads/) lists **23,646** matches, including **4,813 women’s** and **18,833 men’s**. It separately identifies **388 withheld** involving Afghanistan or the Afghanistan Premier League. Respect the exclusion. The [coverage periods](https://cricsheet.org/coverage/) describe the provider's scope. [Missing fixtures](https://cricsheet.org/missing/) cover only selected types and periods.

Contains catalogue information from [Cricsheet](https://cricsheet.org/) under [ODC-By 1.0](https://opendatacommons.org/licenses/by/1-0/). CricIntel grouped the entries for planning. Use the [source review](data_sources.md) for rights and retrieval evidence.

## WPL season reconciliation

The following direct recount includes Super Overs. Legal balls are derived and wicket entries include retirements. See the [inventory definitions](data_dictionary.md#pilot-inventory).

| Season | Matches | Innings | Over records | Deliveries | Legal | Runs | Wicket entries |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 2022/23 | 22 | 44 | 817 | 4,999 | 4,856 | 6,541 | 259 |
| 2023/24 | 22 | 44 | 843 | 5,177 | 5,024 | 6,581 | 267 |
| 2024/25 | 22 | 46 | 851 | 5,230 | 5,049 | 7,042 | 288 |
| 2025/26 | 22 | 44 | 851 | 5,250 | 5,071 | 7,214 | 265 |

## International and format views

Counts below are listed matches. A dash means no separate value verified. Dates are the earliest month the provider says it supplies, which can differ from the earliest month checked. Archive views overlap. Never sum competition, event, team, country and format views together.

| Provider grouping | Women · count and start | Men · count and start |
| --- | --- | --- |
| Tests | 25 · Feb 2003 | 907 · Dec 2001 |
| ODIs | 626 · Jan 2007 | 2,656 · Jun 2002 |
| T20Is | 2,257 · Jun 2009 | 3,694 · Feb 2005 |
| Other international T20s | 80 · Jul 2013 | 240 · Jun 2010 |
| Other one-day matches | 357 · Jul 2016 | 1,740 · May 2010 |
| Other multi-day matches | — | 2,263 · Dec 2006 |
| ODI World Cup | 102 | 265 |
| T20 World Cup | 168 | 230 |

The men's World Cup rows separately flag 24 ODI and 29 T20 matches withheld. Country views include Canada (241), Botswana (137) and Argentina (62), evidence of coverage beyond the largest nations. Use dated membership data to classify associate status. Classify bilateral series, multilateral events and qualifiers from verified competition and fixture metadata.

The [year index](https://cricsheet.org/downloads/) spans **2001–2026**, including one match in 2001, 2,546 in 2025 and 2,699 in 2026 at observation. Calendar years are not seasons. A season can span years. Preserve its original label and verify editions from actual matches. No continuous history is assumed.

## Competition planning matrix

The names below are planning labels for catalogue entries. Month denotes earliest provided on the coverage page. Counts come from the download listing, which can change independently. Separate men’s and women’s rows where the provider splits a shared competition.

| Competition | Category | Listed matches | Earliest provided |
| --- | --- | ---: | --- |
| WPL · pilot | Women | 88 | Mar 2023 |
| WBBL | Women | 562 | Dec 2015 |
| WCPL | Women | 33 | Aug 2022 |
| The Hundred | Women | 188 | Jul 2021 |
| Super Smash | Women | 197 | Jan 2020 |
| Charlotte Edwards Cup | Women | 124 | Jun 2021 |
| Rachael Heyhoe Flint Trophy | Women | 189 | Aug 2020 |
| ECB One-Day Cup | Women | 130 | Apr 2025 |
| T20 Blast | Women | 112 | May 2025 |
| T20 Blaze | Women | 17 | Mar 2019 |
| Super 50 | Women | 8 | Jun 2022 |
| FairBreak Invitational | Women | 39 | May 2022 |
| Cricket Super League | Women | 95 | Jul 2016 |
| T20 Challenge | Women | 13 | May 2018 |
| IPL | Men | 1,243 | Apr 2008 |
| BBL | Men | 668 | Dec 2011 |
| PSL | Men | 357 | Feb 2016 |
| CPL | Men | 445 | Jul 2013 |
| BPL | Men | 469 | Feb 2012 |
| SA20 | Men | 130 | Jan 2023 |
| ILT20 | Men | 167 | Jan 2023 |
| MLC | Men | 109 | Jul 2023 |
| LPL | Men | 143 | Nov 2020 |
| The Hundred | Men | 201 | Jul 2021 |
| Nepal Premier League | Men | 94 | Nov 2024 |
| Super Smash | Men | 270 | Jan 2013 |
| Syed Mushtaq Ali Trophy | Men | 828 | Jan 2016 |
| County Championship | Men | 1,483 | Apr 2014 |
| T20 Blast | Men | 1,570 | May 2014 |
| One-Day Cup | Men | 887 | Jul 2014 |
| Sheffield Shield | Men | 227 | Mar 2017 |
| Australian One-Day Cup | Men | 127 | Feb 2021 |
| CSA T20 Challenge | Men | 314 | Feb 2012 |
| CSA Pro20 | Men | 6 | Sep 2026 |
| Major Clubs limited overs | Men | 160 | Jun 2024 |
| Major Clubs T20 | Men | 121 | May 2024 |
| Major League Tournament | Men | 134 | Dec 2024 |
| Plunket Shield | Men | 355 | Oct 2012 |
| Bob Willis Trophy | Men | 47 | Aug 2020 |
| Irish inter-provincial one-day cup | Men | 90 | May 2016 |
| Irish inter-provincial T20 trophy | Men | 111 | May 2016 |
| Mzansi Super League | Men | 56 | Nov 2018 |
| European T20 Premier League | Men | 31 | Aug 2026 |

## Gaps and discovery rules

- **Known missing examples.** The [provider's list](https://cricsheet.org/missing/) includes England–India on 14 January 2002 and India–South Africa on 19 March 2002 in women's Tests. Women's Super Smash was checked from December 2009 but supplied from January 2020. The gap alone gives no missing-match count.
- **No separate competition archive identified.** Ranji Trophy, Vijay Hazare Trophy, Duleep Trophy, Abu Dhabi T10 and Global T20 Canada need further authorised evidence. Check additional domestic competitions in Pakistan, Bangladesh, Sri Lanka and the West Indies independently. Verify historical sponsor names such as Marsh Cup before linking to Australia's one-day competition.
- **No separate event total verified.** Champions Trophy, World Test Championship, Asia Cup, Women's Asia Cup, ICC qualifiers and under-19 tournaments may be represented within broader files. Do not infer inclusion or absence until there is evidence. Apply appropriate youth-data safeguards. Verify format and playing conditions before accepting T10 or new variants.
- **Future discovery.** Record the current provider catalogue, identifiers, labels, dates and rights at each authorised run. Compare additions, removals and names against a dated alias table. Review ambiguous identities. Preserve discontinued competitions. Resolve overlapping files by source match ID and revision. A new name should require metadata review, not a new ingestion script.

## Reports after approved acquisition

1. Start from one accepted current revision per source match and an explicit release ID. Account separately for retrieved members, duplicates, superseded revisions, quarantined items, withheld entries and independently verified missing fixtures. Report gaps as unknown when a trustworthy fixture list is absent.
2. Group by stable competition and original season, then split by category, format and international, domestic or franchise classification. Keep unresolved classifications visible. Report first and last dates, distinct matches, innings, overs or sets, recorded and legal deliveries, runs, extras by type and wickets lost. Count unique players, teams, officials and venues at their own grain. Recompute distinct totals across groups.
3. Include global distinct competitions and seasons, source revisions and reconciliation counts. For each field at its native grain, report eligible rows, present valid values, missing, invalid, unknown and inapplicable cases. Calculate completeness only with a known positive eligible denominator. Record source, schema and rule versions. Keep the [preliminary field matrix](microdata_availability.md) separate from measured completeness.

## Preliminary competition inventory

The [3C.5A pilot](phase3c5a_acceptance.md) adds one L4 existence reference. The Cricsheet L1 counts and benchmarks above remain unchanged. The 1988 final falls within the time window of the 915 women's ODI gap. Do not subtract it without an official number or add it to overlapping team gaps.

The local report groups all 23,661 canonical starts by exact event label, season, gender, team type and provider match type. There are 1,135 label buckets including 89 matches under unlisted, and 2,598 groups. The 1,724 international groups with two observed team names are possible bilateral series across 805 labels. Names may split aliases or combine tours. Incomplete tournaments can appear bilateral. See `by_event_season` and `two_side_labels` for the individual rows. Counts include all supplied stages without certifying play or official status. Keep qualifiers, warm-ups and unofficial records out of official totals pending verification. There is no independent group-stage, knockout or warm-up census.

| ODI World Cup | Cricsheet matches by edition year using exact labels | Wikidata sample |
| --- | --- | --- |
| Men | 1975, 1979, 1983, 1987, 1992, 1996 and 1999 each zero. 2003 (49), 2007 (50), 2011 (49), 2015 (42), 2019 (36), 2023 (39) | 1987 edition and final, 1992 and 1996 finals. All three finals pending. Parent ID on hold |
| Women | 1973, 1978, 1982, 1988, 1993, 1997, 2000 and 2005 each zero. 2009 (1), 2013 (10), 2017 (30), 2022 (31), 2025 (30) | Parent, 1993 edition and corroborated 1988 final only |

Map seasons to tournament years. Men's labels are `ICC World Cup`, `ICC Cricket World Cup` and `World Cup`. Women's label is `ICC Women's World Cup`. A zero means no matching row. Do not infer complete editions from these counts or assign unlabeled matches.

| Other investigated scopes | Selected exact Cricsheet labels and counts | Wikidata evidence limits |
| --- | --- | --- |
| T20 World Cups and qualifiers | ICC World Twenty20 104, ICC Men's T20 World Cup 173, ICC Women's World Twenty20 21, ICC Women's T20 World Cup 122. ICC Cricket World Cup Qualifier 48, ICC Women's Cricket World Cup Qualifier 10 | Q979298 and Q17003598 are discovery leads only. Qualifying, regional and renamed events remain separate |
| ICC events and youth | ICC Champions Trophy 90, ICC World Test Championship 3. No clear Under-19 World Cup label for either gender | Q13578103 and 2008 youth lead Q4611227 need review. No women's youth fixture confirmed |
| Regional and discontinued | Asia Cup 80, Women's Asia Cup 52, Afro-Asia Cup 3 | Multiple titles and formats. No accepted fixture link |
| Tests, ODIs and T20 internationals of both genders | The Ashes 45, Women's Ashes 37, Border-Gavaskar Trophy 24 | Two series references including the 1998–99 tour. No series match enumeration. Test, ODI and T20I class hits alone cannot establish play |
| Multi-team and associate leads | Spain Triangular T20I Series 12, Bhutan Quadrangular T20I Series 9, Kenya Quadrangular Women's T20 Series 6 | No verified historical addition or dated membership inference |
| Domestic, franchise and shorter formats | County Championship 750, Indian Premier League 1,243, The Hundred Men's Competition 201, The Hundred Women's Competition 188 | IPL Q396412 discovery only. No confirmed new first-class, List A, T10 or other domestic match |

The targeted searches and ten structured responses are a sample. Search leads, parent links and series are excluded from fixture counts. No worldwide coverage percentage or absence claim follows.

## Phase 3C.5C acquisition backlog

**28 December 2026.** [Offline review](phase3c5c_acceptance.md) found no additional authorized records. Count each accepted match once at its deepest available independent evidence level. These counts exclude derived summaries, context entities and unconfirmed leads.

| Level | Added | Retained | Interpretation |
| --- | ---: | ---: | --- |
| L1 deliveries | 0 | 23,661 | Cricsheet canonical matches. Preserve all [3C.3 restrictions](phase3c3_acceptance.md) |
| L2 scorecard only | 0 | 0 | No independent complete cards cleared |
| L3 summary only | 0 | 0 | No independent summaries cleared |
| L4 reference only | 0 | 1 | Q96365120, 1988 women's final. Existence only, outside the canonical match index |

Three men's finals remain possible, six items remain context and no overlap was found with the four match candidates. No new overlap rate can be estimated from zero imports. The tournament ID hold continues. Keep official and non-official internationals, unknown status, warm-ups, age groups and development teams separate. No changes to disputed assignments, missing fielding credit or scoring holds.

### Resume conditions

Use the [source IDs and permission register](historical_sources.md#permission-register) and [existing edition inventory](#preliminary-competition-inventory). Every row is pending. Reopen only with separate approval, verified rights for the intended use and a changed release or new evidence. Prefer deliveries, complete cards, summaries and then corroborated references. Preserve the previous version and compare provider ID, revision and content hash before crediting additions.

| Scope and checkpoint | Source routes and evidence needed |
| --- | --- |
| 2001–26 annual history, 388 withheld | 01. Require a legitimate release signal, reviewed limits and new manifests. Compare changed members individually. No alternative search for withheld records |
| Men's Tests, Ashes, Border-Gavaskar and World Test Championship | 28 and 18 remain blocked. Seek numbered cards with series, ground and dates for the 1,727-number shortfall in the first 2,000 and separate later series rosters |
| Women's Tests since 1934 and first 999 women's ODIs | 06 and 18. Seek authoritative Ashes cards and numbered results for the 915-number ODI shortfall. Keep the 1988 L4 separate |
| Men's 1975–99 World Cups and women's editions from 1973 | 02 holds and official results needed. Reconcile 202 men's programme slots against played status. Require edition fixture lists, including group, knockout and final stages. See [three final decisions](phase3c5c_acceptance.md#offline-identity-review) |
| 2023 men's World Cup, other ODI and T20 World Cups, Champions Trophy and qualifiers | 01 or separately licensed official exports. Compare the nine-record 2023 count difference to published IDs and stages. Obtain separate qualifying and warm-up lists |
| International bilateral Tests, ODIs, T20Is and tri- or quadrangular series across genders | Seek sanctioned tour schedules and played results with series IDs, dated sides and official class. The 1,724 two-side groups remain provisional. Separate IT20 and unnumbered ODM |
| Asia Cup, associates, U19 World Cups, youth and A teams | 11 and 15 for regional leads. Require separate organizers' fixture IDs and squad classes for both genders and each age group |
| Domestic first-class, List A, women's regional cricket, franchise leagues, T10 and discontinued events | 07–09, 13–16. Obtain approval before outreach for season-level results. Require scoring rules, format support, dated names, actual play and archive rights before import |

All [benchmark differences](#independent-benchmarks) remain count comparisons. Do not sum them with team subsets or the 2,934 omission entries (2,932 comparison keys). No complete worldwide denominator is available.

## Phase 3C.5D competition inventory

28 December 2026 · [Reproduction and denominator evidence](phase3c5d_acceptance.md). Counts below are distinct L1 IDs within that view. The [earlier single-label examples](#preliminary-competition-inventory) remain useful for comparison. This pass adds aliases and series links without adding matches. Nulls in the [inventory](data_dictionary.md#competition-inventory) preserve uncertainty. A zero below means no linked L1 item.

The [final reconciliation](phase3c6_acceptance.md#competition-and-backlog) checked all six World Cup rows below against the linked L1 IDs. The 2,302 open scope keys include the five partial comparisons. Their 17 numbered leads may overlap provider and historical gaps. No combined missing-match count is supportable.

### World Cups and ICC events

| Scope | Edition year (L1 count), in chronological order |
| --- | --- |
| Men's ODI | 1975, 1979, 1983, 1987, 1992, 1996 and 1999 (0 each), 2003 (49), 2007 (50), 2011 (49), 2015 (42), 2019 (36), 2023 (39) |
| Women's ODI | 1973, 1978, 1982, 1988, 1993, 1997, 2000 and 2005 (0 each), 2009 (1), 2013 (10), 2017 (30), 2022 (31), 2025 (30) |
| Men's T20 | 2007 (26), 2009 (27), 2010 (25), 2012 (25), 2014 (32), 2016 (27), 2021 (40), 2022 (39), 2024 (44), 2026 (49) |
| Women's T20 | 2009 (2), 2010 (3), 2012 (16), 2014 (23), 2016 (23), 2018 (22), 2020 (21), 2023 (23), 2024 (23), 2026 (33) |
| Men's U19 | 1988 and every even year 1998–2026 (0 each) |
| Women's U19 T20 | 2023 and 2025 (0 each) |
| Champions Trophy including early KnockOut | 1998, 2000 and 2002 (0 each), 2004 (14), 2006 (21), 2009 (15), 2013 (15), 2017 (15), 2025 (10) |
| World Test Championship | 2019–21, 2021–23 and 2023–25 (one final each). Bilateral Tests keep their own series. No cycle percentage |
| Men's ODI qualifier | 1979, 1982, 1986, 1990, 1994, 1997, 2001 and 2005 (0 each), 2009 (2), 2014 (4), 2018 (26), 2023 (34) |
| Women's ODI qualifier | 2003 (0), 2008 (3), 2011 (0), 2017 (30), 2021 (10), 2025 (15) |
| Men's global T20 qualifier | 2008 (3), 2010 (4), 2012 (6), 2013 (54), 2015 (36), 2019 (51), 2022 (20 labelled A and 19 with no letter) |
| Women's global T20 qualifier | 2013 (11), 2015 (16), 2018 (19), 2019 (17), 2022 (19), 2024 (23), 2026 (29) |
| Intercontinental Cup | 2004 (0), 2005 (0), 2006–07 (1), 2007–08 (2), 2009–10 (0), 2011–13 (3), 2015–17 (9) |
| World Cricket League Championship | 2011–13 (25), 2015–17 (36). Retain individual divisions and regional qualifiers separately |

World T20 aliases account for 31 additional label hits in 2014 and 26 in 2016 for men, plus 23 in each edition for women. The 2018 women's qualifier used the shorter label ICC Women's T20 Qualifier. These are reclassifications of existing records. The regional and qualification search view contains 137 candidate scopes across 1,869 IDs, some outside ICC events. Preserve the original official categories inside qualifiers. Other indexed labels include the Intercontinental Shield, Women's Emerging Nations Trophy, World XI tours, Afro-Asia Cup, League 2 and Super League.

### International series

| Provider type | International IDs | Earlier two-side groups | IDs in those groups |
| --- | ---: | ---: | ---: |
| Test | 934 | 394 | 915 |
| ODI | 3,289 | 613 | 1,913 |
| T20, standard international category | 5,954 | 694 | 2,030 |
| IT20, non-official | 320 | 6 | 9 |
| ODM | 506 | 9 | 14 |
| MDM | 17 | 8 | 8 |
| Total | 11,020 | 1,724 | 4,889 |

The 1,724 groups are a subset of the original 2,598 partitions. After grouping formats and label variants, 1,368 named international scopes show two sides. This filter also catches single finals and incomplete tournaments. The 92 triangular, tri-series and quadrangular label leads contain 581 matches. Use exact team labels and dates to investigate associate tours. Team labels alone cannot establish membership status or historical national identities.

The Ashes family covers 61 Tests across 13 seasons. Women's Ashes covers 44 matches in eight seasons. Keep July 2019 provisional because ODI 1168024 lacks an event ordinal. Border-Gavaskar covers 47 Tests across 13 seasons, including only the reviewed Test slices of mixed tours. The 2023 World Test Championship final stays separate. Men's Asia Cup labels yield 96 matches in ten seasons and women's labels 75 in seven. East Asia and Rising Stars remain distinct. See the [reviewed series](phase3c5d_acceptance.md#denominator-evidence) before making completeness claims.

### Domestic and league coverage

The domestic view has 33 competition families and 161 season scopes with 7,507 matches (2,246 MDM, 1,591 ODM, 3,670 T20). County Championship sponsor labels combine to 1,483 and Sheffield Shield labels to 227. Syed Mushtaq Ali Trophy contributes 828. No exact label was found for Ranji, Duleep or Vijay Hazare. Do not infer first-class or List A status from duration alone.

The league view has 21 families and 141 season scopes with 5,134 matches. IPL 1,243, WPL 88, BBL 670, WBBL 562, PSL 357, CPL 445, WCPL 33, BPL 469, SA20 130, ILT20 168 and MLC 109 are label-based counts. The Hundred retains 201 men's and 188 women's records under its own rules. These counts use the local event fields rather than provider menu totals. No supported T10 coverage. Other examples include Nepal Premier League, Mzansi Super League, FairBreak and Women's Cricket Super League. All source labels, season bounds and teams are available in the private report.

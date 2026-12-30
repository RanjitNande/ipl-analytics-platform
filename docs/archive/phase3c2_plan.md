# 3C.2 · Archive choices and estimates

[Audit archive](README.md) · [Current status](../project_progress.md)

**Planning only, 26 December 2026.** Contains catalogue information from [Cricsheet](https://cricsheet.org/downloads/) under [ODC-By 1.0](https://opendatacommons.org/licenses/by/1-0/).

Retain the source link, licence, README and attribution for each archive. CricIntel calculated the estimates. See the [Phase 3C.1 evidence](phase3c1_acceptance.md) for actual downloads.

## Batch order and limits

1. Recheck rights, listing dates, direct URLs, sizes, archive layout, schema and available resources. Verify the existing WPL, Hundred, 2001 and 2003 records first. Reuse unchanged inputs. No refresh is implied. The [coverage periods](https://cricsheet.org/coverage/) and [missing list](https://cricsheet.org/missing/) are partial. The 23,661 released matches (4,816 women, 18,845 men) exclude 388 withheld matches. Respect withholding. Do not infer universal coverage or try alternative routes to those records.
2. After approval, process 2002, then 2004–2026 in ascending order. One calendar-year ZIP per batch, one worker, checkpoint after each verified batch. Review the oldest seasons first. Inspect the first instance of each new format and competition before expanding its validation. Keep original seasons across year boundaries. Track associate and national status only with dated evidence.
3. The 26 listed years sum to 23,661. Equality does not prove disjoint membership. Expect overlaps with all four pilots, especially WPL in 2023–26 and The Hundred in 2021–26. Never add format, club, event or team views to year totals. Use alternate archives only for individually reviewed coverage gaps or bounded repairs. The combined all-match archive remains blocked.
4. Compare every listed count with the actual ZIP membership. Reconcile provider plus match ID, all archive references, revision and SHA-256 using the [history rules](../manifests.md#history-inventory). Retain raw versions. Exclude unresolved conflicts. Report accepted, warning, unsupported, invalid and quarantined counts, overlaps, unique IDs and changes by competition, source season, gender and format. Reconcile delivery totals separately from official innings scores. Investigate withdrawals and delayed additions with overlapping recent-added windows and periodic yearly comparisons.
5. Revalidate cached bytes against manifests and ZIP checks. Recover completed files by digest. Restart interrupted transfers from zero, isolate suspect files, rebuild missing members from the original ZIP, then verify before advancing. Before the larger run, use a bounded on-disk index or partition the current in-memory reconciliation and test restart across batches. Store one readable extraction per distinct member version and retain a membership link for every observation.

## Storage forecast

The ratios of the three new archives vary. Their weighted measured expansion was 23.90×. The plan uses 24× compressed bytes for rough comparisons only. The 24 remaining years total 150,329,642 compressed bytes.

Budget about 3.36 GiB expanded plus 143.37 MiB compressed, approximately 3.50 GiB together before deduplication, filesystems, inventory, quarantine and versions. The largest year estimate is 354.04 MiB.

These estimates are neither admission checks nor guaranteed maxima.

Measure actual output while enforcing the 2 GiB ZIP limit, member and ratio caps. Account for existing storage, directory blocks, archives, manifests, prior releases, temporary files, retained failures and recovery space within 55 GiB.

Reserve 20 GiB free disk and 2 GiB available RAM beyond the worker. Stop on any insufficient allowance. Split only through approved, verified smaller archives. Do not increase limits.

## Verified archive menu

The links below are the exact official JSON endpoints observed in the HTML listing. Source IDs are the linked keys. All HEAD responses returned 200 and ZIP MIME type. Times are UTC on 26 December 2026. Counts and sizes may change.

Only the three approved additions were fetched in Phase 3C.1. These tables confer no execution permission.

### Calendar years

| Source | Group | Listed | Women | Men | ZIP bytes | Estimated MiB expanded | HEAD UTC |
| --- | --- | ---: | ---: | ---: | ---: | ---: | --- |
| [cricsheet-2001](https://cricsheet.org/downloads/2001_json.zip) | 2001 | 1 | 0 | 1 | 20,715 | 0.47 | 07:14:10 |
| [cricsheet-2002](https://cricsheet.org/downloads/2002_json.zip) | 2002 | 5 | 0 | 5 | 66,029 | 1.51 | 07:14:15 |
| [cricsheet-2003](https://cricsheet.org/downloads/2003_json.zip) | 2003 | 140 | 1 | 139 | 1,197,537 | 27.41 | 07:14:12 |
| [cricsheet-2004](https://cricsheet.org/downloads/2004_json.zip) | 2004 | 96 | 0 | 96 | 852,537 | 19.51 | 07:14:17 |
| [cricsheet-2005](https://cricsheet.org/downloads/2005_json.zip) | 2005 | 95 | 1 | 94 | 903,012 | 20.67 | 07:14:19 |
| [cricsheet-2006](https://cricsheet.org/downloads/2006_json.zip) | 2006 | 168 | 1 | 167 | 1,664,169 | 38.09 | 07:14:20 |
| [cricsheet-2007](https://cricsheet.org/downloads/2007_json.zip) | 2007 | 222 | 3 | 219 | 1,788,923 | 40.95 | 07:14:22 |
| [cricsheet-2008](https://cricsheet.org/downloads/2008_json.zip) | 2008 | 221 | 6 | 215 | 1,827,109 | 41.82 | 07:14:24 |
| [cricsheet-2009](https://cricsheet.org/downloads/2009_json.zip) | 2009 | 271 | 8 | 263 | 2,115,373 | 48.42 | 07:14:26 |
| [cricsheet-2010](https://cricsheet.org/downloads/2010_json.zip) | 2010 | 288 | 4 | 284 | 2,186,790 | 50.05 | 07:14:27 |
| [cricsheet-2011](https://cricsheet.org/downloads/2011_json.zip) | 2011 | 292 | 6 | 286 | 2,236,924 | 51.20 | 07:14:29 |
| [cricsheet-2012](https://cricsheet.org/downloads/2012_json.zip) | 2012 | 431 | 39 | 392 | 2,913,469 | 66.68 | 07:14:31 |
| [cricsheet-2013](https://cricsheet.org/downloads/2013_json.zip) | 2013 | 526 | 52 | 474 | 3,560,008 | 81.48 | 07:14:33 |
| [cricsheet-2014](https://cricsheet.org/downloads/2014_json.zip) | 2014 | 863 | 67 | 796 | 6,715,722 | 153.71 | 07:14:35 |
| [cricsheet-2015](https://cricsheet.org/downloads/2015_json.zip) | 2015 | 883 | 53 | 830 | 6,949,302 | 159.06 | 07:14:36 |
| [cricsheet-2016](https://cricsheet.org/downloads/2016_json.zip) | 2016 | 1,032 | 102 | 930 | 7,657,911 | 175.28 | 07:14:38 |
| [cricsheet-2017](https://cricsheet.org/downloads/2017_json.zip) | 2017 | 1,075 | 196 | 879 | 7,731,001 | 176.95 | 07:14:40 |
| [cricsheet-2018](https://cricsheet.org/downloads/2018_json.zip) | 2018 | 1,310 | 242 | 1,068 | 8,419,505 | 192.71 | 07:14:42 |
| [cricsheet-2019](https://cricsheet.org/downloads/2019_json.zip) | 2019 | 1,652 | 294 | 1,358 | 9,738,265 | 222.89 | 07:14:43 |
| [cricsheet-2020](https://cricsheet.org/downloads/2020_json.zip) | 2020 | 728 | 154 | 574 | 4,504,725 | 103.10 | 07:14:45 |
| [cricsheet-2021](https://cricsheet.org/downloads/2021_json.zip) | 2021 | 1,640 | 344 | 1,296 | 9,927,854 | 227.23 | 07:14:47 |
| [cricsheet-2022](https://cricsheet.org/downloads/2022_json.zip) | 2022 | 2,012 | 496 | 1,516 | 12,300,656 | 281.54 | 07:14:49 |
| [cricsheet-2023](https://cricsheet.org/downloads/2023_json.zip) | 2023 | 2,009 | 559 | 1,450 | 11,831,691 | 270.81 | 07:14:50 |
| [cricsheet-2024](https://cricsheet.org/downloads/2024_json.zip) | 2024 | 2,441 | 651 | 1,790 | 13,822,710 | 316.38 | 07:14:52 |
| [cricsheet-2025](https://cricsheet.org/downloads/2025_json.zip) | 2025 | 2,546 | 760 | 1,786 | 15,147,648 | 346.70 | 07:14:54 |
| [cricsheet-2026](https://cricsheet.org/downloads/2026_json.zip) | 2026 | 2,714 | 777 | 1,937 | 15,468,309 | 354.04 | 07:14:56 |

### Format alternatives

| Source | Group | Listed | Women | Men | ZIP bytes | Estimated MiB expanded | HEAD UTC |
| --- | --- | ---: | ---: | ---: | ---: | ---: | --- |
| [cricsheet-tests](https://cricsheet.org/downloads/tests_json.zip) | Test matches | 934 | 25 | 909 | 17,610,458 | 403.07 | 07:14:57 |
| [cricsheet-mdms](https://cricsheet.org/downloads/mdms_json.zip) | Multi-day matches | 2,263 | 0 | 2,263 | 37,201,408 | 851.47 | 07:14:59 |
| [cricsheet-odis](https://cricsheet.org/downloads/odis_json.zip) | One-day internationals | 3,289 | 629 | 2,660 | 22,264,327 | 509.59 | 07:15:01 |
| [cricsheet-odms](https://cricsheet.org/downloads/odms_json.zip) | One-day matches | 2,097 | 357 | 1,740 | 13,631,870 | 312.01 | 07:15:02 |
| [cricsheet-t20s](https://cricsheet.org/downloads/t20s_json.zip) | T20 internationals | 5,954 | 2,257 | 3,697 | 23,748,125 | 543.55 | 07:15:04 |
| [cricsheet-it20s](https://cricsheet.org/downloads/it20s_json.zip) | Non-official T20 internationals | 320 | 80 | 240 | 1,263,915 | 28.93 | 07:15:06 |

### Club competition alternatives

| Source | Group | Listed | Women | Men | ZIP bytes | Estimated MiB expanded | HEAD UTC |
| --- | --- | ---: | ---: | ---: | ---: | ---: | --- |
| [cricsheet-bbl](https://cricsheet.org/downloads/bbl_json.zip) | Big Bash League | 670 | 0 | 670 | 2,753,982 | 63.03 | 07:15:08 |
| [cricsheet-blz](https://cricsheet.org/downloads/blz_json.zip) | T20 Blaze | 17 | 17 | 0 | 70,640 | 1.62 | 07:15:09 |
| [cricsheet-bpl](https://cricsheet.org/downloads/bpl_json.zip) | Bangladesh Premier League | 469 | 0 | 469 | 2,001,357 | 45.81 | 07:15:11 |
| [cricsheet-bwt](https://cricsheet.org/downloads/bwt_json.zip) | Bob Willis Trophy | 47 | 0 | 47 | 720,249 | 16.49 | 07:15:13 |
| [cricsheet-cch](https://cricsheet.org/downloads/cch_json.zip) | County Championship | 1,483 | 0 | 1,483 | 24,236,367 | 554.73 | 07:15:14 |
| [cricsheet-cec](https://cricsheet.org/downloads/cec_json.zip) | Charlotte Edwards Cup | 124 | 124 | 0 | 501,953 | 11.49 | 07:15:16 |
| [cricsheet-cpl](https://cricsheet.org/downloads/cpl_json.zip) | Caribbean Premier League | 445 | 0 | 445 | 1,840,153 | 42.12 | 07:15:18 |
| [cricsheet-ctc](https://cricsheet.org/downloads/ctc_json.zip) | CSA T20 Challenge | 314 | 0 | 314 | 1,255,675 | 28.74 | 07:15:19 |
| [cricsheet-etpl](https://cricsheet.org/downloads/etpl_json.zip) | European T20 Premier League | 31 | 0 | 31 | 133,317 | 3.05 | 07:15:21 |
| [cricsheet-frb](https://cricsheet.org/downloads/frb_json.zip) | FairBreak Invitational Tournament | 39 | 39 | 0 | 163,998 | 3.75 | 07:15:23 |
| [cricsheet-hnd](https://cricsheet.org/downloads/hnd_json.zip) | The Hundred | 389 | 188 | 201 | 1,474,297 | 33.74 | 07:14:13 |
| [cricsheet-ilt](https://cricsheet.org/downloads/ilt_json.zip) | International League T20 | 168 | 0 | 168 | 736,874 | 16.87 | 07:15:24 |
| [cricsheet-ipl](https://cricsheet.org/downloads/ipl_json.zip) | Indian Premier League | 1,243 | 0 | 1,243 | 5,214,168 | 119.34 | 07:15:26 |
| [cricsheet-ipo](https://cricsheet.org/downloads/ipo_json.zip) | Cricket Ireland Inter-Provincial Limited Over Cup | 90 | 0 | 90 | 579,485 | 13.26 | 07:15:28 |
| [cricsheet-ipt](https://cricsheet.org/downloads/ipt_json.zip) | Cricket Ireland Inter-Provincial Twenty20 Trophy | 111 | 0 | 111 | 436,213 | 9.98 | 07:15:30 |
| [cricsheet-lpl](https://cricsheet.org/downloads/lpl_json.zip) | Lanka Premier League | 143 | 0 | 143 | 618,151 | 14.15 | 07:15:32 |
| [cricsheet-mcl](https://cricsheet.org/downloads/mcl_json.zip) | Major Clubs Limited Over Tournament | 160 | 0 | 160 | 1,003,471 | 22.97 | 07:15:34 |
| [cricsheet-mct](https://cricsheet.org/downloads/mct_json.zip) | Major Clubs T20 Tournament | 121 | 0 | 121 | 464,803 | 10.64 | 07:15:36 |
| [cricsheet-mlc](https://cricsheet.org/downloads/mlc_json.zip) | Major League Cricket | 109 | 0 | 109 | 467,530 | 10.70 | 07:15:37 |
| [cricsheet-mlt](https://cricsheet.org/downloads/mlt_json.zip) | Major League Tournament | 134 | 0 | 134 | 1,857,617 | 42.52 | 07:15:39 |
| [cricsheet-msl](https://cricsheet.org/downloads/msl_json.zip) | Mzansi Super League | 56 | 0 | 56 | 231,237 | 5.29 | 07:15:41 |
| [cricsheet-npl](https://cricsheet.org/downloads/npl_json.zip) | Nepal Premier League | 94 | 0 | 94 | 400,066 | 9.16 | 07:15:42 |
| [cricsheet-ntb](https://cricsheet.org/downloads/ntb_json.zip) | T20 Blast | 1,570 | 0 | 1,570 | 6,235,442 | 142.72 | 07:15:44 |
| [cricsheet-odc](https://cricsheet.org/downloads/odc_json.zip) | One-Day Cup (Australia) | 127 | 0 | 127 | 835,261 | 19.12 | 07:15:46 |
| [cricsheet-pks](https://cricsheet.org/downloads/pks_json.zip) | Plunket Shield | 355 | 0 | 355 | 6,125,014 | 140.19 | 07:15:48 |
| [cricsheet-pro20](https://cricsheet.org/downloads/pro20_json.zip) | CSA Pro20 | 6 | 0 | 6 | 29,875 | 0.68 | 07:15:50 |
| [cricsheet-psl](https://cricsheet.org/downloads/psl_json.zip) | Pakistan Super League | 357 | 0 | 357 | 1,510,092 | 34.56 | 07:15:51 |
| [cricsheet-rhf](https://cricsheet.org/downloads/rhf_json.zip) | Rachael Heyhoe Flint Trophy | 189 | 189 | 0 | 1,253,695 | 28.69 | 07:15:53 |
| [cricsheet-rlc](https://cricsheet.org/downloads/rlc_json.zip) | One-Day Cup | 887 | 0 | 887 | 5,841,579 | 133.70 | 07:15:55 |
| [cricsheet-sat](https://cricsheet.org/downloads/sat_json.zip) | SA20 | 130 | 0 | 130 | 533,101 | 12.20 | 07:15:56 |
| [cricsheet-sft](https://cricsheet.org/downloads/sft_json.zip) | Super 50 | 8 | 8 | 0 | 46,557 | 1.07 | 07:15:58 |
| [cricsheet-sma](https://cricsheet.org/downloads/sma_json.zip) | Syed Mushtaq Ali Trophy | 828 | 0 | 828 | 3,266,677 | 74.77 | 07:16:00 |
| [cricsheet-ssh](https://cricsheet.org/downloads/ssh_json.zip) | Sheffield Shield | 227 | 0 | 227 | 3,999,612 | 91.54 | 07:16:02 |
| [cricsheet-ssm](https://cricsheet.org/downloads/ssm_json.zip) | Super Smash | 467 | 197 | 270 | 1,862,459 | 42.63 | 07:16:03 |
| [cricsheet-wbb](https://cricsheet.org/downloads/wbb_json.zip) | Women's Big Bash League | 562 | 562 | 0 | 2,246,444 | 51.42 | 07:16:05 |
| [cricsheet-wcl](https://cricsheet.org/downloads/wcl_json.zip) | Women's Caribbean Premier League | 33 | 33 | 0 | 143,554 | 3.29 | 07:16:07 |
| [cricsheet-wod](https://cricsheet.org/downloads/wod_json.zip) | ECB Women's One-Day Cup | 130 | 130 | 0 | 860,612 | 19.70 | 07:16:09 |
| [cricsheet-wpl](https://cricsheet.org/downloads/wpl_json.zip) | Women's Premier League | 88 | 88 | 0 | 373,336 | 8.54 | 07:16:10 |
| [cricsheet-wsl](https://cricsheet.org/downloads/wsl_json.zip) | Women's Cricket Super League | 95 | 95 | 0 | 378,016 | 8.65 | 07:16:12 |
| [cricsheet-wtb](https://cricsheet.org/downloads/wtb_json.zip) | Women's T20 Blast | 112 | 112 | 0 | 449,827 | 10.30 | 07:16:14 |
| [cricsheet-wtc](https://cricsheet.org/downloads/wtc_json.zip) | Women's T20 Challenge | 13 | 13 | 0 | 61,214 | 1.40 | 07:16:15 |

### Event alternatives

| Source | Group | Listed | Women | Men | ZIP bytes | Estimated MiB expanded | HEAD UTC |
| --- | --- | ---: | ---: | ---: | ---: | ---: | --- |
| [cricsheet-icc_mens_cricket_world_cup](https://cricsheet.org/downloads/icc_mens_cricket_world_cup_json.zip) | ICC Men's Cricket World Cup | 265 | 0 | 265 | 1,824,679 | 41.76 | 07:16:17 |
| [cricsheet-icc_mens_t20_world_cup](https://cricsheet.org/downloads/icc_mens_t20_world_cup_json.zip) | ICC Men's T20 World Cup | 230 | 0 | 230 | 957,171 | 21.91 | 07:16:19 |
| [cricsheet-icc_womens_cricket_world_cup](https://cricsheet.org/downloads/icc_womens_cricket_world_cup_json.zip) | ICC Women's Cricket World Cup | 102 | 102 | 0 | 684,731 | 15.67 | 07:16:20 |
| [cricsheet-icc_womens_t20_world_cup](https://cricsheet.org/downloads/icc_womens_t20_world_cup_json.zip) | ICC Women's T20 World Cup | 168 | 168 | 0 | 704,587 | 16.13 | 07:16:22 |

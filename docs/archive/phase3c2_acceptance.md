# 3C.2 · Calendar-year acquisition

[Audit archive](README.md) · [Current status](../project_progress.md)

**26–27 December 2026 · Native Ubuntu.** Started from clean `main` matching GitHub at `a40911086b436a3631c436cf0dc9be8414ef8327`. The scope covers historical JSON and the existing Register. Publication, Phase 3C.3, photography and warehouse work require separate approval.

## Catalogue and scope

Contains data from [Cricsheet](https://cricsheet.org/downloads/) under [ODC-By 1.0](https://opendatacommons.org/licenses/by/1-0/). CricIntel generated these summaries.

The [reviewed list](../../configs/years.json) records official year URLs, listing counts, byte ceilings, modification dates and UTC verification times. Rechecked [source terms and coverage](source_checks.md#calendar-year-acquisition) on 26 December.

The listing remained byte-identical on 27 December. The 26 years totalled 23,661 released matches, including 4,816 women and 18,845 men. Another 388 were withheld.

All 26 year ZIPs were available. Reused the 2001 and 2003 ZIPs after matching headers and hashes. Retained the WPL, Hundred and four Register inputs. Retrieved 24 new ZIPs in order.

Preserved the original ZIPs, notices, filenames, SHA-256 digests and per-observation manifests under `data/downloads/`. No combined archive, substitute competition download, Register refresh or photograph request occurred.

## Coverage

Reconciled **24,138 archive memberships, 23,661 distinct versions and 23,661 unique provider IDs**. There were 23,043 additions to the original 618. Every year ZIP matched its listed count and all dates started in the assigned year.

One match ran from 31 December 2013 to 4 January 2014 and retained season `2013/14` in the 2013 archive. Each of the 88 WPL and 389 Hundred members was also present in one year ZIP with identical content.

There were no cross-year duplicate IDs, competing versions, unresolved revisions or missing annual endpoints. The comparison to the external listing is count-based.

We have exact evidence for acquired archive memberships, without an independent provider-wide ID list. No additional overlapping download was justified.

The [year and competition table](../global_coverage.md#calendar-years-acquired) covers 18,845 men's and 4,816 women's matches, 11,020 international, 7,507 domestic and 5,134 league matches. Source schema 1.3.0 was observed throughout.

Revisions 1–7 occurred 677, 17,676, 4,497, 718, 75, 15 and 3 times respectively.

| Format or routing group | Matches | Source breakdown |
| --- | ---: | --- |
| Tests | 934 | International |
| Multi-day | 2,263 | MDM, including 2,246 club and 17 international |
| ODI | 3,289 | International |
| Other one-day | 2,097 | ODM, including 1,591 club and 506 international |
| International T20 | 6,274 | 5,954 T20 and 320 IT20, retained separately in source metadata |
| Other club T20 | 8,415 | Excludes The Hundred |
| The Hundred | 389 | T20 source records organised by event, 201 men and 188 women |

The [validator](../../src/data_collection/formats.py) handled all these real formats. The routing group does not imply official status for non-official internationals. Unreviewed types such as T10 remain unsupported.

The final selection contains 18,706 valid and 4,955 valid with warnings. Unsupported, structurally invalid, conflicting revision and quarantined counts are all zero. Four physical CSVs accompany 23,661 read-only JSON files.

**Corrections.** International T20 labels now route to `international/t20i/` without losing their original types. Twenty-five West Indies filenames use `wi_` plus six digits. The validator retains that exact namespace for filenames and event keys.

Preserve unnamed substitutes and explicitly zero leg-byes with warnings. Keep mismatched totals invalid. Two matches list the same identity on both sides.

Preserve the recorded events and flag the assignments in `ambiguous_roster_ids` for exclusion from player attribution.

**Open warnings.** Warning groups overlap. They include 2,852 matches with declared source gaps, 1,052 with adjusted results, 579 with recorded miscounts, 502 incomplete or without a result, 393 with unnamed substitutes, 347 with numeric text in miscount counts and four with zero leg-byes.

One innings references a miscount at over 102 despite having 67 overs. A different match has a seven-legal-ball over with no recorded miscount. Neither was rewritten. Review affected metrics before analytics.

The [microdata recount](../microdata_availability.md#phase-3c2-observations) includes 52,328 innings, 1,953,501 overs or sets, 11,904,372 recorded deliveries, 11,635,520 derived legal balls, 9,635,554 delivery runs and 365,151 wicket entries.

Delivery identity uses match ID, revision and three array positions in the Cricsheet namespace.

The Register resolved all 14,137 distinct roster IDs, 14,197 participant IDs, 1,579 official IDs and 550 venue IDs. No supplied ID in those groups was unresolved. These groups can overlap. The two disputed IDs also occur in undisputed matches.

Of the referenced labels, 211 people labels map to multiple IDs across matches, compared with zero for venues. A shared label is insufficient evidence to merge records. Unnamed substitutes remain unattributed.

The [offline report](../commands.md#calendar-year-history) is stored locally at `data/reports/coverage.json` (SHA-256 `4fab9a0587119c68b28f6d6ca0a79ede7c0b2fc0cf2a1d7d1a5c4cfafcfa7b73`).

## Pilot preservation

Independent Python ZIP and CSV reads reproduced 618 pilot matches, 1,268 innings, 35,698 overs or sets, 204,420 events, 198,258 legal balls, 199,007 delivery runs, 7,977 wicket entries, 925 roster IDs and 67 venue IDs.

The 618 existing JSON files and four Register CSVs remained at the same paths. The original inventory digests matched the [Phase 3B report](phase3b_acceptance.md) and [Phase 3C.1 report](phase3c1_acceptance.md).

The separate WPL recount reproduced 88 matches, 178 innings, 3,362 overs, 20,656 deliveries, 20,000 legal balls, 27,378 runs, 136 roster players, 137 participants and six venues. All 739 previous files were accounted for.

The Register snapshot still has 19,066 people and 598 venues. The [alias-count discrepancy](phase3b_acceptance.md#identity-and-remaining-gaps) remains unresolved.

## Scalability and recovery

The pilot accumulated every record in memory and rebuilt its report per invocation. The [year runner](../../scripts/acquire_years.py) keeps the small pilot baseline and processes one ZIP at a time.

It stores decisions in [global.sqlite](../manifests.md#calendar-year-index) with an 8 MiB page cache and one transaction per observation. The archive remains recoverable independently of the database.

The older JSON inventories apply only to their original scopes. The unversioned diagnostic report is never selected.

Before retrieval, an isolated run processed 24 synthetic ZIPs with 24,000 matches and 5,760,000 delivery events in 87.76 s at 61% CPU and 50,680 KiB peak RSS.

Verified physical membership, archive counts, rollback after process exit, interruption before checkpoint, competing payloads at equal revision, duplicate execution, symlink refusal and storage failures. A concurrent temporary-file change coincided with a failed Bronze check.

The isolated check passed. A later file lookup failed after 2014. The storage guard now retries a full measurement up to three times if a path disappears, then stops. The triggering pathname was not recorded.

The first batch survived a session interruption. The next run verified cached inputs with no further requests for completed years. After correcting validation, preserved superseded indexes privately outside the managed tree and rebuilt from original objects.

Reclassified only new files, including 174 early international T20 records and the 2018 Women's T20 Challenge Match. Verified their hashes before moving them to vacant destinations. See [restart steps](../acquisition.md#year-checkpoints).

## Resources

The table groups first successful year runs by the approved boundaries. The first group omits the previously acquired 2003 archive. Transfer includes the existing downloader's validation and manifest work. Validation includes ZIP rechecking and parsing.

Publication includes staging, filesystem checks and hash verification. Index time includes transaction and final budget checks. CPU is elapsed-time weighted. RSS is the process high-water mark.

Storage is the allocated size of `data/` at each initial checkpoint.

| Years | New ZIPs | Members | ZIP bytes | Expanded bytes | Transfer s | Validation s | Publication s | Index s | Elapsed s | CPU | Peak KiB | Data MiB |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 2002, 2004–10 | 8 | 1,366 | 11,403,942 | 335,079,441 | 381.33 | 6.47 | 3.47 | 0.89 | 392.67 | 2.6% | 45,128 | 421.31 |
| 2011–15 | 5 | 2,995 | 22,375,425 | 640,274,334 | 40.75 | 19.46 | 26.39 | 1.57 | 88.71 | 30.9% | 50,136 | 1,067.12 |
| 2016–20 | 5 | 5,797 | 38,051,407 | 1,044,875,540 | 87.43 | 31.22 | 31.48 | 2.28 | 153.06 | 29.0% | 51,144 | 2,124.25 |
| 2021–26 | 6 | 13,362 | 78,498,868 | 2,036,167,201 | 130.04 | 57.67 | 45.07 | 4.45 | 238.21 | 34.8% | 52,008 | 4,159.61 |
| Total | 24 | 23,520 | 150,329,642 | 4,056,396,516 | 639.55 | 114.83 | 106.41 | 9.19 | 872.65 | 18.9% | 52,008 | — |

These figures exclude later offline replay and reporting. Expanded bytes include notices and overlapping members. The [3.36 GiB forecast](phase3c2_plan.md) understated actual expansion.

One verified extraction per distinct readable version avoided a second full tree. The original pilot's separate copies remain. The 55 GiB project limit, 20 GiB disk reserve, 2 GiB memory reserve, 2 GiB per-archive limit, single worker, TLS checks and ₹0 budget remain in force.

The 26 year ZIPs totalled 151,547,894 compressed and 4,093,166,200 expanded bytes. Post-report allocation was 4,364,390,400 bytes under `data/` (4.065 GiB), including 55,459,840 bytes for SQLite.

The checkout occupied 4.48 GiB including ignored environment and temporary evidence. Free disk was 50.39 GiB and available RAM was 5.28 GiB at that check. These are point measurements.

Used the isolated project interpreter with `scripts/acquire_years.py --execute`, including the original `--through 2010` boundary. Subsequent contiguous batches retained per-year checkpoints.

The corrected `--rebuild` took 123.71 s at 93% CPU and 49,320 KiB peak RSS. Offline `--report` repeated verification and generated the summary in 175.69 s at 92% CPU and 55,320 KiB peak RSS.

Both used zero new downloads. A separate standard-library check read the ZIPs directly, verified SHA-256, CRC, notices, source revisions, array lengths, physical bytes, Register references and membership joins, and independently counted the core events.

It agreed with the inventory and took 62.58 s at 90% CPU and 90,324 KiB peak RSS. The 28 original match archives including WPL and The Hundred totalled 153,395,527 compressed and 4,128,159,295 expanded bytes.

Distinct physical JSON payloads totalled 4,090,844,451 bytes.

## Verification and next decision

Ran `CRICINTEL_TEST_HTTPS=1 .conda/cricintel/bin/python -I -m pytest -q`. All 280 tests passed in 9.95 s, including the existing 255 tests, 25 additions and both HTTPS checks. No failures or skips.

Pinned build and integrity tests passed. `pip check` found no broken requirements. No new dependency or service was installed. The real acquisitions and source recount were separate from synthetic automation.

The next decision is a separate Phase 3C.3 audit. No subsequent phase, GitHub publication, photograph acquisition or infrastructure deployment is included.

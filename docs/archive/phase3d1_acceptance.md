# 3D.1 · Portrait coverage

[Audit archive](README.md) · [Current status](../project_progress.md)

**Conditional pass · 29 December 2026.** Resumed local `1e4f44a`. The previous worker had stopped. The checkout lock was free and there were no partial downloads. Retained the [20 original portraits](phase3d_acceptance.md) and added five.

No identifier queries, completed searches or historical acquisition were repeated. No change to match data, analytical holds, player rankings or the 15 phases.

## Result

25 of 14,137 roster players have a verified portrait (0.177%). The 7,320 linked profiles include all 25. Keep 14,112 neutral placeholders. The 60 substitute-only participants remain separate.

By cricket category, 21 of 10,589 men's and 4 of 3,558 women's participants have portraits. Categories overlap. See the [local report](../commands.md#player-portraits-offline) for citizenship, gender, competition and decade breakdowns.

| Additional player | Commons file and creator | Licence | Retained pixels |
| --- | --- | --- | --- |
| Jahanara Alam | [Digimarka](https://commons.wikimedia.org/?curid=47252377) | CC BY-SA 4.0 | 948 × 969 |
| Tahmeed Rahman | [Knowledge125](https://commons.wikimedia.org/?curid=148259258) | CC0 | 960 × 960 |
| Sally Barton | [Sallybwiki](https://commons.wikimedia.org/?curid=173708038) | CC0 | 960 × 1,707 |
| Kevin Pietersen | [NAPARAZZI](https://commons.wikimedia.org/?curid=36510085) | CC BY-SA 2.0 | 1,280 × 1,063 |
| Lee Yong Lepcha | [Lepcha lee0626](https://commons.wikimedia.org/?curid=135661579) | CC BY-SA 4.0 | 960 × 1,280 |

All 25 are from Commons. Totals are 18 CC BY-SA 4.0, three CC0 and one each CC BY-SA 2.0, CC BY-SA 3.0, CC BY 2.0 and CC BY 4.0. Four additions carry own-work grants.

The fifth has a Commons Flickr licence review. Credits, source links, revision evidence and licence links travel with each file. The 3:4 display and thumbnails retain the same terms. Official media-day status is unconfirmed.

The England training jersey and posed Gibraltar cup portrait met the individual, clear-face and kit checks. The private review covers the exact downloaded bytes. A changed image requires fresh review.

## Reconciliation

The earlier 768 file pages cover 757 players. Of the original 503 transfers, 264 pending leads and one failed validation, each page now has one [recorded outcome](../manifests.md#player-snapshot).

There are 12 retained pages, 497 deleted, 67 below resolution, three recorded visual rejections, one invalid binary, one identity hold and 187 without a confirmed qualifying pose or kit.

Eight retained pages have a separately approved rendition after removal of older bytes. This accounts for all 505 removals. Do not count an old page and its replacement twice.

Replayed 6,760 article links from 7,313 linked participants without portraits. A matching Wikidata revision and article item yielded 3,191 player–file pairs across 2,158 players before removing known titles and deduplicating.

Supplemented these with category listings across 26 regions and three previously successful search responses. Screened 89 additional regional image titles. An audio file was outside scope. Category or name matches alone never qualify.

| Exclusive outcome | New article titles | Additional regional titles |
| --- | ---: | ---: |
| Added | 5 | 0 |
| Visual rejection | 107 | 5 |
| Rights or credit hold | 363 | 5 |
| Original below minimum | 229 | 13 |
| Rendition or format limit | 204 | 22 |
| Age at capture unconfirmed | 64 | 3 |
| Shared subject | 21 | 8 |
| Identity hold | 0 | 33 |
| Missing Commons file | 16 | 0 |
| File verification hold | 1 | 0 |
| No confirmed professional jersey portrait | 255 | 0 |
| **Total** | **1,265** | **89** |

Screening used metadata before visual review. The unconfirmed group includes match scenes and leads without sufficient evidence. It is separate from documented visual rejections.

Reviewed previews included groups, match action, covered faces, casual clothes and unclear kit. Checked the qualifying full-size files and framed thumbnails individually. Removed one new candid image after checking its exact hash and single link.

Kept the rejected receipt. Held a third-party credit without clear permission. No official board, ICC, franchise or other site supplied a separately verified reusable portrait in this run.

All six previously busy Commons search terms returned service-busy errors again after two attempts each, with six seconds between retries and the serial client limits. These are unresolved searches. Their result counts are unknown. No automatic refresh.

Additional sources, permission checks or retries require approval.

## Verification and recovery

- Run `.conda/cricintel/bin/python -I scripts/expand_players.py` with the private evidence. It verifies the baseline first, then the article and regional evidence, review, transfer receipts, media files, thumbnails, manifest, coverage and gallery. Use `--build` only for missing derived outputs. Restore missing evidence from a trusted private copy. Never overwrite a conflict. The earlier four-addition draft is retained under private review and excluded from the current inventory.
- Final build took 8.08 s, 97% of one CPU and 213,380 KiB peak RSS. Offline comparison took 7.65 s, 100% of one CPU and 211,700 KiB peak RSS with zero requests. The [baseline resource controls](phase3d_acceptance.md#verification-and-resources) remain in force. Live peak across interrupted sessions is unknown. Images and thumbnails total 6,725,392 bytes, up 1,212,897 bytes. Player folders used about 60 MiB, checkout 4.7 GiB, free disk about 90 GiB and available RAM about 3.9 GiB. No installs, host changes or spending.
- Verified 417 cached bodies, 25 distinct subjects, 50 unique retained image and thumbnail hashes, all gallery credits and links, and absence of all removed hashes. The original 20 manifest entries match exactly. Expanded manifest SHA-256 is `d7fedbbc09be433355f4b7036705da70106d48eeff9f55493eed638049006fc5`. Coverage SHA-256 is `d7b019c155d29e31a2a4f0856377d01ef823ee34e7781457a4bdb0556ddd964d`.
- Two new cases exposed a thumbnail-field dependency in licence screening. Separated the checks. All 12 new tests passed. `CRICINTEL_TEST_HTTPS=1 .conda/cricintel/bin/python -I -m pytest -q` passed all 453 tests including the original 441 in 12.18 s. `pip check` passed. The lock, 34 build records and cached package hashes matched. No publication or venue work.

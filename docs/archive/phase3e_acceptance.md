# 3E · Stadium profiles and photographs

[Audit archive](README.md) · [Current status](../project_progress.md)

**30 December 2026 · CONDITIONAL PASS.** The local snapshot covers every Register ID. Verified profiles and photographs remain incomplete. No Phase 3F, new service, dependency, publication or expenditure.

| Register scope | IDs | Linked profiles | With photos | Multiple views | Photos | Without photos | Photo coverage |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Match venues | 550 | 280 | 85 | 30 | 127 | 465 | 15.45% |
| Register only | 48 | 20 | 5 | 1 | 6 | 43 | 10.42% |
| All | 598 | 300 | 90 | 31 | 133 | 508 | 15.05% |

## Evidence and limits

- Reused the approved 12 and the cached pilot. Queried 1,487 additional possible titles in 38 batches and checked results against ground references, the Register, article revisions and Wikidata sitelinks. A title alone cannot establish identity. Require a single coordinate pair and compare published article coordinates where present. Of 300 profiles, 84 have capacity claims and 44 have opening claims. These remain undated or source-specific where qualifiers are missing.
- Kept 281 IDs without a verified link, 14 missing or conflicting locations, one coordinate disagreement at Clontarf, one competing link at Ruaraka and the Delhi label hold. Retained the reviewed current Motera site separately from the earlier stadium article. Never backdate a photograph to a match. Preserve [historical restrictions](phase3c6_acceptance.md) and similar-name distinctions.
- Used Wikidata images, infoboxes, article illustrations and Commons categories. Review was bounded, with a maximum of five additional ranked titles per article and six per sampled category in those searches. Adelaide Oval's category has further pages. Other views may exist. Prioritise missing coverage and distinct angles on an authorised refresh.
- **821 distinct Commons titles.** Accepted 12 approved and 121 newly reviewed views. Held 288 for rights or attribution and 178 for missing licence confirmation. Another 24 lacked revision review, eight were unavailable, 66 exceeded media limits or fell below dimensions and 50 were not selected. Two failed decoding. Visual screening excluded 62 for presentation, six for subject and four for duplicate or near-duplicate views. No outstanding transfer failure. Keep the private review cache separate from display files.
- Checked actual previews of the decoded images against the subject and source descriptions. The gallery includes historical and multipurpose configurations. It shows 39 ground views, 30 interiors, 26 exteriors, 15 night views, 12 panoramas, ten aerial views and a pavilion. All are Wikimedia Commons renditions with linked credits. CC BY 2.0, 3.0 and 4.0 cover 13, one and eight files respectively. CC BY-SA 2.5, 3.0 and 4.0 cover one, 38 and 72. Keep individual terms with each view.
- Among venues in women's matches, 75 of 337 have images. Among venues in men's matches, 80 of 468 have images. These groups overlap. See [private reports and field definitions](../manifests.md#stadium-pilot). Unknowns and neutral placeholders have no analytical weight.

## Verification and recovery

Use [the offline commands](../commands.md#stadium-samples-offline). The immutable pilot retains its original pending status. The release confirms approval over the same bytes.

The private review digest in `src/data_collection/venue_coverage.py` binds 157 response envelopes and the decisions. Replay checks the pinned historical manifest and Register files, revision links, grants, receipts, SHA-256, dimensions and isolated full decode.

All 133 display paths resolved to unique images. Exactly 90 are primary. The 25 player files, thumbnails, expansion manifest and backlog hashes matched. No repeat player or match acquisition.

Two interrupted workers resumed from completed receipts and cached responses. Transfers used a single worker, at least 1.1 seconds between requests and the existing retry and resource limits. After interruption, compare receipts before reusing files.

Stop on mismatches. Restore missing originals or private decisions from owner-held evidence. The offline build only restores derived files. The local review and gallery are excluded from Git.

- `.conda/cricintel/bin/python -I scripts/stadiums.py` matched the build in 17.99 seconds at 100% of one CPU and 175,712 KiB peak RSS reported by GNU time. Live peak RAM was not measured. The release manifest SHA-256 is `34397eabf6529de2d44f1520c4d796205afaea686e6fe40dea606627232a2aed`.
- Display images occupied 39,009,699 bytes and 72 private review images occupied 18,717,648 bytes. All stadium directories together used 72,634,368 allocated bytes including metadata, receipts and reports. Checkout about 4.8 GiB, 89 GiB disk free and 3.5 GiB available RAM at the pre-test check. The 55 GiB project limit and 20 GiB free disk reserve remain in force.
- All 34 installed package records matched the lock manifest. `pip check` passed. `CRICINTEL_TEST_HTTPS=1 .conda/cricintel/bin/python -I -m pytest -q` passed 485 tests in 11.54 seconds including the 471-test baseline and 14 additional checks.

# 3C.5B · Permissions and open datasets

[Audit archive](README.md) · [Current status](../project_progress.md)

**27 December 2026 · CONDITIONAL PASS.** Research and local drafts complete. No newly approved acquisition route. Nine [additional routes](../historical_sources.md#additional-dataset-screening) yielded two unresolved leads and seven rejected paths.

All 13 [permission cases](../historical_sources.md#permission-register) remain pending. Four draft openings share one closing. No contact, account, agreement, sample or new dataset.

## Scope and evidence

Reviewed public metadata and indexed descriptions, including older Test and World Cup releases. Traced GitHub and Kaggle mirrors together. Checked Hugging Face, Zenodo, Mendeley and university deposits.

Targeted Figshare, Harvard Dataverse, OSF, data.gov.uk and data.world searches yielded no further verifiable match export. [Tasmania](https://sparc.utas.edu.au/index.php/scoring-a-cricket-match) and [British Library](https://searcharchives.bl.uk/catalog/036-000673061) catalogue hits describe archival material without a verified fixture table. [CricketStatsHub](https://github.com/CooperDenny/CricketStatsHub) wraps Cricsheet.

These negative searches establish no absence. No Parquet, XML or database release cleared the rights and provenance checks.

The best prospects for a small free arrangement are ACS and CricketEurope because they curate identifiable historical collections and can be asked about a narrow extract. CWI and Cricket Australia could clarify official status and more detailed records.

This prioritization reflects scope and contactability. No provider indicated likely approval. A depositor's licence cannot establish authority over all upstream fields by itself.

## Opportunity matrix

IDs reference the catalogue and its terms. Priorities weigh incremental detail, upstream reliability, access barriers and normalization effort. Keep the [prior benchmark definitions](../global_coverage.md#historical-gaps).

Never sum rows, nested team windows, multiple editions or mirror counts. Zero confirmed additional unique matches.

| Priority and routes | Scope and evidence sought | Overlap and possible gain | Feasibility and blocker |
| --- | --- | --- | --- |
| 1 · 09, 06 | Caribbean women's domestic Super50 and T20, Women's Ashes Tests from 1934 and women's ODIs. Seek L1 then L2 | Early overlap low. Australian subset could address part of 915 missing women's numbers among the first 999. Regional games are separate | P. Ask for one official file with scorer clearance. High detail, larger storage. No confirmed historical delivery export |
| 2 · 28, 18, 30 | Men's Tests since 1877 including Ashes, later Border-Gavaskar Trophy and bilateral tours. L2 then L3 | 1,727 missing numbers among the first 2,000. Later dates overlap. No verified full run | U, P, X respectively. Confirm gender, original supplier and authority. Six-table reconciliation costs more than summary CSV |
| 3 · 18, 20, 22, 23, 29, 33 | Men's and women's ODIs, World Cups, Champions Trophy, tri-series and quadrangular events. Seek L2–3 | Men's 1975–99 programmes have 202 slots before Bronze. Women's editions from 1973 overlap the ODI target. No gender assumption for generic extracts | ESPN permissions pending. 29 rejected, 33 unresolved. Cheap summaries require official fixture IDs and played status |
| 4 · 01, 18, 32, 36 | Men's 2023 World Cup and World Test Championship. L1–3 | 39 of 48 World Cup records held. Nine by count. Existing snapshots overlap heavily | Check only authorized future releases. No recovery of withheld matches. Aggregates cannot fill the gap |
| 5 · 15, 11, 16 | Irish women and men, associates, Asia Cup, U19 boys and girls, A teams, qualifiers, both T20 World Cups and bilateral T20Is. L3–4 | Early Irish lists extend before Bronze. Modern series likely overlap. Youth and qualifying completeness unknown | P. Seek dated lists and separate official status. No verified global youth, qualifier or bilateral export |
| 6 · 07, 08, 13, 14, 16, 34 | First-class, List A, domestic and franchise leagues, Hundred, T10 and discontinued competitions. L2–4 | Older seasons promising. Hundred already has 389. T10 unsupported | P except rejected 34. Require board and compiler consent, format review and season crosswalks |

No matching source establishes all editions, group games, knockouts, finals, warm-ups or tours. Keep warm-ups, unofficial games, development teams and uncertain status separate from official career metrics. Never infer a fixture from a competition total.

## Bounded Phase 3C.5C decision

1. Require separate approval. With written clearance prefer a single original L1 export, then complete L2 cards, L3 summaries or corroborated L4 references. Require a free grant naming the supplier, permitted uses, attribution, storage, automation and output rights. Recheck terms and endpoint before any transfer.
2. If no new grant exists at that decision, stop searching and use one offline review of the three cached men's final leads from [3C.5A](phase3c5a_acceptance.md). Check existing edition links and date precision against already authorized evidence. Retain holds where independent evidence is missing. Produce one gap register and close the fallback with zero imports if necessary.
3. For a cleared pilot propose at most one season subset, five fixtures and 16 MiB total incremental allocation including staging, copies and reports, subject to separate sizing and approval. Leave the Wikidata allowance intact. Use one existing secure worker, licensed URLs, bounded retries, hashes, manifests and separate Bronze evidence. Stop on denial, unknown schema, budget pressure or rights changes. Verify identities, dates, match numbers, official status, replay and duplicate decisions before proposing expansion. No canonical writes here.

## Verification

- Clean main at published `4200e27a882a750883c28c44907ba3459b735921`, 0/0. Reused digest-verified quality counts of 23,661 matches and 11,904,372 deliveries. Recounted 23,665 physical Cricsheet files. Original sorted SHA-256 listing matched `4ee54dc56d50eddc83813f90960ca7d7e443f456aa6d86399f17846b937b848b`.
- Offline `scripts/acquire_wikidata.py` reproduced the accepted report digest. Ten entities, one L4, three possible and six context items. No links changed. All [3C.3 restrictions](phase3c3_acceptance.md) continue.
- `CRICINTEL_TEST_HTTPS=1 .conda/cricintel/bin/python -I -m pytest -q` passed 336 tests in 6.95 s. Isolated pip check clean. Documentation only. No executable changes or new tests.
- Native checkout about 4.5 GiB within 55 GiB. Available disk 90 GiB and RAM 3.7–4.0 GiB observed above 20 and 2 GiB reserves. No acquisition workload to profile. ₹0. No infrastructure, experimental features or architecture changes. Keep all 15 phases and defer consolidation to Phase 15. Publication requires separate approval.

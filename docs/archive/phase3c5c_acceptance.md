# 3C.5C · Additional source checks

[Audit archive](README.md) · [Current status](../project_progress.md)

**28 December 2026 · CONDITIONAL PASS.** The [bounded fallback](phase3c5b_acceptance.md#bounded-phase-3c5c-decision) completed. Historical coverage did not expand.

See the [counts and acquisition backlog](../global_coverage.md#phase-3c5c-acquisition-backlog).

## Source decisions

Started on clean main at published `41c178b8f3d6d91a393418de30b155feb108eeca`. Local HEAD, origin/main and GitHub main agreed, ahead/behind 0/0. The [36 source decisions](../historical_sources.md) and prior 336-test baseline applied.

1. **Deliveries.** The [Cricsheet listing](https://cricsheet.org/downloads/) showed 23,661 released matches and 388 withheld. On 28 December at 05:23 UTC a sequential Python HTTPS HEAD check completed against the [26 reviewed URLs](../../configs/years.json). It required exact year paths, ZIP type, HTTP 200, no redirects, a project contact agent, 1.25 seconds between responses and subsequent requests, 10 s socket timeout and 160 s overall limit. All lengths and Last-Modified values matched both catalogue and acquisition manifests. No revision signal. These headers cannot prove remote byte equality. No ZIP bodies were requested. The combined archive and withheld records stayed out of scope.
2. **Rights.** The live licensing page returned a verification screen. No bypass attempted. All 26 retained ZIPs contain the same ODC-By text. Contains data from [Cricsheet](https://cricsheet.org/) under [ODC-By 1.0](https://opendatacommons.org/licenses/by/1-0/). Keep notices and [attribution](source_checks.md#calendar-year-acquisition). Recheck current terms before any future transfer.
3. **Scorecards and summaries.** No new grant or cleared independent source. All [13 pending cases](../historical_sources.md#permission-register) stay restricted. No sample, scraping, permission request or further source search.
4. **References.** Reused only the [ten cached Wikidata responses](phase3c5a_acceptance.md), credited to Wikidata contributors, CC0 structured data. Checked each returned ID, revision, manifest, object hash and readable copy. No follow-up requests. Every decision below is traceable by returned ID in the accepted report and by observation ID in the manifests.

## Offline identity review

The three men's World Cup final items have cricket and match type claims. P585 has Gregorian precision 9 (year only), normal rank and no reference on each. No official match number is supplied.

Each P1346 winner is one of the two distinct P1923 participants. Team and venue claims on each item cite a single shared wiki revision. The winner points to the same article family. These citations are correlated. No linked article was acquired.

| Final and item revision | Participant IDs and claimed winner | Edition P361 and venue P276 | Decision |
| --- | --- | --- | --- |
| 1987 Q8406397 rev 2447523884 | Q142555, Q1321565. Winner Q142555 | Q1139939, Q2035004 | Possible. Edition rev 2558597810 names this final via P3967. Its P582 end date 1987-11-08 cannot supply the match day. Reconcile country P17 Q843 against edition Q668 and the ground before geographic use |
| 1992 Q5262151 rev 2447523033 | Q182538, Q1321565. Winner Q182538 | Q1139945, Q330136 | Possible. The 1987 edition's P3450 successor qualifier P156 also points to Q1139945. The 1992 edition itself is outside the cache |
| 1996 Q14422139 rev 2447524212 | Q142555, Q203092. Winner Q203092 | Q1139943, Q1490881 | Possible. Edition claim lacks a citation and the edition item is outside the cache |

Only participant identifiers can be checked here. The cache lacks the team and ground entities, and the venue Register has no Wikidata key. Preserve provider IDs without assigning team or venue aliases. No canonical start predates 19 December 2001.

All three year comparisons produced zero overlap, which alone cannot certify play. To reopen, require independent authorized evidence of exact date, sides, ground, played status and edition with a stable match identifier.

Keep historical classification and official status separate.

**Tournament hold.** Request Q10761906 returned Q192202 rev 2510634019, SHA-256 `f95d7d3289f0de52cb38af252a015ad5861ad2fd42e1b0cf98d23caec600d5d9`. Its 13 P527 links include all three edition IDs. Q1139939 points back to Q192202.

This supports tournament context only. The response contains no requested ID or explicit redirect mapping. Require authoritative redirect or merge history before linking the IDs. Keep the exact-payload hold and both identifiers.

## Verification and resources

- Verified the accepted quality report digest. Read-only canonical rows independently totalled 23,661 distinct IDs and 11,904,372 deliveries. All 24,138 memberships matched canonical digests. The 477 repeated memberships still contribute zero additional matches. Recounted 23,661 match files and four Register tables. The sorted SHA-256 listing for original acquisition and Bronze paths excluding Wikidata matched `4ee54dc56d50eddc83813f90960ca7d7e443f456aa6d86399f17846b937b848b`. No original changes, new revisions or merges.
- Ran `.conda/cricintel/bin/python -I scripts/acquire_wikidata.py` twice offline. Both reproduced the [accepted report digest](phase3c5a_acceptance.md#reproduction-and-measurements). Sorted file hash listings across Wikidata inputs, historical references and reports matched before and after at `06f27dc40bfbeff11e998da59abbe1d7713ac283856de079b9d5495dbb9bb0b3`.
- GNU time recorded 59.07 s, 0% CPU rounded and 23,208 KiB peak RSS for HEAD checks. Offline replays took 2.98 and 4.09 s, 97% and 99% CPU, 40,672 and 40,900 KiB peak RSS respectively. Zero new dataset bytes. Wikidata occupied 1,089,536 allocated bytes within 16 MiB. Checkout about 4.48 GiB within 55 GiB. Observed 90 GiB disk and 5.0–5.2 GiB RAM available above the 20 and 2 GiB reserves. ₹0.
- `CRICINTEL_TEST_HTTPS=1 .conda/cricintel/bin/python -I -m pytest -q` passed 336 tests in 9.65 s. Isolated pip check passed. All 34 installed package metadata hashes matched the SHA-256 manifest and filenames matched the verified lock. No downloader, parser or schema changes to test. No new persistent executable code. Data dictionary and architecture remain unchanged.

Publication and 3C.5D require separate approvals. No enrichment or later phase started.

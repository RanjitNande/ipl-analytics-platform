# Phase 3C.5A · Wikidata historical reference pilot

**27 December 2026 · CONDITIONAL PASS.** Ten acquired items establish one additional match at reference level. Three finals require review and one tournament identity is on hold. No canonical merges, new deliveries, scorecards or career statistics. See the [edition and series inventory](global_coverage.md#preliminary-competition-inventory).

## Scope and access

Started clean on main at published `3bea372ab41862c1e8382e20745c8f910b16e5fa`, 0 ahead and 0 behind. Reviewed [data access](https://www.wikidata.org/wiki/Wikidata:Data_access), [structured data licensing](https://www.wikidata.org/wiki/Wikidata:Licensing), [API guidelines](https://foundation.wikimedia.org/wiki/Policy:Wikimedia_Foundation_API_Usage_Guidelines) and [query service limits](https://www.mediawiki.org/wiki/Wikidata_Query_Service/User_Manual). Credit Wikidata contributors for CC0 structured data. No implied rights to linked material. No articles, images, dumps, external extraction, permission requests or changes to other source decisions.

Targeted Wikidata searches supplied leads. Selected four early finals and six context items to test the distinction between match and competition records within ten requests. No SPARQL or automatic expansion. Each partition is one reviewed Special:EntityData JSON URL. Use TLS, the existing CricIntel project contact agent, one worker, three-second request spacing, 10 s connect, 30 s read, 90 s overall per item, one retry with backoff and Retry-After handling, no redirects and at most 250,000 bytes per response.

## Decisions

| Returned item | Decision and evidence |
| --- | --- |
| Q96365120 | Women's 1988 final, revision 1990592054. Gregorian day 18 December, P1923 Q5378062 and Q4823736, P276 Q330136 and P2094 Q8031140. The prior [ICC evidence](phase3c4_acceptance.md) corroborates Australia–England and play. Imported wiki references on date, venue and teams do not provide independent corroboration. Accept existence only at L4 against the reviewed SHA-256. No winner or P361 supplied |
| Q8406397, Q5262151, Q14422139 | Men's 1987, 1992 and 1996 finals. Year precision only. Preserve P361 links to Q1139939, Q1139945 and Q1139943. Hold all three. Check the 1987 country and location statements before geographic use |
| Q1139939, Q963213 | 1987 men's and 1993 women's editions. The first links back to its final via P3967. Neither constitutes a match |
| Q583296, Q3107265 | England in Australia 1998–99 and Border–Gavaskar Trophy. A tour with incomplete sides and a recurring series cannot establish individual fixtures |
| Q1580299, Q192202 | Women's and men's World Cup parents. Q10761906 returned Q192202. Strict parsing stopped after storage. Retained both IDs and accepted only that exact payload for context with an identity hold. No alias, redirect follow-up or retry |

Compare each candidate with every canonical start at its supplied precision. All four predate the earliest Cricsheet start. Zero overlaps, zero conflicting match decisions, zero insufficient cases, three possible and one verified additional. Six context items excluded. Zero L1–L3 additions. Do not infer eligibility from ODI context. Reviewed provider links would require a unique matching day. None exists here. Check normalized team IDs and dated aliases, gender, format, competition, edition, series, match number and venue before accepting any link. Missing crosswalks or approximate dates stay under review. All [analytical holds](phase3c3_acceptance.md) continue.

## Reproduction and measurements

- Separate live check through the runner's retrieval function, first Q96365120 then nine more. Ten HTTP 200 responses in ten attempts, 159,525 payload bytes. Manifest window 14:02:21–14:02:58 UTC includes the review pause. Live peak memory was not instrumented.
- Authoritative objects and structured manifests under `data/acquisition/wikidata/` occupy 233,472 bytes. Read-only copies under `data/bronze/historical_references/wikidata/{matches,editions,series,tournaments}/` occupy 204,800 bytes including parents. Use [offline verification](../README.md#verify-wikidata-references-offline) to recompute and verify the report. With approval, resume interrupted publication using `--execute`. It verifies existing responses and retrieves missing ones. Stop on discrepancies and preserve all versions for review.
- Use only `data/reports/wikidata/f1cfb6fee740c11d239b2135300954f38288100694030d676a52fe67f1c315e4/coverage.json` for this snapshot. Its folder is its SHA-256. The earlier diagnostic report lacks two-side groups. All retained reports occupy 651,264 bytes. Total allocated 1,089,536 bytes inside 16 MiB. Reserve 1 MiB before each operation. Stop if unavailable. Project about 4.5 GiB within 55 GiB, 90 GiB disk and 3.8 GiB RAM available above 20 and 2 GiB reserves. ₹0, unchanged environment.
- Cached execution and offline verification produced identical report bytes. GNU time measured 3.95 s, 41,012 KiB peak RSS and 99% CPU on cached execution, 2.34 s, 41,280 KiB and 99% CPU offline. All ten copies matched the manifest objects. The sorted SHA-256 listing of original acquisition and Bronze files retained digest `4ee54dc56d50eddc83813f90960ca7d7e443f456aa6d86399f17846b937b848b`. Preserved 23,665 physical datasets, 23,661 canonical matches and the earlier verified 11,904,372 deliveries.
- `CRICINTEL_TEST_HTTPS=1 .conda/cricintel/bin/python -I -m pytest -q` passed 336 tests in 6.86 s including 30 new offline cases. The isolated interpreter's `pip check` found no broken requirements. No external endpoint required for Wikidata unit tests.

Publication requires separate approval. Next consider [3C.5B](phase3_readiness.md#historical-sequence) for open historical schedules and permitted results exports with official identifiers. Enrichment, experimental features and later phases remain on hold.

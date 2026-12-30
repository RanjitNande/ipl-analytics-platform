# 3C.4 · Historical source research

[Audit archive](README.md) · [Current status](../project_progress.md)

**27 December 2026 · Conditional pass.** The published Phase 3C.3 checkpoint was clean on main. Local HEAD, origin/main, live GitHub HEAD and main all matched `8a0f96fb4c98aac87b60c5fc6652682b0addbd24` at 0/0. Research complete for the assessed routes.

No bulk historical expansion is cleared. The [sequence](../project_progress.md#historical-sequence) keeps cross-source verification ahead of enrichment.

## What the evidence supports

The [27-route catalogue](../historical_sources.md) includes one existing automated source and **one additional restricted route**. Of the remaining 25, one is manual only, 13 require permission, four require payment for the target history, three remain unverified and four are unsuitable.

No new automated L1 or L2 archive cleared the access, rights and budget checks. Provider, research and mirror counts must never be added together.

- The [gap analysis](../global_coverage.md#historical-gaps) measures 2,642 missing numbers across two disjoint historical windows. These are potential records to investigate. **Confirmed new imports are zero.** The total potentially available under new permissions remains unknown.
- [Cricket Database](https://cricketdatabase.com/matches/test) reports 2,652 men's and 154 women's Tests. The 2,806 combined count exceeds local Tests by 1,872. This is a catalogue difference only. The [ODI page](https://cricketdatabase.com/matches/odi) displayed 6,680 while the Test page linked to 6,687 ODIs. Cutoffs, membership and underlying sources can differ. Do not publish national or all-time coverage rates from these counts.
- Verified the [1988 women's final](https://www.icc-cricket.com/media-releases/history-of-the-icc-women-s-cricket-world-cup) as a pre-Bronze lead. A single HTTPS GET for [Q96365120](https://www.wikidata.org/wiki/Special:EntityData/Q96365120.json) returned 200 and 6,977 bytes of JSON with event label, date, place and participating-team properties. One potential L4 reference, pending verification of statement values and provenance. No scorecard verified.
- The [1859 catalogue entry](https://www.loc.gov/item/99472667/) was readable, but its public JSON request returned 403 and 5,544 bytes of HTML. Stopped without retries or workarounds. Both checks used an identifying agent, a 250,000-byte response ceiling, 15-second limit and no redirects or saved files. No media, bulk downloads, accounts, API keys or paid services. Web research used public listings, documentation and indexed leads. Inaccessible, incomplete and dynamic responses remain qualified in the matrix.

## Phase 3C.5 plan

**Separate approval required.** Only the first route below qualifies for a new pilot. Other ranks prioritise permission research. None of these steps has started.

| Priority | Scope and incremental value | Quality, rights, reliability and cost |
| --- | --- | --- |
| 1 | Wikidata structured event facts. Start with Q96365120. If accepted, consider up to nine more individually reviewed pre-2001 match IDs within the approved scope. | Verified endpoint, CC0, small JSON, variable statement quality. Use citations and independent fixtures. No player or venue enrichment. Simple Python fit. |
| 2 | Seek rights for an official historical results or scorecard export. Prioritise early women's ODIs and Tests, then missing men's Tests, early World Cups and women's T20Is. | High L2–3 value, stronger status evidence. Require dated rights for a free export. No generic scraping. Cricket Database's paid history is outside budget. |
| 3 | Seek sanctioned ACS, Irish and national archives, starting with one competition season. Extend the search by board and region to associates, first-class, List A, discontinued, women's, youth, development and shorter formats. | High potential historical breadth. Variable L2–4 records. Scans, historical naming and status disputes need manual review. Prefer a small structured file. |
| 4 | Review provider additions and revisions against the 26 annual ZIPs. Research sanctioned L1 gaps in the named competitions. | Highest detail and best current compatibility. Low likely yield from overlapping ZIPs. A refresh needs its own approval. No re-import of derivatives. |

Before any pilot, recheck the endpoint, data licence, attribution, source revision, retention and redistribution terms. Require a reviewed exact path per ID, the existing TLS checks, contact agent, single worker, at least one second between calls and stricter provider limits.

Honour throttling and stop on denial. Test small synthetic responses, wrong ID, bad MIME, missing references, duplicate observation, changed revision, interrupted writes and prohibited redirects offline before live access.

No change to the existing allowlist in this phase.

For the first item verify ID, revision, claim rank, date precision, sides, event class, venue and cited evidence. Resolve conflicting statements through review.

Preserve authorised bytes, manifest, hash, attribution and source URL under the current private Bronze conventions. Keep uncertain items out of counts. Stop on access, rights, storage or schema changes.

Require an identical offline replay and report bytes, errors, linked records and unresolved candidates before expanding. Defer the [global merge](../acquisition.md#cross-source-reconciliation) to 3C.6.

## Resource estimates

Planning scenarios per 1,000 records, **not supplier file sizes**. Budget an illustrative 4:1 ZIP ratio for structured data. For plain JSON the original already costs the full uncompressed size.

Estimate one readable extraction per distinct archived version. Avoid a separate identical copy for a standalone object where the approved layout permits it. The last column shows a redundant full copy to avoid.

| Route by evidence | Assumed raw per record | Compressed MiB | Expanded MiB | Extra duplicate MiB | Work |
| --- | ---: | ---: | ---: | ---: | --- |
| L1 | 200 KiB | 48.83 | 195.31 | 195.31 | Stream arrays, hash and reconcile events |
| L2 | 40 KiB | 9.77 | 39.06 | 39.06 | Check lines and totals per innings |
| L3 | 4 KiB | 0.98 | 3.91 | 3.91 | Validate result, date and sides |
| L4 | 8 KiB | 1.95 | 7.81 | 7.81 | Review references and evidence manually |

For ten uncompressed JSON responses capped at 250,000 bytes each, allow 2.39 MiB original, up to another 2.39 MiB if readable copies are required, and **zero planned redundant copies**.

Reserve 16 MiB total for this proposal including staging, manifests and indexes. No extra allocation for excluded routes. Reject unmeasured PDFs, OCR or bulk sets pending a separate estimate.

For scale only, 2,642 L2 records at the table assumptions would use about 25.8 MiB compressed plus 103.2 MiB expanded. No licence or actual delivery of those records is implied.

Checkout measured 4.48 GiB including 4.065 GiB under data. About 50.52 GiB remains within 55 GiB. Free disk about 89.94 GiB and available RAM 4.09 GiB at the final resource check.

Keep 20 GiB free disk, 2 GiB available memory plus 0.5 GiB worker allowance at preflight and 2 GiB maximum expansion per archive. Use actual sizes and worst-case limits before each batch. No additional infrastructure. ₹0 spent.

## Verification record

- Read the immutable [quality report](phase3c3_acceptance.md#verification-and-decision) and checked its directory digest. Reproduced 23,661 matches, 11,904,372 events, 14,137 roster players, 14,197 participants and 550 venues from that evidence. The existing scoring and identity holds remain mandatory.
- Used the project interpreter in isolated mode and read-only SQLite. Join versions to matches by ID and canonical digest. Group first playing date, exact team and event labels, gender and source type. Read match numbers only for the four benchmark slices. Compared the saved [missing list](https://cricsheet.org/missing/) dated headings and unordered labels without fuzzy joins. Timed local check with `/usr/bin/time` took 1.63 s at 99% CPU and 36,160 KiB peak RSS. This excludes external research and tests.
- Recomputed the [3C.3](phase3c3_acceptance.md) sorted SHA-256 listing with `find`, bytewise NUL sorting and `sha256sum`. Digest `4ee54dc56d50eddc83813f90960ca7d7e443f456aa6d86399f17846b937b848b` matched across acquisition and Bronze including SQLite. The 23,661 readable JSON files and four CSVs remain unchanged. No copies or new data reports. Full historical replay was unnecessary. No change to the 23,835 local data files or the Phase 3C.3 restrictions was required.
- `CRICINTEL_TEST_HTTPS=1 .conda/cricintel/bin/python -I -m pytest -q` passed all 306 tests in 10.36 seconds, including HTTPS and environment integrity. `pip --no-cache-dir check` found no broken requirements. Documentation only. No new configuration, executable helper, schema migration or dependency. Live ingestion, load, failure and restart tests for prospective providers remain pending approval.
- Phase 3C.5 can be considered for the narrow pilot above. Publication, acquisition, reconciliation, photography and later phases require separate decisions.

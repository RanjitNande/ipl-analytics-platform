# 3D.1 · Final player photo review

[Audit archive](README.md) · [Current status](../project_progress.md)

**30 December 2026 · Conditional pass from `ef6b6d4`.** All 25 [approved Commons portraits](phase3d1_acceptance.md) and their thumbnails verified. No new assignments, image downloads or changes to the original records.

Keep placeholders for the remaining 14,112 roster players. Use the [professional jersey standard](../../PROJECT_CONTEXT.md#worldwide-photographs) for every future review.

## Observed coverage

See [the coverage table and ICC directories](../photo_review.md#observed-coverage) for the regional comparisons.

## Title review and opportunities

1,265 article titles plus 89 regional titles yielded 1,338 distinct Commons page IDs and 16 missing titles. Each title has exactly one outcome.

The [route breakdown](phase3d1_acceptance.md#reconciliation) sums to 5 previously approved additions, 368 rights holds, 255 unconfirmed portraits or kits, 242 low-resolution originals, 226 rendition or format limits, 112 visual rejections, 67 age holds, 33 identity holds, 29 shared subjects, 16 unavailable files and one file verification hold.

The original 768-page queue and six busy searches are separate.

All 368 remain held. Primary reasons are 243 public-domain labels, 47 GODL-India entries, 62 additional personality restrictions, six missing credits, four subject or permission concerns, three unsupported terms, two manual permission holds and one Commons warning.

Reasons can coexist. In particular, 22 Dave Morton titles labelled “mugshot” meet the original pixel threshold but lack an accepted grant. A [Public Domain Mark](https://creativecommons.org/public-domain/pdm/) alone cannot clear the project's per-file review.

No contact or permission request was sent.

Cached revision-matched Commons category claims provide leads for 896 missing roster IDs. Prioritise the 353 with no title in this screening round, including 21 Syed Mushtaq Ali and 15 WPL participants.

Deduplicate against earlier pages, removed hashes and completed searches before any approved follow-up. A targeted check found an [Abhinav Mukund 2019 category entry](https://commons.wikimedia.org/wiki/Category:Abhinav_Mukund) requiring file-level review. [Vijay Shankar 2](https://commons.wikimedia.org/wiki/File:Vijay_Shankar_2.jpg) carries a sunglasses category.

The [Rajeshwari Gayakwad category](https://commons.wikimedia.org/wiki/Category:Rajeshwari_Gayakwad) lists match and group examples. These checks add no approved portraits or new rows to the frozen title count.

Some category pages could not be opened directly. No cached search was repeated.

## Offline verification and recovery

Run `.conda/cricintel/bin/python -I scripts/photo_review.py` with private evidence. Use `--build` to recreate missing review outputs only. The original expansion verifier runs first.

Reconcile the [private report and queues](../manifests.md#player-snapshot) by their hashes. Restore missing inputs from trusted evidence and stop on conflicts.

List 25 IDs with `--batch check_category`, `--batch seek_new_evidence` or `--batch resolve_identity`. Resume the same queue with `--after` and the last completed Register ID. Listing does not change state or access the network.

Keep the cursor with the private work record. Keep 16 missing titles, 368 rights holds and six service-busy terms separate. The saved retry receipt confirms the same six unresolved terms and zero successful responses. No refresh or automatic retry.

Require new approval for acquisition, Phase 3E or publication.

Verified 23,661 match hashes against the historical manifest and canonical index, plus four Register file hashes. The offline comparison reproduced both outputs in 18.73 s at 75% of one CPU and 250,232 KiB peak RSS. The two files total 1,390,373 bytes.

About 90 GiB disk and 3.8 GiB RAM were available. All 34 builds and cached package hashes matched and `pip check` passed. The HTTPS-enabled suite passed 461 tests in 8.55 s, including the 453 baseline and eight new cases. No installations or spending.

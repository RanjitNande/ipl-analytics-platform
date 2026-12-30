# 3A · Download and ZIP security fixes

[Audit archive](README.md) · [Current status](../project_progress.md)

**25 December 2026 · Python 3.12.16 on native Ubuntu.** Scope was the acquisition code published at `5628ec6`. Findings below give original and corrected lines under `src/data_collection/`. Severity describes impact on the local pilot.

All bodies and archives used in tests were synthetic.

## Findings and regression evidence

| Risk and location | Observation before correction | Correction, test and limit |
| --- | --- | --- |
| High · [archives.py](../../src/data_collection/archives.py) 104–145 → 105–198 | Confirmed. A raw DEFLATE fixture with the final byte removed after a sync flush produced the complete expected JSON and CRC while the decoder reported no end marker. The old length probe accepted it. It also accepted a trailing byte and inconsistent local CRC or compression method. | Check local headers against the central directory, disjoint physical spans, descriptors, input consumption, bounded output, CRC and decoder EOF. [Archive tests](../../tests/test_archives.py) 123–192 cover truncation, extra bytes, overlap and multi-block stored and Deflate entries. Unrecognised layouts fail closed. |
| High · [download.py](../../src/data_collection/download.py) 74–104 → 111–179 | Confirmed. The standard chunk reader discarded two separator bytes without comparison and tolerated EOF during trailers. Bad separator, missing final blank line, unterminated trailer, signed size and bare LF all passed through the original downloader. | Keep standard HTTPS and headers. Check plain chunk boundaries on the response stream, including the final empty line. [Download tests](../../tests/test_download.py) 333–349. Extensions and nonempty trailers are unsupported. Recheck the response stream interface on runtime changes. |
| Medium · download.py 32–46, 122–200 → 35–78, 192–335 | Confirmed by inspection. Connect and read timeouts alone had no cumulative bound across progress, redirects, retries or waits. | One monotonic budget plus an interrupt timer. Tests 377–453 cover simulated delays at six stages and a single blocking read making progress every 20 ms interrupted by a 300 ms budget. Requires a dedicated Linux main thread with an available timer. Cleanup can outlast expiry. |
| Medium · [storage.py](../../src/data_collection/storage.py) 27–55 → 19–76, download.py 283–end, archives.py 206–end | Confirmed by inspection. Space checks and publication assumed exclusive use without enforcing it. | A nonblocking advisory lock spans preflight through publication. Tests 483–end reject five symlink paths, block competing download and extraction, kill a child in each operation and verify restart without deleting orphan staging files. Only cooperating processes are excluded. |
| Medium · [manifest.py](../../src/data_collection/manifest.py) 69–132 → 72–end | Confirmed. A 404 received a success timestamp. Invalid acquisition time, negative attempts, float byte count or HTTP code and numeric ETag were accepted. The writer stamped every outcome alike and the reader relied on partial equality checks. | Schema 3A.2 distinguishes completion, successful retrieval and local reuse. Validate types, chronology, status, identity, unique fields and checksum claims on read and publication. Tests 351–375, 421–428 and 456–480. A local manifest is not independently authenticated. |

## Existing controls and recovery

- No acceptance reproduced for duplicate equal or conflicting Content-Length, simultaneous length and transfer encoding, missing terminal chunk, nonhex size or unsupported encoding. Existing truncation and trusted checksum tests remain in force. All nine configured sources returned HTTP 200, Content-Length and no transfer or content encoding on direct HEAD checks. GET framing and dataset compatibility remain unverified.
- No loss of a previous valid revision reproduced. The original repeat, refresh, interrupted transfer, cancellation, disk pressure, damaged cache and manifest failure tests still pass. The new revision test keeps both objects and returns the second after a failed refresh. A cache hit proves local integrity only. Follow the [restart procedure](../acquisition.md#limits-and-recovery).
- No cricket datasets, photos, new dependencies or services were used. Actual member inventory, schema and coverage checks require [Phase 3B approval](../project_progress.md).

## Commands and measurements

The targeted command `.conda/cricintel/bin/python -I -m pytest -q tests/test_download.py tests/test_archives.py` passed 114 tests. The first truncation fixture also shortened the output, so the reproducer was corrected to assert full output, matching CRC and missing EOF before testing rejection.

`CRICINTEL_TEST_HTTPS=1 .conda/cricintel/bin/python -I -m pytest -q` passed 140 tests in 2.90 s, including the 94 original cases and both HTTPS checks. No skips. GNU time reported 3.13 s elapsed, 68% CPU and 42,524 KiB peak RSS. Near the run, `free -b` showed 3.99 GiB available and `df -B1 .` showed 91.22 GiB free. No acquisition output directory was created. `.conda/cricintel/bin/python -I -m pip --no-cache-dir check` reported no broken requirements. Additional cost was ₹0.

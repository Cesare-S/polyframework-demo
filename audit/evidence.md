# Diagnostic evidence — PolyFramework 0.3.1

## Scope and reproducibility

Public Linux AMD64 binary SHA-256:
`29321637d322b078b27ad5acd521d6d930fd4a9f8b89e456893feafc9ed4e14f`.
GitHub-hosted Ubuntu runner, native PHP and Python, PyMuPDF 1.26.7.
No private framework code or patched SDK was used at runtime.

- [Corrected diagnostic run 52779887083](https://github.com/Cesare-S/polyframework-demo/actions/runs/52779887083), commit 0a6e7b7.
- [Extended diagnostic run 52780560508](https://github.com/Cesare-S/polyframework-demo/actions/runs/52780560508), commit b5a53cd.
- [Initial invalid commerce test](https://github.com/Cesare-S/polyframework-demo/actions/runs/52778476364): JSON sent with the wrong media type; HTTP 415 is expected. Its original RSS aggregation also omitted some descendants.

Both corrected runs completed with no failed diagnostic assertions. A passing burst test means that the observed HTTP codes were permitted and all accepted jobs completed, not that every request was accepted.

## Findings

| Scenario | Evidence | Interpretation |
| --- | --- | --- |
| OCR | 30 native OCR calls: Python RSS 67,648 -> 348,916 KiB. 30 identical PDFs via PolyFramework: Python aggregate RSS 99,392 -> 386,892 KiB. PHP approximately stable. | Similar growth outside the framework. Investigate OCR library/process lifecycle separately. Not proof of absence of framework memory issues. |
| Lost acknowledgement | Two runs: HTTP 503 after forced PHP exit, same accepted job ID recovered with a stable key, exactly one SQLite order, correct result. | Existing submission deduplication works in this scenario, within retention. No exactly-once external effects guarantee. |
| Queue capacity | Count and MiB limits returned -32012; count capacity became available after retention; small submission accepted after byte rejection. | Existing bounded queue behavior verified. |
| Binary integrity | 12 exact upload/job/download round trips (three each of 64 KiB, 1, 4, 8 MiB). Median whole-cycle times 58, 64, 103, 191 ms. Worker RSS stable; core sampled maximum 70,844 KiB, idle 60,968 KiB. | No corruption observed. Samples are post-operation RSS, not heap peaks or internal copy counts. Long-running retention and core RSS still need observation. |
| CSV concurrency | 16 clients, 3 x 32 submissions per setting. Default 3 waiters/2 instances per namespace: 44/96 accepted. 16 waiters/2 instances: 96/96. 16 waiters/4 instances: 96/96. All accepted jobs finished. | Waiter tuning solved rejection for this workload; doubling workers did not improve acceptance. |
| Commerce concurrency | Immediately after crash/recovery: 5/24 and 4/24 accepted with 4 clients. | Isolate recovery, SQLite and admission pressure; CSV findings cannot be generalized to this case. |

Four-client CSV bursts accepted 96/96 in every configuration. Final sampled aggregate RSS for the three 16-client configurations: 158.5, 168.1, 295.5 MiB. This sums process RSS, so shared pages may be counted multiple times.

## Disposition

Do not change scheduler, SDK memory management or job protocol based on these results alone. Improve guidance for stable keys, bounded queues and waiter settings after completing the workload-specific tests. Next run: fresh and recovered commerce pools, repeat safe orders after rejected requests, and a bounded binary retention soak. Full application UI, authentication, browser testing, Docker app deployment and extended mixed-workload tests remain outside this diagnostic evidence.

## Follow-up diagnostic run

[Run 52781434113](https://github.com/Cesare-S/polyframework-demo/actions/runs/52781434113), commit a2851c0, succeeded. No failed assertions.

- Commerce: four configurations (3/16 waiters, fresh/recovered pools), three trials of 24 orders each, four concurrent clients. All 288 orders accepted on first attempt and completed. Unique job IDs and exact SQLite cardinality verified; two additional crash warm-up orders excluded from the 288. Earlier immediate post-crash rejection is consistent with transient recovery, not conclusively attributed to a specific scheduler mechanism.
- Binary soak: 200 exact 1 MiB upload/download round trips over 128.03 seconds including idle observation; 400 MiB combined application payload. Core RSS 10,584 KiB initially, 33,060 KiB at 20, 34,516 KiB at 200, 34,836 KiB after idle. PHP 96,664 -> 96,932 KiB; Python 34,392 KiB throughout. Core file descriptors remained 20 in every sample. Database grew from 32,768 bytes to 16,777,216 at 20 operations, then 33,689,600 at 120 and remained there through idle. This is compatible with bbolt high-water allocation and retention reuse. Physical file size is not the logical queue budget. No corruption or unbounded growth demonstrated in this short run. Peak allocations and hours-long behavior remain unverified.

## Diagnostic disposition

The four original concerns do not presently justify a core rewrite or SDK changes. Document stable operation keys, transient 503 retry behavior, waiter tuning and OCR dependency attribution. Keep v0.3.1 pinned for the next validation phase. The diagnostic suite is complete within its stated scope; complete authenticated applications, browser workflows, mixed sustained loads, Docker deployment, IDE experience and architecture consolidation are still pending. Do not equate the green diagnostic run with production readiness.


## First full application run — 52784911406

Commit 0845ecb. Diagnostic and mixed jobs passed; browser and Docker failed. Browser commerce passed all tested security, UI and restart flows. Documents passed security, processing and download, then failed the strict mobile overflow assertion; analytics was not reached. Docker failed in BuildKit before container startup: the fixture had changed storage ownership to UID 65534 and mode 0700 before image construction. Mixed workload completed 600 operations (200 per app, 100 per client) in five minutes, zero submission retries, all results verified and downloaded, exact database row/job cardinality (200/200 each) and commerce stock consistency. The mixed document workload uses text PDFs, not repeated OCR. The correction retains the strict overflow check and private storage permissions, changes their application order, and reports each app independently even when one fails. Revalidation pending.

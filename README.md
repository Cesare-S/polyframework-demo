# PolyFramework independent validation 03

Pinned public release: **0.3.1**. Three fresh API-first applications are assembled from the installed CLI's generated project, with independent application controllers and services in this repository. No framework source or modified SDK is used at runtime. Previous validation is retained in Git history at 33846802c2e2288f3690bab26318aa3ae6e915af.

Run `python3 audit/run.py /path/to/poly` on Linux with PHP CLI + PDO SQLite, Python, PyMuPDF and English Tesseract data installed. The runner creates three disposable projects using poly create and overlays application code. All inputs are synthetic. CI downloads the exact public binary, checks VERSION and SHA256SUMS, and retains stdout and stderr. It never uses the private source repository or secrets.

- commerce: durable SQLite orders, receipt jobs, interrupted dispatch acknowledgement, concurrent order retries.
- documents: PDF upload, OCR, output download, direct OCR comparison, worker RSS and resource integrity.
- analytics: CSV aggregation, output downloads, count/byte admission and retention, concurrent HTTP submissions.

This is an initial diagnostic suite, not a production audit or a claim that the earlier issues have been resolved. Raw timings, HTTP statuses and RSS are observations; use repeated controlled runs before assigning causes. No authentication or public deployment is provided. API services bind to loopback and use synthetic data only.

The first CI run rejected the commerce request with HTTP 415 because the audit harness sent JSON as application/octet-stream. The corrected harness sends application/json, preserves the original accepted job ID before the intentional worker exit, and compares it with the retry. Process memory now groups all descendants by PPID and runtime; prior aggregate RSS samples are not comparable. RSS is not unique memory and does not establish a leak by itself.

Follow-up diagnostics: repeated binary round trips of 64 KiB, 1, 4 and 8 MiB use streaming SHA-256 without OCR, and verify exact returned bytes. The pool matrix repeats identical CSV bursts with 3/16 waiters, 2/4 instances per namespace and 4/16 clients, recording response times, accepted and completed jobs, and RSS. These are configuration comparisons, not a production capacity guarantee. They do not measure internal copy counts or peak allocations.

Recorded findings: [diagnostic evidence](audit/evidence.md). Follow-up isolates clean versus recovered commerce pools and verifies safe retries and order cardinality, and runs a two-minute paced 1 MiB binary retention test with RSS, database size and descriptor samples. The latter is a short soak, not a long-duration production test.

## Application validation phase

See [the three standalone application overlays](applications/README.md). The existing diagnostic harness remains unchanged; audit/full.py adds browser/authorization and restart, a five-minute mixed native workload across all three engines, and a Docker Compose recreation scenario for every app. These are new acceptance tests, not yet observed results. CI stores browser screenshots and execution evidence.
## Independent validation 04

See [fresh-project database acceptance](validation04/README.md), using public v0.4.0. The v0.3.1 suite remains historical; it is not an upgrade requirement.

# Test results

The application was tested with the public PolyFramework 0.1.0 Linux amd64 executable. Its SHA-256 matched the scaffold's recorded digest, `e8b423d9fa24ee5c4ed3d8bed0271b2ad9ce865a4b0b60cd1f3c9662b0a47856`. The client and test database ran on the same development machine.

## Environment

| Layer | Tested configuration |
| --- | --- |
| Host | Ubuntu 24.04.5, Linux 6.8.0-1070-azure amd64, PHP CLI 8.4.27 and CPython 3.14.2 for the standalone release probe |
| Containers | Docker Engine 29.9.2, Compose 5.6.1, Debian trixie-slim amd64 application image |
| Runtime | PHP CLI 8.4.28 with PDO PostgreSQL, CPython 3.13.5, PostgreSQL 17 Alpine |
| Packages | Composer Debian 2.8.8-1+deb13u4, php-fpdf 3:1.8.4.dfsg-3, php8.4-pgsql 8.4.28-1~deb13u1, libpq5 17.12-0+deb13u1, psycopg 3.2.9, Chart.js 4.4.9 |

## Public framework probe

Run `python3 tests/python/framework_probe.py --poly "$(command -v poly)"`. It starts the public binary in a temporary project and opens real HTTP connections to both SDK-backed workers.

| Check | Observation |
| --- | --- |
| Startup and routing | `poly validate` passed. Native PHP and Python handlers returned 200. Captured path text was escaped and UTF-8 round-tripped. |
| HTTP request metadata | Query values, form bodies and multipart filenames/content were absent from action arguments. A marker set in the parent environment was absent in both workers. |
| Result contract | A raw result with a status, custom header and body returned 500 and omitted the header. A nested array passed as view context returned 500. |
| SDK interoperability | Named PHP and Python web methods registered. The distributed guide documents general calls as future work. The probe did not find the named PHP client class or Python callable API. |
| Worker exceptions | The failing action returned 500 and the next PHP action returned 200. An explicit stderr marker appeared in logs. The exception message did not. |
| Busy worker and timeout | Busy Python returned 503 and concurrent PHP returned 200. The isolated sleeper returned 504 after 2.002 and 2.003 seconds in two probe runs. Later Python actions returned 503 and the HTTP direct view still returned 200. SIGTERM closed the listener. |
| Payload boundary | Plain ASCII view strings of 64, 256, 512 and 768 KiB rendered with status 200. A string of 1 MiB returned 500. The probe measures one PHP action and includes SDK framing overhead. The exact universal transport limit and Python limit were outside this check. |

## Application verification

| Check | Result |
| --- | --- |
| Clean Compose startup | New PostgreSQL volume, one-shot migration, both framework health routes and app health check passed. The second seed invocation reported that demo data was already present. |
| PHP and Python unit checks | PHP validated amount, quantity, date and text edge cases. Four Python forecast unit tests passed. |
| Authentication and CRUD | Registration code, cookie flags, protected routes, login/logout, CSRF, product and supplier changes, search and safe rendering passed over HTTP. |
| Stock and sales | Invalid withdrawal, atomic rollback of a two-line sale, totals in cents and two competing sessions passed. Exactly one sale was accepted for the remaining stock. |
| CSV and reports | Multipart delivery, invalid-row reporting, confirmation, replay rejection, historical imports, attachment headers and PDF bytes passed. |
| Analytics | The native Python action calculated forecasts, handled insufficient history and persisted snapshots consumed by the PHP dashboard. |
| Chromium browser | Playwright 1.58.2 with Chromium 145.0.7632.6 in its matching Docker image passed desktop and mobile layout, navigation, sign-in/sign-out, catalog search and both Chart.js visualizations. No browser errors were observed. |
| Restart | Restarted the database, framework and app services. Health checks passed. The smoke test signed in again and found its product and the saved analytics snapshot. PostgreSQL and the framework listener had no published host port. |

The full suite ran against the seeded environment with an empty volume at startup, using the Docker listener at `127.0.0.1:18082`. It recorded ten sequential requests for each page after the functional assertions and one request for each write.

| Request | Samples | Median | Maximum |
| --- | ---: | ---: | ---: |
| Overview | 10 | 41.9 ms | 75.4 ms |
| Products | 10 | 34.6 ms | 51.9 ms |
| Inventory | 10 | 33.9 ms | 56.6 ms |
| Analytics | 10 | 35.9 ms | 57.7 ms |
| Multipart preview | 1 | 20.7 ms | 20.7 ms |
| Analytics refresh POST | 1 | 81.1 ms | 81.1 ms |

## Scope

The smoke suite makes real HTTP requests to the PHP ingress and follows native action dispatch into the public engine and both runtimes. It uses test users with independent sessions for a two-request contention case. Test quantities are the deterministic seed and an independently named set of products, suppliers and import records. The seed contains 50 products, five categories and 10 suppliers.

No aggressive load testing, deployment testing, native host platform matrix beyond Linux amd64 or formal security assessment was performed. The timing samples are local end-to-end measurements. The analytics POST includes the gateway, Python action and persistence. Native PHP-to-Python RPC latency is unavailable because the public release supplies no SDK client for that operation.

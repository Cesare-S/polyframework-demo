# Issue log

| ID | Category | Priority | Status | Observation |
| --- | --- | --- | --- | --- |
| ENV-01 | Tooling issue | P2 | Resolved | The host sandbox could not resolve github.com during `git clone`. The approved network retry cloned the demo. This is unrelated to PolyFramework. |
| ENV-02 | Tooling issue | P2 | Resolved | `command -v poly` found no host CLI in PATH. The existing demo pins the public Linux amd64 release 0.1.0 and publishes its digest in the Dockerfile. |
| ENV-03 | Tooling issue | P2 | Resolved | `docker ps` in the sandbox returned `permission denied` on `/var/run/docker.sock`. Compose needs access to the existing Docker daemon. |

Initial review of the distributed PolyInsight README and AGENTS identifies string path arguments and HTML view results as the public action contract. The demo already uses a PHP ingress to receive multipart requests. The README documents query/body input, general RPC, JSON and redirects as future work. Runtime checks are tracked separately as they are performed. No time measurements were collected for the initial review.

## APP-01 · Non-root image could not traverse source directories

- **Category / severity / status:** Application bug, P1, resolved and retested with the Dockerfile permission fix.
- **Environment:** PolyFramework 0.1.0, Docker Engine 29.9.2, Debian trixie-slim, Linux amd64 sandbox checkout.
- **Expected:** The one-shot migration opens its Composer-loaded classes as UID 65534.
- **Observed:** The first `docker compose -p polystock-eval up -d --build --wait` stopped with migration exit 255. PHP reported `Failed to open stream: Permission denied` for `app/services/php/Db.php`, followed by `Class "PolyStock\\Db" not found`. The workspace directory modes were 0754, which prevented traversal by the container user.
- **Reproduction:** Build the initial extended Dockerfile with application directories lacking the other-execute bit, then run the migration service as UID 65534.
- **Impact / fix:** Normalize read and traversal permission in the image. Keep the framework and gateway running as UID 65534. No engine change is needed.
- **Attempts / time:** One failing startup observed. Time spent diagnosing was not measured.

## PF-01 · Worker process does not receive database environment

- **Category / severity / status:** Configuration issue and documentation gap, P1, workaround implemented.
- **Environment:** Public PolyFramework 0.1.0, Docker Engine 29.9.2, Debian trixie-slim amd64.
- **Operation / expected:** Run the two-runtime application with PostgreSQL configuration supplied to the framework service through Compose. An application worker can load its connection settings.
- **Observed:** `GET /register` returned HTTP 500 with no matching worker diagnostic. A name-only read of `/proc/*/environ` showed `PGHOST`, `PGDATABASE`, `PGUSER` and `PGPASSWORD` in the engine process and none of them in either worker. Both workers had `POLY_SDK_ROOT` and `PATH`. No value was printed.
- **Reproduction:** Start the project with `docker compose up -d --build --wait`. Inspect the names received by each process via `/proc/<pid>/environ` inside the framework container, or use the environment marker in the framework probe.
- **Impact / workaround:** Configuration needed an application bootstrap that writes a UID-only file in private container storage. The production-facing README should explain worker environment isolation and a supported secret/configuration injection mechanism. Relevant components are worker startup and manifest configuration.
- **Attempts / time:** One failing HTTP suite run before inspecting the engine and workers. Time spent diagnosing was not measured.

## PF-02 · Actions receive only path fields and return HTML views

- **Category / severity / status:** Missing framework feature, P1, confirmed in the public release.
- **Environment:** PolyFramework 0.1.0, PHP 8.4.27, CPython 3.14.2, Ubuntu 24.04 amd64.
- **Operation / expected:** Read query parameters, form values, multipart files and request metadata in an action. Return status, headers or a bounded byte response.
- **Observed:** The two-runtime probe returned only the captured path for requests with conflicting query/form values and for multipart. A custom result with status 201 and a header returned HTTP 500 and omitted the header. Passing an array in the native view context also produced HTTP 500. Both route methods registered and worked with path-only input.
- **Reproduction:** `python3 tests/python/framework_probe.py --poly "$(command -v poly)"` exercises GET, POST, multipart, a raw response and nested context against independent workers.
- **Impact / workaround:** The gateway handles request metadata, multipart, access control, custom status and download headers. The framework executes protected page actions, escapes the response model and serves assets. Native redirects, binary responses, authentication middleware and file uploads remain unavailable.
- **Proposal:** Extend the route/handler contract and SDK helpers with request metadata, bounded bodies and typed responses. Provide streaming uploads/downloads with documented limits and ownership. Put route-level security hooks before dispatch. Relevant components are the listener, protocol and SDKs.
- **Attempts / time:** One successful release probe. Engineering time was not measured.

## PF-03 · Worker-to-worker calls have no public client API

- **Category / severity / status:** Missing framework feature, P1, blocked in both directions.
- **Environment:** PolyFramework 0.1.0, public application guide and both SDKs loaded by the actual CLI.
- **Operation / expected:** Have a PHP action call a registered Python forecast and return the result. Have Python retrieve a rule from PHP using the same public mechanism.
- **Observed:** The generated guide lists general calls as future work. The probe found no public PHP `PolyFramework\\Client` class or Python `call` function, while explicitly registered PHP and Python HTTP actions worked independently. The release CLI help lists no general API client workflow.
- **Reproduction:** Read the generated guide, then run `python3 tests/python/framework_probe.py --poly "$(command -v poly)"`. The two independent workers verify the documented execution model and record named client entry-point availability.
- **Impact / workaround:** The direct calls are blocked. A browser request goes through a native Python action to compute forecasts persisted in PostgreSQL. PHP subsequently reads the stored forecasts as business data for its dashboard.
- **Proposal:** Document and implement the caller API with named grants, JSON values, timeout, cancellation, errors, payload limits and nested-call policy. Relevant components are engine dispatch, manifest, wire contract and both SDKs.
- **Attempts / time:** One guide review and one release probe. Engineering time was not measured.

## PF-04 · Limited correlation and recovery after action errors

- **Category / severity / status:** Developer experience issue, P1, confirmed.
- **Environment:** PolyFramework 0.1.0, PHP 8.4.27, CPython 3.14.2, Ubuntu 24.04 amd64.
- **Operation / expected:** Diagnose a worker exception and recover a worker following timeout.
- **Observed:** An exception returned HTTP 500 and the next PHP action returned 200. Explicit worker stderr appeared in the engine output. The exception message did not. A second request to a busy worker returned 503, while a simultaneous PHP request returned 200. The sleeping Python action returned 504 after about 2 seconds. Subsequent requests to that worker returned 503 while direct views remained available.
- **Reproduction:** Run `tests/python/framework_probe.py` against public 0.1.0. It uses a file marker to know when the isolated sleeper has entered the Python handler.
- **Impact / workaround:** Log a sanitized application error class and SQLSTATE to stderr. Health checks exercise both workers. Restart the framework service after a worker is terminated.
- **Proposal:** Add request IDs and structured events for action errors and timeout/exit. Document restart behavior and plan bounded worker recovery with readiness state. Relevant components are dispatch, process supervision, CLI logging and SDK diagnostics.
- **Attempts / time:** One successful probe. The client-observed duration was 2.003 seconds. Investigation time was not measured.

## PF-05 · Single-language scaffold and dependency workflow require manual composition

- **Category / severity / status:** Developer experience issue, P2, confirmed.
- **Environment:** PolyFramework 0.1.0 on Linux amd64, generated Docker setup.
- **Operation / expected:** Create a PHP/Python application with persistence and confirm runtime health.
- **Observed:** `poly create PolyStock` generated a PHP project with a single-runtime Dockerfile and guide. `poly --help` and `poly doctor` showed the intended single-worker path. The Python worker, route, language directories, database adapter, psycopg environment and Compose dependency chain were added explicitly. No migration or native test runner was listed.
- **Reproduction:** Run `poly create` in a fresh directory, inspect `poly.toon`, `routes/web.poly`, the Dockerfile and `poly doctor`. Compare with the mixed-runtime app and run `poly validate` after adding Python.
- **Impact / workaround:** Manually declare each additional worker and dependency. Docker and language tools own the package build. Transactional SQL migrations live in the app.
- **Proposal:** Publish a mixed-runtime Docker example with DB configuration and one integration test. Add a check to `poly doctor` for the worker interpreter and optional package import. Relevant components are the starter, Docker example and CLI diagnostics.
- **Attempts / time:** One fresh scaffold was generated with 0.1.0. Engineering time was not measured.

## APP-02 · Readiness checks competed for the PHP action slot

- **Category / severity / status:** Application bug, P2, bounded GET retry implemented.
- **Environment:** PolyFramework 0.1.0, Docker Compose 5.6.1, seeded evaluation database.
- **Operation / expected:** Navigate inventory during integration tests while Compose probes worker readiness.
- **Observed:** A sequential `GET /inventory` intermittently returned 503 after an otherwise successful movement. The release probe independently reproduced 503 whenever a second request reaches a busy worker. The application health check used the same single PHP dispatch slot.
- **Reproduction:** Run both the worker readiness check and the HTTP suite against the application. Use the release probe's sleeping action for a deterministic 503.
- **Impact / fix:** Retry eligible page reads twice with 25 ms and 75 ms pauses. Submissions continue to execute once. A sustained 503 remains visible with `Retry-After`.
- **Attempts / time:** One failing clean-stack suite run observed before mitigation. Diagnostic time was not measured.

## ENV-04 · Chromium shared libraries missing from the host

- **Category / severity / status:** External dependency issue, P2, resolved using the Playwright container.
- **Environment:** Ubuntu 24.04 amd64 host, Playwright 1.58.2 and Chromium 145.0.7632.6. PolyFramework 0.1.0 serves the test app.
- **Operation / expected:** Run the optional desktop and mobile browser smoke test on the host.
- **Observed:** Chromium exited 127 with `error while loading shared libraries: libatk-1.0.so.0`. `ldd` reported additional missing graphical libraries. The application HTTP suite uses Python and could proceed independently.
- **Reproduction:** Install Chromium using Playwright 1.58.2 on this host and run `node tests/browser-smoke.cjs` with demo test credentials.
- **Impact / workaround:** Run the smoke test in the matching Playwright image with its browser dependencies. Keep the application image unchanged.
- **Attempts / time:** The host launch failed once. A container run initially failed to resolve the runner dependency because it was mounted outside a node_modules directory. The run passed after correcting the mount. Investigation time was not measured.

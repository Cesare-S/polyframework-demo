# Feature requests

| Priority | Proposal | Motivation and owner |
| --- | --- | --- |
| P1 | Document and support explicit worker config and secret injection | Database settings disappeared at process creation. Add an intentional manifest contract and a `doctor` check in worker startup tooling. |
| P1 | Add a web request and response contract | Query, cookies, multipart, binary bytes, redirects and status are required for ordinary application routes. Scope bounded requests and supported streaming to the engine/protocol/SDKs. |
| P1 | Implement public bidirectional client RPC | Two workers can serve HTTP today. Build direct calls with scoped grants, bounded JSON values, diagnostics and an explicit deadline policy. Cover both directions and nested-call depth with real-process tests. |
| P1 | Add diagnosable worker failure and health | A timed-out process retires and cannot serve its routes. Add correlated structured events and define recovery and health semantics before adding a deployment workflow. |
| P2 | Add route listing and startup diagnostics | The app needed to reconcile route declarations, worker exports and ingress names. Expose resolved methods, actions and missing registrations with a CLI listing or extend `doctor`. |
| P2 | Publish a supported integration test starter | The experiment needed real HTTP probes for auth, uploads, downloads and worker loss. A documented minimal native test harness would lower setup cost. |
| P2 | Add shared layouts, typed view context and form support | A grid required serializing view data manually and rendering client-side. Start with structured, escaped context and explicit examples. |
| P2 | Add a mixed-runtime Docker template and upgrade guide | The scaffold was PHP-only and pinned a binary. Publish the exact path to add Python, a venv, a PostgreSQL driver and migrate to a new engine release. |
| P3 | Evaluate app command hooks if more projects need them | This app has a seed and migration runner invoked through Compose. An app-command convention might improve discoverability after actual usage broadens. |

Controller and service generators, a framework-wide dependency manager and an interactive console were evaluated against this application. Explicit registration, Composer, pip and the DB shell covered the observed needs. Further CLI expansion can wait for more evidence.

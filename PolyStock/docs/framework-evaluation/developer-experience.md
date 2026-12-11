# Developer experience

The experiment started from PolyInsight, the existing independent demo, then generated a fresh PHP scaffold with the public Linux amd64 binary. The digest matched the demo Dockerfile and `poly --version` printed `poly 0.1.0`. The generated guide described the directory layout, route syntax, dependency ownership, SDK location and path-only actions. The audit log was opened before feature development. The application was verified against distributed artifacts and public commands.

## Workflow

1. Read the demo and generated application guides, inspect Docker and manifest configuration, run `--help`, `doctor`, `validate` and `create`.
2. Extend the generated app with PostgreSQL, a migration service, a synthetic seed, Composer PSR-4 autoloading, a Python virtual environment and worker dispatch in both languages.
3. Exercise session handling and CRUD through real HTTP. Recover the first Docker migration failure by normalizing the app directory permissions inside the image. Investigate the subsequent registration 500 by inspecting only environment variable names for the actual worker processes.
4. Implement a private configuration bootstrap and keep the first failing cases reproducible in the audit. Run the application and release probes with native PHP and Python processes.
5. Exercise protected pages, CSV imports, reports and a two-client sale contention case using the Docker front door. Test the separate release process for timeout, worker recovery and diagnostics.

## What worked

- The CLI is compact and deterministic. Manifest and route validation are quick, and process startup reports registered worker processes and listening state.
- Named routes are easy to read. The engine serves the same native HTML layout and public assets for either worker. Dynamic markup uses the standard escaping behavior.
- PHP and Python dependencies can use their normal tooling and paths. The Docker layer successfully created and reused a Python virtual environment and Composer autoloader.
- A busy or timed-out worker does not make the other runtime or direct views unavailable. The HTTP probe can reproduce that property without mocks.

## Where the app grew

A commerce workflow needs form/query input, cookie handling, file uploads, access control and downloads. Most HTTP contract integration therefore lives in the PHP gateway. The app also needs a private file for worker DB configuration, one-shot migration entry point, explicit readiness endpoints and independent test scripts. The first three require decisions during Docker and request-path design, before feature work can proceed.

The mixed-runtime split fits this scenario when Python can own a separate analytics workflow and publish database snapshots. A feature requiring an inline PHP-to-Python computation cannot be expressed as a direct SDK call in this release. Capability sources and runnable reproductions are indexed in the [issue log](issues.md) and [test results](test-results.md).

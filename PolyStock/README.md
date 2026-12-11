# PolyStock

PolyStock is an inventory and sales workspace for a small retailer. It uses the public **PolyFramework 0.1.0** CLI for native routes, PHP and Python workers, HTML views and static assets. PHP handles inventory transactions, authentication, CSV imports and reports. The Python worker analyzes sales and stores demand forecasts in PostgreSQL.

## Start with Docker

Use Docker Engine with BuildKit and Docker Compose v2 or newer. The public starter pins the Linux amd64 executable. On ARM hosts the application image requires amd64 emulation. The initial build downloads packages, Chart.js and the checksum-verified release asset from their public hosts.

```sh
cd PolyStock
umask 077
cp .env.example .env
```

Set `POSTGRES_PASSWORD` and `REGISTRATION_CODE` in `.env` to separate random values of at least 16 characters, for example values generated independently with `openssl rand -hex 24`. Use the registration code to admit members to this single shared workspace. The gateway binds to loopback by default. Change `POLYSTOCK_PORT` if port 8080 is occupied.

```sh
docker compose up -d --build --wait
docker compose exec -T framework poly --version
docker compose exec -T framework php config/seed.php
```

Open [PolyStock](http://127.0.0.1:8080/), choose **Register** and enter the registration code. The optional seed creates 50 fictional products, five categories, 10 suppliers and six months of synthetic transactions. Run it on a demo database. Repeating the seed leaves the existing demo records in place.

Compose runs the migrations before serving traffic. To see the current process status or rerun idempotent migrations, use:

```sh
docker compose ps -a
docker compose logs -f app framework
docker compose run --rm migrate
```

Use `docker compose down` to stop the stack. PostgreSQL and its records persist in the named volume. Session files belong to the gateway container, so recreating it requires signing in again. Use the local development gateway only on a trusted host. `COOKIE_SECURE=1` requires HTTPS in front of the gateway.

## Workspace

- **Overview** displays value at purchase cost, active product count, sales and revenue for the selected period, stock alerts, sales charts and the latest replenishment snapshot.
- **Products** supports case-insensitive search, category filters, pagination, sorting, editing and deactivation. Use Inventory to change on-hand quantity.
- **Suppliers** supports contact details, editing, deactivation and links to products.
- **Inventory** records receipts and issues with notes and filters movement history by date and product.
- **Sales** prices each line from the catalog, records items as immutable price snapshots and decrements stock in the same transaction.
- **Analytics** recalculates a 28-day demand estimate and replenishment recommendation from completed UTC days. Products with insufficient history are marked in the forecast table. Refresh after changing sales history or stock if you want updated recommendations.
- **Imports** requires a preview and confirmation. CSV sales are historical records and do not adjust current stock. Use UTF-8, comma separators, one record per line, up to 100 data rows and 256 KiB. See [products.csv](tests/fixtures/products.csv) and [sales.csv](tests/fixtures/sales.csv).
- **Reports** filters by date and downloads CSV or PDF. The inventory report shows current balances with receipts and issues from the selected period.

## Application layout

| Path | Responsibility |
| --- | --- |
| `poly.toon`, `routes/web.poly` | Native listener, worker commands and named action routes |
| `app/controllers/php/http.php` | Browser ingress for sessions, CSRF, HTTP input and downloads |
| `app/controllers/php/stock.php` | Native PHP page handlers |
| `app/controllers/python/dashboard.py` | Native Python analytics page and forecast refresh |
| `app/services/` | Validation, persistence, transactions, forecasts and reports |
| `app/views/`, `public/` | Escaped native HTML layout, JavaScript, CSS and charts |
| `config/migrations/`, `config/seed.php` | Versioned schema and synthetic demo data |
| `tests/` | HTTP, forecast, browser and public-binary regression checks |

The framework listens on the private Compose network. The browser gateway forwards protected page requests to named native routes, using short-lived, single-use tickets bound to the target action. Both workers load database settings from a private file created at startup because the released engine isolates worker environment variables. App-defined migrations and Composer autoloading are independent of PolyFramework. [Workarounds and trade-offs](docs/framework-evaluation/workarounds.md)

## Dependencies

| Dependency | Use | Version and license |
| --- | --- | --- |
| PolyFramework | Native routing, views and process supervision | Public 0.1.0 Linux amd64, MIT, digest pinned in Dockerfile |
| PHP and PDO PostgreSQL | Domain code and transactional persistence | Debian trixie PHP 8.4 with matching `php-pgsql`, PHP License 3.01 |
| Composer | PHP PSR-4 autoload and platform requirement checks | Debian trixie Composer 2.x, MIT. No third-party Composer packages are required. |
| Python | Forecasting with the standard library | Debian trixie Python 3.13, PSF License |
| Psycopg and libpq | PostgreSQL queries from Python | psycopg 3.2.9, LGPL-3.0-only, and the Debian libpq client, PostgreSQL License |
| typing-extensions | Psycopg compatibility on older Python | 4.14.1, PSF License 2.0, installed only on Python below 3.13 |
| PostgreSQL | Database and persistent storage | PostgreSQL 17 Alpine official image, PostgreSQL License |
| Chart.js | Local chart rendering | 4.4.9 browser UMD build, MIT, digest pinned. [License](licenses/Chart.js.LICENSE.md) |
| FPDF | PDF reports | Debian trixie `php-fpdf` 1.8.4, permissive FPDF license packaged by Debian |
| Playwright | Optional browser regression test | 1.58.2, Apache-2.0, development and test only |

The application containers target Linux amd64. Debian and its base packages, as well as the PostgreSQL 17 base image, receive patch updates through their selected distribution tags. The tested package revisions are recorded in the [test results](docs/framework-evaluation/test-results.md). The Docker image preserves packaged notices and the upstream Chart.js and PolyFramework notices.

## Test

```sh
docker compose exec -T framework poly validate
python3 -m unittest discover -s tests/python -p 'test_*.py'
php tests/php/validation.php

# Run against a seeded throwaway workspace.
set -a
. ./.env
set +a
python3 tests/python/http_smoke.py --base "http://127.0.0.1:${POLYSTOCK_PORT:-8080}" --suffix eval
docker compose restart --no-deps db framework app
docker compose up -d --wait
python3 tests/python/http_smoke.py --base "http://127.0.0.1:${POLYSTOCK_PORT:-8080}" --suffix eval --verify

# With the public CLI and PHP/Python interpreters installed locally.
python3 tests/python/framework_probe.py --poly "$(command -v poly)"
```

Choose a new `--suffix` for repeated runs of the full HTTP suite. Use the same suffix for its `--verify` run. The optional browser test requires Playwright 1.58.2 and Chromium. Run `node tests/browser-smoke.cjs` with `POLYSTOCK_URL`, `POLYSTOCK_TEST_EMAIL` and `POLYSTOCK_TEST_PASSWORD` set for a demo account. Set `PLAYWRIGHT_MODULE` to the installed Playwright module if it is outside this project.

Read the [release evaluation](docs/framework-evaluation/final-assessment.md), [issue log](docs/framework-evaluation/issues.md) and [original scaffold guide](docs/framework-evaluation/generated-guide.md).

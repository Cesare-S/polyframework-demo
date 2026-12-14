# Field Supply

Browse gear, set quantities on one page and preview a demo checkout. Picks use the first fictional customer. Sales aggregates seeded orders.

Local public demo only. All displayed data is readable by anyone reaching the listener. Use synthetic data only. No account or protected writes. See [validation](../reports/ecommerce.md) and [original SDK guide](STARTER.md) (starter routes have been replaced).

Install [PolyFramework 0.1.0](https://github.com/Cesare-S/PolyFramework-Releases), PHP 8.4 with PDO SQLite, Python 3.14 and no additional packages. From this folder run

~~~sh
php config/seed.php
poly doctor
poly validate
poly dev
~~~

Open http://127.0.0.1:8081/ and restart after changes. Keep storage private and writable. In another terminal from this folder run

~~~sh
php tests/php/orders.php
python3 tests/python/web.py
~~~

For Docker after preparing the same demo data, stop native poly, then run `LOCAL_UID=$(id -u) LOCAL_GID=$(id -g) docker compose up --build`. Stop with `docker compose down`. The bind mount persists storage. See the benchmark report for actual container test status.

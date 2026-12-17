# Field Supply

Browse gear, set quantities on one page and preview a demo checkout. Picks use the first fictional customer. Sales aggregates seeded orders.

Use synthetic data on loopback only. Public pages show the demo catalogue or seeded examples. Open **Private workspace** to register or sign in. The browser keeps an authorization token for this tab. The token expires after two hours. Sign out to revoke it. Use [the API guide](../API.md) for automation. See [the validation report](../ecommerce.md) and [the generated guide](STARTER.md).

Install [PolyFramework 0.2.0](https://github.com/Cesare-S/PolyFramework-Releases), PHP 8.4 with PDO SQLite, Python 3.14 and no additional packages. From this folder run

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

For Docker after preparing the same demo data, stop native poly, then run `LOCAL_UID=$(id -u) LOCAL_GID=$(id -g) docker compose up --build`. Stop with `docker compose down`. The bind mount persists application data. A named volume persists the job queue. Use one deployment mode per copy because native and container queues are separate, while the application index is shared. Never run two owners of the same queue. Rebuild if the volume owner changes and check permissions on existing volumes.

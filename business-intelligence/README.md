# Metric Studio

Import trusted synthetic CSV or XLSX with `python config/import.py file.csv` after activation. Use header date,category,amount, ISO dates, ASCII category codes and decimal points (max two places). Imports append snapshots. Chart shows absolute amounts, signed labels and the last 90 active days.

Local public demo only. All displayed data is readable by anyone reaching the listener. Use synthetic data only. No account or protected writes. See [validation](../reports/business-intelligence.md) and [original SDK guide](STARTER.md) (starter routes have been replaced).

Install [PolyFramework 0.1.0](https://github.com/Cesare-S/PolyFramework-Releases), PHP 8.4 with PDO SQLite, Python 3.14 and the packages in requirements.txt. From this folder run

~~~sh
python3 -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt
python config/seed.py
poly doctor
poly validate
poly dev
~~~

Open http://127.0.0.1:8083/ and restart after changes. Keep storage private and writable. In another terminal from this folder run

~~~sh
. .venv/bin/activate
python tests/python/check.py
python3 tests/python/web.py
~~~

For Docker after preparing the same demo data, stop native poly, then run `LOCAL_UID=$(id -u) LOCAL_GID=$(id -g) docker compose up --build`. Stop with `docker compose down`. The bind mount persists storage. See the benchmark report for actual container test status.

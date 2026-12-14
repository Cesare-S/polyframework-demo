# Papertrail

Browse and search synthetic files. To import a trusted local example run `php config/import.php example.pdf tag` then `.venv/bin/python config/index.py`. Same names replace metadata. Run one importer at a time. Preview repeats extraction synchronously. English OCR only.

Local public demo only. All displayed data is readable by anyone reaching the listener. Use synthetic data only. No account or protected writes. See [validation](../reports/document-management.md) and [original SDK guide](STARTER.md) (starter routes have been replaced).

Install [PolyFramework 0.1.0](https://github.com/Cesare-S/PolyFramework-Releases), PHP 8.4 with PDO SQLite, Python 3.14 and PHP fileinfo, curl and the packages installed below. From this folder run

~~~sh
sh config/setup.sh
sh config/seed.sh
. .venv/bin/activate
poly doctor
poly validate
poly dev
~~~

Open http://127.0.0.1:8082/ and restart after changes. Keep storage private and writable. In another terminal from this folder run

~~~sh
. .venv/bin/activate
python tests/python/files.py
python3 tests/python/web.py
~~~

For Docker after preparing the same demo data, stop native poly, then run `LOCAL_UID=$(id -u) LOCAL_GID=$(id -g) docker compose up --build`. Stop with `docker compose down`. The bind mount persists storage. See the benchmark report for actual container test status.

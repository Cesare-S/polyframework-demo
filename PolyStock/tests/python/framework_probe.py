"""Black-box checks against an installed public PolyFramework executable."""

import argparse
from concurrent.futures import ThreadPoolExecutor
import os
from pathlib import Path
import socket
import subprocess
import tempfile
import time
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


PHP = """<?php
use PolyFramework\\Worker;
require getenv('POLY_SDK_ROOT') . '/php/Worker.php';
Worker::serve([
    'php.echo' => static fn(array $path): array => Worker::view('echo', [
        'input' => json_encode($path, JSON_UNESCAPED_UNICODE),
        'environment' => getenv('POLYSTOCK_PROBE_MARKER') === false ? 'absent' : 'present',
        'client' => class_exists('PolyFramework\\Client') ? 'present' : 'absent',
    ]),
    'php.size' => static fn(array $path): array => Worker::view('echo', [
        'input' => str_repeat('a', (int)$path['bytes']), 'environment' => '', 'client' => '',
    ]),
    'php.raw' => static fn(array $path): array => ['status'=>201,'headers'=>['X-Probe'=>'check'],'body'=>'binary'],
    'php.typed' => static fn(array $path): array => Worker::view('echo', ['input'=>['nested']]),
    'php.throw' => static function (array $path): array {
        fwrite(STDERR, "poly-probe-worker-stderr\\n");
        throw new RuntimeException('poly-probe-exception');
    },
]);
"""

PYTHON = """import os
from pathlib import Path
import sys
import time
sys.path.insert(0, str(Path(os.environ["POLY_SDK_ROOT"]) / "python"))
import polyframework as sdk

def slow(path):
    Path("worker-started").write_text("yes")
    time.sleep(20)
    return echo(path)

def echo(path):
    return sdk.view("echo", {"input": path.get("name", ""),
                             "environment": "present" if os.getenv("POLYSTOCK_PROBE_MARKER") else "absent",
                             "client": "present" if hasattr(sdk, "call") else "absent"})

sdk.serve({"python.echo": echo, "python.slow": slow})
"""

ROUTES = """GET / show health
GET /php/{name} call php.echo
POST /php/{name} call php.echo
GET /size/{bytes} call php.size
GET /raw call php.raw
GET /typed call php.typed
GET /throw call php.throw
GET /python/{name} call python.echo
GET /slow call python.slow
"""

VIEW = """<p>{{ .input }}</p><p id="env">{{ .environment }}</p><p id="client">{{ .client }}</p>"""


def wait_for(predicate, seconds=8):
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        if predicate():
            return
        time.sleep(0.025)
    raise AssertionError("Condition was not reached before the local test timeout")


def run(binary):
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    with tempfile.TemporaryDirectory(prefix="polystock-framework-probe-") as directory:
        root = Path(directory)
        (root / "app/views").mkdir(parents=True)
        (root / "routes").mkdir()
        (root / "public").mkdir()
        (root / "php-worker.php").write_text(PHP)
        (root / "python-worker.py").write_text(PYTHON)
        (root / "routes/web.poly").write_text(ROUTES)
        (root / "app/views/health.html").write_text("ready\n")
        (root / "app/views/echo.html").write_text(VIEW)
        (root / "poly.toon").write_text(f"""version: 1
web:
  address: "127.0.0.1:{port}"
workers:
  php[2]: php,php-worker.php
  python[2]: python3,python-worker.py
callers:
""")
        subprocess.run([binary, "validate"], cwd=root, check=True)
        base = f"http://127.0.0.1:{port}"

        def http(path, data=None, headers=None):
            request = Request(base + path, data=data, headers=headers or {})
            start = time.perf_counter()
            try:
                response = urlopen(request, timeout=9)
            except HTTPError as error:
                response = error
            with response:
                return response.status, response.read().decode(), response.headers, time.perf_counter() - start

        def ready():
            try:
                return http("/")[0] == 200
            except URLError:
                return False

        environment = dict(os.environ, POLYSTOCK_PROBE_MARKER="probe-value")
        environment.pop("POLY_CONTAINER_HTTP", None)
        with (root / "engine.log").open("w") as log:
            engine = subprocess.Popen([binary, "dev"], cwd=root, env=environment, stdout=log, stderr=log)
            try:
                wait_for(ready)
                status, body, _, _ = http("/php/%3Ctag%3E?name=query")
                assert status == 200 and "&lt;tag&gt;" in body and "query" not in body, body
                assert 'id="env">absent' in body and 'id="client">absent' in body, body
                status, body, _, _ = http("/php/path", b"name=form&other=body")
                assert status == 200 and "path" in body and "form" not in body and "other" not in body, body
                payload = b'--probe\r\nContent-Disposition: form-data; name="file"; filename="input.csv"\r\n\r\nsecret-csv\r\n--probe--\r\n'
                status, body, _, _ = http("/php/path", payload, {"Content-Type":"multipart/form-data; boundary=probe"})
                assert status == 200 and "secret-csv" not in body and "input.csv" not in body, body
                status, body, _, _ = http("/python/%C3%A8?name=ignored")
                assert status == 200 and "è" in body and "ignored" not in body and 'id="env">absent' in body and 'id="client">absent' in body, body
                print("PASS two native runtimes, escaped path parameters, absent query/form/multipart input and environment marker")

                code, _, headers, _ = http("/raw")
                print("Raw action result HTTP status:", code)
                assert code == 500 and headers.get("X-Probe") is None
                nested, _, _, _ = http("/typed")
                print("Nested view context HTTP status:", nested)
                assert nested == 500
                assert http("/throw")[0] == 500 and http("/php/recovered")[0] == 200
                print("PASS unsupported raw action result and nested context rejected, exception recovery")

                with ThreadPoolExecutor(1) as pool:
                    pending = pool.submit(http, "/slow")
                    wait_for(lambda: (root / "worker-started").exists())
                    assert http("/python/busy")[0] == 503
                    assert http("/php/parallel")[0] == 200
                    status, _, _, duration = pending.result()
                assert status == 504
                assert http("/python/after-timeout")[0] == 503 and http("/")[0] == 200
                print(f"PASS per-worker busy rejection, other worker available, timeout={duration:.3f}s, subsequent worker unavailable")

                for size in (65536, 262144, 524288, 786432, 1048576):
                    status, body, _, _ = http(f"/size/{size}")
                    print(f"View string {size} bytes: HTTP {status}")
                    if status == 200:
                        assert body.count("a") >= size
                    else:
                        break
            finally:
                engine.terminate()
                engine.wait(timeout=8)
        text = (root / "engine.log").read_text()
        print("Worker stderr marker forwarded:", "poly-probe-worker-stderr" in text)
        print("Worker exception message forwarded:", "poly-probe-exception" in text)
        assert not ready()
        print("PASS development listener closed after SIGTERM")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--poly", default="poly")
    options = parser.parse_args()
    run(options.poly)

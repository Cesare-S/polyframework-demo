from urllib.request import urlopen
from urllib.parse import quote
from urllib.error import HTTPError

base = "http://127.0.0.1:8082"
for path, expected in [["/","invoice.pdf"],["/search/450","scan.pdf"],["/overview","Finance"],["/preview/1","EUR 450"],["/preview/2","EUR 450"],["/preview/3","EUR 450"],["/preview/999","unavailable"]]:
    with urlopen(base + quote(path, safe="/,"), timeout=15) as response:
        body = response.read().decode()
        assert expected in body and "<em>test</em>" not in body, (path, body[:300])
        print("PASS", path)
for path in ["/storage/.gitkeep", "/poly.toon", "/insights.private", "/config/seed.php"]:
    try:
        urlopen(base + path, timeout=5)
        raise AssertionError(path)
    except HTTPError as error:
        assert error.code == 404, error
        print("404", path)

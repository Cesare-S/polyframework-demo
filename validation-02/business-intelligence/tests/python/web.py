from urllib.request import urlopen
from urllib.parse import quote
from urllib.error import HTTPError

base = "http://127.0.0.1:8083"
for path, expected in [["/","sales.xlsx"],["/history","forecast"],["/report/1","95025"],["/report/2","95025"],["/report/1/2026-02-01/2026-02-01/retail","10110"],["/report/1/bad/date/all","Invalid range"],["/report/99","no matching"]]:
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

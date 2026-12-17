from urllib.request import urlopen
from urllib.parse import quote
from urllib.error import HTTPError

base = "http://127.0.0.1:8081"
for path, expected in [["/","Trail pack"],["/find/Camp","Linen tent"],["/find/è茶","è茶"],["/find/<em>","&lt;em&gt;"],["/quote/1x2,2x1","184.50"],["/quote/2x999","Invalid basket"],["/suggestions","Map case"],["/sales","17000"]]:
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

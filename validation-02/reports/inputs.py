"""Local read-only regression checks on the seeded demos."""
from urllib.parse import quote
from urllib.request import urlopen
from urllib.error import HTTPError
import html
import json
import re


def page(port, path):
    with urlopen(f"http://127.0.0.1:{port}"+quote(path),timeout=5) as response:
        return response.read().decode()


def rows(port, path):
    text = page(port,path)
    assert "Stack trace" not in text and "Fatal error" not in text
    return json.loads(html.unescape(re.search(r'<pre id="data">(.*?)</pre>',text).group(1)))


for port, path in [(8081,"/find/"),(8082,"/search/"),(8083,"/report/")]:
    for value in ["O'Brien", "%", "_", "岩", "<em>"]:
        assert rows(port,path+value)==[], (port,value)
    for file in ("shop.db","library.db","metrics.db"):
        try:
            page(port,"/storage/"+file)
        except HTTPError as error:
            assert error.code==404
        else:
            raise AssertionError(file)
    print("PASS literal input, no SQL wildcard expansion or exposed DB", port)
assert "&lt;em&gt;" in page(8081,"/find/<em>")
assert "Invalid basket" in page(8081,"/quote/1x2,1x1")
assert "Search too long" in page(8081,"/find/"+"a"*101)
assert rows(8082,"/preview/999")==[]
assert rows(8083,"/report/1/2026-02-28/2026-02-01/all")==[]
print("PASS escaping, duplicate lines, long input, missing preview, reversed range")

"""Exercise the real Docker application over HTTP using only the standard library."""

import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from html.parser import HTMLParser
from http.cookiejar import CookieJar
import json
import os
from statistics import median
import time
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import build_opener, HTTPCookieProcessor, HTTPRedirectHandler, Request
from uuid import uuid4


class ModelParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.model = None

    def handle_starttag(self, tag, attrs):
        values = dict(attrs)
        if values.get("id") == "view-model":
            self.model = json.loads(values["data-model"])


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


class Browser:
    def __init__(self, base):
        self.base = base
        self.opener = build_opener(NoRedirect(), HTTPCookieProcessor(CookieJar()))

    def request(self, path, body=None, headers=None, status=200):
        if isinstance(body, dict):
            body = urlencode(body, doseq=True).encode()
        before = time.perf_counter()
        request = Request(self.base + path, data=body, headers=headers or {})
        try:
            response = self.opener.open(request, timeout=12)
        except HTTPError as error:
            response = error
        with response:
            content, actual, info = response.read(), response.status, response.headers
        assert actual == status, (path, status, actual, content[:300])
        return content, info, (time.perf_counter() - before) * 1000

    def page(self, path):
        content, _, _ = self.request(path)
        parser = ModelParser()
        parser.feed(content.decode())
        assert parser.model is not None, (path, content[:200])
        return parser.model

    def post(self, url, fields, csrf=None):
        token = self.page(url.split("?")[0])["csrf"] if csrf is None else csrf
        _, headers, elapsed = self.request(url, {"csrf": token, **fields}, status=303)
        return headers["Location"], elapsed

    def action(self, url, expected="success", **fields):
        location, elapsed = self.post(url, fields)
        model = self.page(location)
        assert model["flash"] and model["flash"]["kind"] == expected, (url, model["flash"])
        return model, elapsed

    def upload(self, kind, csv):
        token = self.page("/imports")["csrf"]
        boundary = "PolyStockBoundary" + uuid4().hex
        values = []
        for field, value in [("csrf", token), ("action", "preview"), ("kind", kind)]:
            values += [f'--{boundary}\r\nContent-Disposition: form-data; name="{field}"\r\n\r\n{value}\r\n']
        values += [f'--{boundary}\r\nContent-Disposition: form-data; name="csv"; filename="test.csv"\r\n'
                   f'Content-Type: text/csv\r\n\r\n{csv}\r\n--{boundary}--\r\n']
        _, headers, elapsed = self.request("/imports", "".join(values).encode(),
                                          {"Content-Type": f"multipart/form-data; boundary={boundary}"}, status=303)
        return self.page(headers["Location"]), elapsed


def with_query(path, **values):
    return path + "?" + urlencode(values)


PASSWORD = "PolyStock-test-passphrase-9"


def sign_in(base, email, register=False):
    browser = Browser(base)
    if register:
        _, headers, _ = browser.request("/register")
        cookie = headers["Set-Cookie"].lower()
        assert "httponly" in cookie and "samesite=lax" in cookie
        browser.action("/register", email=email, password=PASSWORD, name="Test Operator",
                       code=os.environ["REGISTRATION_CODE"])
    else:
        browser.action("/login", email=email, password=PASSWORD)
    return browser


def run(base, suffix, verify):
    email = f"polystock-{suffix}@example.test"
    sku = f"TEST-{suffix.upper()}"
    if verify:
        browser = sign_in(base, email)
        assert browser.page(with_query("/products", q=sku))["data"]["rows"][0]["sku"] == sku
        assert browser.page("/analytics")["data"]["hasSnapshot"]
        print("PASS database and analytics snapshot after Compose restart")
        return

    guest = Browser(base)
    for path in ("/", "/products", "/reports/pdf", "/analytics"):
        _, headers, _ = guest.request(path, status=303)
        assert headers["Location"] == "/login"
    guest.request("/render/products/" + "a" * 64, status=404)
    guest.request("/css/app.css")
    guest.request("/js/chart.js")
    guest.request("/healthz")
    guest.action("/register", "error", email=email, password=PASSWORD, name="Test Operator", code="wrong")
    browser = sign_in(base, email, register=True)
    browser.request("/products", {"action": "save", "csrf": "wrong"}, status=403)
    print("PASS registration, cookie flags, access control and CSRF")

    overview = browser.page("/")["data"]
    assert overview["metrics"]["products"] >= 50 and overview["metrics"]["sales"] > 0
    catalog = browser.page("/products")["data"]
    assert len(catalog["rows"]) == 12 and catalog["pages"] >= 5
    category = catalog["categories"][0]["id"]
    fields = dict(action="save", sku=sku, name="<script>Test stock</script>", description="Test inventory",
                  category_id=category, cost="1.25", price="2.40", threshold=2)
    browser.action("/products", "error", **{**fields, "price": "2.123"})
    browser.action("/products", **fields)
    browser.action("/products", "error", **fields)
    path = with_query("/products", q=sku, category=category, sort="stock")
    product = browser.page(path)["data"]["rows"][0]
    assert product["price_cents"] == 240 and product["name"] == fields["name"]
    assert b"<script>Test stock</script>" not in browser.request(path)[0]
    browser.action("/products", **{**fields, "id": product["id"], "name": "Edited test product"})
    assert browser.page(path)["data"]["rows"][0]["name"] == "Edited test product"

    supplier_name = f"Test Supplier {suffix}"
    supplier_fields = dict(action="save", name=supplier_name, email="supplier@example.test", phone="555-0101")
    browser.action("/suppliers", **supplier_fields)
    supplier = next(row for row in browser.page("/suppliers")["data"]["rows"] if row["name"] == supplier_name)
    browser.action("/suppliers", **{**supplier_fields, "id":supplier["id"], "phone":"555-0102"})
    model, _ = browser.action("/suppliers", action="link", supplier_id=supplier["id"], product_id=product["id"])
    assert model["data"]["supplied"][0]["sku"] == sku and model["data"]["edit"]["phone"] == "555-0102"
    browser.action("/suppliers", action="deactivate", id=supplier["id"])
    assert not browser.page(with_query("/suppliers", edit=supplier["id"]))["data"]["edit"]["active"]
    print("PASS product and supplier CRUD, filtering, validation and escaping")

    browser.action("/inventory", product_id=product["id"], direction="in", quantity=5, note="Integration opening")
    browser.action("/inventory", "error", product_id=product["id"], direction="out", quantity=6, note="Invalid withdrawal")
    browser.action("/inventory", product_id=product["id"], direction="out", quantity=1, note="Integration issue")
    demo = browser.page(with_query("/products", q="DEMO-050"))["data"]["rows"][0]
    browser.action("/sales", "error", **{"product_id[]": [product["id"], demo["id"]], "quantity[]": [1,100_000]})
    assert browser.page(path)["data"]["rows"][0]["stock"] == 4
    sale, _ = browser.action("/sales", **{"product_id[]": [product["id"], demo["id"]], "quantity[]": [2,1]})
    assert len(sale["data"]["items"]) == 2
    assert next(item for item in sale["data"]["items"] if item["sku"] == sku)["total"] == "480"

    second = sign_in(base, f"polystock-peer-{suffix}@example.test", register=True)
    # Read each session's token before contention to isolate the concurrent POSTs.
    clients = [browser, second]
    tokens = [client.page("/sales")["csrf"] for client in clients]
    with ThreadPoolExecutor(2) as pool:
        results = list(pool.map(lambda item: item[0].post(
            "/sales", {"product_id[]":[product["id"]],"quantity[]":[2]}, csrf=item[1]), zip(clients,tokens)))
    outcomes = [client.page(result[0])["flash"]["kind"] for client, result in zip(clients, results)]
    assert sorted(outcomes) == ["error","success"], outcomes
    assert browser.page(path)["data"]["rows"][0]["stock"] == 0
    assert len(browser.page(with_query("/inventory", product=product["id"]))["data"]["rows"]) == 4
    print("PASS atomic sales, movement history, rollback and two concurrent sales")

    imported_sku = f"IMPORT-{suffix.upper()}"
    header = "sku,name,description,category,cost,price,threshold"
    category_name = catalog["categories"][0]["name"]
    row = f'{imported_sku},"Imported, stock",CSV item,{category_name},2.12,3.54,4'
    model, _ = browser.upload("products", f"{header}\n{row}\ninvalid")
    preview = model["data"]["preview"]
    assert len(preview["errors"]) == 1 and len(preview["rows"]) == 1
    browser.action("/imports", "error", action="confirm", token=preview["token"])
    assert not browser.page(with_query("/products", q=imported_sku))["data"]["rows"]
    model, upload_ms = browser.upload("products", f"{header}\n{row}")
    token = model["data"]["preview"]["token"]
    browser.action("/imports", action="confirm", token=token)
    browser.action("/imports", "error", action="confirm", token=token)
    historical = f"sale_ref,date,sku,quantity,unit_price\nTEST-{suffix},{date.today()},{imported_sku},2,3.54"
    review, _ = browser.upload("sales", historical)
    browser.action("/imports", action="confirm", token=review["data"]["preview"]["token"])
    assert browser.page(with_query("/products", q=imported_sku))["data"]["rows"][0]["stock"] == 0
    print("PASS multipart preview, row errors, confirmation, replay rejection and historical sales")

    forecast, analytics_ms = browser.action("/analytics")
    snapshot = forecast["data"]
    assert snapshot["hasSnapshot"] and any(row["predicted_28d"] is not None for row in snapshot["rows"])
    assert next(row for row in snapshot["rows"] if row["sku"] == imported_sku)["predicted_28d"] is None
    assert browser.page("/")["data"]["forecast"] == snapshot["asOf"]
    csv, headers, _ = browser.request("/reports/csv?kind=inventory")
    assert b"Current stock" in csv and imported_sku.encode() in csv and "attachment" in headers["Content-Disposition"]
    pdf, headers, _ = browser.request("/reports/pdf?kind=sales")
    assert pdf.startswith(b"%PDF-") and headers["Content-Type"] == "application/pdf"
    browser.request("/reports/pdf?kind=invalid", status=422)
    print("PASS Python analytics worker and persisted results, CSV and binary PDF downloads")

    for path in ["/", "/products", "/inventory", "/analytics"]:
        samples = [browser.request(path)[2] for _ in range(10)]
        print(f"TIMING {path}: median={median(samples):.1f} ms, max={max(samples):.1f} ms, n=10")
    print(f"TIMING multipart preview={upload_ms:.1f} ms, analytics refresh POST={analytics_ms:.1f} ms, n=1 each")
    browser.action("/products", action="deactivate", id=product["id"])
    assert not browser.page(with_query("/products", q=sku))["data"]["rows"][0]["active"]
    csrf = browser.page("/")["csrf"]
    browser.post("/logout", {}, csrf=csrf)
    browser.request("/", status=303)
    print("PASS product deactivation and logout")
    print("Persistence marker:", suffix)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--base", default="http://127.0.0.1:8080")
    parser.add_argument("--suffix", default=uuid4().hex[:8])
    parser.add_argument("--verify", action="store_true", help="Verify a suffix from the suite after restarting Compose")
    arguments = parser.parse_args()
    run(arguments.base.rstrip("/"), arguments.suffix, arguments.verify)

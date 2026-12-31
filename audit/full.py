"""Browser, ownership, restart, mixed workload and container acceptance on the public binary."""
import concurrent.futures
import contextlib
import hashlib
import http.cookiejar
import json
import os
from pathlib import Path
import secrets
import shutil
import sqlite3
import subprocess
import tempfile
import time
from urllib.error import HTTPError
from urllib.request import build_opener, HTTPCookieProcessor, Request
from playwright.sync_api import sync_playwright, expect
from run import ROOT, POLY, ENV, RESULTS, cli, record, memory, pdf, server as diagnostic_server

@contextlib.contextmanager
def server(site):
    previous=RESULTS/(site.name+".stdout")
    if previous.exists():
        previous.rename(RESULTS/(site.name+".before-restart.stdout"))
        stderr=RESULTS/(site.name+".stderr")
        if stderr.exists(): stderr.rename(RESULTS/(site.name+".before-restart.stderr"))
    with diagnostic_server(site) as live:
        yield live

APPS=("commerce","documents","analytics")
PASSWORD=secrets.token_urlsafe(24)
CSV=b"region,cents\nnorth,700\nsouth,1100\nnorth,300\n"

def build(root, app, docker=False):
    name=app+("-container" if docker else "-full")
    site=root/name
    cli(root,"create",name)
    shutil.copytree(ROOT/"applications/shared",site,dirs_exist_ok=True)
    shutil.copytree(ROOT/"applications"/app,site,dirs_exist_ok=True)
    (site/".env").write_text(f"APP_NAME={app}\nAPP_DEBUG=false\nDEMO_PASSWORD={PASSWORD}\n")
    (site/".env").chmod(0o600)
    manifest=site/"poly.toon"
    if docker:
        manifest.write_text(manifest.read_text().replace(":0",":8080"))
        dockerfile=site/"Dockerfile"
        dockerfile.write_text(dockerfile.read_text().replace("WORKDIR /app", """RUN apt-get update && apt-get install -y --no-install-recommends php-sqlite3 python3-venv tesseract-ocr-eng && rm -rf /var/lib/apt/lists/* \\
    && python3 -m venv /opt/app-venv && /opt/app-venv/bin/pip install --no-cache-dir PyMuPDF==1.26.7
WORKDIR /app"""))
        manifest.write_text(manifest.read_text().replace("python3,app/","/opt/app-venv/bin/python,app/"))
    else:
        import sys
        manifest.write_text(manifest.read_text().replace("python3,app/",str(Path(sys.executable))+",app/"))
    cli(site,"validate")
    return site

class Client:
    def __init__(self, base):
        self.base=base
        self.opener=build_opener(HTTPCookieProcessor(http.cookiejar.CookieJar()))
        self.csrf=None
    def call(self,path,body=None,headers=None,method=None):
        h=dict(headers or {})
        if self.csrf: h.setdefault("X-CSRF-Token",self.csrf)
        req=Request(self.base+path,data=body,headers=h,method=method)
        try:
            with self.opener.open(req,timeout=12) as r: return r.status,r.read()
        except HTTPError as e: return e.code,e.read()
    def login(self,owner="alice"):
        code,raw=self.call("/api/login",json.dumps({"user":owner,"password":PASSWORD}).encode(),{"Content-Type":"application/json"})
        assert code==200,(code,raw)
        self.csrf=json.loads(raw)["csrf"]
    def submit(self,app,ref,data=None):
        if app=="commerce":
            payload=json.dumps({"qty":2 if data is None else data}).encode()
            media="application/json"
        else:
            payload=data if data is not None else CSV
            media="application/pdf" if app=="documents" else "text/csv"
        return self.call("/api/items",payload,{"Content-Type":media,"X-Label":"Audit input","X-Operation-Key":ref})
    def wait(self,ref):
        until=time.monotonic()+60
        while time.monotonic()<until:
            code,raw=self.call("/api/items/"+ref)
            if code==200:
                state=json.loads(raw)
                if state["state"]=="succeeded": return state["data"]
                assert state["state"] not in ("failed","outcome_unknown","cancelled"),state
            else: assert code in (503,504),(code,raw)
            time.sleep(.1)
        raise AssertionError("Operation did not finish: "+ref)

def check_result(app,result,data):
    if app=="commerce": assert result=={"qty":2,"total_cents":2598}
    elif app=="documents": assert result["pages"]==1 and result["sha256"]==hashlib.sha256(data).hexdigest() and result["characters"]>0
    else: assert result["totals"]=={"north":1000,"south":1100} and result["sha256"]==hashlib.sha256(data).hexdigest()

def api_security(base,app,data):
    anon=Client(base)
    assert anon.call("/api/items")[0]==401
    assert anon.call("/api/items",b"{}",{"Content-Type":"application/json"})[0]==401
    assert anon.call("/api/login",b'{"user":"alice","password":"wrong"}',{"Content-Type":"application/json"})[0]==401
    a,b=Client(base),Client(base)
    a.login();b.login("bob")
    token=a.csrf;a.csrf=None
    assert a.submit(app,"csrf-denied",data if app!="commerce" else None)[0]==403
    a.csrf=token
    ref="api-security"
    code,raw=a.submit(app,ref,data if app!="commerce" else None)
    assert code==202,(code,raw)
    first=json.loads(raw)["job"]
    code,raw=a.submit(app,ref,data if app!="commerce" else None)
    assert code==202 and json.loads(raw)["job"]==first
    check_result(app,a.wait(ref),data)
    assert b.call("/api/items/"+ref)[0]==404
    assert b.call("/api/items/"+ref+"/download")[0]==404
    assert not json.loads(b.call("/api/items")[1])["items"]
    assert a.call("/api/items/"+ref+"/download")[0]==200
    if app=="commerce": assert a.submit(app,ref,3)[0]==409
    assert a.call("/api/logout",method="POST")[0]==200
    assert a.call("/api/items")[0]==401
    record("application_security",app=app,owner_isolation=True,csrf=True,idempotency=True,logout=True)

def browser_flow(browser,base,app,data,site):
    ctx=browser.new_context(viewport={"width":390,"height":844},accept_downloads=True)
    page=ctx.new_page()
    errors=[]
    page.on("pageerror",lambda e: errors.append(str(e)))
    page.goto(base)
    expect(page.locator("#login-panel")).to_be_visible()
    page.locator("#user").fill("bob")
    page.locator("#password").fill("invalid")
    page.locator("#login button").click()
    expect(page.locator("#message")).to_contain_text("Invalid credentials")
    page.locator("#password").fill(PASSWORD)
    page.locator("#login button").click()
    expect(page.locator("#identity")).to_have_text("bob")
    if app!="commerce":
        page.locator("#label").fill("Browser import")
        page.locator("#file").set_input_files({"name":"invoice.pdf" if app=="documents" else "regional.csv","mimeType":"application/pdf" if app=="documents" else "text/csv","buffer":data})
    page.locator("#submit-button").click()
    expect(page.locator("#download")).to_be_visible(timeout=60000)
    check_result(app,json.loads(page.locator("#result").inner_text()),data)
    ref=page.locator("#items button").first.get_attribute("data-ref")
    assert ref
    with page.expect_download() as downloaded:
        page.locator("#download").click()
    payload=Path(downloaded.value.path()).read_bytes()
    if app=="commerce": assert json.loads(payload)["total_cents"]==2598
    elif app=="documents": assert b"Invoice" in payload
    else: assert payload==b"region,cents\nnorth,1000\nsouth,1100\n"
    page.screenshot(path=str(RESULTS/(app+"-mobile.png")),full_page=True)
    layout=page.evaluate("""() => ({width:innerWidth, scroll:document.documentElement.scrollWidth,
        overflowing:[...document.querySelectorAll('body *')].filter(e=>e.getBoundingClientRect().right>innerWidth+1).map(e=>e.tagName+'#'+e.id).slice(0,20)})""")
    assert layout["scroll"] <= layout["width"],layout
    page.set_viewport_size({"width":1280,"height":900})
    page.reload()
    expect(page.locator("#identity")).to_have_text("bob")
    page.locator("#items button").first.click()
    expect(page.locator("#download")).to_be_visible()
    page.screenshot(path=str(RESULTS/(app+"-desktop.png")),full_page=True)
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    page.locator("#logout").click()
    expect(page.locator("#login-panel")).to_be_visible()
    assert not errors,errors
    ctx.close()
    record("browser_flow",app=app,mobile=True,desktop=True,download=True,reload=True)
    return ref

def persistence(base,app,ref,data):
    c=Client(base);c.login("bob")
    assert any(row["ref"]==ref for row in json.loads(c.call("/api/items")[1])["items"])
    check_result(app,c.wait(ref),data)
    assert c.call("/api/items/"+ref+"/download")[0]==200
    record("application_restart",app=app,ref=ref)

def mixed_load(root):
    # Three independent engines, six concurrent clients, bounded requests for
    # five minutes. Pace OCR to avoid exhausting the runner on the known native
    # OCR retention issue; use text PDFs for the mixed load.
    import pymupdf
    with pymupdf.open() as doc:
        page=doc.new_page();page.insert_text((72,72),"Invoice mixed workload")
        text_pdf=doc.tobytes()
    data={"commerce":None,"documents":text_pdf,"analytics":CSV}
    with contextlib.ExitStack() as stack:
        sites={app:build(root,app) for app in APPS}
        servers={app:stack.enter_context(server(sites[app])) for app in APPS}
        start=time.monotonic()
        def load(app,client_id):
            base,p=servers[app]
            c=Client(base);c.login("alice" if client_id==0 else "bob")
            n=0; retries=0; samples=[]
            while time.monotonic()-start<300:
                cycle=time.monotonic();ref=f"mixed-{client_id}-{n:06d}"
                for attempt in range(10):
                    code,raw=c.submit(app,ref,data[app])
                    if code==202:break
                    assert code in (503,504),(app,code,raw)
                    retries+=1;time.sleep(.2)
                assert code==202,(app,code,raw)
                check_result(app,c.wait(ref),data[app])
                assert c.call("/api/items/"+ref+"/download")[0]==200
                n+=1
                if n%20==0: samples.append(memory(p.pid))
                time.sleep(max(0,3-(time.monotonic()-cycle)))
            return app,client_id,n,retries,samples
        with concurrent.futures.ThreadPoolExecutor(6) as pool:
            jobs=[pool.submit(load,app,i) for app in APPS for i in range(2)]
            for job in jobs:
                app,i,n,retries,samples=job.result()
                assert n>=20,(app,n)
                record("mixed_load",app=app,client=i,completed=n,retries=retries,rss_kib=samples)
        for app,site in sites.items():
            with sqlite3.connect(site/"storage/application.db") as db:
                rows=db.execute("SELECT COUNT(*),COUNT(DISTINCT job) FROM operations").fetchone()
                assert rows[0]==rows[1],(app,rows)
                if app=="commerce":
                    remaining=db.execute("SELECT remaining FROM inventory").fetchone()[0]
                    assert remaining==1000-2*rows[0],remaining
                record("mixed_database",app=app,rows=rows)

def docker_check(root,app,data):
    site=build(root,app,docker=True)
    compose=["docker","compose","-p","audit"+app]
    def command(*args):
        return subprocess.check_output(compose+list(args),cwd=site,text=True,timeout=420)
    try:
        # BuildKit reads the build context as the host user. Only transfer
        # the disposable storage directory after the image is built.
        (RESULTS/(app+"-build.log")).write_text(command("build","--build-arg","POLY_PYTHON=1"))
        subprocess.run(["sudo","chown","65534:65534",str(site/"storage")],check=True)
        subprocess.run(["sudo","chmod","700",str(site/"storage")],check=True)
        command("up","-d","--no-build")
        base="http://127.0.0.1:8080"
        for _ in range(100):
            try:
                if Client(base).call("/api/items")[0]==401:break
            except OSError:pass
            time.sleep(.3)
        else: raise RuntimeError("Container not ready")
        c=Client(base);c.login()
        ref="docker-restart"
        code,raw=c.submit(app,ref,data if app!="commerce" else None)
        assert code==202,(code,raw)
        check_result(app,c.wait(ref),data)
        command("up","-d","--force-recreate","--no-build")
        for _ in range(100):
            try:
                if c.call("/api/session")[0]==200:break
            except OSError:pass
            time.sleep(.3)
        else: raise RuntimeError("Container session not restored")
        check_result(app,c.wait(ref),data)
        assert c.call("/api/items/"+ref+"/download")[0]==200
        record("docker_application",app=app,recreated=True,session_and_result=True)
    finally:
        try:(RESULTS/(app+"-docker.log")).write_text(command("logs","--no-color"))
        finally:
            command("down","--volumes","--rmi","local")
            subprocess.run(["sudo","chown","-R",str(os.getuid())+":"+str(os.getgid()),str(site/"storage")],check=True)

def main():
    import sys
    mode=sys.argv[2] if len(sys.argv)>2 else "browser"
    assert cli(ROOT,"--version").strip()=="poly 0.3.1"
    datasets={"commerce":None,"documents":pdf(),"analytics":CSV}
    with tempfile.TemporaryDirectory() as folder:
        root=Path(folder)
        # Docker's unprivileged user must traverse the bind-mounted project.
        root.chmod(0o755)
        if mode=="mixed": mixed_load(root)
        else:
            import traceback
            failed=[]
            if mode=="docker":
                for app in APPS:
                    try: docker_check(root,app,datasets[app])
                    except Exception:
                        traceback.print_exc()
                        failed.append(app)
            elif mode=="browser":
                with sync_playwright() as pw:
                    browser=pw.chromium.launch()
                    for app in APPS:
                        try:
                            site=build(root,app)
                            with server(site) as (base,_):
                                api_security(base,app,datasets[app])
                                ref=browser_flow(browser,base,app,datasets[app],site)
                            with server(site) as (base,_): persistence(base,app,ref,datasets[app])
                        except Exception:
                            traceback.print_exc()
                            failed.append(app)
                    browser.close()
            else: raise ValueError("Unknown validation mode: "+mode)
            record("application_batch",mode=mode,failed=failed)
            if failed: raise SystemExit(1)
    record("full_validation_complete",mode=mode)

if __name__=="__main__":main()

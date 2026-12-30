"""Run real applications using only the pinned public executable and native runtimes."""
import concurrent.futures
import contextlib
from collections import Counter
import hashlib
import json
import os
from pathlib import Path
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import time
from urllib.request import Request, urlopen
from urllib.error import HTTPError

import pymupdf

ROOT = Path(__file__).resolve().parents[1]
POLY = str(Path(sys.argv[1]).resolve())
RESULTS = ROOT / "results"
RESULTS.mkdir(exist_ok=True)
ENV = dict(os.environ)
ENV["PATH"] = str(Path(sys.executable).parent) + os.pathsep + ENV["PATH"]

def cli(site, *args):
    return subprocess.check_output([POLY, *args], cwd=site, env=ENV, text=True, timeout=30)

def record(kind, **values):
    print(json.dumps({"test":kind, **values}, sort_keys=True), flush=True)

def build(root, app, name=None):
    site = root / (name or app)
    cli(root, "create", site.name)
    shutil.copytree(ROOT / app, site, dirs_exist_ok=True)
    (site / ".env").write_text(f"APP_NAME={app}\nAPP_DEBUG=false\n")
    # Use the installed virtual environment interpreter, not a copied SDK.
    manifest = site / "poly.toon"
    manifest.write_text(manifest.read_text().replace("python3,app/", str(Path(sys.executable)) + ",app/"))
    cli(site, "validate")
    return site

@contextlib.contextmanager
def server(site):
    with (RESULTS / (site.name + ".stderr")).open("w") as err, (RESULTS / (site.name + ".stdout")).open("w") as out:
        p = subprocess.Popen([POLY,"dev"],cwd=site,env=ENV,stdout=out,stderr=err)
        try:
            for _ in range(150):
                lines = (RESULTS / (site.name + ".stdout")).read_text().splitlines()
                addresses = [line.split()[-1] for line in lines if line.startswith("Listening on ")]
                if addresses:
                    yield addresses[-1], p
                    return
                if p.poll() is not None:
                    raise RuntimeError(f"{site.name} exited: {p.returncode}")
                time.sleep(.1)
            raise RuntimeError(f"{site.name} did not start")
        finally:
            if p.poll() is None:
                p.terminate()
                try:
                    p.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    p.kill()
                    p.wait()

def request(base, path, body=None, headers=None):
    req=Request(base+path,data=body,headers=headers or {})
    try:
        with urlopen(req, timeout=10) as r:
            return r.status,r.read()
    except HTTPError as e:
        return e.code,e.read()

def submit(base, data, key, extra=None):
    return request(base, "/submit", data, {"Content-Type":"application/octet-stream", "X-Operation-Key":key, **(extra or {})})

def submit_order(base, order, extra=None):
    return request(base, "/submit", json.dumps(order).encode(),
                   {"Content-Type": "application/json", **(extra or {})})

def accepted(response):
    status, body=response
    assert status==202, (status,body)
    return json.loads(body)["id"]

def wait(base, jid):
    deadline=time.monotonic()+45
    while time.monotonic()<deadline:
        code, raw=request(base, "/jobs/"+jid)
        if code==200:
            state=json.loads(raw)
            if state["state"]=="succeeded":
                return state["data"]
            assert state["state"] not in ("failed","cancelled","outcome_unknown"),state
        else:
            assert code in (503,504), (code,raw)
        time.sleep(.05)
    raise AssertionError("job timed out")

def memory(pid):
    # Include children spawned by any OS thread, not just the main Go thread.
    processes = {}
    for line in subprocess.check_output(["ps", "-eo", "pid=,ppid=,rss=,comm="], text=True).splitlines():
        p, parent, rss, command = line.split(maxsplit=3)
        processes[int(p)] = (int(parent), int(rss), command)
    descendants = {pid}
    while True:
        extra = {p for p, (parent, _, _) in processes.items() if parent in descendants} - descendants
        if not extra:
            break
        descendants.update(extra)
    result = {"core": 0, "php": 0, "python": 0, "other": 0, "workers": 0}
    for p in descendants:
        if p not in processes:
            continue
        _, rss, command = processes[p]
        runtime = "core" if p == pid else next((r for r in ("php", "python") if command.startswith(r)), "other")
        result[runtime] += rss
        if runtime in ("php", "python"):
            result["workers"] += 1
    return result

def commerce(root):
    site=build(root,"commerce")
    with server(site) as (base,p):
        assert json.loads(request(base,"/info")[1])["app"]=="commerce"
        order={"ref":"lost-ack","qty":3}
        assert submit(base,json.dumps(order).encode(),"wrong-type")[0] == 415
        code,_=submit_order(base,order,{"X-Audit-Crash":"1"})
        assert code in (500,503,504),code
        original_id=(site/"storage/lost-ack.id").read_text()
        for _ in range(30):
            response=submit_order(base,order)
            if response[0]==202: break
            time.sleep(.2)
        jid=accepted(response)
        assert jid == original_id
        assert accepted(submit_order(base,order))==jid
        assert wait(base,jid)["total_cents"]==3897
        assert json.loads(request(base,"/download/"+jid)[1])["qty"]==3
        with sqlite3.connect(site/"storage/orders.db") as db:
            assert db.execute("SELECT COUNT(*) FROM orders").fetchone()[0]==1
        record("commerce_lost_ack",initial_http=code,job=jid,same_job=True,orders=1)
        with concurrent.futures.ThreadPoolExecutor(4) as pool:
            outcomes=list(pool.map(lambda i:submit_order(base,{"ref":f"order-{i}","qty":2}),range(24)))
        assert all(r[0] in (202,503,504) for r in outcomes), outcomes
        ids=[accepted(r) for r in outcomes if r[0]==202]
        assert ids
        for j in ids: assert wait(base,j)["total_cents"]==2598
        record("commerce_concurrency",accepted=len(ids),statuses=[r[0] for r in outcomes])

def pdf():
    with pymupdf.open() as original:
        page=original.new_page()
        page.insert_text((72,100),"Invoice 2026 12345",fontsize=24)
        pix=page.get_pixmap(dpi=120)
        with pymupdf.open() as scan:
            scan.new_page().insert_image(page.rect,pixmap=pix)
            return scan.tobytes()

def documents(root):
    data=pdf()
    direct=[memory(os.getpid())["core"]]
    for i in range(30):
        with pymupdf.open(stream=data,filetype="pdf") as doc:
            page=doc[0]
            text=page.get_text(textpage=page.get_textpage_ocr(language="eng",dpi=180,full=True))
            assert "Invoice" in text
        if i%5==4: direct.append(memory(os.getpid())["core"])
    record("ocr_native_rss_kib",samples=direct)
    site=build(root,"documents")
    with server(site) as (base,p):
        samples=[memory(p.pid)]
        assert samples[0]["workers"] == 4, samples[0]
        for i in range(30):
            jid=accepted(submit(base,data,f"document-{i}"))
            result=wait(base,jid)
            assert result["sha256"]==hashlib.sha256(data).hexdigest()
            code,content=request(base,"/download/"+jid)
            assert code==200 and b"Invoice" in content
            if i%5==4: samples.append(memory(p.pid))
        record("ocr_framework_rss_kib",samples=samples,documents=30,pdf_bytes=len(data))

def analytics(root):
    site=build(root,"analytics")
    data=b"region,cents\n"+b"north,7\nsouth,11\n"*10000
    with server(site) as (base,p):
        before=memory(p.pid)
        start=time.monotonic()
        jid=accepted(submit(base,data,"import-1"))
        result=wait(base,jid)
        assert result["totals"]=={"north":70000,"south":110000}
        assert result["sha256"]==hashlib.sha256(data).hexdigest()
        assert request(base,"/download/"+jid)==(200,b"region,cents\nnorth,70000\nsouth,110000\n")
        record("analytics_binary",bytes=len(data),elapsed_ms=round((time.monotonic()-start)*1000),rss_before_kib=before,rss_after_kib=memory(p.pid))
        with concurrent.futures.ThreadPoolExecutor(16) as pool:
            outcomes=list(pool.map(lambda i:submit(base,data,f"burst-{i}"),range(32)))
        assert all(r[0] in (202,503,504) for r in outcomes), outcomes
        ids=[accepted(r) for r in outcomes if r[0]==202]
        assert ids
        for jid in ids:
            assert wait(base,jid)["totals"]=={"north":70000,"south":110000}
        record("analytics_burst",statuses=[r[0] for r in outcomes],completed=len(ids))
    site=build(root,"analytics","analytics-capacity")
    manifest=site/"poly.toon"
    manifest.write_text(manifest.read_text().replace("count: 1000","count: 2").replace("retention_seconds: 300","retention_seconds: 3"))
    with server(site) as (base,p):
        for i in range(2): wait(base,accepted(submit(base,data,f"cap-{i}")))
        rejected=submit(base,data,"cap-full")
        assert rejected[0]==409,rejected
        time.sleep(5)
        wait(base,accepted(submit(base,data,"cap-recovered")))
        record("queue_count_retention",rejected_http=rejected[0],error=json.loads(rejected[1]),recovered=True)
    site=build(root,"analytics","analytics-bytes")
    manifest=site/"poly.toon"
    manifest.write_text(manifest.read_text().replace("mib: 128","mib: 1"))
    with server(site) as (base,p):
        rejected=submit(base,b"region,cents\n"+b"north,7\n"*200000,"oversize")
        assert rejected[0]==409,rejected
        wait(base,accepted(submit(base,data,"small")))
        record("queue_byte_capacity",rejected_http=rejected[0],error=json.loads(rejected[1]),small_accepted=True)

def resource_profile(root):
    site = build(root, "analytics", "binary-profile")
    with server(site) as (base, p):
        for size in (65536, 1 << 20, 4 << 20, 8 << 20):
            data = os.urandom(size)
            digest = hashlib.sha256(data).hexdigest()
            for trial in range(3):
                start = time.monotonic()
                jid = accepted(submit(base, data, f"binary-{size}-{trial}", {"X-Audit-Mode": "binary"}))
                assert wait(base, jid) == {"bytes": size, "sha256": digest}
                code, payload = request(base, "/download/" + jid)
                assert code == 200 and payload == data
                record("binary_roundtrip", bytes=size, trial=trial,
                       elapsed_ms=round((time.monotonic()-start)*1000), rss_kib=memory(p.pid))
        time.sleep(2)
        record("binary_idle", rss_kib=memory(p.pid))

def concurrency_profile(root):
    # Same application, same inputs, same concurrency; change one knob at a time.
    data = b"region,cents\n" + b"north,7\nsouth,11\n"*10000
    for waiters, instances in ((3,2),(16,2),(16,4)):
        site = build(root, "analytics", f"pool-w{waiters}-p{instances}")
        manifest = site/"poly.toon"
        manifest.write_text(manifest.read_text().replace("  rpc_pool: true\n",
            f"  rpc_pool: true\n  rpc_waiters: {waiters}\n  rpc_instances:\n    api: {instances}\n    compute: {instances}\n"))
        cli(site,"validate")
        with server(site) as (base,p):
            for parallel in (4,16):
                for trial in range(3):
                    def send(i):
                        start = time.monotonic()
                        status, body = submit(base,data,f"matrix-{parallel}-{trial}-{i}")
                        return status, body, round((time.monotonic()-start)*1000)
                    start = time.monotonic()
                    with concurrent.futures.ThreadPoolExecutor(parallel) as pool:
                        outcomes = list(pool.map(send,range(32)))
                    elapsed = round((time.monotonic()-start)*1000)
                    assert all(code in (202,503,504) for code,_,_ in outcomes), outcomes
                    ids = [json.loads(body)["id"] for code,body,_ in outcomes if code == 202]
                    assert ids
                    for jid in ids:
                        assert wait(base,jid)["totals"] == {"north":70000,"south":110000}
                    record("pool_matrix", waiters=waiters, instances_per_namespace=instances,
                           clients=parallel, trial=trial, statuses=dict(Counter(code for code,_,_ in outcomes)),
                           completed=len(ids), submit_elapsed_ms=elapsed,
                           response_ms=[ms for _,_,ms in outcomes], rss_kib=memory(p.pid))

def commerce_profile(root):
    # Fresh pools distinguish admission from the previous test's injected crash.
    for waiters in (3, 16):
        for recovered in (False, True):
            site = build(root, "commerce", f"commerce-w{waiters}-crash{int(recovered)}")
            manifest = site/"poly.toon"
            manifest.write_text(manifest.read_text().replace("  rpc_pool: true\n", f"  rpc_pool: true\n  rpc_waiters: {waiters}\n"))
            cli(site, "validate")
            with server(site) as (base,p):
                if recovered:
                    order = {"ref":"warmup-crash","qty":1}
                    assert submit_order(base,order,{"X-Audit-Crash":"1"})[0] in (500,503,504)
                    original = (site/"storage/lost-ack.id").read_text()
                    for _ in range(50):
                        response = submit_order(base,order)
                        if response[0] == 202:
                            break
                        time.sleep(.1)
                    assert accepted(response) == original
                    wait(base, original)
                    # Verify replacement has started before measuring recovered capacity.
                    deadline = time.monotonic() + 10
                    while memory(p.pid)["workers"] != 4:
                        assert time.monotonic() < deadline, "worker pool not restored"
                        time.sleep(.1)
                    time.sleep(.5)
                for trial in range(3):
                    orders = [{"ref":f"profile-{trial}-{i}","qty":2} for i in range(24)]
                    with concurrent.futures.ThreadPoolExecutor(4) as pool:
                        outcomes = list(pool.map(lambda order: submit_order(base,order),orders))
                    assert all(code in (202,503,504) for code,_ in outcomes), outcomes
                    first = Counter(code for code,_ in outcomes)
                    ids = []
                    for order,response in zip(orders,outcomes):
                        if response[0] != 202:
                            for _ in range(20):
                                response = submit_order(base,order)
                                if response[0] == 202:
                                    break
                                time.sleep(.1)
                        jid = accepted(response)
                        assert accepted(submit_order(base,order)) == jid
                        assert wait(base,jid)["total_cents"] == 2598
                        ids.append(jid)
                    assert len(set(ids)) == len(orders)
                    with sqlite3.connect(site/"storage/orders.db") as db:
                        count = db.execute("SELECT COUNT(*) FROM orders").fetchone()[0]
                    assert count == 24*(trial+1)+int(recovered), count
                    record("commerce_matrix", waiters=waiters, recovered=recovered, trial=trial,
                           first_statuses=dict(first), eventually_completed=len(ids), total_orders=count,
                           rss_kib=memory(p.pid))

def resource_soak(root):
    site = build(root, "analytics", "binary-retention-soak")
    manifest = site/"poly.toon"
    manifest.write_text(manifest.read_text().replace("mib: 128","mib: 32").replace("retention_seconds: 300","retention_seconds: 3"))
    cli(site,"validate")
    with server(site) as (base,p):
        def sample(n, elapsed):
            store = site/"storage/jobs/queue.db"
            record("binary_soak_sample", completed=n, elapsed_s=round(elapsed,2),
                   rss_kib=memory(p.pid), db_bytes=store.stat().st_size,
                   core_fds=len(list(Path(f"/proc/{p.pid}/fd").iterdir())))
        start = time.monotonic()
        sample(0,0)
        n = 0
        # 120 seconds of paced requests; retention limits retained logical bytes.
        while time.monotonic()-start < 120:
            cycle = time.monotonic()
            data = os.urandom(1 << 20)
            jid = accepted(submit(base,data,f"soak-{n}",{"X-Audit-Mode":"binary"}))
            assert wait(base,jid)=={"bytes":len(data),"sha256":hashlib.sha256(data).hexdigest()}
            assert request(base,"/download/"+jid)==(200,data)
            n += 1
            if n % 20 == 0:
                sample(n,time.monotonic()-start)
            time.sleep(max(0,.6-(time.monotonic()-cycle)))
        assert n >= 20
        time.sleep(8)
        sample(n,time.monotonic()-start)
        record("binary_soak_complete", completed=n, seconds=round(time.monotonic()-start,2))

def main():
    assert cli(ROOT,"--version").strip()=="poly 0.3.1"
    failed=[]
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp)
        for test in (commerce,documents,analytics,resource_profile,concurrency_profile,commerce_profile,resource_soak):
            try:
                test(root)
                record("application_complete",app=test.__name__)
            except Exception:
                import traceback
                traceback.print_exc()
                failed.append(test.__name__)
    record("audit_complete",failed=failed)
    if failed: raise SystemExit(1)

if __name__=="__main__":
    main()

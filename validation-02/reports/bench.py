import json
import math
import os
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack
from pathlib import Path
from statistics import median
from tempfile import TemporaryDirectory
from urllib.request import urlopen
from servers import projects, serve

sys.path.insert(0,"business-intelligence/app/services/python")
from metrics import analyze, normalize


def request(url):
    begin = time.perf_counter()
    try:
        with urlopen(url, timeout=15) as result:
            size = len(result.read())
            status = result.status
    except OSError as error:
        size, status = 0, getattr(error, "code", str(error))
    return [round(1000*(time.perf_counter()-begin),3),status,size]


def usage(pid):
    ticks = rss = 0
    children = set()
    for path in Path(f"/proc/{pid}/task").glob("*/children"):
        try:
            children.update(map(int,path.read_text().split()))
        except FileNotFoundError:
            pass
    for key in children | {pid}:
        fields = Path(f"/proc/{key}/stat").read_text().split()
        ticks += int(fields[13])+int(fields[14])
        rss += int(fields[23])
    return ticks/os.sysconf("SC_CLK_TCK"), rss*os.sysconf("SC_PAGE_SIZE")/2**20


def measure(proc, port, path, concurrency, n):
    url = f"http://127.0.0.1:{port}"+path
    assert request(url)[1] == 200
    cpu,_ = usage(proc.pid)
    start = time.perf_counter()
    with ThreadPoolExecutor(concurrency) as pool:
        samples = list(pool.map(request,[url]*n))
    elapsed = time.perf_counter()-start
    end_cpu, rss = usage(proc.pid)
    values = sorted(r[0] for r in samples)
    quantiles = [values[math.ceil(q*n)-1] for q in [.5,.95,.99]]
    errors = sum(r[1]!=200 for r in samples)
    label = path if len(path)<50 else f"/find/ + {len(path)-6} B"
    print(f"|{port} {label}|{concurrency}|{n}|"+"|".join(map(str,quantiles))+
          f"|{n/elapsed:.1f}|{errors}|{rss:.1f}|{100*(end_cpu-cpu)/elapsed:.1f}|")
    return dict(port=port,path=label,c=concurrency,elapsed=elapsed,cpu=end_cpu-cpu,rss=rss,samples=samples)


raw = []
with TemporaryDirectory() as folder:
    for i in range(3):
        start = time.perf_counter()
        subprocess.run(["poly","create",f"sample{i}"],cwd=folder,stdout=subprocess.DEVNULL,check=True)
        print("create_ms",round(1000*(time.perf_counter()-start),3))
for project in projects:
    with serve(project):
        pass
with ExitStack() as stack:
    servers = {projects[p]:stack.enter_context(serve(p)) for p in projects}
    for port,path,n in [(8081,"/",100),(8081,"/sales",100),(8081,"/find/"+"x"*8192,50),
                        (8082,"/preview/1",30),(8082,"/preview/3",10),(8083,"/report/1",100)]:
        for c in [1,4]:
            raw.append(measure(servers[port],port,path,c,n))
for n in [100,10000,100000]:
    rows = [["date","category","amount"]]+[[f"2026-02-{i%28+1:02}","Retail","105.11"] for i in range(n)]
    times=[]
    for _ in range(5):
        start = time.perf_counter()
        result = analyze(normalize(iter(rows)))
        times.append(round(1000*(time.perf_counter()-start),3))
        assert result["total"] == str(n*10511)
    print("rows",n,"ms",times,"median",median(times))
    raw.append(dict(rows=n,ms=times))
Path("reports/raw.json").write_text(json.dumps(raw,indent=1)+"\n")

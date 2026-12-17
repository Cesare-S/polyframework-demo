"""Isolated generated project. Exercise only documented route and worker interfaces."""
from tempfile import TemporaryDirectory
import subprocess
from pathlib import Path
import time
from urllib.request import Request, urlopen
from urllib.error import HTTPError
from urllib.parse import quote


def request(path, data=None, timeout=10):
    url = "http://127.0.0.1:8098/" + quote(path, safe="/?=")
    try:
        with urlopen(Request(url, data=data, headers={"Cookie":"demo=fixture"}),timeout=timeout) as r:
            body = r.read().decode()
            print(path[:50], r.status, len(body), body[:140],flush=True)
    except HTTPError as error:
        print(path[:50], error.code, error.read()[:160],flush=True)
    except OSError as error:
        print(path[:50], str(error),flush=True)


with TemporaryDirectory() as tmp:
    subprocess.run(["poly","create","probe"],cwd=tmp,check=True)
    root=Path(tmp)/"probe"
    manifest=root/"poly.toon"
    manifest.write_text(manifest.read_text().replace("8080","8098").replace("callers:",
        "  second[2]: python3,app/controllers/python/probe.py\ncallers:"))
    python=root/"app/controllers/python/probe.py"
    python.parent.mkdir(exist_ok=True)
    python.write_text('''import sys, os, time, json
from pathlib import Path
sys.path.insert(0,str(Path(os.environ["POLY_SDK_ROOT"])/"python"))
from polyframework import serve, view

def check(path):
    value=path.get("value")
    if value=="fail": raise ValueError("fixture exception")
    if value=="crash": os._exit(17)
    if value=="slow": time.sleep(6)
    if value=="brief": time.sleep(.5)
    return view("echo",{"message":"original "+json.dumps(path,ensure_ascii=False)})

serve({"second.echo":check})
''')
    (root/"app/views/echo.html").write_text("<p>{{ .message }}</p>")
    routes=root/"routes/web.poly"
    routes.write_text("""GET /php/{name} call greeting.show
GET /empty call second.echo
GET /test/{value} call second.echo
POST /post/{value} call second.echo
""")
    def start():
        process=subprocess.Popen(["poly","dev"],cwd=root)
        time.sleep(.6)
        return process
    def stop(process):
        if process.poll() is None:
            process.terminate()
        print("exit", process.wait(timeout=10))
    proc=start()
    try:
        request("post/42?q=Alice",b"name=Alice")
        request("empty")
        for value in ["true","1.25","null","è茶","[1,2]",'{"a":[1]}',"<em>","x"*8192,"x"*65536,"x"*1048576]:
            request("test/"+value)
        request("test/")
        request("test/fail")
        request("test/recovery")
        python.write_text(python.read_text().replace("original","changed"))
        time.sleep(.4)
        request("test/reload")
        request("test/brief",timeout=.1)
        request("php/Other")
        time.sleep(1)
        request("test/resume")
        stop(proc)
        proc=start()
        request("test/slow")
        request("test/after_slow")
        stop(proc)
        proc=start()
        request("test/crash")
        time.sleep(.6)
        request("php/Alive")
        request("test/restart")
        time.sleep(5)
        request("test/later")
    finally:
        stop(proc)
    proc=start()
    try:
        request("test/manual")
    finally:
        stop(proc)
    with routes.open("a") as out:
        out.write("GET /missing call second.missing\n")
    subprocess.run(["poly","validate"],cwd=root)
    proc=start()
    stop(proc)

"""Independent fresh-project acceptance using only the installed public binary."""
import argparse
import concurrent.futures
import contextlib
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

ROOT=Path(__file__).resolve().parent
RESULTS=ROOT.parent/"results"
RESULTS.mkdir(exist_ok=True)
POLY=str(Path(sys.argv[1]).resolve())
DRIVER=sys.argv[2]
MODE=sys.argv[3]
assert DRIVER in ("sqlite","mysql","mongodb") and MODE in ("native","docker")

def record(test,**values):
    print(json.dumps({"test":test,"driver":DRIVER,"mode":MODE,**values},sort_keys=True),flush=True)

def command(args,cwd,ok=True,timeout=180,env=None):
    p=subprocess.run(args,cwd=cwd,text=True,capture_output=True,timeout=timeout,env=env)
    if (p.returncode==0)!=ok:
        raise AssertionError((args,p.returncode,p.stdout,p.stderr))
    return p.stdout

def cli(site,*args,ok=True):
    # Host CLI creates migration templates; Compose uses its own interpreter.
    return command([POLY,*args],site,ok,env=dict(os.environ,MIGRATION_PYTHON=sys.executable))

def migration_files(site,call):
    ext="json" if DRIVER=="mongodb" else "sql"
    specs={
        "sqlite":[("imports","CREATE TABLE imports(ref TEXT PRIMARY KEY,qty INTEGER NOT NULL CHECK(qty>0));","DROP TABLE imports;"),("index","CREATE INDEX imports_qty ON imports(qty);","DROP INDEX imports_qty;")],
        "mysql":[("orders","CREATE TABLE orders(ref VARCHAR(64) PRIMARY KEY,qty INTEGER NOT NULL CHECK(qty>0));","DROP TABLE orders;"),("stock","CREATE TABLE stock(id INTEGER PRIMARY KEY,remaining INTEGER NOT NULL CHECK(remaining>=0));","DROP TABLE stock;"),("seed","INSERT INTO stock VALUES(1,1000);","DELETE FROM stock WHERE id=1;"),("index","CREATE INDEX orders_qty ON orders(qty);","DROP INDEX orders_qty ON orders;")],
        "mongodb":[("documents",'[{"create":"documents"}]','[{"drop":"documents"}]'),("index",'[{"createIndexes":"documents","indexes":[{"key":{"ref":1},"name":"ref_unique","unique":true}]}]','[{"dropIndexes":"documents","index":"ref_unique"}]')]
    }[DRIVER]
    folder=site/"database/migrations/main"
    for i,(name,up,down) in enumerate(specs,1):
        call("migrate","create","main",name)
        (folder/f"{i:04d}_{name}.up.{ext}").write_text(up)
        (folder/f"{i:04d}_{name}.down.{ext}").write_text(down)
    return folder,ext,len(specs)

def setup(root):
    name={"sqlite":"metric-studio","mysql":"field-supply","mongodb":"papertrail"}[DRIVER]
    cli(root,"create",name)
    site=root/name
    shutil.copy(ROOT/"app/php.php",site/"app/controllers/php/api.php")
    (site/"app/controllers/python").mkdir()
    shutil.copy(ROOT/"app/analysis.py",site/"app/controllers/python/analysis.py")
    (site/"routes/web.poly").write_text("POST /api/items http api.create\nGET /api/summary http api.summary\n")
    python=sys.executable if MODE=="native" else "/opt/app-venv/bin/python"
    decl={"sqlite":"    path_env: DB_PATH","mysql":"    url_env: MYSQL_URL","mongodb":"    url_env: MONGO_URL\n    name_env: MONGO_DATABASE"}[DRIVER]
    (site/"poly.toon").write_text(f'version: 1\nweb:\n  address: "127.0.0.1:{0 if MODE=="native" else 8080}"\n  rpc: true\n  rpc_pool: true\n  rpc_waiters: 16\nworkers:\n  api[2]: php,app/controllers/php/api.php\n  analysis[2]: {python},app/controllers/python/analysis.py\ncallers:\ndatabases:\n  main:\n    driver: {DRIVER}\n{decl}\n')
    env={"sqlite":"DB_PATH=storage/application.db","mysql":"MYSQL_URL="+os.environ.get("TEST_MYSQL_URL",""),"mongodb":"MONGO_URL="+os.environ.get("TEST_MONGO_URL","")+"\nMONGO_DATABASE=poly_demo"}[DRIVER]
    if MODE=="docker":
        if DRIVER=="mysql": env="MYSQL_URL=mysql://poly_demo:synthetic-password@db:3306/poly_demo"
        if DRIVER=="mongodb": env="MONGO_URL=mongodb://db:27017\nMONGO_DATABASE=poly_demo"
    (site/".env").write_text(f"APP_DRIVER={DRIVER}\nAPP_DEBUG=true\nMIGRATION_PYTHON={python}\n{env}\n")
    (site/".env").chmod(0o600)
    if DRIVER=="mongodb" and MODE=="native":
        shutil.copytree(os.environ["TEST_MONGO_VENDOR"],site/"vendor")
    return site

@contextlib.contextmanager
def native_server(site):
    with (RESULTS/"server.stdout").open("a") as out,(RESULTS/"server.stderr").open("a") as err:
        p=subprocess.Popen([POLY,"dev"],cwd=site,stdout=subprocess.PIPE,stderr=err,text=True)
        try:
            for line in p.stdout:
                out.write(line);out.flush()
                if line.startswith("Listening on "):
                    yield line.split()[-1]
                    break
            else: raise RuntimeError("Server exited before binding")
        finally:
            p.terminate()
            try: p.wait(timeout=10)
            except subprocess.TimeoutExpired: p.kill();p.wait();raise

def compose_command(site,*args,ok=True):
    return command(["docker","compose","-p","validation04"+DRIVER,*args],site,ok,timeout=600)

def docker_setup(site):
    f=site/"Dockerfile"
    packages="php-sqlite3 python3-venv"
    install=""
    if DRIVER=="mysql": packages+=" php-mysql";install=" 'PyMySQL[rsa]==1.2.4'"
    if DRIVER=="mongodb":
        # Match the extension and library on the actual container platform.
        # Build a versioned PHP extension from PECL, not the distro's older one.
        packages+=" php-dev php-pear make gcc g++ pkg-config libssl-dev ca-certificates curl unzip"
        install=" 'PyMongo==4.20.3'"
    extra=f"RUN apt-get update && apt-get install -y --no-install-recommends {packages} && rm -rf /var/lib/apt/lists/*\nRUN python3 -m venv /opt/app-venv"
    if install: extra+=" && /opt/app-venv/bin/pip install --no-cache-dir"+install
    if DRIVER=="mongodb":
        extra+="\nRUN printf '\\n' | pecl install mongodb-2.6.0 && echo extension=mongodb.so > /etc/php/8.4/cli/conf.d/30-mongodb.ini"
        extra+="\nCOPY --from=composer:2 /usr/bin/composer /usr/local/bin/composer\nRUN mkdir /opt/mongo && cd /opt/mongo && composer require mongodb/mongodb:2.6.0 --no-interaction && composer check-platform-reqs && composer audit --no-interaction"
        p=site/"app/controllers/php/api.php"
        p.write_text(p.read_text().replace("if (is_file('vendor/autoload.php')) require 'vendor/autoload.php';","require '/opt/mongo/vendor/autoload.php';"))
    f.write_text(f.read_text().replace("WORKDIR /app",extra+"\nWORKDIR /app"))
    compose=site/"compose.yaml"
    text=compose.read_text()
    if DRIVER=="mysql":
        text=text.replace("volumes:\n  jobs:","  db:\n    image: mysql:26.10.0.1\n    environment:\n      MYSQL_ROOT_PASSWORD: synthetic-root\n      MYSQL_DATABASE: poly_demo\n      MYSQL_USER: poly_demo\n      MYSQL_PASSWORD: synthetic-password\n    volumes:\n      - dbdata:/var/lib/mysql\nvolumes:\n  dbdata:\n  jobs:")
    if DRIVER=="mongodb":
        text=text.replace("volumes:\n  jobs:","  db:\n    image: mongo:9.0.9\n    volumes:\n      - dbdata:/data/db\nvolumes:\n  dbdata:\n  jobs:")
    compose.write_text(text)
    def dc(*args,ok=True):
        return compose_command(site,*args,ok=ok)
    dc("build","--build-arg","POLY_PYTHON=1")
    subprocess.run(["sudo","chown","65534:65534",str(site/"storage")],check=True)
    subprocess.run(["sudo","chmod","700",str(site/"storage")],check=True)
    if DRIVER!="sqlite":
        dc("up","-d","db")
        # Use the same native driver path that will execute migrations.
        probe=("import pymysql;pymysql.connect(host='db',user='poly_demo',password='synthetic-password',database='poly_demo',connect_timeout=2).close()" if DRIVER=="mysql" else "from pymongo import MongoClient;MongoClient('db',serverSelectionTimeoutMS=2000).admin.command('ping')")
        for _ in range(60):
            p=subprocess.run(["docker","compose","-p","validation04"+DRIVER,"run","--rm","--no-deps","--entrypoint","/opt/app-venv/bin/python","app","-c",probe],cwd=site,capture_output=True,timeout=30)
            if p.returncode==0:break
            time.sleep(2)
        else: raise RuntimeError("Database not ready")
    return dc

def http(base,path,data=None):
    req=Request(base+path,data=None if data is None else json.dumps(data).encode(),headers={"Content-Type":"application/json"} if data is not None else {"Accept":"application/json"})
    try:
        with urlopen(req,timeout=10) as r: return r.status,json.load(r)
    except HTTPError as e:
        raw=e.read().decode('utf-8',errors='replace')
        try: body=json.loads(raw)
        except ValueError: body=raw[:1000]
        record('http_error',path=path,status=e.code,body=body)
        return e.code,body

def verify(base,start,count):
    def one(i):
        ref=f"order-{i}"
        for attempt in range(8):
            code,body=http(base,"/api/items",{"ref":ref,"qty":2})
            if code==200: break
            assert code in (503,504),(code,body)
            time.sleep(.15)
        assert code==200 and body=={"ref":ref,"qty":2},(code,body)
        return attempt
    with concurrent.futures.ThreadPoolExecutor(4) as pool:
        retries=sum(pool.map(one,range(start,start+count)))
    # Replay every key and reject a conflicting duplicate.
    with concurrent.futures.ThreadPoolExecutor(4) as pool:
        retries+=sum(pool.map(one,range(start,start+count)))
    assert http(base,"/api/items",{"ref":f"order-{start}","qty":3})[0]==409
    expected={"count":start+count,"total":2*(start+count)}
    if DRIVER=="mysql": expected["stock"]=1000-expected["total"]
    actual=http(base,"/api/summary")
    assert actual==(200,expected),(actual,expected)
    record("application_workload",new=count,replays=count,retries=retries,**expected)

def run(root):
    site=setup(root)
    dc=lambda *a,**kw:compose_command(site,*a,**kw)
    try:
        if MODE=="docker":
            # Host creates the templates, the unprivileged container applies them.
            folder,ext,n=migration_files(site,lambda *a,**kw:cli(site,*a,**kw))
            docker_setup(site)
            call=lambda *a,**kw:dc("run","--rm","--no-deps","--entrypoint","poly","app",*a,**kw)
        else:
            call=lambda *a,**kw:cli(site,*a,**kw)
            folder,ext,n=migration_files(site,call)
        cli(site,"validate")
        if MODE=="native": cli(site,"doctor");cli(site,"sdk","sync")
        assert call("migrate","status","main").count("pending")==n
        assert f"Completed {n} migrations" in call("migrate","up","main")
        assert "Completed 0 migrations" in call("migrate","up","main")
        # A schema change after the initial installation, then rollback and reapply.
        call("migrate","down","main","--steps","1")
        assert call("migrate","status","main").count("pending")==1
        call("migrate","up","main")
        last=sorted(folder.glob("*.up."+ext))[-1]
        old=last.read_text();last.write_text(old+"\n")
        call("migrate","status","main",ok=False)
        last.write_text(old)
        record("migration_lifecycle",revisions=n,rollback=True,checksum=True)
        if MODE=="native":
            with native_server(site) as base: verify(base,0,40)
            with native_server(site) as base: verify(base,40,40)
        else:
            dc("up","-d","app")
            base="http://127.0.0.1:8080"
            def ready():
                for _ in range(80):
                    try:
                        status,body=http(base,"/api/summary")
                        if status==200:return
                        assert status in (503,504),(status,body)
                    except OSError:pass
                    time.sleep(.25)
                raise RuntimeError("Application not ready")
            ready();verify(base,0,40)
            dc("up","-d","--force-recreate","--no-build","app")
            ready();verify(base,40,40)
        record("restart_persistence",count=80)
        # New migration after real application data exists.
        if MODE=="docker": cli(site,"migrate","create","main","later")
        else: call("migrate","create","main","later")
        up=folder/f"{n+1:04d}_later.up.{ext}"
        down=folder/f"{n+1:04d}_later.down.{ext}"
        up.write_text('[{"create":"extra"}]' if DRIVER=="mongodb" else "CREATE TABLE extra(id INTEGER PRIMARY KEY);")
        down.write_text('[{"drop":"extra"}]' if DRIVER=="mongodb" else "DROP TABLE extra;")
        call("migrate","up","main")
        call("migrate","down","main","--steps","1")
        if MODE=="native":
            with native_server(site) as base: assert http(base,"/api/summary")[1]["count"]==80
        else: assert http(base,"/api/summary")[1]["count"]==80
        record("schema_evolution_preserves_data",count=80)
    finally:
        if MODE=="docker":
            try:
                p=subprocess.run(["docker","compose","-p","validation04"+DRIVER,"logs","--no-color"],cwd=site,text=True,capture_output=True,timeout=60)
                (RESULTS/"compose.log").write_text(p.stdout+p.stderr)
                if sys.exc_info()[0] is not None: print((p.stdout+p.stderr)[-6000:],file=sys.stderr)
                dc("down","--volumes","--rmi","local")
            finally:
                subprocess.run(["sudo","chown","-R",f"{os.getuid()}:{os.getgid()}",str(site/"storage")],check=True)
        elif sys.exc_info()[0] is not None:
            for log in ('server.stdout','server.stderr'):
                file=RESULTS/log
                if file.exists(): print(file.read_text()[-6000:],file=sys.stderr)

if __name__=="__main__":
    with tempfile.TemporaryDirectory() as d:
        root=Path(d);root.chmod(0o755)
        assert cli(root,"--version").strip()=="poly 0.4.0"
        run(root)
    record("validation_complete")

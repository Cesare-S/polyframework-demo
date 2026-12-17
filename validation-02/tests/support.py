import os, secrets, time, hashlib, subprocess, shutil, tempfile, requests, psutil
from contextlib import contextmanager
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from collections import Counter

projects = ['ecommerce','document-management','business-intelligence']
clock = time.monotonic
sha = lambda b: hashlib.sha256(b).hexdigest()


class Client:
    def __init__(self, port):
        self.base = f'http://127.0.0.1:{port}'
        self.auth = {}
        self.credentials = dict(name=secrets.token_hex(6), password=secrets.token_hex(12))
        self.login('register')

    def login(self, action='login'):
        r = requests.post(self.base+'/account/'+action, json=self.credentials, timeout=10)
        r.raise_for_status()
        self.auth = {'Authorization': r.json()['authorization']}

    def request(self, op, **options):
        method = 'POST' if 'json' in options or 'files' in options else 'GET'
        url = self.base + (op if op.startswith('/') else '/api/'+op)
        return requests.request(method, url, headers=options.pop('headers',self.auth),
                                timeout=options.pop('timeout',15), **options)

    def json(self, op, **options):
        r = self.request(op, **options)
        assert r.ok, (op,r.status_code,r.text[:100])
        return r.json()

    def status(self, job):
        return self.json('status?id='+job)

    def wait(self, job, seconds=15):
        end = clock()+seconds
        while clock()<end:
            s = self.status(job)
            if s['finished_ms']:
                return s
            time.sleep(.15)
        raise TimeoutError(s)

    def verify(self, job):
        value = self.json('result?id='+job)
        file = self.request('download?id='+job)
        assert file.ok and sha(file.content)==value['output'], (file.status_code,file.content[:80])
        return value,file.content


@contextmanager
def isolated(index, port, log, transform=lambda s:s, prepare=lambda root:None):
    project = Path(projects[index])
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)/project
        shutil.copytree(project,root,ignore=shutil.ignore_patterns('.venv','.poly','jobs','private.db*','__pycache__'))
        manifest = root/'poly.toon'
        manifest.write_text(transform(manifest.read_text().replace(str(8081+index),str(port))))
        env = dict(os.environ,PATH=str(project.resolve()/'.venv/bin')+':'+os.environ['PATH'],
                   VALIDATION='1',SHOP_ADMIN_SECRET=secrets.token_hex(12))
        (root/"storage/admin.key").write_text(env["SHOP_ADMIN_SECRET"])
        (root/"storage/validation.flag").touch()
        def start():
            nonlocal proc
            proc = subprocess.Popen(['poly','dev'],cwd=root,env=env,stdout=log,stderr=log,start_new_session=True)
            for _ in range(150):
                if proc.poll() is not None: raise RuntimeError('startup '+str(root))
                try:
                    if requests.get(f'http://127.0.0.1:{port}/',timeout=2).ok: return proc
                except requests.ConnectionError: pass
                time.sleep(.05)
            raise TimeoutError('startup')
        prepare(root)
        proc = None
        try:
            yield root,start(),start,env
        finally:
            if proc and proc.poll() is None:
                proc.terminate()
                proc.wait(timeout=15)


def resources(root, proc):
    p = psutil.Process(proc.pid)
    group = [p]+p.children(recursive=True)
    stats = Counter()
    for child in group:
        try:
            stats.update(processes=1,fd=child.num_fds(),rss=child.memory_info().rss,
                         cpu=sum(child.cpu_times()[:2]))
        except psutil.Error: pass
    for f in (root/'storage').rglob('*'):
        try:
            if f.is_file(): stats['disk'] += f.stat().st_blocks*512
            if f.name.startswith('tmp'): stats['temp'] += 1
        except FileNotFoundError: pass
    return dict(stats)

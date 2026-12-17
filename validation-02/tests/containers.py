from support import *
import traceback

def test(i):
    project=projects[i]
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp)/project
        shutil.copytree(project,root,ignore=shutil.ignore_patterns('.venv','jobs','private.db*','__pycache__'))
        name='proof-'+secrets.token_hex(4)
        def compose(*args):
            subprocess.run(['docker','compose','-p',name,*args],cwd=root,check=True,
                           env=dict(os.environ,LOCAL_UID=str(os.getuid()),LOCAL_GID=str(os.getgid())),timeout=240)
        def wait():
            for _ in range(60):
                try:
                    if requests.get(f'http://127.0.0.1:{8081+i}/',timeout=2).ok: return
                except requests.ConnectionError: pass
                time.sleep(.25)
            raise TimeoutError(project)
        try:
            print(project,name,time.time())
            compose('config','-q')
            compose('up','--build','-d')
            wait()
            compose('exec','-T','app','poly','--version')
            subprocess.run(['python3','tests/python/web.py'],cwd=root,check=True)
            c=Client(8081+i)
            if i==0:
                job=c.json('order',json=dict(items={'1':1},key='container'))['job']
            else:
                f=root/'storage'/('scan.pdf' if i==1 else 'sales.xlsx')
                job=c.json('upload',files={'file':(f.name,f.read_bytes())})[0]['id']
            print(c.wait(job))
            result=c.verify(job)
            for args in [('restart',),('up','-d','--force-recreate')]:
                compose(*args)
                wait()
                assert c.verify(job)==result
                print(project,args,job,sha(result[1]),'verified',time.time())
        finally:
            compose('logs')
            compose('down','--volumes')

errors=[]
for i in range(3):
    try: test(i)
    except Exception:
        traceback.print_exc()
        errors.append(i)
assert not errors,errors

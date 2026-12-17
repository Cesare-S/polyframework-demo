"""Probe public CLI validation of optional settings without touching application code."""
from support import *
with tempfile.TemporaryDirectory() as tmp:
    root=Path(tmp)/'ecommerce'
    shutil.copytree('ecommerce',root,ignore=shutil.ignore_patterns('storage','.poly','__pycache__','.venv'))
    (root/'storage').mkdir()
    manifest=root/'poly.toon'
    text=manifest.read_text()
    for setting in ['queue','queue_limit','queue_capacity','queue_size','queue_timeout_ms','worker_queue','rpc_queue','rpc_queue_limit','rpc_queue_size','rpc_queue_ms','rpc_timeout_ms','rpc_max_pending','rpc_queue_timeout_ms','request_queue','request_queue_size','http_queue','http_queue_size']:
        manifest.write_text(text.replace('web:',f'web:\n  {setting}: 8'))
        p=subprocess.run(['poly','validate'],cwd=root,capture_output=True,text=True)
        print(setting,p.returncode,(p.stdout+p.stderr).strip().splitlines()[0])
    for setting in ['retention_seconds','concurrency','max_pending','queue_limit','queue_size','max_queued']:
        manifest.write_text(text.replace('concurrency: 2',f'{setting}: 2'))
        p=subprocess.run(['poly','validate'],cwd=root,capture_output=True,text=True)
        print('jobs',setting,p.returncode,(p.stdout+p.stderr).strip().splitlines()[0])

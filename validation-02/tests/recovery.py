from support import *
import signal, sqlite3


def wait_running(c,key):
    for _ in range(100):
        state=c.status(key)
        if state['state']=='running' and state['progress']: return state
        time.sleep(.1)
    raise RuntimeError(state)


with open('final/recovery.server','w') as log, isolated(2,8783,log) as (root,proc,start,env):
    c=Client(8783)
    data=(root/'storage/sales.csv').read_bytes()
    def submit(seconds=0):
        return c.json(f'upload?seconds={seconds}',files={'file':('sales.csv',data)})[0]['id']
    def confirmed(key):
        s=c.wait(key)
        v,file=c.verify(key)
        print('confirmed',key,s['state'],v['total'],sha(file))
        assert v['total']=='404695' and v['digest']==sha(data)
    saved=submit()
    confirmed(saved)
    for fault in ['worker','core-kill','core-stop']:
        print('case',fault,time.time())
        key=submit(30)
        print('running',wait_running(c,key))
        children=psutil.Process(proc.pid).children()
        if fault=='worker':
            # Only the compute-bound child in this disposable process group.
            usage={p.pid:p.cpu_times().user for p in children}
            time.sleep(.6)
            active=max(children,key=lambda p:p.cpu_times().user-usage[p.pid])
            print('active',active.pid,active.name())
            assert 'python' in active.name() and active.cpu_times().user-usage[active.pid]>.05
            active.kill()
            time.sleep(2)
        else:
            second=submit(30)
            wait_running(c,second)
            queued=submit()
            print('pending',c.status(queued))
            proc.kill() if fault=='core-kill' else proc.terminate()
            print('exit',proc.wait(timeout=45))
            gone,live=psutil.wait_procs(children,timeout=2)
            print('remaining',[(x.pid,x.status()) for x in live])
            for child in live:
                if child.status()!=psutil.STATUS_ZOMBIE: child.kill()
            proc=start()
            print('second',c.status(second))
            confirmed(queued)
        print('interrupted',c.status(key),'availability',c.json('ping'),resources(root,proc))
        confirmed(saved)
        confirmed(submit())

with open('final/web-crash.server','w') as log, isolated(1,8782,log) as (root,proc,start,env), ThreadPoolExecutor(4) as pool:
    c=Client(8782)
    workers=[p for p in psutil.Process(proc.pid).children() if 'python' in p.name()]
    futures=[pool.submit(c.request,'/preview/3') for _ in range(4)]
    time.sleep(.04)
    for worker in workers: worker.kill()
    print('during OCR',[(f.result().status_code,len(f.result().content)) for f in futures])
    for delay in [.05,.5,2]:
        time.sleep(delay)
        print('after',delay,c.request('/').status_code,c.request('/preview/3').status_code,resources(root,proc))
    assert c.request('/preview/3').ok

with open('final/shop-crash.server','w') as log, isolated(0,8781,log) as (root,proc,start,env):
    c=Client(8781)
    a=dict(key='after-restart',items={'1':2})
    first=c.json('order',json=a)
    confirmed_id=first['job']
    print(c.wait(confirmed_id))
    receipt=c.verify(confirmed_id)
    proc.kill()
    proc.wait()
    time.sleep(1)
    proc=start()
    assert c.json('order',json=a)==first and c.verify(confirmed_id)==receipt
    with sqlite3.connect(root/'storage/shop.db') as db:
        row=db.execute('SELECT stock,(SELECT count(*) FROM purchases) FROM products WHERE id=1').fetchone()
        print('after kill and retry',first,row)
        assert row==(26,1)

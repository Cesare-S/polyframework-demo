from support import *
import sqlite3

with open('final/lifecycle.server','w') as log, isolated(2,8883,log,lambda s:s.replace('concurrency: 2','concurrency: 2\n    retention_seconds: 4')) as (root,proc,start,env):
    c=Client(8883)
    data=b'date,category,amount\n'+b'2026-02-01,trade,10.00\n'*5000
    def measure():
        paths=[root/'storage/jobs/queue.db',root/'storage/private.db']
        return [(p.name,p.stat().st_size,p.stat().st_blocks*512) for p in paths]
    def observe(id):
        r=c.request('status?id='+id)
        print('age',round(clock()-begin,2),measure(),r.status_code,r.text[:300])
    print('start',measure())
    for cycle in range(4):
        keys=[]
        for _ in range(20):
            keys.append(c.json('upload',files={'file':('orders.csv',data)})[0]['id'])
        for key in keys:
            assert c.wait(key)['state']=='succeeded'
            assert c.verify(key)[0]['total']=='5000000'
            assert c.json('audit?id='+key)==dict(digest=sha(data),label='orders.csv')
            assert c.request('original?id='+key).content==data
        begin=clock()
        print('cycle',cycle,'verified',len(keys))
        observe(keys[-1])
        for key in keys:
            assert c.request('forget?id='+key,json={}).ok
            assert c.request('original?id='+key).status_code==404
        time.sleep(6)
        observe(keys[-1])
    for _ in range(5):
        time.sleep(12)
        observe(keys[-1])
    print('after',resources(root,proc))

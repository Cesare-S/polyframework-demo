"""Compare retained documents with expiration, using the same private scan."""
from support import *
import json


def measure(seconds):
    def config(text):
        return text.replace('concurrency: 2',f'concurrency: 2\n    retention_seconds: {seconds}') if seconds else text
    with open(f'final/memory-{seconds}.server','w') as log, isolated(1,9982,log,config) as (root,p,start,env):
        client=Client(9982)
        data=(root/'storage/scan.pdf').read_bytes()
        core=psutil.Process(p.pid)
        begin=clock()
        def memory(n):
            info=resources(root,p)
            info['core_rss']=core.memory_info().rss
            for name in ['php','python']:
                info[name]=sum(c.memory_info().rss for c in core.children() if name in c.name())
            stat=(root/'storage/jobs/queue.db').stat()
            print(json.dumps(dict(retention=seconds,done=n,t=round(clock()-begin,3),
                                  queue_alloc=stat.st_blocks*512,queue_bytes=stat.st_size,**info)))
        memory(0)
        for n in range(1,91):
            key=client.json('upload',files={'file':('scan.pdf',data)})[0]['id']
            if n==1: first=key
            assert client.wait(key)['state']=='succeeded'
            assert b'450' in client.verify(key)[1]
            assert client.json('audit?id='+key)['digest']==sha(data)
            assert client.request('forget?id='+key,json={}).ok
            if n%10==0: memory(n)
            time.sleep(.15)
        time.sleep(10)
        memory(90)
        print('after idle',seconds,'first',client.request('status?id='+first).status_code,
              'last',client.request('status?id='+key).status_code)

for retention in (4,0): measure(retention)

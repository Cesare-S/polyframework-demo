from support import *
import sys, json, statistics, gzip

def run(i):
    port = int(os.getenv("BASE_PORT","8381"))+i
    with open(f'final/{port}.server','w') as log, isolated(i,port,log) as (root,proc,start,env), \
         open(f'final/{port}.jsonl','w') as out, ThreadPoolExecutor(5) as pool:
        c = Client(port)
        def record(**data):
            print(json.dumps(data),file=out,flush=True)
        if i==0:
            product=c.json('product',headers={**c.auth,'X-Admin':env['SHOP_ADMIN_SECRET']},
                           json=dict(name='Stress test',category='Outdoor',price=105,stock=5000))['id']
        def job(n):
            if i==0:
                item=c.json('order',json={'items':{str(product):1},'key':f'load-{n:08}'})
                return item['job']
            file=root/'storage'/('scan.pdf' if i==1 else 'sales.csv')
            return c.json('upload',files={'file':(file.name,file.read_bytes())})[0]['id']
        def hit(op):
            t=clock()
            try:
                r=c.request(op)
                return [op,r.status_code,round((clock()-t)*1000,3)]
            except Exception as e: return [op,type(e).__name__,round((clock()-t)*1000,3)]
        begin=clock()
        n=0
        record(start=time.time(),usage=resources(root,proc))
        while clock()-begin<duration:
            t=clock()
            data={}
            try:
                future=pool.submit(job,n) if n%5==0 else None
                hits=list(pool.map(hit,['/','ping','ping',['/sales','/preview/1','/report/1'][i]]))
                data['hits']=hits
                if future:
                    key=future.result()
                    state=c.wait(key)
                    data['job']=state['state']
                    c.verify(key)
                    if os.getenv('AUDIT'):
                        assert c.json('audit?id='+key)['label']
                        assert c.request('forget?id='+key,json={}).ok
                    data['verified']=True
            except Exception as e: data['error']=str(e)[:160]
            if n%30==0: data['usage']=resources(root,proc)
            record(t=round(clock()-begin,3),**data)
            n+=1
            time.sleep(max(0,1-(clock()-t)))
        record(duration=clock()-begin,usage=resources(root,proc))
    with open(f'final/{port}.server','rb') as src, gzip.open(f'final/{port}.log.gz','wb') as dest:
        shutil.copyfileobj(src,dest)

duration=int(sys.argv[1]) if len(sys.argv)>1 else 1800
with ThreadPoolExecutor(3) as pool:
    list(pool.map(run,range(3)))

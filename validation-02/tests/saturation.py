from support import *
import sqlite3, statistics, json


def exercise(size):
    def config(s):
        if size==0:
            return s[:s.index('  rpc_instances:')]+s[s.index('  jobs:'):]
        return s.replace('site: 4',f'site: {size}').replace('insights: 4',f'insights: {size}')
    with open(f'final/saturation-{size}.server','w') as log, isolated(0,8681,log,config) as (root,proc,start,env):
        c=Client(8681)
        print('config',size,resources(root,proc))
        product=c.json('product',headers={**c.auth,'X-Admin':env['SHOP_ADMIN_SECRET']},
                       json=dict(name='Load test',category='Camp',price=17,stock=5000))['id']
        with sqlite3.connect(root/'storage/shop.db') as db:
            for n in [1,4,12,32,64]:
                def send(j):
                    kind=['ping','order','/sales','order'][j%4]
                    key=f'load-{size}-{n}-{j}'
                    options={'json':dict(items={str(product):1},key=key)} if kind=='order' else {}
                    begin=clock()
                    try:
                        r=c.request(kind,**options)
                        code=r.status_code
                        if kind=='order' and r.ok: assert r.json()['job']
                    except requests.RequestException as e: code=type(e).__name__
                    return kind,key,code,round(1000*(clock()-begin),3)
                with ThreadPoolExecutor(n) as pool:
                    begin=clock()
                    results=list(pool.map(send,range(max(n*2,16))))
                    elapsed=clock()-begin
                time.sleep(.5)
                saved={r[0] for r in db.execute('SELECT ref FROM purchases')}
                unknown=[key for kind,key,code,_ in results if kind=='order' and code!=202 and key in saved]
                missing=[key for kind,key,code,_ in results if kind=='order' and code==202 and key not in saved]
                stock=db.execute('SELECT stock FROM products WHERE id=?',(product,)).fetchone()[0]
                lines=db.execute('SELECT sum(qty),sum(cents) FROM lines WHERE product=?',(product,)).fetchone()
                with open('final/saturation.jsonl','a') as out:
                    print(json.dumps(dict(size=size,n=n,elapsed=elapsed,results=results,unknown=unknown,missing=missing)),file=out)
                print(size,n,round(len(results)/elapsed,1),round(statistics.quantiles([r[3] for r in results],n=100,method='inclusive')[94],2),
                      Counter((r[0],r[2]) for r in results),'effects after error',unknown,'missing',missing,
                      'stock',stock,'saved',len(saved),'lines',lines,'post',c.request('ping').status_code)
                assert stock+len(saved)==5000 and lines==(len(saved),17*len(saved)) and not missing
            ids=[row[0] for row in db.execute('SELECT job FROM purchases')]
            print('jobs',Counter(c.wait(job,30)['state'] if job else 'missing' for job in ids),resources(root,proc))

for size in [0,4,8]: exercise(size)

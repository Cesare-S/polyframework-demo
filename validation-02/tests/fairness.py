from support import *
import statistics


def check(instances):
    def config(text):
        return text.replace('insights: 4',f'insights: {instances}')
    with open(f'final/fairness-{instances}.server','w') as log, isolated(2,9783,log,config) as (root,proc,start,env):
        c=Client(9783)
        data=(root/'storage/sales.csv').read_bytes()
        def send(duration):
            return c.json(f'upload?seconds={duration}',files={'file':('sample.csv',data)})[0]['id']
        big=[send(30),send(30)]
        time.sleep(1)
        small=[send(0) for _ in range(3)]
        print('instances',instances,'long jobs',[c.status(k)['state'] for k in big])
        def request(op):
            t=clock()
            try:
                r=c.request(op)
                return (op,r.status_code,round((clock()-t)*1000,1))
            except Exception as e: return (op,str(e),round((clock()-t)*1000,1))
        with ThreadPoolExecutor(4) as pool:
            for n in range(3):
                print('burst',n,list(pool.map(request,['/','/report/1','ping','status?id='+small[0]])))
        print('small queue before release',[c.status(k)['state'] for k in small])
        for k in big:
            if not c.status(k)['finished_ms']: print('cancel',c.json('cancel?id='+k,json={})['state'])
        for k in small:
            s=c.wait(k)
            print('small',s['state'],'queue_ms',s['started_ms']-s['created_ms'])
            assert c.verify(k)[0]['total']=='404695'
        time.sleep(1)
        print('post',request('/report/1'),request('ping'),resources(root,proc))

for size in [2,4]: check(size)

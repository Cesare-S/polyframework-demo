from support import *
import json

with open('final/long.server','w') as log, isolated(2,8483,log) as (root,proc,start,env), ThreadPoolExecutor(5) as pool:
    c=Client(8483)
    data=b'date,category,amount\n'+b''.join(
        f'2026-03-{i%28+1:02},retail,{i%117}.25\n'.encode() for i in range(10000))
    expected=sum((i%117)*100+25 for i in range(10000))
    def submit(seconds):
        return c.json(f'upload?seconds={seconds}',files={'file':('retail.csv',data)})[0]['id']
    def availability(path):
        start=clock()
        r=c.request(path)
        return path,r.status_code,round(1000*(clock()-start),2)
    for duration in [30,60,300]:
        start_time=clock()
        key=submit(duration)
        print('begin',duration,key,sha(data),expected)
        other=submit(30)
        time.sleep(2)
        print('cancel',c.json('cancel?id='+other,json={}))
        print('after cancel',c.wait(other))
        ticks=0
        while clock()-start_time<duration+45:
            state=c.status(key)
            hits=list(pool.map(availability,['/','ping','/report/1']))
            print(json.dumps(dict(t=round(clock()-start_time,2),state=state['state'],progress=state['progress'],hits=hits)))
            if state['finished_ms']: break
            if ticks%5==0:
                small=submit(0)
                print('parallel',c.wait(small),c.verify(small)[0]['total'])
            ticks+=1
            time.sleep(2)
        print('end',state)
        value,file=c.verify(key)
        print('verified',value,resources(root,proc))
        assert state['finished_ms']-state['started_ms']>=duration*1000
        assert int(value['total'])==expected and value['digest']==sha(data)

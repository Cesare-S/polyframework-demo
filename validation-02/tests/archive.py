from support import *
import traceback

errors=[]
for i in range(3):
    try:
        port=9281+i
        with open(f'final/archive{i}.server','w') as log, isolated(i,port,log) as (root,p,start,env):
            c,other=Client(port),Client(port)
            if i==0:
                item=c.json('order',json=dict(items={'1':1},key='new-order'))
                key=item['job']
                data=c.json('orders')[0]['receipt'].encode()
            else:
                file=root/'storage'/('scan.pdf' if i==1 else 'sales.csv')
                data=file.read_bytes()
                suffix='?start=2026-02-01&end=2026-02-01' if i==2 else ''
                key=c.json('upload'+suffix,files={'file':(file.name,data)})[0]['id']
            print(projects[i],c.wait(key))
            result=c.verify(key)
            if i==2: assert result[0]['total']=='10110'
            for op in ['original','audit','retry','forget']:
                assert other.request(op+'?id='+key,json={}).status_code==404
            assert c.request('original?id='+key).content==data
            assert c.json('audit?id='+key)['digest']==sha(data)
            clone=c.json('retry?id='+key,json={})['id']
            print('reprocess',c.wait(clone))
            assert c.verify(clone)==result and clone!=key
            if i==0: assert len(c.json('orders'))==1
            assert c.request('forget?id='+key,json={}).ok
            assert c.request('original?id='+key).status_code==404
            assert c.verify(key)==result
            assert c.request('/account/order',json={}).status_code==404
            print('PASS archive',projects[i],len(data),sha(data),sha(result[1]))
    except Exception:
        traceback.print_exc()
        errors.append(i)
assert not errors,errors

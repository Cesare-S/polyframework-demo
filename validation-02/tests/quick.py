from support import *
for i in range(3):
 with open(f'final/quick{i}.log','w') as log, isolated(i,8281+i,log) as (root,p,start,env):
    c=Client(8281+i)
    if i==0:
        r=c.request('product',headers={**c.auth,'X-Admin':env['SHOP_ADMIN_SECRET']},json=dict(name='Stress test',category='Outdoor',price=105,stock=5000))
        print(r.status_code,r.text)
        r=c.request('order',json=dict(items={'1':1},key='key12345'))
    else:
        f=root/'storage'/('scan.pdf' if i==1 else 'sales.csv')
        r=c.request('upload',files={'file':(f.name,f.read_bytes())})
    print(r.status_code,r.text)
    if r.ok:
        job=r.json()['job'] if i==0 else r.json()[0]['id']
        print(c.wait(job))
        print(c.json('audit?id='+job))
        print(c.request('result?id='+job).text[:400],c.request('download?id='+job).content[:100])

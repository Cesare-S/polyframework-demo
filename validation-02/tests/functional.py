from support import *
import sqlite3, statistics, csv, traceback
from collections import defaultdict


def security(c,other):
    assert c.request('list',headers={}).status_code==401
    assert c.request('list',headers={**c.auth,'Origin':'https://example.invalid'}).status_code==403
    assert c.request('/site.confirm').status_code==404
    assert c.request('/storage/private.db').status_code==404
    assert c.json('ping')=={'reply':'confirmed'}
    assert c.request('/account/register',json=c.credentials).status_code==409
    assert c.request('/account/login',json={**c.credentials,'password':'invalidpassword'}).status_code==401
    assert c.request('logout',json={}).ok
    assert c.request('list').status_code==401
    c.login()
    print('PASS middleware, origin, private routes, credentials, logout and login')


def check(c,other,key,digest):
    s=c.wait(key)
    print(s)
    assert s['state']=='succeeded'
    for op in ('result','download','status','cancel'):
        assert other.request(op+'?id='+key,**({'json':{}} if op=='cancel' else {})).status_code==404
    value,data=c.verify(key)
    assert digest==value['digest']
    print('PASS private result, input and output SHA256',value['digest'],sha(data),len(data))
    return value,data


def shop(c,other,root,env):
    assert c.json('catalog?q=map&category=Hiking')[0]['id']==6
    assert len(c.json('catalog?page=2'))==1
    assert c.request('catalog?page=0').status_code==422
    product=dict(name='New item',category='Camp',price=173,stock=7)
    assert c.request('product',json=product).status_code==403
    pid=c.json('product',headers={**c.auth,'X-Admin':env['SHOP_ADMIN_SECRET']},json=product)['id']
    items={str(pid):1}
    admin={**c.auth,'X-Admin':env['SHOP_ADMIN_SECRET']}
    assert c.request('product',headers=admin,json=dict(product,id=pid,previousStock=8)).status_code==409
    assert c.request('product',headers=admin,json=dict(product,id=pid,previousStock=7,name='Edited item')).status_code==200
    assert c.json('cart',json=dict(items=items))==items
    c.login()
    assert c.json('cart')==items
    order=dict(items=items,key='repeat-123')
    def send(order):
        r=c.request('order',json=order)
        return r.status_code,r.json() if r.ok else r.text
    with ThreadPoolExecutor(12) as pool:
        repeated=list(pool.map(send,[order]*12))
        print('same key',repeated)
        assert all(r==repeated[0] for r in repeated) and repeated[0][0]==202
        assert send(dict(order,items={str(pid):2}))[0]==422
        assert not c.json('cart')
        batch=list(pool.map(send,[dict(order,key=f'order-{n:03}') for n in range(20)]))
    print('stock race',Counter(code for code,_ in batch))
    assert Counter(code for code,_ in batch)=={202:6,422:14}
    assert other.json('orders')==[]
    with sqlite3.connect(root/'storage/shop.db') as db:
        stock=db.execute('SELECT stock FROM products WHERE id=?',(pid,)).fetchone()
        totals=db.execute('SELECT count(distinct sale),sum(qty),sum(cents) FROM lines WHERE product=?',(pid,)).fetchone()
        print('stock and ledger',stock,totals)
        assert stock==(0,) and totals==(7,7,1211)
    assert len(c.json('orders'))==len(c.json('list'))==7
    for row in c.json('orders'):
        result,receipt=check(c,other,row['job'],sha(row['receipt'].encode()))
        assert b'1.73' in receipt and result['total']==173
    uncertain=dict(items={'1':1},key='uncertain')
    try: print('short timeout status',c.request('order',json=uncertain,timeout=.001).status_code)
    except requests.Timeout: print('client timeout')
    time.sleep(.5)
    print('before retry',len(c.json('orders')))
    assert send(uncertain)[0]==202
    assert len(c.json('orders'))==8
    print('PASS reconciliation')


def docs(c,other,root,env):
    names=['scan.pdf','invoice.pdf','receipt.png']
    files=[('file',(name,(root/'storage'/name).read_bytes())) for name in names]
    batch=c.json('upload',files=files)
    print('multipart',batch)
    assert len(batch)==3
    for item,(_,(_,data)) in zip(batch,files):
        result,text=check(c,other,item['id'],sha(data))
        assert b'450' in text and result['category']=='Finance'
    def upload(n):
        name,data=files[n%3][1]
        if n%3==1: data+=b' '*(50000*n)
        return c.json('upload',files={'file':(name,data)})[0]['id'],sha(data),len(data)
    with ThreadPoolExecutor(8) as pool:
        results=list(pool.map(upload,range(18)))
    print('sizes',[r[2] for r in results])
    for key,digest,_ in results: check(c,other,key,digest)
    assert not list((root/'storage').glob('tmp*'))
    for name,data in [('bad.txt',b'x'),('empty.pdf',b''),('big.pdf',b'x'*5000001),('huge.pdf',b'x'*12000000)]:
        r=c.request('upload',files={'file':(name,data)})
        print(name,len(data),r.status_code,r.text[:60])
        assert r.status_code in (413,422)
    invalid(c,'invalid.pdf',b'%PDF-invalid')


def invalid(c,name,data):
    r=c.request('upload',files={'file':(name,data)})
    print('invalid submit',r.status_code,r.text[:180])
    if r.status_code==422: return
    key=r.json()[0]['id']
    state=c.wait(key)
    print('invalid final',state)
    assert state['state'] in ('failed','outcome_unknown') and c.request('download?id='+key).status_code==409


def bi(c,other,root,env):
    for name in ('sales.csv','sales.xlsx'):
        data=(root/'storage'/name).read_bytes()
        key=c.json('upload',files={'file':(name,data)})[0]['id']
        value,file=check(c,other,key,sha(data))
        assert value['total']=='404695' and value['forecast']==12510 and b'2026-02-12,95025,1' in file
    for n in [100,10000,100000]:
        daily=defaultdict(int)
        data=bytearray(b'date,category,amount\n')
        for i in range(n):
            date=f'2026-{i%12+1:02}-{i%27+1:02}'
            cents=(i*173)%30000
            category='retail' if i%5 else 'trade'
            if category=='retail': daily[date]+=cents
            data.extend(f'{date},{category},{cents//100}.{cents%100:02}\n'.encode())
        begin=clock()
        key=c.json('upload?category=retail',files={'file':('orders.csv',bytes(data))})[0]['id']
        value,file=check(c,other,key,sha(data))
        rows=list(csv.DictReader(file.decode().splitlines()))
        assert {r['day']:int(r['cents']) for r in rows}==daily
        assert int(value['total'])==sum(daily.values()) and value['count']==n*4//5
        avg=sum(daily.values())/len(daily)
        assert value['spread']==round((sum((x-avg)**2 for x in daily.values())/len(daily))**.5,2)
        print('PASS rows, bytes, cents, elapsed',n,len(data),value['total'],clock()-begin)
    invalid(c,'invalid.csv',b'date,category,amount\n2026-01-01,a,NaN\n')


errors=[]
for i,test in enumerate([shop,docs,bi]):
    try:
        begin=clock()
        port=8581+i
        with open(f'final/{port}.server','w') as log, isolated(i,port,log,lambda s:s.replace('site: 4','site: 16') if i==0 and os.getenv('LARGE') else s) as (root,proc,start,env):
            c,other=Client(port),Client(port)
            security(c,other)
            test(c,other,root,env)
            print('PASS',projects[i],clock()-begin,resources(root,proc))
    except Exception:
        traceback.print_exc()
        errors.append(i)
assert not errors,errors

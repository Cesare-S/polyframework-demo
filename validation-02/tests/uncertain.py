"""Hold a write lock on the application's own task index after checkout."""
from support import *
import sqlite3

with open('final/uncertain.server','w') as log, isolated(0,9381,log) as (root,p,start,env):
    c=Client(9381)
    args=dict(items={'1':1},key='committed')
    assert c.json('orders')==[]
    with sqlite3.connect(root/'storage/private.db') as registry:
        registry.execute('BEGIN IMMEDIATE')
        before=clock()
        r=c.request('order',json=args)
        print('held lock',r.status_code,r.text,clock()-before)
    print('ledger before retry',c.json('orders'),c.json('list'))
    again=c.json('order',json=args)
    print('retry',again,c.wait(again['job']))
    print('ledger after retry',c.json('orders'),c.json('list'))
    with sqlite3.connect(root/'storage/shop.db') as db:
        stock=db.execute('SELECT stock FROM products WHERE id=1').fetchone()[0]
        print('stock',stock)
        assert stock==27 and len(c.json('orders'))==1
    settled=[s for s in Path(log.name).read_text().splitlines() if 'Job settled' in s]
    print('jobs settled',settled)
    assert len(settled)==1, 'Duplicate job for one committed purchase'

# Interrupt the PHP worker in the exact gap between queue acceptance and
# application registration, in a disposable copy only.
def interrupt(root):
    php=root/'app/controllers/php/api.php'
    php.write_text(php.read_text().replace("        sqlApi($db,'INSERT INTO tasks", "        exit(17);\n        sqlApi($db,'INSERT INTO tasks"))

with open('final/gap.server','w') as log, isolated(0,9381,log,prepare=interrupt) as (root,p,start,env):
    c=Client(9381)
    first=c.request('order',json=args)
    print('interrupted',first.status_code)
    time.sleep(2)
    retry=c.request('order',json=args)
    print('replay',retry.status_code,retry.text,c.json('orders'))
    assert retry.status_code==409 and len(c.json('orders'))==1
    settled=[s for s in Path(log.name).read_text().splitlines() if 'Job settled' in s]
    print('settled',settled)
    assert len(settled)==1

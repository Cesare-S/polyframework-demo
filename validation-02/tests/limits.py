from support import *
from urllib.parse import urlparse

with open('final/limits.server','w') as log, isolated(1,9682,log) as (root,proc,start,env):
    c=Client(9682)
    other=Client(9682)
    data=(root/'storage/invoice.pdf').read_bytes()
    options=requests.options(c.base+'/api/upload',headers={'Origin':'https://example.invalid','Access-Control-Request-Method':'POST'},timeout=5)
    print('preflight',options.status_code,options.headers.get('Access-Control-Allow-Origin'))
    assert 'Access-Control-Allow-Origin' not in options.headers
    for headers in [{},dict(Origin='https://example.invalid',**c.auth),dict(Authorization='Bearer invalid')]:
        r=c.request('upload',headers=headers,files={'file':('invoice.pdf',data)})
        print('rejected',r.status_code)
        assert r.status_code in (401,403)
    assert c.json('list')==[]
    cases=[
        [('file',('empty.png',b''))],
        [('file',('not-image.png',data))],
        [('file',('invoice.pdf',data)),('file',('bad.exe',data))],
        [('file',('invoice.pdf',data))]*9,
        [('file',('invoice.pdf',b'X'*5000001))],
        [('file',('large.pdf',b'X'*20000000))],
    ]
    for batch in cases:
        r=c.request('upload',files=batch)
        print('invalid batch',len(batch),len(batch[0][1][1]),r.status_code,r.text[:80])
        assert r.status_code in (413,422) and c.json('list')==[]
    for name in ('../test.pdf','a\\b.pdf','valid.pdf'):
        r=c.request('upload',files={'file':(name,data)})
        print('name',repr(name),r.status_code,r.text[:170])
        if r.ok:
            row=r.json()[0]
            key=row['id']
            assert '/' not in row['label'] and chr(92) not in row['label']
            assert c.wait(key)['state']=='succeeded'
            assert c.request('original?id='+key).content==data
            for op in ('original','result','audit','status','download','retry','forget','cancel'):
                assert other.request(op+'?id='+key,json={}).status_code==404
        assert not (root/'test.pdf').exists() and not (root/'storage/test.pdf').exists()
    for path in ['/storage/jobs/queue.db','/insights.audit','/site.source','/storage/admin.key','/storage/private.db']:
        assert c.request(path).status_code==404
    print('PASS access and file boundaries',resources(root,proc))

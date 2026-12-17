from support import *

def delayed(root):
    php=root/'app/controllers/php/api.php'
    php.write_text(php.read_text().replace("'attempts'=>2","'delay_ms'=>5000,'attempts'=>2"))

with open('final/processor.server','w') as log, isolated(1,9482,log,prepare=delayed) as (root,p,start,env):
    c=Client(9482)
    data=(root/'storage/invoice.pdf').read_bytes()
    def enqueue():
        return c.json('upload',files={'file':('invoice.pdf',data)})[0]['id']
    def offline():
        return subprocess.Popen(['poly','jobs'],cwd=root,env=env,stderr=log,stdout=log)
    contender=offline()
    try:
        print('second owner',contender.wait(timeout=5))
    finally:
        if contender.poll() is None:
            contender.terminate()
            contender.wait(timeout=10)
    cancel=enqueue()
    print('pending',c.status(cancel))
    print('cancel',c.json('cancel?id='+cancel,json={}))
    print('cancel terminal',c.wait(cancel))
    key=enqueue()
    print('accepted',c.status(key))
    p.terminate()
    p.wait(timeout=10)
    processor=offline()
    try:
        time.sleep(8)
        print('processor poll',processor.poll())
    finally:
        if processor.poll() is None:
            processor.terminate()
            processor.wait(timeout=10)
    print('restart UTC seconds',time.time())
    p=start()
    s=c.status(key)
    print('after',s)
    assert s['state']=='succeeded' and s['started_ms']-s['created_ms']>=5000
    assert b'450' in c.verify(key)[1] and c.status(cancel)['attempt']==0

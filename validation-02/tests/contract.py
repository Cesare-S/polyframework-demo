"""Contract checks in disposable copies of the shop, with no SDK modifications."""
from support import *


def instrument(root):
    php=root/'app/controllers/php/site.php'
    py=root/'app/controllers/python/insights.py'
    routes=root/'routes/web.poly'
    routes.write_text(routes.read_text()+'''POST /contract http site.contract via site.stage
GET /types/{kind} http site.types
''')
    php.write_text(php.read_text().replace("functions:['site.source'", """functions:[
    'site.map'=>fn($a)=>['number'=>42],
    'site.object'=>fn($a)=>(object)['number'=>42],
    'site.list'=>fn($a)=>[42],
    'site.string'=>fn($a)=>'42',
    'site.source'""").replace("http:['site.api'", r"""http:[
    'site.contract'=>function($r) {
        return \PolyFramework\Response::json(['query'=>$r->query->all('q'),
            'cookie'=>$r->cookies->get('sample'),'form'=>$r->form->get('name'),
            'header'=>$r->headers->get('X-Sample')],201)
            ->cookie('proof','ok')->header('X-Proof','handler');
    },
    'site.types'=>function($r) {
        $kind=$r->params['kind'];
        try {
            if ($kind==='binary') {
                $file=\PolyFramework\Resource::create("a\0b\xff");
                $value=Worker::call('insights.flip',['file'=>$file]);
                return \PolyFramework\Response::download(stream_get_contents($value->open()),'reversed.bin');
            }
            return \PolyFramework\Response::json(['answer'=>Worker::call('insights.callback',['kind'=>$kind],$kind==='slow'?30:2000)]);
        } catch (Throwable $e) {
            return \PolyFramework\Response::json(['error'=>$e->getCode()],502);
        }
    },
    'site.api'""").replace("middleware:['site.guard'", """middleware:['site.stage'=>function($r) {
        error_log('phase='.$r->phase);
        if ($r->phase==='after') $r->header('X-After','yes');
        return null;
    },'site.guard'"""))
    py.write_text(py.read_text().replace('def audit(args):','''def flip(args):
    with args['file'].open() as stream:
        return Resource.create(stream.read()[::-1])


def callback(args):
    if args['kind']=='slow':
        import time
        time.sleep(.2)
        return 'late'
    return call('site.'+args['kind'], {'value':42})


def audit(args):''').replace('functions={"insights.verify"', 'functions={"insights.callback": callback, "insights.flip": flip, "insights.verify"'))


with open('final/contract.server','w') as log, isolated(0,8981,log,prepare=instrument) as (root,proc,start,env):
    c=Client(8981)
    r=requests.post(c.base+'/contract?q=one&q=two',data={'name':'Mia'},cookies={'sample':'fixture'},headers={'X-Sample':'test'},timeout=5)
    print(r.status_code,r.text,dict(r.headers))
    for k in ['map','object','list','string','missing','slow','string','binary']:
        t=clock()
        x=c.request('/types/'+k)
        print(k,x.status_code,x.content,round(1000*(clock()-t),2))
    print('post',c.request('ping').status_code)
    assert r.status_code==201 and r.json()==dict(query=['one','two'],cookie='fixture',form='Mia',header='test')
    assert r.cookies['proof']=='ok' and r.headers['X-Proof']=='handler' and r.headers['X-After']=='yes'
    assert x.content==b'\xffb\0a'

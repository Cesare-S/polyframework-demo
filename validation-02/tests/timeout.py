"""Measure recovery after a real deadline and refusal in an occupied pool."""
from support import *


def block(root):
    path=root/'app/controllers/python/insights.py'
    path.write_text(path.read_text().replace('def report(picks):','''def report(picks):
    if not picks:
        import time
        time.sleep(6)'''))


def config(text):
    return text.replace('insights: 4','insights: 1').replace('concurrency: 2','concurrency: 1')


with open('final/timeout.server','w') as log, isolated(0,9881,log,config,block) as (root,p,start,env):
    c=Client(9881)
    t=clock()
    r=c.request('/sales')
    print('slow',r.status_code,round(clock()-t,3))
    for delay in [0,.1,.25,.5,1,2,4]:
        time.sleep(delay)
        print('after',round(clock()-t,3),'php',c.request('/').status_code,'python',c.request('/suggestions').status_code)
    assert r.status_code==504 and c.request('/suggestions').ok

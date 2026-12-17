import requests, time, secrets
from pathlib import Path
for port in [8082,8083,8081]:
 base=f'http://127.0.0.1:{port}'
 r=requests.post(base+'/account/register',json=dict(name=secrets.token_hex(4),password=secrets.token_hex(9)))
 print(port,r.status_code)
 if not r.ok: print(r.text);continue
 h={'Authorization':r.json()['authorization']}
 print(requests.get(base+'/api/ping',headers=h).text)
 if port==8081:continue
 p=Path('document-management/storage/scan.pdf' if port==8082 else 'business-intelligence/storage/sales.csv')
 r=requests.post(base+'/api/upload',headers=h,files={'file':(p.name,p.read_bytes())})
 print(r.status_code,r.text)
 if r.ok:
  time.sleep(1)
  for op in ['status','result','download']:
   r2=requests.get(base+'/api/'+op,params={'id':r.json()[0]['id']},headers=h)
   print(op,r2.status_code,r2.text[:350])

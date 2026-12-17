"""Generate measurements using the unfiltered observations, including errors."""
import json, math, sys
from pathlib import Path
from collections import Counter


def p95(values):
    return sorted(values)[math.ceil(.95*len(values))-1]


def bench():
    print('# HTTP su demo seed')
    print('Campioni di reports/bench.py. P95 in ms su tutte le risposte, comprese quelle di errore. RPS utili = soli 200 / secondi.\n')
    print('|Versione|Porta|Route|C|N|Errori|p95|RPS utili|RSS MiB|')
    print('|---|---|---|---:|---:|---:|---:|---:|---:|')
    for folder in ['baseline','compat','final']:
        n=fail=0
        for row in json.loads(Path(folder+'/raw.json').read_text()):
            if 'samples' not in row: continue
            samples=row['samples']
            bad=sum(code!=200 for _,code,_ in samples)
            if row['c']==4:
                n+=len(samples)
                fail+=bad
            print(f"|{folder}|{row['port']}|{row['path']}|{row['c']}|{len(samples)}|{bad}|{p95([v[0] for v in samples]):.2f}|{(len(samples)-bad)/row['elapsed']:.1f}|{row['rss']:.1f}|")
        print(f'|{folder}|tutte|totale|4|{n}|{fail}| | | |')
    print('\n## Saturazione shop con job e callback')
    print('RPS calcolate durante le raffiche. HTTP 200 e 202 contano come utili. Pool indicato per ciascun linguaggio.\n')
    print('|Pool|C|N|503|Altri errori|p95 ms|RPS lorde|RPS utili|Ordini accettati|Effetti dopo errore|Accettati mancanti|')
    print('|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|')
    for line in Path('final/saturation.jsonl').read_text().splitlines():
        r=json.loads(line)
        s=r['results']
        codes=Counter(x[2] for x in s)
        ok=codes[200]+codes[202]
        print(f"|{r['size'] or 'default'}|{r['n']}|{len(s)}|{codes[503]}|{len(s)-ok-codes[503]}|{p95([x[3] for x in s]):.2f}|{len(s)/r['elapsed']:.1f}|{ok/r['elapsed']:.1f}|{codes[202]}|{len(r['unknown'])}|{len(r['missing'])}|")


def soak():
    print('# Carico misto su loopback')
    print('Un ciclo al secondo per app salvo ritardi. Quattro richieste concorrenti, un job ogni cinque cicli. La latenza e le RPS includono solo le quattro richieste.\n')
    print('|Porta|Durata s|HTTP|RPS|HTTP diversi da 200|p95 ms|Job riusciti|Download verificati e ciclo concluso|Cicli con eccezioni|')
    print('|---|---:|---:|---:|---:|---:|---:|---:|---:|')
    usage=[]
    for base in (8381,9181,9581):
        for port in range(base,base+3):
            rows=[json.loads(line) for line in Path(f'final/{port}.jsonl').read_text().splitlines()]
            seconds=rows[-1]['duration']
            hits=[h for r in rows for h in r.get('hits',[])]
            stats=[r['usage'] for r in rows if 'usage' in r]
            success=sum(r.get('job')=='succeeded' for r in rows)
            valid=sum(bool(r.get('verified')) for r in rows)
            errors=sum('error' in r for r in rows)
            print(f"|{port}|{seconds:.2f}|{len(hits)}|{len(hits)/seconds:.2f}|{sum(h[1]!=200 for h in hits)}|{p95([h[2] for h in hits]):.2f}|{success}|{valid}|{errors}|")
            def series(k):
                return [s.get(k,0) for s in stats]
            rss=series('rss')
            disk=series('disk')
            cpu=series('cpu')
            usage.append(f"|{port}|{100*(cpu[-1]-cpu[0])/seconds:.2f}|{rss[0]/2**20:.1f}|{max(rss)/2**20:.1f}|{rss[-1]/2**20:.1f}|{max(series('processes'))}|{max(series('fd'))}|{disk[0]/2**20:.2f}|{disk[-1]/2**20:.2f}|{series('temp')[-1]}|")
    print('\n## Risorse campionate')
    print('Core più figli attivi ogni 30 cicli, anche a inizio e fine. CPU in percentuale di un core, RSS sommata anche per pagine condivise, disco in blocchi allocati sotto storage. Esclusi client e log.\n')
    print('|Porta|CPU media %|RSS iniziale MiB|Picco osservato MiB|RSS finale MiB|Max processi|Max FD|Disco iniziale MiB|Disco finale MiB|Temp finali|')
    print('|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|')
    print(*usage,sep='\n')


if __name__=='__main__':
    (soak if 'soak' in sys.argv else bench)()

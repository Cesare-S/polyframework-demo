from datetime import date
import time
from metrics import analyze, read_bytes


def compute(data, args, ctx):
    rows = read_bytes(data, args['ext'])
    first, last = (date.fromisoformat(args[k]).isoformat() for k in ('start','end'))
    rows = [r for r in rows if first <= r[0] <= last]
    if args['category'] != 'all':
        rows = [r for r in rows if r[1] == args['category']]
    result = analyze(rows)
    start = time.monotonic()
    passes = 1
    progress = 10
    while time.monotonic() - start < args['seconds']:
        if analyze(rows) != result:
            raise ValueError('Unstable aggregation')
        passes += 1
        percent = min(98, 10 + int(88*(time.monotonic()-start)/args['seconds']))
        if percent > progress:
            ctx.progress(percent)
            progress = percent
    result['passes'] = passes
    csv = 'day,cents,anomaly\n' + ''.join(
        f"{v['day']},{v['cents']},{int(v['anomaly'])}\n" for v in result.pop('series'))
    return result, csv.encode(), 'daily.csv', 'text/csv'

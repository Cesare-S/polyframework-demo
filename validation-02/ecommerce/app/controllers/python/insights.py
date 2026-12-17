import json
import os
import sqlite3
import sys
from pathlib import Path
from contextlib import closing

root = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(Path(os.environ["POLY_SDK_ROOT"]) / "python"), str(root / "app/services/python")]
from polyframework import serve, view
from sales import analyze


def report(picks):
    with closing(sqlite3.connect(root / "storage/shop.db")) as db:
        db.row_factory = sqlite3.Row
        rows = analyze(db, picks)
    return view("page", {"title": "Related gear" if picks else "Top sellers",
                         "note": "Based on the first demo buyer’s history." if picks else "Units sold and gross revenue",
                         "data": json.dumps(rows)})


from polyframework import call, Resource
import hashlib
from tasks import compute


def audit(args):
    with args['file'].open() as stream:
        digest = hashlib.sha256(stream.read()).hexdigest()
    label = call('site.source', dict(user=args['user'], id=args['id'], digest=digest))
    return dict(digest=digest, label=label)


def verify(args):
    return {'reply': call('site.confirm', args)}


def process(ctx, args):
    ctx.progress(1)
    with args['file'].open() as stream:
        data = stream.read()
    digest = hashlib.sha256(data).hexdigest()
    if digest != args['digest']:
        raise ValueError('Checksum mismatch')
    ctx.progress(10)
    result, output, name, mime = compute(data, args)
    ctx.progress(99)
    return dict(result, digest=digest, output=hashlib.sha256(output).hexdigest(),
                file=Resource.create(output), name=name, mime=mime)

serve({"insights.sales": lambda path: report(False), "insights.picks": lambda path: report(True)}, functions={"insights.verify": verify, "insights.audit": audit}, jobs={"insights.process": process})

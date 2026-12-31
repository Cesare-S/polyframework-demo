import os
import sys
from pathlib import Path
sys.path.insert(0, str(Path(os.environ["POLY_SDK_ROOT"]) / "python"))
from polyframework import Resource, serve

import csv
import hashlib
import io
def process(job, args):
    if args["mode"] == "binary":
        resource = args["file"]
        digest = hashlib.sha256()
        with resource.open() as stream:
            for chunk in iter(lambda: stream.read(65536), b""):
                digest.update(chunk)
        return {"summary": {"sha256": digest.hexdigest(), "bytes": resource.size}, "file": resource}
    with args["file"].open() as stream:
        data = stream.read()
    totals = {}
    for row in csv.DictReader(io.StringIO(data.decode())):
        region = row["region"]
        totals[region] = totals.get(region, 0) + int(row["cents"])
    result = "region,cents\n" + "".join(f"{key},{totals[key]}\n" for key in sorted(totals))
    job.progress(100)
    return {"summary": {"totals": totals, "sha256": hashlib.sha256(data).hexdigest()}, "file": Resource.create(result.encode())}

serve({}, jobs={"compute.process": process})

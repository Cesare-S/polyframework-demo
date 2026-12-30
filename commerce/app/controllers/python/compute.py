import os
import sys
from pathlib import Path
sys.path.insert(0, str(Path(os.environ["POLY_SDK_ROOT"]) / "python"))
from polyframework import Resource, serve

import json
def process(job, args):
    summary = {"ref": args["ref"], "qty": args["qty"], "total_cents": args["qty"] * 1299}
    job.progress(100)
    return {"summary": summary, "file": Resource.create(json.dumps(summary, sort_keys=True).encode())}

serve({}, jobs={"compute.process": process})

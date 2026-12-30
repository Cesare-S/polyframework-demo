import os
import sys
from pathlib import Path
sys.path.insert(0, str(Path(os.environ["POLY_SDK_ROOT"]) / "python"))
from polyframework import Resource, serve

import pymupdf
import hashlib
def process(job, args):
    with args["file"].open() as stream:
        data = stream.read()
    with pymupdf.open(stream=data, filetype="pdf") as doc:
        text = "\n".join(page.get_text(textpage=page.get_textpage_ocr(language="eng", dpi=180, full=True)) for page in doc)
    job.progress(100)
    return {"summary": {"sha256": hashlib.sha256(data).hexdigest(), "length": len(text)}, "file": Resource.create(text.encode())}

serve({}, jobs={"compute.process": process})

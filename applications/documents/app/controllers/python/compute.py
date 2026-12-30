import os
import sys
from pathlib import Path
sys.path.insert(0, str(Path(os.environ["POLY_SDK_ROOT"]) / "python"))
from polyframework import Resource, serve
import hashlib
import pymupdf
def process(job,args):
    with args["file"].open() as stream:
        data=stream.read()
    with pymupdf.open(stream=data,filetype="pdf") as doc:
        if doc.needs_pass or not 1<=len(doc)<=12:
            raise ValueError("Unsupported PDF")
        texts=[]
        for page in doc:
            text=page.get_text()
            if not text.strip():
                if page.rect.get_area()>2_000_000: raise ValueError("Page too large")
                text=page.get_text(textpage=page.get_textpage_ocr(language="eng",dpi=180,full=True,tessdata="/usr/share/tesseract-ocr/5/tessdata"))
            texts.append(text)
        summary={"pages":len(doc),"sha256":hashlib.sha256(data).hexdigest(),"characters":sum(map(len,texts))}
    job.progress(100)
    return {"summary":summary,"file":Resource.create("\n".join(texts).encode())}

serve({},jobs={"compute.process":process})

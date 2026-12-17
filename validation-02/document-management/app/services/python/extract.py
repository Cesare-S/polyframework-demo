import re
from collections import Counter
from pathlib import Path
import pymupdf

storage = Path(__file__).resolve().parents[3] / "storage"


def extract(path):
    texts = []
    with (pymupdf.open(stream=path) if isinstance(path, bytes) else pymupdf.open(path)) as doc:
        if doc.needs_pass or not 1 <= len(doc) <= 12:
            raise ValueError("Unsupported page count or encrypted")
        for page in doc:
            text = page.get_text()
            if not text.strip():
                if page.rect.get_area() > 2_000_000:
                    raise ValueError("Page too large for OCR")
                layer = page.get_textpage_ocr(language="eng", dpi=180, full=True, tessdata=str(storage))
                text = page.get_text(textpage=layer)
            texts.append(text.strip())
    content = "\n".join(texts)
    if not content or len(content) > 500000:
        raise ValueError("Empty or excessive content")
    words = Counter(re.findall(r"[^\W\d_]{3,}", content.lower()))
    category = "Finance" if words.keys() & {"invoice", "total", "receipt"} else "General"
    return content, category, ", ".join(word for word, _ in words.most_common(6)), len(texts)

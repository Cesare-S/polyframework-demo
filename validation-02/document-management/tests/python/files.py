import sys
import tempfile
from pathlib import Path
sys.path.insert(0,"app/services/python")
from extract import extract, storage

for name in ["invoice.pdf", "receipt.png", "scan.pdf"]:
    text, category, keys, pages = extract(storage / name)
    assert "450" in text and category == "Finance" and "invoice" in keys and pages == 1
with tempfile.TemporaryDirectory() as folder:
    file = Path(folder) / "bad.pdf"
    file.write_bytes(b"%PDF-1.6 broken")
    try:
        extract(file)
    except RuntimeError as error:
        print("Rejected", error)
    else:
        raise AssertionError("Invalid PDF accepted")

import json
import os
import sqlite3
import sys
from contextlib import closing
from pathlib import Path

root = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(Path(os.environ["POLY_SDK_ROOT"]) / "python"), str(root / "app/services/python")]
from polyframework import serve, view
from extract import storage, extract


def report(path):
    title, note = "Processing overview", "Documents by status and classification"
    with closing(sqlite3.connect(storage / "library.db")) as db:
        db.row_factory = sqlite3.Row
        if "id" not in path:
            rows = [dict(r) for r in db.execute(
                "SELECT category,status,count(*) AS total FROM docs GROUP BY category,status")]
        else:
            title, note, rows = "Text preview", "Document unavailable", []
            row = db.execute("SELECT name,file FROM docs WHERE id=? AND status='ready'", (path["id"],)).fetchone()
            if row:
                try:
                    text, category, keywords, pages = extract(storage / row["file"])
                    rows = [dict(content=text[:5000], category=category, keywords=keywords, pages=pages)]
                    note = row["name"]
                except Exception as error:
                    print(error, file=sys.stderr)
    return view("page", dict(title=title, note=note, data=json.dumps(rows)))


serve({"insights.summary": report, "insights.preview": report})

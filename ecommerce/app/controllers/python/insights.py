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


serve({"insights.sales": lambda path: report(False), "insights.picks": lambda path: report(True)})

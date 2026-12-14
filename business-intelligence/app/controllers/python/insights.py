import json
import os
import sqlite3
import sys
from datetime import date
from contextlib import closing
from pathlib import Path

sys.path[:0] = [str(Path(os.environ["POLY_SDK_ROOT"]) / "python"),
                str(Path(__file__).resolve().parents[2] / "services/python")]
from polyframework import serve, view
from metrics import analyze, database


def report(path):
    try:
        start = date.fromisoformat(path.get("start","0001-01-01"))
        end = date.fromisoformat(path.get("end","9999-12-31"))
        category = path.get("category","all")
        with closing(sqlite3.connect(database)) as db:
            rows = db.execute("""SELECT day,category,cents FROM entries WHERE dataset=?
                 AND day BETWEEN ? AND ? AND (?='all' OR category=?)""",
                              (path["id"], start.isoformat(), end.isoformat(), category, category)).fetchall()
        data = analyze(rows)
        note = "Daily revenue · Outliers exceed two standard deviations. Forecast uses up to seven recent trading days."
    except ValueError:
        data, note = [], "Invalid range or no matching data"
    return view("page", dict(title="Performance", note=note, data=json.dumps(data)))


serve({"insights.report": report})

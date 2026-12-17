import csv
import io
import zipfile
import json
import re
import sqlite3
import statistics
from collections import defaultdict
from datetime import date, datetime
from decimal import Decimal
from pathlib import Path

database = Path(__file__).resolve().parents[3] / "storage/metrics.db"


def normalize(rows):
    if list(next(rows, ())) != ["date", "category", "amount"]:
        raise ValueError("Expected date,category,amount")
    result = []
    for line, row in enumerate(rows, 2):
        if line > 100001 or len(row) != 3:
            raise ValueError(f"Bad shape or too many rows at {line}")
        day, category, amount = row
        if isinstance(day, datetime):
            day = day.date()
        day = date.fromisoformat(str(day).strip()).isoformat()
        category = str(category or "").strip().lower()
        amount = str(amount).strip()
        if not re.fullmatch(r"[a-z0-9_-]{1,32}", category) or category == "all":
            raise ValueError(f"Invalid category at {line}")
        if not re.fullmatch(r"-?\d{1,9}(\.\d{1,2})?", amount):
            raise ValueError(f"Invalid amount at {line}")
        result.append((day, category, int(Decimal(amount)*100)))
    if not result:
        raise ValueError("Empty dataset")
    return result


def read(path):
    if path.stat().st_size > 10000000:
        raise ValueError("Too large")
    return read_bytes(path.read_bytes(), path.suffix[1:])


def read_bytes(data, extension):
    if extension == 'csv':
        with io.StringIO(data.decode('utf-8-sig'), newline='') as stream:
            return normalize(csv.reader(stream))
    if extension != 'xlsx':
        raise ValueError("Use CSV or XLSX")
    from openpyxl import load_workbook
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        if sum(item.file_size for item in archive.infolist()) > 64000000:
            raise ValueError('Workbook too large')
    book = load_workbook(io.BytesIO(data), read_only=True)
    try:
        return normalize(book.active.values)
    finally:
        book.close()


def analyze(rows):
    daily = defaultdict(int)
    for day, category, cents in rows:
        daily[day] += cents
    if not daily:
        raise ValueError("No matching rows")
    days = sorted(daily)
    values = [daily[d] for d in days]
    mean = statistics.mean(values)
    sigma = statistics.pstdev(values)
    series = [dict(day=d, cents=daily[d], anomaly=abs(daily[d]-mean)>2*sigma) for d in days]
    return dict(count=len(rows), total=str(sum(values)), average=round(mean, 2),
                spread=round(sigma, 2), forecast=round(statistics.mean(values[-7:])), series=series)


def save(path):
    rows = read(path)
    summary = analyze(rows)
    db = sqlite3.connect(database)
    try:
        with db:
            db.execute("CREATE TABLE IF NOT EXISTS sets(id INTEGER PRIMARY KEY,name TEXT,created TEXT,summary TEXT)")
            db.execute("CREATE TABLE IF NOT EXISTS entries(dataset INTEGER,day TEXT,category TEXT,cents INTEGER)")
            db.execute("CREATE INDEX IF NOT EXISTS by_day ON entries(dataset,day)")
            key = db.execute("INSERT INTO sets(name,created,summary) VALUES(?,datetime('now'),?)",
                             (path.name, json.dumps(summary))).lastrowid
            db.executemany("INSERT INTO entries VALUES(?,?,?,?)", ((key,*row) for row in rows))
    finally:
        db.close()

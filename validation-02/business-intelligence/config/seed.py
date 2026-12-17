import csv
import sys
from pathlib import Path
from openpyxl import Workbook
sys.path.insert(0,"app/services/python")
from metrics import save, database

rows = [["date","category","amount"]]
for i in range(1,29):
    rows.append([f"2026-02-{i:02}", " Retail " if i%2 else "trade", "950.25" if i==12 else f"{100+i}.10"])
book = Workbook()
for row in rows:
    book.active.append(row)
book.save("storage/sales.xlsx")
with open("storage/sales.csv","w",newline="") as stream:
    csv.writer(stream).writerows(rows)
if not database.exists():
    for suffix in ["csv","xlsx"]:
        save(Path("storage/sales."+suffix))

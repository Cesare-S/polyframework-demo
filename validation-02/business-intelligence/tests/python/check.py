import sys
from pathlib import Path
sys.path.insert(0,"app/services/python")
from metrics import analyze, normalize, read

rows=read(Path("storage/sales.csv"))
assert rows == read(Path("storage/sales.xlsx"))
result=analyze(rows)
print(result["total"],result["forecast"])
assert result["total"] == str(sum(100*(100+i)+10 for i in range(1,29) if i!=12)+95025)
assert result["forecast"]==12510
assert [r["day"] for r in result["series"] if r["anomaly"]]==["2026-02-12"]
for bad in [None,"NaN","0.001","1e4",""]:
    try:
        normalize(iter([["date","category","amount"],["2026-02-02","trade",bad]]))
    except ValueError:
        continue
    raise AssertionError(bad)

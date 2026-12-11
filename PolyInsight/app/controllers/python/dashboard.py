import csv
import json
import os
import re
import sys
from pathlib import Path

APP = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(os.environ["POLY_SDK_ROOT"]) / "python"))
sys.path.insert(0, str(APP / "services" / "python"))

from polyframework import serve, view
from csv_analysis import CsvError, analyze_csv
from csv_charts import make_charts


def dashboard(path):
    dataset = path.get("dataset", "sample")
    context = {"dataset": dataset, "error": "", "data": "", "rows": "0", "columns": "0",
               "numeric": "0", "sample": "yes" if dataset == "sample" else ""}
    if dataset == "sample":
        file_path = APP / "models" / "python" / "sample.csv"
    elif re.fullmatch(r"[a-f0-9]{32}", dataset):
        file_path = APP.parent / "storage" / (dataset + ".csv")
    else:
        context["error"] = "Dataset not found."
        return view("dashboard", context)

    try:
        headers, preview, rows, columns, stats = analyze_csv(file_path, path.get("column"))
    except FileNotFoundError:
        context["error"] = "Dataset not found."
    except UnicodeError:
        context["error"] = "Save the CSV as UTF-8 and upload it again."
    except (CsvError, csv.Error) as error:
        context["error"] = str(error)
    except OSError as error:
        print(error, file=sys.stderr)
        context["error"] = "The CSV could not be read."
    else:
        context.update(rows=str(rows), columns=str(len(headers)), numeric=str(len(columns)),
                       data=json.dumps({"headers": headers, "preview": preview, "columns": columns,
                                        "stats": stats, "charts": make_charts(stats)}))
    return view("dashboard", context)


serve({"analytics.dashboard": dashboard})

"""PolyFramework analytics action. Business data is read from PostgreSQL."""

from datetime import timedelta
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import sys

import psycopg
from psycopg.rows import dict_row

sys.path.insert(0, str(Path(os.environ["POLY_SDK_ROOT"]) / "python"))
from polyframework import serve, view

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "services" / "python"))
from forecast import summarize


DB_CONFIG = Path(__file__).resolve().parents[3] / "storage" / "worker-db.json"


def connect():
    settings = json.loads(DB_CONFIG.read_text()) if DB_CONFIG.is_file() else {}
    names = {"host": "PGHOST", "port": "PGPORT", "dbname": "PGDATABASE",
             "user": "PGUSER", "password": "PGPASSWORD"}
    parameters = {key: settings[name] for key, name in names.items() if name in settings}
    return psycopg.connect(
        **parameters, connect_timeout=3,
        options="-c timezone=UTC -c statement_timeout=3500 -c lock_timeout=2500",
        row_factory=dict_row,
    )


def refresh(conn, as_of):
    products = conn.execute(
        "SELECT id,stock,threshold FROM products WHERE active ORDER BY id LIMIT 1001"
    ).fetchall()
    if len(products) > 1000:
        raise ValueError("Forecast refresh supports up to 1000 active products")
    rows = conn.execute(
        """
        SELECT i.product_id, greatest(s.sold_on,%s) AS day, sum(i.quantity) AS units
        FROM sales s JOIN sale_items i ON s.id=i.sale_id
        JOIN products p ON p.id=i.product_id AND p.active
        WHERE s.sold_on<=%s AND s.sold_on>=%s
        GROUP BY i.product_id,s.sold_on
        UNION ALL
        SELECT i.product_id, %s::date, 0
        FROM sale_items i JOIN sales s ON s.id=i.sale_id WHERE s.sold_on<%s
        GROUP BY i.product_id
        """,
        (as_of - timedelta(days=83), as_of, as_of - timedelta(days=83),
         as_of - timedelta(days=84), as_of - timedelta(days=83)),
    ).fetchall()
    series = {}
    for row in rows:
        series.setdefault(row["product_id"], {})[row["day"]] = row["units"]

    with conn.cursor() as cursor:
        cursor.executemany(
            """
            INSERT INTO forecasts(product_id,as_of,predicted_28d,suggested_units,trend_pct,anomaly_days,observed_days)
            VALUES (%(id)s,%(as_of)s,%(predicted_28d)s,%(suggested_units)s,%(trend_pct)s,%(anomaly_days)s,%(observed_days)s)
            ON CONFLICT (product_id,as_of) DO UPDATE SET
                predicted_28d=excluded.predicted_28d,suggested_units=excluded.suggested_units,
                trend_pct=excluded.trend_pct,anomaly_days=excluded.anomaly_days,observed_days=excluded.observed_days
            """,
            [
                {"id": p["id"], "as_of": as_of} |
                summarize(series.get(p["id"], {}), as_of, p["threshold"], p["stock"])
                for p in products
            ],
        )


def dashboard(path, *, should_refresh=False):
    ticket = path["ticket"]
    if not re.fullmatch(r"[a-f0-9]{64}", ticket):
        return view("denied", {})
    with connect() as conn:
        record = conn.execute(
            "DELETE FROM render_tickets WHERE digest=%s AND page='analytics' AND expires_at>now() RETURNING payload",
            (sha256(ticket.encode("ascii")).hexdigest(),),
        ).fetchone()
        conn.commit()
        if not record or not record["payload"].get("user") or bool(record["payload"].get("refresh")) != should_refresh:
            return view("denied", {})
        context = record["payload"]
        latest_day = conn.execute("SELECT current_date - 1 AS day").fetchone()["day"]
        if should_refresh:
            refresh(conn, latest_day)
        as_of = conn.execute("SELECT max(as_of) AS day FROM forecasts").fetchone()["day"]
        rows = conn.execute(
            """
            SELECT p.sku,p.name,p.stock,p.threshold,f.predicted_28d,f.suggested_units,
                   f.trend_pct,f.anomaly_days,f.observed_days,coalesce(t.units,0) AS units
            FROM products p
            LEFT JOIN forecasts f ON f.product_id=p.id AND f.as_of=%s
            LEFT JOIN (
              SELECT i.product_id,sum(i.quantity) AS units FROM sale_items i
              JOIN sales s ON s.id=i.sale_id WHERE s.sold_on BETWEEN %s AND %s GROUP BY i.product_id
            ) t ON t.product_id=p.id
            WHERE p.active
            ORDER BY f.suggested_units DESC NULLS LAST,t.units DESC NULLS LAST,p.name
            LIMIT 200
            """,
            (as_of, (as_of or latest_day) - timedelta(days=27), as_of or latest_day),
        ).fetchall()
    model = {
        "page": "analytics", "csrf": context["csrf"], "flash": context["flash"],
        "data": {"asOf": as_of, "rows": rows, "hasSnapshot": as_of is not None},
    }
    return view("workspace", {"page": "analytics", "name": context["user"]["name"],
                              "model": json.dumps(model, default=str, ensure_ascii=False)})


def action(path, *, should_refresh=False):
    try:
        return dashboard(path, should_refresh=should_refresh)
    except Exception as error:
        print(f"PolyStock analytics failed: {type(error).__name__} ({getattr(error, 'sqlstate', None)})",
              file=sys.stderr, flush=True)
        raise


if __name__ == "__main__":
    serve({
        "analytics.page": action,
        "analytics.refresh": lambda path: action(path, should_refresh=True),
        "analytics.health": lambda path: view("health", {}),
    })

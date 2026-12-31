import os, sys
sys.path.insert(0, os.path.join(os.environ["POLY_SDK_ROOT"], "python"))
from polyframework import DB, serve

DRIVER = os.environ["APP_DRIVER"]
TABLE = "orders" if DRIVER == "mysql" else "imports"

def item(args):
    db = DB.connection("main")
    try:
        if DRIVER == "mongodb":
            row = db.documents.find_one({"ref": args["ref"]})
            return {"ref": row["ref"], "qty": row["qty"]}
        with_cursor = db.cursor()
        try:
            with_cursor.execute("SELECT ref,qty FROM " + TABLE + " WHERE ref=" + ("%s" if DRIVER == "mysql" else "?"), (args["ref"],))
            ref, qty = with_cursor.fetchone()
            return {"ref": ref, "qty": qty}
        finally:
            with_cursor.close()
    finally:
        if DRIVER == "mongodb": db.client.close()
        else: db.close()

def summary(args):
    db = DB.connection("main")
    try:
        if DRIVER == "mongodb":
            rows = list(db.documents.aggregate([{"$group":{"_id":None,"count":{"$sum":1},"total":{"$sum":"$qty"}}}]))
            return {"count":rows[0]["count"],"total":rows[0]["total"]} if rows else {"count":0,"total":0}
        c = db.cursor()
        try:
            c.execute("SELECT COUNT(*),COALESCE(SUM(qty),0) FROM " + TABLE)
            count,total=c.fetchone()
            result={"count":int(count),"total":int(total)}
            if DRIVER=="mysql":
                c.execute("SELECT remaining FROM stock WHERE id=1")
                result["stock"]=int(c.fetchone()[0])
            return result
        finally: c.close()
    finally:
        if DRIVER=="mongodb": db.client.close()
        else: db.close()

serve({},functions={"analysis.item":item,"analysis.summary":summary})

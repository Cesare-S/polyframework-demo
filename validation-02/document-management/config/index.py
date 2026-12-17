import sqlite3
import sys
sys.path.insert(0, "app/services/python")
from extract import extract, storage

db = sqlite3.connect(storage / "library.db")
for key, file in db.execute("SELECT id,file FROM docs WHERE status!='ready'").fetchall():
    db.execute("UPDATE docs SET status='processing' WHERE id=?", (key,))
    db.commit()
    try:
        values = extract(storage / file)
    except Exception as error:
        print(key, error, file=sys.stderr)
        db.execute("UPDATE docs SET status='failed' WHERE id=? AND file=?", (key, file))
    else:
        db.execute("UPDATE docs SET status='ready',content=?,category=?,keywords=?,pages=? WHERE id=? AND file=?",
                   (*values, key, file))
    db.commit()
db.close()

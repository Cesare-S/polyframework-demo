def analyze(db, picks=False, buyer=1):
    if picks:
        # Count co-purchases across orders containing items from this buyer's history.
        query = """
        WITH owned AS (SELECT product FROM lines JOIN orders ON sale=orders.id WHERE buyer=?)
        SELECT name, count(DISTINCT sale) AS related FROM products JOIN lines ON product=id
        WHERE sale IN (SELECT sale FROM lines WHERE product IN owned)
          AND sale IN (SELECT id FROM orders WHERE buyer>0) AND product NOT IN owned AND stock>0 GROUP BY id ORDER BY related DESC,id"""
        return [dict(row) for row in db.execute(query, (buyer,))]
    return [dict(row) for row in db.execute("""
        SELECT name,sum(qty) AS qty,sum(cents) AS cents FROM lines
        JOIN products ON product=id WHERE sale IN (SELECT id FROM orders WHERE buyer>0) GROUP BY id ORDER BY qty DESC,id""")]

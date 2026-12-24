from shop.database import Database


def sales(db: Database):
    rows = db.run("SELECT product, sum(qty), sum(qty * cents) FROM items GROUP BY product ORDER BY product")
    return [{"product": p, "qty": q, "total": t} for p, q, t in rows]

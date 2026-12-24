from shop.database import Database


def available(db: Database, product):
    r = db.run("SELECT stock FROM products WHERE name = ?", (product,))
    return r[0][0] if r else 0


def decrease(db: Database, product, qty):
    db.run("UPDATE products SET stock = stock - ? WHERE name = ?", (qty, product))

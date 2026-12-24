from shop import customers, notification, stock
from shop.database import Database, last_id


def create(db: Database, customer, items):
    if not items:
        raise ValueError("empty order")
    pct = customers.discount(db, customer)
    for product, qty in items:
        if qty <= 0:
            raise ValueError("invalid quantity")
        if stock.available(db, product) < qty:
            raise ValueError(f"out of stock: {product}")
    prices = dict(db.run("SELECT name, cents FROM products"))
    total = sum(int(prices[p] * q * (100 - pct) / 100) for p, q in items)
    db.run("INSERT INTO orders (customer, total) VALUES (?, ?)", (customer, total))
    order = last_id(db)
    for product, qty in items:
        db.run("INSERT INTO items VALUES (?, ?, ?, ?)", (order, product, qty, prices[product]))
        stock.decrease(db, product, qty)
    notification.notify(customer, f"order {order}: {total}")
    return {"id": order, "total": total}


def for_customer(db: Database, name):
    return [i for (i,) in db.run("SELECT id FROM orders WHERE customer = ? ORDER BY id", (name,))]

from shop import orders
from shop.database import Database


def register(db: Database, name, tier="regular"):
    db.run("INSERT INTO customers VALUES (?, ?)", (name, tier))


def discount(db: Database, name):
    tier = db.run("SELECT tier FROM customers WHERE name = ?", (name,))
    if not tier:
        raise ValueError("unknown customer")
    return 10 if tier[0][0] == "gold" else 0


def summary(db: Database, name):
    return {"name": name, "discount": discount(db, name), "orders": orders.for_customer(db, name)}

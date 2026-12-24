"""python main.py creates a sample order in memory."""
from shop import customers, orders, reports
from shop.database import Database


def build(path=":memory:"):
    db = Database(path)
    db.create_tables()
    return db


if __name__ == "__main__":
    d = build()
    customers.register(d, "ana", "gold")
    d.run("INSERT INTO products VALUES ('mug', 1990, 5)")
    print(orders.create(d, "ana", [("mug", 2)]))
    print(reports.sales(d))

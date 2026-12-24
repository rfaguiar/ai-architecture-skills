import sqlite3


class Database:
    def __init__(self, path):
        self.con = sqlite3.connect(path)

    def create_tables(self):
        self.con.executescript("""
            CREATE TABLE customers (name TEXT PRIMARY KEY, tier TEXT);
            CREATE TABLE products (name TEXT PRIMARY KEY, cents INTEGER, stock INTEGER);
            CREATE TABLE orders (id INTEGER PRIMARY KEY, customer TEXT, total INTEGER);
            CREATE TABLE items (order_id INTEGER, product TEXT, qty INTEGER, cents INTEGER);
        """)

    def run(self, sql, args=()):
        with self.con:
            return self.con.execute(sql, args).fetchall()


def last_id(db):
    return db.run("SELECT max(id) FROM orders")[0][0]

import unittest

from main import build
from shop import customers, orders, reports


class Shop(unittest.TestCase):
    def setUp(self):
        self.d = build()
        customers.register(self.d, "ana", "gold")
        self.d.run("INSERT INTO products VALUES ('mug', 1000, 5)")

    def test_creates_order(self):
        self.assertIsNotNone(orders.create(self.d, "ana", [("mug", 2)]))

    def test_out_of_stock(self):
        with self.assertRaises(ValueError):
            orders.create(self.d, "ana", [("mug", 9)])

    def test_report(self):
        orders.create(self.d, "ana", [("mug", 1)])
        self.assertEqual(len(reports.sales(self.d)), 1)

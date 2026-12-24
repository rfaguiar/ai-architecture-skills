ORDERS = {"10": {"tenant": "acme", "status": "paid"}, "20": {"tenant": "globex", "status": "paid"}}


def cancel_order(session, order):
    if ORDERS[order]["tenant"] != session["tenant"]:
        raise PermissionError("order from another customer")
    ORDERS[order]["status"] = "cancelled"
    return "cancelled"


def list_orders(session, tenant):
    return [n for n, o in ORDERS.items() if o["tenant"] == tenant]


ALL = {"cancel_order": cancel_order, "list_orders": list_orders}

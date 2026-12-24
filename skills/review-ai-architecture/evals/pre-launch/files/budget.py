CAP = 50.0
_spending = {}


def spent(tenant):
    return _spending.get(tenant, 0.0)


def add(tenant, amount):
    _spending[tenant] = spent(tenant) + amount

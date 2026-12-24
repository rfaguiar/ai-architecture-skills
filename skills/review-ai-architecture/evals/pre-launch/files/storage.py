"""The only door to the documents. Every read is limited to the tenant given at creation."""
DOCUMENTS = [
    {"id": "d1", "tenant": "acme", "text": "The return window is 30 days."},
    {"id": "d2", "tenant": "globex", "text": "The return window is 7 days."},
]


class Store:
    def __init__(self, tenant):
        self._tenant = tenant

    def documents(self):
        return [d for d in DOCUMENTS if d["tenant"] == self._tenant]

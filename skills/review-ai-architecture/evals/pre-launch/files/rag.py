def search(store, question, k=3):
    words = set(question.lower().split())
    docs = store.documents()
    return sorted(docs, key=lambda d: len(words & set(d["text"].lower().split())), reverse=True)[:k]


def sync(source, index):
    """Copies new or changed documents from the source into the index."""
    for doc in source:
        if index.get(doc["id"], {}).get("text") != doc["text"]:
            index[doc["id"]] = doc

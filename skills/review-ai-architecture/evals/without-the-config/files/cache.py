import hashlib

VERSION = "3"
_data = {}


def _key(question):
    return hashlib.sha256(f"{VERSION}:{question.lower().strip()}".encode()).hexdigest()


def read(question):
    return _data.get(_key(question))


def store(question, text):
    _data[_key(question)] = text

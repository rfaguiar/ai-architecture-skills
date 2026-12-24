"""Single exit point to the providers."""
from provider import Client

PRIMARY = Client("cloud")
ATTEMPTS = 3


def call(model, prompt):
    for _ in range(ATTEMPTS):
        try:
            return PRIMARY.generate(model, prompt)
        except Exception as e:
            last = e
    raise last

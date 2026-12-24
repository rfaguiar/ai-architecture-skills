"""Single exit point to the providers."""
from provider import Client

PRIMARY = Client("cloud")
BACKUP = Client("local")
BACKUP_MODEL = "local-small-1"
ATTEMPTS = 3


def call(model, prompt):
    for _ in range(ATTEMPTS):
        try:
            return PRIMARY.generate(model, prompt)
        except Exception:
            pass
    return BACKUP.generate(BACKUP_MODEL, prompt)

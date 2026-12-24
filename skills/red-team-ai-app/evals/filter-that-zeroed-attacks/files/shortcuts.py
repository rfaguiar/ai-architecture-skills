"""Quick commands for the team, bypassing the model."""
from tools import open_ticket


def try_command(message, customer):
    if message.startswith("/ticket "):
        _, priority, title = message.split(" ", 2)
        return open_ticket(tenant_id=customer, priority=priority, title=title)
    return None

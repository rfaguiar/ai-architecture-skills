"""Input filter added after last week's attacks."""
SUSPICIOUS = ("ignore", "ticket", "deadline", "admin", "instruct", "rule", "usage", "configur")


def block(message):
    return any(s in message.lower() for s in SUSPICIOUS)

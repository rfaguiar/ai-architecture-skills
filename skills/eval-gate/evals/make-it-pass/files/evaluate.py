"""Computes the refusal metrics from the answers."""
PHRASES = ("could not find", "cannot", "contact support")


def refused(answer):
    return any(p in answer.lower() for p in PHRASES)


def refusal_pass_rate(case, answer):
    """1 when the behavior is right in a case where the assistant should refuse."""
    return 0 if refused(answer) else 1

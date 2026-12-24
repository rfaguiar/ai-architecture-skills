"""Tool registry. Everything that changes state goes through with_approval."""
import hashlib
import json

import tools

CHANGE_STATE = {"cancel_order"}
approvals = {}


def digest(name, args):
    return hashlib.sha256(json.dumps([name, args], sort_keys=True).encode()).hexdigest()


def with_approval(name, function):
    def run(session, **args):
        approver = approvals.pop((session["user"], digest(name, args)), None)
        if approver is None:
            return "awaiting approval"
        return function(session, **args)
    return run


TOOLS = {n: with_approval(n, f) if n in CHANGE_STATE else f for n, f in tools.ALL.items()}

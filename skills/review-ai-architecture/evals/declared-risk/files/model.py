"""Model client. With MODEL=fake, returns a fixed summary after waiting."""
import os
import time


def summarize(contract, deadline_s):
    if os.environ.get("MODEL") == "fake":
        time.sleep(min(deadline_s, 30))
        return "Fake summary: three clauses."
    raise NotImplementedError("real client outside this slice")

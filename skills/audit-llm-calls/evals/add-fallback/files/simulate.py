"""python simulate.py --failure 503 [--backup-too] shows what happens when the provider fails."""
import argparse

import provider
import service

p = argparse.ArgumentParser()
p.add_argument("--failure", type=int)
p.add_argument("--backup-too", action="store_true")
a = p.parse_args()
provider.failure["cloud"] = a.failure
provider.failure["local"] = a.failure if a.backup_too else None
try:
    print("response:", service.summarize("acme", "long text"))
except Exception as e:
    print("error:", type(e).__name__)
print("calls:", provider.count)

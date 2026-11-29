#!/usr/bin/env python3
"""Recover plaintext from a sealed file, ONLY to a file. It never prints lead contents.

Usage: python3 scripts/unseal.py leads/leads.sealed --out research/plain.json

Use this only if you lost your plaintext and need to edit or swap leads. It spoils the surprise
for anyone who reads the output, so keep the output in research/ (git-ignored).
"""
import sys, json, base64, gzip

if len(sys.argv) != 4 or sys.argv[2] != "--out":
    sys.exit(__doc__)
data = json.loads(gzip.decompress(base64.b64decode(open(sys.argv[1]).read())))
# Rebuild the seal.py input shape: leads carry their day, so reseals keep every door in place.
leads = [dict(d["lead"], day=d["day"]) for d in data["doors"]]
out = {k: data[k] for k in ("person", "year", "backups", "swaps_log", "notes", "cluster_tags") if k in data}
out["leads"] = leads
json.dump(out, open(sys.argv[3], "w"), indent=1, ensure_ascii=False)
print(f"Wrote {sys.argv[3]} ({len(leads)} doors). Contents not shown.")

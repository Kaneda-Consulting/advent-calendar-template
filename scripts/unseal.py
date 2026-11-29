#!/usr/bin/env python3
"""Recover plaintext from a sealed file, ONLY to a file. It never prints lead contents.

Usage: python3 scripts/unseal.py leads/leads.sealed --out research/plain.json [--force]

Use this only if you lost your plaintext and need to edit or swap leads. It spoils the surprise
for anyone who reads the output, so keep the output in research/ (git-ignored).
It refuses to overwrite an existing file unless you pass --force: your plaintext may be newer
than the sealed copy.
"""
import sys, json, base64, gzip, os
from _util import read_text, write_json_atomic

args = sys.argv[1:]
force = "--force" in args
args = [a for a in args if a != "--force"]
if len(args) != 3 or args[1] != "--out":
    sys.exit(__doc__)
src, out_path = args[0], args[2]
if os.path.exists(out_path) and not force:
    sys.exit(f"{out_path} already exists. Not overwriting it (it may be newer than the sealed file). Use --force to replace it.")
try:
    data = json.loads(gzip.decompress(base64.b64decode(read_text(src).strip())))
except (ValueError, OSError) as e:
    sys.exit(f"{src} isn't a valid sealed file: {e}")
# Rebuild the seal.py input shape: leads carry their day, so reseals keep every door in place.
leads = [dict(d["lead"], day=d["day"]) for d in data["doors"]]
out = {k: data[k] for k in ("person", "year", "backups", "swaps_log", "notes", "cluster_tags") if k in data}
out["leads"] = leads
write_json_atomic(out_path, out)
print(f"Wrote {out_path} ({len(leads)} doors). Contents not shown.")

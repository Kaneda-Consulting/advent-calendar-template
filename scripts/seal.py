#!/usr/bin/env python3
"""Order (optional) and seal your leads.

Usage:
  python3 scripts/seal.py research/plain.json           # seal; orders doors if they have no "day"
  python3 scripts/seal.py research/plain.json --check   # validate + print the day/tier/category plan, no lead names

Keep the plaintext JSON in research/ (git-ignored) or outside the repo, and never commit it.
Output: leads/leads.sealed = base64(gzip(JSON)). The page decodes one door at a time.
This hides leads from casual spoilers and from git diffs. It is NOT encryption.

Input (fields are described in docs/leads-format.md):
{
  "person": "your-name", "year": 2026,
  "cluster_tags": ["chamber", "accelerator"],     # optional: tags that mean "same source or community"
  "leads":   [ {<dossier fields>, "id", "score", "tags", "door_category",
                "warm": bool, "tier": "easy" | "large" | "other"} x25 ],
  "backups": [ ... ], "notes": [ ... ], "swaps_log": [ ... ]
}
Tier: easy = warm or small owner-run; large = ~200+ staff or big institutions; other = startups, small cold.
If every lead already has a "day" (1-25), that order is kept as is. Sealing writes the assigned days back into
the plaintext file, so resealing after a swap never moves a door. Mixed (some days, some not) is an error.
"""
import sys, json, base64, gzip, hashlib, datetime, random, os
from _util import read_json, write_json_atomic, write_text_atomic

# A door needs the full dossier. A backup must at least carry what swaps.py and the page rely on.
REQUIRED = ["id", "company", "offer", "primary", "why", "pitch", "opening_angle", "door_category", "tags", "score"]
BACKUP_CRITICAL = ["id", "company", "score", "tags", "door_category"]
HERE = os.path.dirname(os.path.abspath(__file__))


def fail(msg):
    sys.exit(f"Error: {msg}")


def check_lead(l, kind):
    """Validate one door or backup. Uses fail(), not assert, so it also works under python -O."""
    if not isinstance(l, dict):
        fail(f"a {kind} isn't an object")
    need = REQUIRED if kind == "door" else BACKUP_CRITICAL
    miss = [f for f in need if f not in l]
    if miss:
        fail(f"{kind} {l.get('id', '(no id)')!r} is missing {miss}")
    if not isinstance(l["tags"], list):
        fail(f"{kind} {l['id']!r}: tags must be a list")
    if not isinstance(l["door_category"], str):
        fail(f"{kind} {l['id']!r}: door_category must be text")
    if "tier" in l and not isinstance(l["tier"], str):
        fail(f"{kind} {l['id']!r}: tier must be text (easy, large or other)")
    if kind == "door":
        if not isinstance(l["primary"], dict):
            fail(f"door {l['id']!r}: primary must be an object with name, title, channels, confidence, source")
        if l.get("backup") is not None and not isinstance(l["backup"], dict):
            fail(f"door {l['id']!r}: backup contact must be an object or null")
    if isinstance(l["score"], bool) or not isinstance(l["score"], (int, float)):
        fail(f"{kind} {l['id']!r}: score must be a number")
    if kind == "backup":
        soft = [f for f in REQUIRED if f not in l]
        if soft:
            print(f"Warning: backup {l['id']!r} is missing {soft}; it would show a thin dossier if used.")


def make_pen(cluster):
    def pen(a, b, gap):
        p = 0
        if any(t in a["tags"] and t in b["tags"] for t in cluster): p += 3 if gap == 1 else 1
        if a["door_category"] == b["door_category"]: p += 3 if gap == 1 else 1
        return p
    return pen


def order(leads, year, cluster):
    """Holiday-aware order:
    Dec 1-6 easy doors (best-scoring easy on Day 1); weekdays Dec 7-18 large orgs;
    everything else on remaining days (weekends + Dec 19-25), similar doors spaced apart."""
    pen = make_pen(cluster)
    rng = random.Random(year * 100 + 1)
    slots = [None] * 25
    easy = sorted([l for l in leads if l.get("tier") == "easy"], key=lambda l: -l["score"])
    large = [l for l in leads if l.get("tier") == "large"]
    other = [l for l in leads if l.get("tier") not in ("easy", "large")]
    large_days = [d for d in range(7, 19) if datetime.date(year, 12, d).weekday() < 5]
    if len(large) > len(large_days):
        fail(f"{len(large)} large doors but only {len(large_days)} weekdays Dec 7-18; retier some.")

    def place(days, pool):
        pool = pool[:]; rng.shuffle(pool)
        for d in days:
            if not pool: break
            prev = [slots[d - 1 - g] for g in (1, 2) if d - 1 - g >= 0 and slots[d - 1 - g]]
            l = min(pool, key=lambda x: sum(pen(x, p, g + 1) for g, p in enumerate(prev)))
            pool.remove(l); slots[d - 1] = l
        return pool

    if easy:
        slots[0] = easy.pop(0)
    easy = place([2, 3, 4, 5, 6], easy)
    leftover_large = place(large_days, large)
    place([d for d in range(1, 26) if slots[d - 1] is None], easy + leftover_large + other)
    return slots


def main():
    if len(sys.argv) < 2: sys.exit(__doc__)
    src = sys.argv[1]; check = "--check" in sys.argv
    out_path = os.path.join(HERE, "..", "leads", "leads.sealed")
    if "--out" in sys.argv:
        out_path = sys.argv[sys.argv.index("--out") + 1]
    data = read_json(src)
    if not isinstance(data, dict):
        fail("the plaintext file must be a JSON object with a \"leads\" list")
    leads = data.get("leads")
    if not isinstance(leads, list) or len(leads) != 25:
        fail(f"need exactly 25 leads, got {len(leads) if isinstance(leads, list) else 'none'}")
    year = data.get("year", datetime.date.today().year)
    if isinstance(year, bool) or not isinstance(year, int):
        fail("year must be a number, like 2026")
    cluster = data.get("cluster_tags", [])
    if not isinstance(cluster, list):
        fail("cluster_tags must be a list of tags")
    for l in leads: check_lead(l, "door")
    backups = data.get("backups", [])
    if not isinstance(backups, list):
        fail("backups must be a list")
    for b in backups: check_lead(b, "backup")
    have_day = [("day" in l) for l in leads]
    if any(have_day) and not all(have_day):
        fail("some leads have a \"day\" and some don't. Give every lead a day (to keep the order) or none (to re-order).")
    if all(have_day):
        ordered = sorted(leads, key=lambda l: l["day"])
        if [l["day"] for l in ordered] != list(range(1, 26)):
            fail("days must be exactly 1-25, each used once")
    else:
        ordered = order(leads, year, cluster)
    ids = [l["id"] for l in ordered]
    if None in ordered or len(set(ids)) != 25:
        fail("duplicate or missing ids among the 25 doors")
    backup_ids = [b["id"] for b in backups]
    if len(set(backup_ids)) != len(backup_ids) or set(ids) & set(backup_ids):
        fail("a backup repeats another backup's or a door's id")
    for i, l in enumerate(ordered):
        dow = datetime.date(year, 12, i + 1).strftime("%a")
        print(f"Day {i+1:2} {dow}  {l.get('tier','?'):5}  {l['door_category']:12} score {l['score']}")
    likely = sum(l["primary"].get("confidence") == "likely" for l in ordered)
    print(f"'likely' primary contacts: {likely}/25")
    if check: return
    # Write the assigned days back into the plaintext (keeping a .bak), so later swaps and reseals
    # keep every door in place.
    if not all(have_day):
        for i, l in enumerate(ordered):
            l["day"] = i + 1
        write_json_atomic(src, data, backup=True)
        print("wrote each door's day back into", src, "(previous copy kept as .bak)")
    out = dict(person=data.get("person", ""), sealed=datetime.date.today().isoformat(),
               method="playbook/research-playbook.md", year=year, cluster_tags=cluster,
               doors=[dict(day=i + 1, lead=l) for i, l in enumerate(ordered)],
               backups=backups, notes=data.get("notes", []),
               swaps_log=data.get("swaps_log", []))
    raw = json.dumps(out, indent=1, ensure_ascii=False).encode("utf-8")
    write_text_atomic(out_path, base64.b64encode(gzip.compress(raw)).decode())
    print("sealed ->", os.path.normpath(out_path), "sha256", hashlib.sha256(raw).hexdigest()[:12])


if __name__ == "__main__":
    main()

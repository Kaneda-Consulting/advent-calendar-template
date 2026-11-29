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

REQUIRED = ["id", "company", "offer", "primary", "why", "pitch", "opening_angle", "door_category", "tags", "score"]
HERE = os.path.dirname(os.path.abspath(__file__))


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
        sys.exit(f"{len(large)} large doors but only {len(large_days)} weekdays Dec 7-18; retier some.")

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
    data = json.load(open(src))
    leads = data["leads"]; year = data.get("year", datetime.date.today().year)
    cluster = data.get("cluster_tags", [])
    assert len(leads) == 25, f"need 25 leads, got {len(leads)}"
    for l in leads:
        miss = [f for f in REQUIRED if f not in l]
        assert not miss, f"{l.get('id')} missing {miss}"
    have_day = [("day" in l) for l in leads]
    if any(have_day) and not all(have_day):
        sys.exit("Some leads have a \"day\" and some don't. Give every lead a day (to keep the order) or none (to re-order).")
    if all(have_day):
        ordered = sorted(leads, key=lambda l: l["day"])
        assert [l["day"] for l in ordered] == list(range(1, 26)), "days must be exactly 1-25"
    else:
        ordered = order(leads, year, cluster)
    assert all(ordered) and len({l["id"] for l in ordered}) == 25, "duplicate or missing ids"
    assert not {l["id"] for l in ordered} & {b.get("id") for b in data.get("backups", [])}, "a backup repeats a door's id"
    for i, l in enumerate(ordered):
        dow = datetime.date(year, 12, i + 1).strftime("%a")
        print(f"Day {i+1:2} {dow}  {l.get('tier','?'):5}  {l['door_category']:12} score {l['score']}")
    likely = sum(l["primary"].get("confidence") == "likely" for l in ordered)
    print(f"'likely' primary contacts: {likely}/25")
    if check: return
    # Write the assigned days back into the plaintext, so later swaps and reseals keep every door in place.
    if not all(have_day):
        for i, l in enumerate(ordered):
            l["day"] = i + 1
        json.dump(data, open(src, "w"), indent=1, ensure_ascii=False)
        print("wrote each door's day back into", src)
    out = dict(person=data.get("person", ""), sealed=datetime.date.today().isoformat(),
               method="playbook/research-playbook.md", year=year, cluster_tags=cluster,
               doors=[dict(day=i + 1, lead=l) for i, l in enumerate(ordered)],
               backups=data.get("backups", []), notes=data.get("notes", []),
               swaps_log=data.get("swaps_log", []))
    raw = json.dumps(out, indent=1, ensure_ascii=False).encode()
    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    open(out_path, "w").write(base64.b64encode(gzip.compress(raw)).decode())
    print("sealed ->", os.path.normpath(out_path), "sha256", hashlib.sha256(raw).hexdigest()[:12])


if __name__ == "__main__":
    main()

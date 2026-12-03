#!/usr/bin/env python3
"""Plan and apply bad-rating swaps WITHOUT printing lead names (keeps the surprise).

  python3 scripts/swaps.py plan  <feedback.json|feedback.csv> [--plain research/plain.json] [--today YYYY-MM-DD]
  python3 scripts/swaps.py apply --swap DAY:BACKUP [--swap DAY:BACKUP ...] [--open] [--plain research/plain.json] [--today YYYY-MM-DD]
  python3 scripts/swaps.py reframe --day N [--day M ...] [--open] [--plain research/plain.json] [--today YYYY-MM-DD]

plan   reads feedback (formats: docs/feedback-format.md), finds ratings of 1-2, and prints only day numbers,
       tags, tiers and scores: which unopened doors share the tags behind each miss, and which backups
       (by number) could replace them. The reason text is the person's own note about a door they already opened.
apply  swaps each DAY's lead for backup number BACKUP (numbers as printed by `plan`, all relative to the
       current backup list), logs it in swaps_log, saves a .bak copy, and rewrites the plaintext file.
       With --open it does the opposite check: it only accepts days that have already opened (used by /advent-redo).
       reframe  for doors that should KEEP their lead but get a new pitch angle: checks each day is still unopened, saves a
       .bak copy, and logs it in swaps_log. It does not edit the lead; a subagent rewrites why/pitch/opening_angle
       afterward (see .claude/skills/advent-update/SKILL.md). With --open it does the opposite check: it only
       accepts days that have already opened (used by /advent-reframe, at the user's request).
check-open  --day N: read-only; exits with an error unless door N has already opened (used by /advent-redo).
Then run: python3 scripts/seal.py research/plain.json  and  python3 scripts/build.py

A door counts as opened once its date has passed (or is today), by this computer's date unless you pass --today.
Only later days are ever swapped.
"""
import csv, datetime, os, shutil, sys
from _util import read_json, write_json_atomic

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_PLAIN = os.path.join(HERE, "..", "research", "plain.json")
LOW, HIGH = 2, 4


def arg(name, default=None):
    return sys.argv[sys.argv.index(name) + 1] if name in sys.argv else default


def today_date():
    t = arg("--today")
    return datetime.date.fromisoformat(t) if t else datetime.date.today()


def unopened_after(today, year):
    """Doors on days after this number are still closed."""
    if today.year < year or (today.year == year and today.month < 12): return 0
    if today.year > year: return 25
    return today.day


def load_feedback(path):
    if path.lower().endswith(".csv"):
        rows = list(csv.DictReader(open(path, encoding="utf-8-sig")))
    else:
        data = read_json(path)
        rows = data.get("feedback", []) if isinstance(data, dict) else data
    latest = {}
    for i, r in enumerate(rows):
        try:
            rec = dict(lead_id=str(r["lead_id"]).strip(), day=int(r["day"]), rating=int(r["rating"]),
                       why=str(r.get("why") or ""), when=str(r.get("sentAt") or r.get("timestamp") or ""), n=i)
        except (KeyError, ValueError, TypeError):
            continue
        if not (1 <= rec["rating"] <= 5) or not rec["lead_id"]: continue
        old = latest.get(rec["lead_id"])
        if not old or (rec["when"], rec["n"]) >= (old["when"], old["n"]):
            latest[rec["lead_id"]] = rec
    return latest


def require_days(plain):
    if not isinstance(plain, dict) or not isinstance(plain.get("leads"), list):
        sys.exit("This plaintext isn't a valid leads file (expected an object with a \"leads\" list).")
    if not all(isinstance(l.get("day"), int) for l in plain.get("leads", [])):
        sys.exit("This plaintext has no door days yet. Run: python3 scripts/seal.py research/plain.json (it records each day), then try again.")


def tags_of(lead):
    return set(lead.get("tags", [])) | {"cat:" + lead["door_category"]}


def plan(fb_path):
    plain = read_json(arg("--plain", DEFAULT_PLAIN))
    require_days(plain)
    year = plain.get("year", datetime.date.today().year)
    leads = {l["id"]: l for l in plain["leads"]}
    closed_through = unopened_after(today_date(), year)
    fb = {k: v for k, v in load_feedback(fb_path).items() if k in leads}
    print(f"Using this computer's date, {today_date().isoformat()}. Feedback on {len(fb)} current doors. "
          f"Doors up to day {closed_through} count as opened; later days can be swapped.")
    good = set().union(*[tags_of(leads[k]) for k, v in fb.items() if v["rating"] >= HIGH] or [set()])
    lows = sorted((v for v in fb.values() if v["rating"] <= LOW), key=lambda v: v["day"])
    if not lows:
        print("No ratings of 1-2. Nothing to swap."); return
    backups = plain.get("backups", [])
    taken, suggestions = set(), []
    for v in lows:
        miss = tags_of(leads[v["lead_id"]]) - good
        print(f"\nDay {v['day']} rated {v['rating']}: tags behind the miss (minus tags of 4-5 rated doors): {sorted(miss) or 'none'}")
        print(f"  their note: {v['why'].strip()[:300] or '(none)'}")
        hits = [(d, sorted(tags_of(l) & miss)) for l in plain["leads"] for d in [l["day"]]
                if d > closed_through and l["id"] not in fb and len(tags_of(l) & miss) >= 2]
        if not hits:
            print("  No unopened door shares 2+ of those tags."); continue
        for d, shared in hits:
            if any(s[0] == d for s in suggestions):
                print(f"  Day {d} also matches, already covered by a swap above."); continue
            lead = next(l for l in plain["leads"] if l["day"] == d)
            # Never offer a lookalike: skip backups sharing 2+ of the miss tags. Prefer the same tier, then score.
            cands = sorted(
                [(i, b) for i, b in enumerate(backups) if i not in taken and len(tags_of(b) & miss) < 2],
                key=lambda ib: (ib[1].get("tier") != lead.get("tier"), len(tags_of(ib[1]) & miss), -ib[1]["score"]))
            if not cands:
                print(f"  Day {d} (tier {lead.get('tier','?')}) shares {shared} -> no suitable backup left (research more)")
                continue
            pick = cands[0][0]
            taken.add(pick); suggestions.append((d, pick, shared))
            print(f"  Day {d} (tier {lead.get('tier','?')}) shares {shared} -> suggested backup #{pick}")
    print("\nBackups (number: tier, score, category, tags):")
    for i, b in enumerate(backups):
        mark = " [suggested]" if i in taken else ""
        print(f"  #{i}: {b.get('tier','?')}, {b['score']}, {b['door_category']}, {sorted(b.get('tags', []))}{mark}")
    if suggestions:
        print("\nSuggested: " + " ".join(f"--swap {d}:{i}" for d, i, _ in suggestions))


def apply():
    path = arg("--plain", DEFAULT_PLAIN)
    plain = read_json(path)
    require_days(plain)
    year = plain.get("year", datetime.date.today().year)
    closed_through = unopened_after(today_date(), year)
    pairs = [a.split(":") for i, a in enumerate(sys.argv) if i and sys.argv[i - 1] == "--swap"]
    if not pairs: sys.exit("Give at least one --swap DAY:BACKUP")
    opened_mode = "--open" in sys.argv
    backups = plain.get("backups", [])
    days, idxs = set(), set()
    for pair in pairs:
        try:
            d, i = (int(x) for x in pair)
        except ValueError:
            sys.exit("Use --swap DAY:BACKUP with whole numbers, for example --swap 14:2")
        if len(pair) != 2: sys.exit("Use --swap DAY:BACKUP, for example --swap 14:2")
        if opened_mode and d > closed_through:
            sys.exit(f"Door {d} hasn't opened yet (it opens Dec {d}). --open only works on doors that have opened.")
        if not opened_mode and d <= closed_through: sys.exit(f"Day {d} is already open (today counts as open). Not swapping it.")
        if d in days or i in idxs: sys.exit("Each day and each backup can be used once.")
        if not any(l.get("day") == d for l in plain["leads"]): sys.exit(f"No door on day {d}.")
        if not (0 <= i < len(backups)): sys.exit(f"No backup #{i}.")
        days.add(d); idxs.add(i)
    shutil.copyfile(path, path + ".bak")
    today = today_date().isoformat()
    log = plain.setdefault("swaps_log", [])
    for d, i in ((int(a), int(b)) for a, b in pairs):
        pos = next(k for k, l in enumerate(plain["leads"]) if l["day"] == d)
        out, inc = plain["leads"][pos], dict(backups[i], day=d)
        plain["leads"][pos] = inc
        log.append({"date": today, "day": d, "out": out["id"], "in": inc["id"], "type": "swap-opened" if opened_mode else "swap",
                    "reason": "replaced at the user's request" if opened_mode else "rated 1-2 on a door sharing tags"})
    plain["backups"] = [b for i, b in enumerate(backups) if i not in idxs]
    write_json_atomic(path, plain)
    print(f"Swapped {len(pairs)} door(s) (days {sorted(days)}); {len(plain['backups'])} backups left. Backup copy: {path}.bak")


def reframe():
    path = arg("--plain", DEFAULT_PLAIN)
    plain = read_json(path)
    require_days(plain)
    year = plain.get("year", datetime.date.today().year)
    closed_through = unopened_after(today_date(), year)
    days = [int(a) for i, a in enumerate(sys.argv) if i and sys.argv[i - 1] == "--day"]
    if not days: sys.exit("Give at least one --day N")
    if len(set(days)) != len(days): sys.exit("Each day can be given once.")
    by_day = {l["day"]: l for l in plain["leads"]}
    opened_mode = "--open" in sys.argv
    for d in days:
        if d not in by_day: sys.exit(f"No door on day {d}.")
        if opened_mode and d > closed_through:
            sys.exit(f"Door {d} hasn't opened yet (it opens Dec {d}). This only works on doors that have opened.")
        if not opened_mode and d <= closed_through:
            sys.exit(f"Day {d} is already open (today counts as open). Not reframing it.")
    shutil.copyfile(path, path + ".bak")
    log = plain.setdefault("swaps_log", [])
    for d in days:
        log.append({"date": today_date().isoformat(), "day": d, "type": "reframe-opened" if opened_mode else "reframe",
                    "id": by_day[d]["id"],
                    "reason": "rewrote the angle as discovery at the user's request" if opened_mode
                              else "need unclear; kept the lead, rewrote the angle as discovery"})
    write_json_atomic(path, plain)
    print(f"Logged a reframe for day(s) {sorted(days)}. Backup copy: {path}.bak. Now rewrite why/pitch/opening_angle for those doors.")


def check_open():
    path = arg("--plain", DEFAULT_PLAIN)
    plain = read_json(path)
    require_days(plain)
    year = plain.get("year", datetime.date.today().year)
    closed_through = unopened_after(today_date(), year)
    try:
        d = int(arg("--day", ""))
    except ValueError:
        sys.exit("Give --day N (a whole number)")
    if not any(l.get("day") == d for l in plain["leads"]): sys.exit(f"No door on day {d}.")
    if d > closed_through:
        sys.exit(f"Door {d} hasn't opened yet (it opens Dec {d}). Redo only works on doors that have opened.")
    print(f"Door {d} has opened.")


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "plan" and len(sys.argv) > 2: plan(sys.argv[2])
    elif cmd == "apply": apply()
    elif cmd == "reframe": reframe()
    elif cmd == "check-open": check_open()
    else: sys.exit(__doc__)

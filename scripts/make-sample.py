#!/usr/bin/env python3
"""Make leads/sample.sealed: 25 FAKE doors for building and testing the site.

Usage: python3 scripts/make-sample.py
Everything here is made up. Seals through scripts/seal.py so the format is identical.
"""
import json, os, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))

NAMES = [
    "Snowflake Bakery", "Example Co.", "Mittens & Mugs Cafe", "Evergreen Dental", "Frostbite Brewing",
    "Candy Cane Logistics", "North Pole Pet Supply", "Tinsel Town Florists", "Sleigh Bell Cycles",
    "Gingerbread Architects", "Cocoa Cloud Software", "Icicle HVAC", "Mistletoe Legal Group",
    "Holly Jolly Toys", "Yule Log Fitness", "Pine & Needle Tailors", "Sugar Plum Pediatrics",
    "Wreath Works Nursery", "Aurora Learning Lab", "Hearth & Home Realty", "Snowdrift Analytics",
    "Peppermint Print Shop", "Cozy Cabin Outfitters", "Starlight Credit Union", "Jingle Bell Bookkeeping",
]
CATS = ["bakery", "tech", "health", "retail", "services"]


def lead(i, name):
    day = i + 1
    slug = name.lower().replace(" ", "-").replace("&", "and").replace(".", "")
    likely = day % 4 == 0
    return {
        "day": day, "id": f"fake-{day:02d}", "company": name,
        "website": f"https://example.com/{slug}" if day % 5 else "(search 'fake company name')",
        "location": "Snowville, OR", "size": f"{5 + day * 3} staff",
        "offer": "AI workflow audit", "fallback_offer": "Half-day team training",
        "primary": {"name": f"Pat Example {day}", "title": "Owner",
                    "channels": ["pat@example.com", "(555) 010-%04d" % day],
                    "confidence": "likely" if likely else "confirmed",
                    "source": "Made-up source page"},
        "backup": None if day % 3 == 0 else {"name": "Sam Sample", "title": "Office Manager",
                    "channels": ["LinkedIn: search 'Sam Sample'"], "confidence": "likely",
                    "source": "Made-up directory"},
        "general_contact": "hello@example.com, contact form on site",
        "why": f"{name} is entirely fictional. Pretend they just opened a second location.",
        "pitch": "Pretend pitch: save the team five hours a week on scheduling.",
        "opening_angle": "Congratulate them on the new shop, then ask how scheduling is going.",
        "background": "Fake background paragraph.\nIt even has a second line.",
        "watch_out": "Don't mention snow puns more than once." if day % 2 else "",
        "signals": [{"desc": "Opened a fake second location", "url": "https://example.com/news",
                     "date": "2026-10-%02d" % (day % 28 + 1)}],
        "warm": day % 6 == 0, "warm_angle": "Fellow member of the Fictional Chamber" if day % 6 == 0 else "",
        "tags": ["chamber"] if day % 2 else ["community"], "geo": "local", "score": 50 + day,
        "door_category": CATS[i % len(CATS)], "tier": "easy",
    }


def main():
    leads = [lead(i, n) for i, n in enumerate(NAMES)]
    data = {"person": "sample", "year": 2026, "leads": leads,
            "cluster_tags": ["chamber"],
            "backups": [lead(30 + i, f"Backup Biz {i}") for i in range(3)], "notes": ["fake sample"]}
    with tempfile.TemporaryDirectory() as d:
        p = os.path.join(d, "sample.json")
        with open(p, "w", encoding="utf-8") as f:
            json.dump(data, f)
        out = os.path.join(HERE, "..", "leads", "sample.sealed")
        subprocess.run([sys.executable, os.path.join(HERE, "seal.py"), p, "--out", out],
                       check=True, stdout=subprocess.DEVNULL)
    print("wrote leads/sample.sealed (fake)")


if __name__ == "__main__":
    main()

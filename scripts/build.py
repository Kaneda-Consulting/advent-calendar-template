#!/usr/bin/env python3
"""Build the deployable calendar into dist/.

Usage:
  python3 scripts/build.py                 # uses leads/leads.sealed
  python3 scripts/build.py --sample        # fake leads + testing helpers (dev.js)
  python3 scripts/build.py --leads FILE    # another sealed file
  python3 scripts/build.py --dev           # include dev.js (?now=YYYY-MM-DD, reset button); never deploy this

dist/ holds a static site: upload that folder to any static host, or run scripts/serve.py.
The sealed file is copied as bytes. It is never opened or printed here.
"""
import argparse, os, re, shutil, sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
DIST = os.path.join(ROOT, "dist")
DEV_TAG = '  <script src="dev.js"></script>\n'


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--sample", action="store_true")
    ap.add_argument("--leads")
    ap.add_argument("--dev", action="store_true")
    args = ap.parse_args()

    leads = args.leads or os.path.join(ROOT, "leads", "sample.sealed" if args.sample else "leads.sealed")
    if not os.path.isfile(leads):
        hint = "python3 scripts/make-sample.py" if args.sample else "run /advent-build in Claude Code to research and seal your leads first"
        sys.exit(f"Missing {os.path.relpath(leads, ROOT)}. {hint}")

    dev = args.dev or args.sample
    shutil.rmtree(DIST, ignore_errors=True)
    os.makedirs(DIST)
    for name in ("style.css", "theme.css", "app.js", "config.js", "_headers"):
        shutil.copyfile(os.path.join(ROOT, "site", name), os.path.join(DIST, name))
    page = open(os.path.join(ROOT, "site", "index.html"), encoding="utf-8").read()
    if dev:
        shutil.copyfile(os.path.join(ROOT, "site", "dev.js"), os.path.join(DIST, "dev.js"))
    else:
        if DEV_TAG not in page:
            sys.exit("site/index.html changed: can't find the dev.js script tag to remove.")
        page = page.replace(DEV_TAG, "")
    open(os.path.join(DIST, "index.html"), "w", encoding="utf-8").write(page)
    shutil.copyfile(leads, os.path.join(DIST, "leads.sealed"))
    cfg = open(os.path.join(ROOT, "site", "config.js"), encoding="utf-8").read()
    if not args.sample and re.search(r"YEAR\s*:\s*new Date", cfg):
        print("Warning: YEAR in site/config.js follows the current year. After Dec 31 every door would lock and your\n"
              "saved ratings would seem to vanish. Set it to a number (e.g. YEAR: 2026) and rebuild.", file=sys.stderr)
    print("Built dist/" + (" (testing helpers included; don't deploy this build)" if dev else "") + ".")


if __name__ == "__main__":
    main()

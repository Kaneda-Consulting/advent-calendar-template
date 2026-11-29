---
name: advent-build
description: Build the user's lead advent calendar end to end. Takes them through the intake questions (or reads a filled-in intake doc), researches 25 leads plus backups, seals them, designs a theme from their answers, and builds a calendar they can run or deploy. Use only when the user runs /advent-build.
argument-hint: "[path to a filled-in intake doc]"
disable-model-invocation: true
---

# /advent-build

Build one person's lead advent calendar. The leads must stay a surprise until each door opens.

## Rules that never bend

Read `CLAUDE.md` first and follow it. In particular:

- **Never print, quote, or summarize lead names or details** in chat, commits, or logs. Report counts and patterns only ("3 doors have stale signals"). The only exceptions are the user's own intake answers.
- **The main conversation never touches lead content.** It must not run WebSearch or WebFetch on candidates, and must not Read, Write, or Edit anything under `research/` (the terminal shows those calls and their contents). All lead-touching work happens in subagents (Agent tool) or in scripts that print counts only. Each subagent writes to `research/` and replies with counts only. The main conversation orchestrates and reports counts.
- Tell the user once, up front: "To keep the surprise, don't expand the research agents' output while I work."
- Never log into or scrape LinkedIn or any site behind a login. Never invent an email address.
- Never commit, push, or create a remote. Never write personal files outside `intake/`, `research/`, `leads/`, `dist/` or the settings files named below.

## Step 0: Check the setup

1. `python3 --version` must be 3.8 or newer (on Windows the command may be `python`; use whichever works for every script call). If not, stop and say so. Run `mkdir -p research leads` (these folders are git-ignored, so a fresh clone doesn't have them).
2. Confirm web search works by trying one harmless search. If it isn't available, stop: the research can't run without it. Say how to enable it and end here.
3. If `leads/leads.sealed` already exists, stop and ask before replacing it. Point to `/advent-update` as the way to change an existing calendar.
4. Note today's date. If it is already past Dec 1 (or past Dec 25), say what that means: doors for earlier dates will already be unlocked, and past Dec 25 the calendar would be for next year. Ask what year to build for.

## Step 1: Intake

- **With an argument** (the path is `$ARGUMENTS`): read that file. It should follow `intake/template.md`. If `$ARGUMENTS` is empty, there is no argument.
- **Without one:** ask the questions in `intake/template.md` in short batches (3–5 at a time, grouped by its section headings), starting with "About you". Every question is optional. Don't ask them all at once.
- Save the answers to `intake/<first-last>.md` using the template's headings (create it from the user's name; use `intake/me.md` if they gave none).
- Add a **Decisions** section: door mix (doors per offer), geography, skip list, and whether they're new to outreach. Ask only if something is truly unclear; otherwise choose sensible defaults and list them under **Assumptions**.
- The business name (question 3), time zone (infer from where they're based, question 8, and confirm), and the theme answers (questions 33–34) are used later.

## Step 2: Research

Follow `playbook/research-playbook.md` steps 0–6 and `playbook/contact-guide.md` exactly, **entirely through subagents**.

- Split the pool-building (playbook step 1) across subagents by source type, in parallel. Each writes candidates to `research/pool-<source>.json` and replies with a count.
- One subagent merges the pools, applies gates and scoring, picks the 25 plus 8–10 backups, and writes the dossiers. Another may write `research/plain.json` in the format of `docs/leads-format.md`: every lead has a unique stable `id`, `tier`, `tags`, `score`, `door_category`, and a top-level `cluster_tags` list. Leads do not need a `day`: sealing assigns and records it.
- Step 6 quality review: a subagent reviews the file as a skeptic and replies with counts and patterns only. Fixes (swapping in backups, finding second sources) are also done by subagents. Add a counts-only summary to the intake file.
- Each subagent prompt must repeat: write findings to `research/`, never include lead names or details in the reply.

## Step 3: Order and seal

1. `python3 scripts/seal.py research/plain.json --check` and read the plan (it shows days, tiers and categories, no names). Adjust tiers if the order looks off.
2. `python3 scripts/seal.py research/plain.json` to write `leads/leads.sealed`. This also writes each door's `day` back into `research/plain.json`, which `/advent-update` relies on.
3. Keep `research/plain.json`: `/advent-update` needs it. Remind the user to delete `research/` after Dec 25.

## Step 4: Theme

Make `site/theme.css` from intake questions 33–34, following `docs/theme.md`. Write something that fits their answer (their words, colors, and mood), not a preset. Then check it without touching their leads:

1. Build with the fake leads: `python3 scripts/make-sample.py && python3 scripts/build.py --sample`.
2. If a browser is available (for example `"/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" --headless=new --screenshot=research/theme.png --window-size=420,900 file://$PWD/dist/index.html`, or the claude-in-chrome skill), look at it. Otherwise review against the checklist in `docs/theme.md`.
3. Fix contrast and readability problems. Delete `leads/sample.sealed`.

## Step 5: Settings and build

Edit `site/config.js`:

- `YEAR`: the calendar's year (the year in `research/plain.json`).
- `TIMEZONE`: an IANA name such as `"America/Chicago"`, or leave `""` for each device's own time zone.
- `COMPANY`: the business name from intake question 3, or `""` if they gave none.
- `FEEDBACK_URL`: ask how they'll use it. Running on their own computer → `"/feedback"` (only works with `python3 scripts/serve.py`; it saves `feedback.json` for them). Deploying `dist/` to a host, or just one device → `""` (they use the Export button); using `"/feedback"` on a static host makes every save show a "couldn't send" warning. Syncing across devices → point them to `docs/google-sheets-sync.md`, and do not set it until they have the `/exec` URL.
- Leave `CREDIT` as `true` unless they ask to hide it.

Then `python3 scripts/build.py`. It never opens the leads file.

## Step 6: Hand off

Tell them, using counts only:

- What was built (e.g. "25 doors, 9 backups, theme: cozy cabin").
- How to run it: `python3 scripts/serve.py`, then open `http://localhost:8765`. Or upload `dist/` to a static host (read "Deploying" in the README first: the lock is a treat, not security, and never push leads to a public repo).
- Their ratings live in their browser's localStorage. Use **Export feedback** now and then, or the local server's `feedback.json`.
- When a lead is a bad fit, run `/advent-update`.
- Don't open `leads/` or `research/` if they want to keep the surprise.

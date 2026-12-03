# Lead Advent Calendar

![The Lead Advent Calendar: a snowy page with 25 locked doors, one for each day of December](docs/images/calendar.png)

One researched outreach lead per day, Dec 1–25, behind the doors of an advent calendar. You answer an intake form, Claude researches your leads, and you get a calendar page you can run on your own computer or put on any static host. When a lead gets a bad rating, Claude swaps similar unopened doors for better ones.

It's built for one person (you). There are no accounts, no tracking, and nothing to host: a tiny local server is included for running it on your own computer.

**Want help setting this up yourself? Reach out to us for options!**

## What you need

- [Claude Code](https://claude.com/claude-code) with web search available (the research step searches the web)
- Python 3.8 or newer (already on most Macs and Linux machines)
- **Use Opus, not Sonnet.** Research quality depends heavily on the model. In our testing, Sonnet found thin pools (mostly unconfirmed contacts, clustered sources, weak signals) and burned through search limits trying to compensate, while Opus found usable leads on the first pass. Switch with `/model` in Claude Code before you run `/advent-build`. Opus uses more of your plan, so run it when you have capacity.
- A higher web-search limit. A full build takes roughly 300–500 searches and Claude Code caps searches per session, so start it with `CLAUDE_CODE_MAX_WEB_SEARCHES_PER_SESSION=600 claude`. If you hit the cap, restart that way and re-run `/advent-build`: your progress is saved and it resumes.
- About 30 minutes of attention. The research itself uses a fair amount of Claude usage, so run it when you have capacity.

## Skills: what you can do

Run these inside Claude Code in this folder. None of them ever show you lead names in chat.

| Skill | Use it to | Works on | Example |
| --- | --- | --- | --- |
| `/advent-build` | Create the whole calendar: intake questions, research, 25 sealed doors, theme, and the built site. Resumes if it was stopped. | Everything (run once) | `/advent-build` or `/advent-build my-answers.md` |
| `/advent-update` | Fix doors after bad ratings. Reads your feedback, finds unopened doors that look like the lead you rated 1–2, then either keeps the lead and rewrites the pitch (need was unclear) or swaps in a better backup. | Unopened doors, several at once | `/advent-update` or `/advent-update feedback.json` |
| `/advent-reframe` | Keep a lead but rewrite how to approach it as a discovery pitch. Add a note to steer it. | One door that has **already opened** | `/advent-reframe 7` or `/advent-reframe 7 ask about support instead` |
| `/advent-redo` | Redo one door using your rating and note on it. It picks the fix: reframe the pitch (calls `/advent-reframe`), refresh an out-of-date lead (checks the company first, then where the contact moved), or swap in a different lead. | One door that has **already opened** (unopened doors are refused) | `/advent-redo 12` |

Which one do I want?

- **Starting out:** `/advent-build`.
- **Rated a few doors badly and want similar future doors fixed:** `/advent-update`.
- **A door you opened has the right lead but the wrong pitch:** `/advent-reframe <door>`.
- **A door you opened is wrong or stale and you want Claude to decide the fix:** `/advent-redo <door>`.

All of them reseal and rebuild for you. Then refresh the page (running locally) or re-upload `dist/` (deployed).

## Quick start

1. Clone this repo and open it in Claude Code.
2. Make sure you're on Opus (`/model`), then run `/advent-build`. It walks you through the intake questions, or run `/advent-build my-answers.md` if you already filled in a copy of `intake/template.md`.
3. Claude researches, checks quality, seals 25 doors, designs your theme from your answers to the "Make it yours" questions, and builds the site into `dist/`.
4. Start it: `python3 scripts/serve.py`, then open <http://localhost:8765>. Or upload `dist/` to a static host (see "Deploying").
5. Open a door each day. Rate each lead on the form under its dossier.
6. When a lead is a bad fit or needs a new approach, use the skills in the table above (`/advent-update`, `/advent-reframe`, `/advent-redo`).

> Claude never shows you the leads in chat. The surprise is the point. Open the doors on the calendar.

### Preview with fake leads

To see how the calendar looks and feels before you build your own, use made-up leads (nothing real, so nothing is spoiled):

```
python3 scripts/make-sample.py && python3 scripts/build.py --sample && python3 scripts/serve.py
```

Then open `http://localhost:8765/?now=2026-12-10`.

## Where your feedback is saved (localStorage)

When you rate a lead, the page saves your rating, notes, status and channel **in your browser's localStorage**. localStorage is a small storage area every browser gives each website. What that means for you:

- **It stays on that device and in that browser.** Nothing is sent anywhere unless you set `FEEDBACK_URL` in `site/config.js`.
- **It belongs to one web address.** Ratings you save at `http://localhost:8765` are separate from ratings saved at `https://my-calendar.example.com`, and from the same page on your phone.
- **It can disappear.** Clearing site data or history, using a private/incognito window, or switching browsers means a fresh, empty calendar. Some browsers also clear storage for sites you haven't visited in a while.
- **It isn't encrypted.** Anyone who can use that browser profile can read it. Don't put anything in the "why" box you wouldn't want on a shared computer.
- **It's keyed to each lead.** If a lead is swapped out, the new lead starts with a blank form.

So **export now and then**: the **Export feedback** button under the calendar downloads `feedback.json`. That file is also what `/advent-update` reads. If you run the local server (`FEEDBACK_URL: "/feedback"` in `site/config.js`), it writes `feedback.json` into the project folder for you, with no export step.

### Want it to sync across devices?

Two options:

1. **Google Sheet + Apps Script (what the original used).** A free script under your Google account receives each rating and adds a row to your Sheet. About 10 minutes to set up. Full steps: [`docs/google-sheets-sync.md`](docs/google-sheets-sync.md). Quick version:
   1. Create a Sheet, then **Extensions → Apps Script**, paste in `apps-script/Code.gs`, and run `setup` once.
   2. Add a Script Property named `secret` with a long random value.
   3. **Deploy → New deployment → Web app**, Execute as **Me**, access **Anyone**. Copy the `/exec` URL.
   4. Put the URL in `FEEDBACK_URL` and the secret in `FEEDBACK_SECRET` in `site/config.js`, then rebuild.
   5. To update leads, download the Sheet's `Latest` tab as CSV and hand it to `/advent-update`.
2. **Your own backend database.** Point `FEEDBACK_URL` at any endpoint that accepts the same POST (Supabase, Firebase, your own server). The request and reply format is at the bottom of the Sheets doc, and the fields are in [`docs/feedback-format.md`](docs/feedback-format.md).

The secret in `config.js` is visible to anyone who can open your deployed page, so it only stops drive-by spam.

## Deploying

`dist/` is a plain static site: `index.html`, `app.js`, `style.css`, `theme.css`, `config.js`, `leads.sealed`. Any static host works (Cloudflare Pages, Netlify, an S3 bucket). Avoid GitHub Pages unless the repo is private; see below. **Upload the `dist/` folder itself** (drag and drop, or the host's CLI). Don't connect the host to your git repo and build there: your leads are git-ignored on purpose, so a build from the repo has nothing to seal.

Be aware before you deploy:

- **Set `FEEDBACK_URL` to `""`** in `site/config.js` (then rebuild) unless you use Google Sheets. `"/feedback"` only works with `serve.py`; on a static host every save would show a "couldn't send" warning.
- **The door lock is a "no peeking" treat, not security.** Doors unlock by date in the browser, and the sealed file is downloaded by the page. Anyone who can open your page and knows how can read every lead. Keep the address private, and use your host's password or access feature if you want more than that.
- **Don't push your leads to a public repo.** `leads/`, `research/`, `dist/`, `intake/` (except the template) and `feedback.json` are git-ignored on purpose. If you publish the built site through a public repository (for example GitHub Pages), your leads are published too. Use drag-and-drop hosting or a private repo.
- Set `TIMEZONE` in `site/config.js` (for example `"America/New_York"`) if doors should unlock at midnight in a specific zone. Left empty, it uses the device's time zone.

## Privacy and outreach rules

The research uses only public information and never logs into or scrapes sites like LinkedIn. You are still the sender: follow the laws that apply to your outreach (for example CAN-SPAM in the US, GDPR/PECR in Europe and the UK, CASL in Canada). Contacts are suggestions to verify before you write, not permission to email.

## What's in the repo

| Path | What it is |
| --- | --- |
| `.claude/skills/` | `/advent-build`, `/advent-update`, `/advent-reframe`, and `/advent-redo` |
| `CLAUDE.md` | Rules Claude follows here, including keeping the surprise |
| `playbook/` | How leads are researched, scored, and chosen; who to contact |
| `intake/template.md` | The intake questions |
| `scripts/` | `seal.py` (order + seal), `build.py` (make `dist/`), `serve.py` (run locally, save feedback), `swaps.py` (plan and apply swaps without showing lead names), `make-sample.py` (fake leads), `unseal.py` (recovery only; won't overwrite your plaintext), `_util.py` (shared file helpers) |
| `site/` | The calendar page; `config.js` holds your settings, `theme.css` holds your look |
| `apps-script/` | Optional Google Sheet feedback collector |
| `docs/` | Leads format, feedback format, theming, Sheets setup |

Your own files (`intake/<you>.md`, `research/`, `leads/`, `dist/`, `feedback.json`) are created on your machine and never committed.

## Disclaimer
This is a personal project, not production software. It's been tested and built with security in mind, but only for a handful of people with private links. Scaling it up or making it public could open up risks this code doesn't currently cover. Use at your own risk.

## License

MIT. See [LICENSE](LICENSE).

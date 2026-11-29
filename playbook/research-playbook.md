# Research Playbook

How to turn one intake into 25 sealed doors. Follow it in order. The contact rules live in `contact-guide.md`.
Never show the user lead names or details: the doors are a surprise. Report counts and patterns only.

## 0. Before searching

- Read the intake (`intake/<name>.md`), including the door mix, geography, and skip list.
- Turn the answers into search terms: buying signals, job-posting phrases, industries, places, and the problem in buyers' own words.
- Fill gaps with sensible defaults and write them down in the intake file under "Assumptions."

## 1. Build the pool (aim for 50–60 candidates)

Search by signal first, then by place. A company only enters the pool with a specific reason.

| Source | What to look for |
| --- | --- |
| Job postings (job boards, company careers pages) | Roles or duties from the intake that show the company is feeling the problem the offer solves |
| Local business news (regional business journals, local papers, press releases) | New leadership, expansion, funding, new locations, relevant announcements |
| Member directories (chambers, associations, the person's own communities) | Members who fit the intake; warm angle "fellow member" |
| Nonprofit sources (Form 990s, grant announcements, foundation grantee lists) | Organizations with new funding or capacity grants |
| Event and speaker pages, podcasts, public posts surfaced by search | People talking publicly about the problem the offer solves |
| Startup sources (accelerator cohorts, local pitch events, funding news) | Founders who just raised money and need what the person sells |

Never log into or scrape LinkedIn or any site behind a login. Use only what search results show publicly. (See `contact-guide.md`.)

## 2. Gates (fail any one and the candidate is out)

1. On the skip list, or in an excluded industry
2. A direct competitor of the person
3. No named person we can reach (email, LinkedIn, direct line, or a form addressed to them)
4. A clear sign they trip an instant-no rule from the intake
5. Outside the company size range, unless there's an unusually strong signal
6. Outside the geography rules for the offer (in-person offers need to be in the service area)

## 3. Score (100 points)

| Factor | Points | What earns full points |
| --- | --- | --- |
| Offer fit | 25 | A specific offer clearly solves something we can point to |
| Signal strength and recency | 20 | Public evidence from the last 90 days (a posting, news, a post) |
| Firm fit | 15 | Matches the person's values and best-client pattern |
| Reachability | 15 | Named contact confirmed by two sources, with a good channel |
| Warm angle | 10 | Shared community, membership, mutual connection, or local tie |
| Geography priority | 10 | In the person's preferred area for this offer |
| Budget plausibility | 5 | Size and situation suggest they can afford the lead offer |

Write one line of evidence for each score. A score without evidence counts as 0.

## 4. Pick the 25

1. Fill the door mix from the intake (doors per offer), taking the highest-scoring candidates for each offer.
2. Balance the calendar: no more than 3 doors from one industry, a mix of warm and cold, and geography matching the intake.
3. The next best 8–10 candidates become **backups**, tagged the same way.
4. Tag each door with a **tier** for ordering: `easy` (warm, or small and owner-run), `large` (about 200+ staff or a big institution), or `other` (startups, small cold businesses). Order is set in step 7.
5. Give every lead a unique, stable `id` and tags. Add the tags that mean "same source or community" to `cluster_tags`, so similar doors get spaced apart.

## 5. Write each dossier

| Field | Notes |
| --- | --- |
| Company, website, location, size | Size as a range with its source |
| General contact | Main email, phone, or contact page |
| Primary contact | Name, title, channels, confidence (confirmed or likely), source and date |
| Backup contact | A different role; same fields |
| Why we picked it | 2–3 sentences tied to evidence, with links |
| What to pitch | Lead offer and a fallback offer, with why |
| Opening angle | The hook for the first message (not a full email) |
| Background | What to know before reaching out: recent news, leadership, mission |
| Watch out for | The likely objection and how to handle it |
| Tags | Industry, size band, offer, signal type, geography, warm or cold |

Exact field names are in `docs/leads-format.md`.

## 6. Quality review (before sealing)

Re-read every door as a skeptic. Fix what fails, swap in backups where needed, and never show lead details to the person.

| Check | Fails when |
| --- | --- |
| Budget vs. price | They clearly can't afford the lead offer (e.g. a pre-funding startup for a large project). Exception: they're budgeting for the role the offer replaces or de-risks |
| Signal still live | The signal is older than ~90 days. Check whether the posting is still up or reposted; if it closed, pitch support for the new hire or swap |
| Real "why now" | The only reason is a directory listing or an industry trend, with no event of their own |
| Right first contact | At larger orgs it's the CEO when a named leader owns the problem (see `contact-guide.md`) |
| Contact confidence | More than ~1 in 4 primary contacts are "likely." Look for second sources first |
| Clusters | 3+ doors from one source list, sector, or community; or a sector with heavy overlap |
| Gates still pass | Any doubt about the skip list, competitors, or excluded industries. Check, or note "confirm on first call" |
| First-timer fit | If the person is new to outreach, at least 6 doors are easy (warm or small, owner-run) |

Write a short summary of what changed (counts only, no lead names) in `intake/<name>.md`.

## 7. Order the doors

`scripts/seal.py` orders doors automatically from their tiers (holiday-aware):

- **Dec 1–6:** easy doors, the highest-scoring one on Day 1, so the person builds confidence.
- **Weekdays Dec 7–18:** large organizations, before year-end time off and closures. Put any with a known winter break earliest.
- **Weekends and Dec 19–25:** startups, small owner-run businesses and the rest of the easy doors; they're more likely to still be answering.
- Similar doors (same door category or a shared cluster tag) are kept at least 3 days apart where possible.
- For doors opened Dec 22–25: research and draft that day, but send after Jan 4 if they look closed.

Run `python3 scripts/seal.py <file> --check` to see the plan (no lead names), adjust tiers if needed, then seal.

## 8. Feedback and swaps

Feedback comes from `feedback.json` (see `docs/feedback-format.md`). `scripts/swaps.py plan` and `apply` do the matching below without printing lead names; `/advent-update` runs them.

- Ratings of 3 or higher: no change.
- Ratings of 1–2 because the need looked **unclear or assumed**, when the company otherwise fits (size, sector, budget, reachable contact): don't swap. **Reframe** unopened doors that share the miss tags: keep the lead and rewrite the angle as discovery (what's known vs. assumed, a low-commitment first ask, one observation plus one open question). The goal is to learn the need, not claim it.
- Other ratings of 1–2 (wrong kind of lead, can't afford it, unreachable, no reason given): read the reason, find the tags behind the miss (for example, "nonprofit + cold + policy"), and swap any **unopened** door sharing two or more of those tags with the best backup that doesn't share them.
- Never touch a door that has been opened, and keep `day` on every door so nothing moves.
- Log every swap in `swaps_log`: date, door, out, in, reason.
- Feedback follows `lead_id`, so a swapped-in lead starts with a clean slate.

## 9. Leads file and sealing

- Write the 25 leads + backups to a plaintext JSON in `research/` (git-ignored; format in `docs/leads-format.md`).
- Run `python3 scripts/seal.py research/plain.json`. It validates, orders, and writes `leads/leads.sealed` (base64 of gzipped JSON) so git diffs and casual glances don't spoil anything.
- Never commit the plaintext. Keep it until the season ends, since swaps edit it and reseal. Delete it after Dec 25.
- When resealing mid-month, keep `day` on every door so opened doors don't move.

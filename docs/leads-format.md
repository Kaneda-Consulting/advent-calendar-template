# Leads file format

`leads/leads.sealed` = base64( gzip( UTF-8 JSON ) ), made by `scripts/seal.py` from a plaintext JSON you keep in `research/` (git-ignored).

## Plaintext (what `seal.py` reads)

```
{ "person": "your-name", "year": 2026,
  "cluster_tags": ["chamber", "accelerator"],     // optional: tags meaning "same source or community"
  "leads":   [ {lead} × 25 ],
  "backups": [ {lead} × 8–10 ],
  "notes": [], "swaps_log": [] }
```

## Sealed file (what the page reads)

```
{ "person", "sealed", "method", "year", "cluster_tags",
  "doors": [ { "day": 1-25, "lead": {...} } ],
  "backups": [...], "notes": [...], "swaps_log": [...] }
```

## A lead (the dossier behind a door)

| Field | Notes |
| --- | --- |
| `id` | Unique, stable, e.g. `acme-widgets`. Feedback is saved under it |
| `company`, `website`, `location`, `size` | `website` is only shown as a link if it starts with `https://`; otherwise it's plain text like "(search 'acme widgets')" |
| `offer`, `fallback_offer` | What to pitch, and the backup pitch |
| `primary`, `backup` | `{name, title, channels[], confidence: "confirmed" or "likely", source}`. `backup` can be null. "likely" shows a "check before sending" hint |
| `general_contact` | Plain text |
| `why`, `pitch`, `opening_angle`, `background`, `watch_out` | Plain-text paragraphs |
| `signals` | `[{desc, url, date}]`: the evidence behind the lead |
| `warm`, `warm_angle` | Boolean + text (e.g. a shared membership) |
| `tags`, `geo`, `score`, `door_category`, `tier` | Mostly for ordering. `tier` is `easy`, `large` or `other`; `score` is hidden on the page |

Every field is shown as plain text (never HTML). Only values starting with `https://` become links.

## Ordering

If no lead has a `day`, `seal.py` orders them (holiday-aware, see playbook step 7). If every lead has a `day`, that order is kept. Always keep `day` on every door when resealing mid-month so opened doors don't move.

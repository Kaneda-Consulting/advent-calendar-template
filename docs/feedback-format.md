# Feedback format

Every place feedback can live uses the same fields, so `/advent-update` can read any of them.

| Field | Type | Notes |
| --- | --- | --- |
| `day` | integer 1–25 | The door |
| `lead_id` | text | The lead's `id`. Ratings follow the lead, so a swapped-in lead never inherits an old rating |
| `rating` | integer 1–5 | 1 = not a fit, 5 = great |
| `why` | text, up to 2,000 characters | The reason |
| `status` | one of the list in `site/config.js` | Not yet, Drafted, Sent, Replied, Meeting booked, Not a fit |
| `channel` | one of the list in `site/config.js` | None yet, Email, Phone, LinkedIn, Contact form, In person, Other |
| `sentAt` | ISO date-time | When it was saved. (In a Google Sheet this column is called `timestamp`) |

## Where it can come from

- **Export button** on the calendar: `feedback.json` = `{ "year": 2026, "feedback": [ {record}, … ] }`, the newest record per lead on that device.
- **Local server** (`python3 scripts/serve.py`): writes the same `feedback.json` in the project folder.
- **Google Sheet**: download the `Latest` tab as CSV (File → Download → Comma-separated values). Columns: `timestamp, day, lead_id, rating, why, status, channel`.

If the same `lead_id` appears more than once, the newest record wins.

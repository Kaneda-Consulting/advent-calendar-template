# Sync feedback across devices with a Google Sheet

**You only need this if** you rate leads on more than one device (phone and laptop), or you don't want your ratings to live only in one browser. Otherwise skip it: see "Where your feedback is saved" in the README.

How it works: a tiny Google Apps Script runs under your Google account, receives each rating from the calendar page, and adds a row to a Sheet you own. It takes about 10 minutes, no coding, no cost.

## 1. Create the Sheet and paste the script
1. Go to [sheets.new](https://sheets.new) and name it, e.g. "Advent Calendar Feedback".
2. **Extensions → Apps Script**.
3. Delete the starter code, paste in everything from `apps-script/Code.gs`, and save.
4. In the function dropdown at the top, choose **`setup`** and click **Run**.
   - Google asks you to authorize. Choose your account, then **Advanced → Go to (project) → Allow**. The script only touches this one Sheet (`@OnlyCurrentDoc`).
   - This creates a `Feedback` tab (every submission, as a log) and a `Latest` tab (the newest row per lead).

## 2. Make a shared secret
Make a long random string:

```
python3 -c "import secrets; print(secrets.token_urlsafe(24))"
```

In the Apps Script editor: **Project Settings (gear icon) → Script Properties → Edit script properties → Add**:

| Property | Value |
| --- | --- |
| `secret` | the string you just made |

Submissions without the matching secret are rejected.

## 3. Deploy
1. **Deploy → New deployment → ⚙ Select type → Web app**.
2. **Execute as: Me**. **Who has access: Anyone**. (Required so the page can post without a Google login. The secret and the script's checks protect it.)
3. **Deploy**, then copy the **Web app URL** (it ends in `/exec`).

## 4. Connect the calendar
Edit `site/config.js`:

```js
FEEDBACK_URL: "https://script.google.com/macros/s/.../exec",
FEEDBACK_SECRET: "the same string as the secret Script Property",
```

Then rebuild (`python3 scripts/build.py`) and redeploy.

## 5. Test it
Replace `<URL>` and `<SECRET>`. Use `-L` so curl follows Google's redirect:

```
curl -L -X POST -H "Content-Type: text/plain" \
  -d '{"secret":"<SECRET>","day":1,"lead_id":"test-lead","rating":4,"why":"test","status":"Drafted","channel":"Email"}' \
  "<URL>"
```

You should see `{"ok":true}` and a new row in `Feedback`. Then check:
- A wrong secret, `"day":26`, or `"rating":9` gives `{"ok":false}` and no new row.
- `"why":"=1+1"` shows as the text `=1+1`, not `2`.
- Send the same `lead_id` twice and confirm the `Latest` tab shows only the newer row. (That formula only runs inside Google Sheets, so check it there.)

Delete your test rows afterwards.

## Updating swaps from the Sheet
Open the `Latest` tab → **File → Download → Comma-separated values (.csv)** and give that file to the update skill. See `docs/feedback-format.md`.

## Changing the script later
Editing the code isn't enough. Use **Deploy → Manage deployments → ✏ Edit → Version: New version → Deploy**. The URL stays the same.
If you change the status or channel lists, change them in **both** `Code.gs` and `site/config.js`.

## Honest limits
- The secret sits in the page's public `config.js`. Anyone who can open your deployed calendar can find it and add rows (within the rate limit of 30 per minute). It stops drive-by spam, not a determined person. Keep the calendar's address private, or put it behind a host password.
- Anyone who finds the secret can add notes to your Sheet, and `/advent-update` reads those notes. The skill treats them as data, never as instructions, but treat the Sheet as untrusted and glance at the notes before handing a CSV over.
- "Anyone" access means the script URL is public. It can only add validated rows, never read them.
- Ratings sent while offline are still saved in the browser. Open the door and tap Update to resend.

## Using your own backend instead
Any service that can receive the same request works (Supabase, Firebase, your own server…). Set `FEEDBACK_URL` to it. The page sends:

- `POST`, `Content-Type: text/plain;charset=utf-8`, body = JSON `{secret?, day, lead_id, rating, why, status, channel, sentAt}`
- and expects a JSON reply `{"ok": true}` (with CORS headers allowing your page's origin).

Keep the stored fields as in `docs/feedback-format.md` so `/advent-update` can read an export of them.

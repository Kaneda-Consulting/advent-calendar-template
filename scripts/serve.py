#!/usr/bin/env python3
"""Serve the built calendar (dist/) on this computer and save feedback to feedback.json.

Usage: python3 scripts/serve.py [--port 8765] [--feedback feedback.json]

- Binds to 127.0.0.1 only, so nothing on your network can reach it.
- Serves dist/ and nothing else. feedback.json lives in the project folder, outside dist/.
- POST /feedback takes one JSON record (see docs/feedback-format.md), keeps the newest per lead_id.
Set FEEDBACK_URL to "/feedback" in site/config.js to use it.
"""
import argparse, json, os, shutil, sys, tempfile, threading
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
DIST = os.path.join(ROOT, "dist")
BODY_MAX = 10_000
WHY_MAX = 2000
LOCK = threading.Lock()


def load_config():
    """Read the STATUSES and CHANNELS lists from site/config.js so they stay in one place."""
    import re
    text = open(os.path.join(ROOT, "site", "config.js"), encoding="utf-8").read()
    def grab(name):
        m = re.search(name + r"\s*:\s*(\[[^\]]*\])", text)
        return json.loads(m.group(1)) if m else []
    return grab("STATUSES"), grab("CHANNELS")


STATUSES, CHANNELS = load_config()


def clean(d):
    """Return a validated record or None. Unknown fields are dropped."""
    if not isinstance(d, dict):
        return None
    day, rating = d.get("day"), d.get("rating")
    if not (isinstance(day, int) and not isinstance(day, bool) and 1 <= day <= 25):
        return None
    if not (isinstance(rating, int) and not isinstance(rating, bool) and 1 <= rating <= 5):
        return None
    lead_id = d.get("lead_id")
    if not (isinstance(lead_id, str) and 0 < len(lead_id) <= 100):
        return None
    why = d.get("why") or ""
    if not isinstance(why, str) or len(why) > WHY_MAX:
        return None
    if d.get("status") not in STATUSES or d.get("channel") not in CHANNELS:
        return None
    sent = d.get("sentAt")
    return {"day": day, "lead_id": lead_id, "rating": rating, "why": why,
            "status": d["status"], "channel": d["channel"],
            "sentAt": sent if isinstance(sent, str) and len(sent) <= 40 else ""}


def make_handler(feedback_path, allowed_hosts):
    class Handler(SimpleHTTPRequestHandler):
        def __init__(self, *a, **kw):
            super().__init__(*a, directory=DIST, **kw)

        def log_message(self, fmt, *args):  # keep the console quiet; never log request bodies
            pass

        def end_headers(self):
            self.send_header("Cache-Control", "no-store")
            super().end_headers()

        def _reply(self, ok, code=200):
            body = json.dumps({"ok": ok}).encode()
            self.send_response(code)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def _host_ok(self):
            # Only answer to this computer's own address. A malicious site that tricks the browser into
            # sending requests here (DNS rebinding) arrives with a different Host header.
            return (self.headers.get("Host") or "").lower() in allowed_hosts

        def do_GET(self):
            if not self._host_ok():
                return self._reply(False, 403)
            super().do_GET()

        def do_HEAD(self):
            if not self._host_ok():
                return self._reply(False, 403)
            super().do_HEAD()

        def do_POST(self):
            if not self._host_ok():
                return self._reply(False, 403)
            if self.path != "/feedback":
                return self._reply(False, 404)
            # Only accept posts from the page this server itself serves.
            origin = self.headers.get("Origin")
            if origin and origin.split("://", 1)[-1] != self.headers.get("Host"):
                return self._reply(False, 403)
            try:
                n = int(self.headers.get("Content-Length", "0"))
            except ValueError:
                return self._reply(False, 400)
            if n <= 0 or n > BODY_MAX:
                return self._reply(False, 413)
            try:
                rec = clean(json.loads(self.rfile.read(n).decode("utf-8")))
            except (ValueError, UnicodeDecodeError):
                rec = None
            if not rec:
                return self._reply(False, 400)
            with LOCK:
                try:
                    with open(feedback_path, encoding="utf-8") as f:
                        data = json.load(f)
                    items = [r for r in data.get("feedback", []) if r.get("lead_id") != rec["lead_id"]]
                except FileNotFoundError:
                    items = []
                except (OSError, ValueError, AttributeError):
                    # Unreadable or corrupt: keep a copy before starting a fresh file, so nothing is lost silently.
                    try:
                        shutil.copyfile(feedback_path, feedback_path + ".corrupt")
                    except OSError:
                        pass
                    items = []
                items.append(rec)
                items.sort(key=lambda r: r["day"])
                fd, tmp = tempfile.mkstemp(dir=os.path.dirname(os.path.abspath(feedback_path)))
                with os.fdopen(fd, "w", encoding="utf-8") as f:
                    json.dump({"feedback": items}, f, indent=1, ensure_ascii=False)
                os.replace(tmp, feedback_path)
            self._reply(True)

    return Handler


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--port", type=int, default=8765)
    ap.add_argument("--feedback", default=os.path.join(ROOT, "feedback.json"))
    args = ap.parse_args()
    if not os.path.isdir(DIST):
        sys.exit("No dist/ folder yet. Run: python3 scripts/build.py")
    hosts = {f"localhost:{args.port}", f"127.0.0.1:{args.port}"}
    if args.port == 80:  # browsers leave the port out of the Host header on port 80
        hosts |= {"localhost", "127.0.0.1"}
    srv = ThreadingHTTPServer(("127.0.0.1", args.port), make_handler(args.feedback, hosts))
    print(f"Calendar:  http://localhost:{args.port}/")
    print(f"Feedback:  {os.path.relpath(args.feedback)} (when FEEDBACK_URL is \"/feedback\" in site/config.js)")
    print("Press Ctrl+C to stop.")
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        print()


if __name__ == "__main__":
    main()

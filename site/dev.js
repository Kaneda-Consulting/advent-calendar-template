// LOCAL TESTING ONLY. scripts/build.py leaves this file out unless you pass --dev or --sample.
// It does nothing unless the page is on localhost or file://.
//
//   ?now=2026-12-10   pretend today is that date (in the configured time zone)
//   a "Testing: reset" button forgets opened doors and saved feedback on this browser
(function () {
  const local = ["localhost", "127.0.0.1", ""].includes(location.hostname) || location.protocol === "file:";
  if (!local) return;

  const params = new URLSearchParams(location.search);
  const dev = {};

  const m = /^(\d{4})-(\d{1,2})-(\d{1,2})$/.exec(params.get("now") || "");
  if (m) dev.today = Number(m[1] + m[2].padStart(2, "0") + m[3].padStart(2, "0"));

  // Called by app.js once the calendar is on screen.
  dev.onBoot = function (api) {
    const btn = document.createElement("button");
    btn.type = "button";
    btn.style.cssText = "display:block;margin:12px auto 0;font:inherit;font-size:.75rem;padding:6px 10px;border-radius:8px;border:1px dashed #fff8;background:#0b1530aa;color:#fff;cursor:pointer";
    btn.textContent = "Testing: reset opened doors & saved feedback";
    btn.addEventListener("click", () => {
      try {
        for (const k of Object.keys(localStorage)) if (k.startsWith(api.prefix)) localStorage.removeItem(k);
      } catch { /* ignore */ }
      api.rebuild();
      api.message("Reset. All doors are closed again.");
    });
    document.querySelector("main").append(btn);
  };

  window.DEV = dev;
})();

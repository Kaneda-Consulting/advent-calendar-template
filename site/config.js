// Site settings. Nothing secret belongs here: this file is public if you deploy the site.
window.CONFIG = {
  // The year of your calendar (doors are Dec 1-25 of this year). Match the year in your sealed file.
  YEAR: new Date().getFullYear(),
  // Optional name shown above the title, e.g. "Acme Co." /advent-build fills this from the intake (business name).
  COMPANY: "",
  // Shows "Built courtesy of Kaneda Consulting" with a link under the calendar. Set to false to hide it.
  CREDIT: true,
  // Doors unlock at midnight in this time zone, e.g. "America/New_York". Leave "" to use the
  // time zone of whatever device opens the page.
  TIMEZONE: "",
  // Where ratings go besides this browser's localStorage:
  //   ""               nowhere (device only). Use the Export button to get a feedback.json file.
  //   "/feedback"      the local server (python3 scripts/serve.py), which writes feedback.json for you.
  //                    Only works with serve.py. If you deploy dist/ to a host, set this to "".
  //   "https://script.google.com/macros/s/.../exec"   a Google Sheet (see docs/google-sheets-sync.md).
  FEEDBACK_URL: "",
  // Only for the Google Sheet option: a shared secret that must match the "secret" Script Property.
  // It's visible to anyone who opens the page, so it only blocks drive-by spam, not a determined person.
  FEEDBACK_SECRET: "",
  // These lists must match the allowlists in apps-script/Code.gs exactly.
  STATUSES: ["Not yet", "Drafted", "Sent", "Replied", "Meeting booked", "Not a fit"],
  CHANNELS: ["None yet", "Email", "Phone", "LinkedIn", "Contact form", "In person", "Other"],
  WHY_MAX: 2000,
};

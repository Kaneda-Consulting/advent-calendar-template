# Theming

The calendar looks snowy by default. To make it yours, `site/theme.css` is loaded after `site/style.css`, so it only needs to hold the differences. Claude writes it from your intake answers to "Pick a theme" and "Describe the vibe", so it can be anything you describe, not only a preset. You can also edit it by hand. No file content means the default look.

## Easiest: change the colors
`site/style.css` uses these variables, so a theme can be as small as:

```css
:root {
  --sky-top: #1d3b2f;
  --sky-bottom: #3f7a5c;
  --snow: #f4f8ff;
  --red: #b5502b;
  --red-dark: #7a3118;
  --green: #2d5f8a;
  --green-dark: #1c3d5c;
  --gold: #f2c14e;
  --door-locked: #5b6f95;
}
```

## Going further
Any CSS in `theme.css` wins over the default:

```css
h1 { font-family: "Georgia", serif; }
.snowman { display: none; }                /* hide the snowmen */
```

Useful hooks: `body` (background), `h1`, `.cell` / `.door` / `.behind` (doors), `.scene` and `.snowman` (the hill and snowmen), `#snow` (falling snow canvas, hide it with `display:none`), `#dossier` (the lead dialog).

Layout and text come from `site/index.html` and `site/app.js`. A theme can restyle them. Changing the artwork (different doors, a different scene) means editing those files.

## Keep it self-contained
The page makes no outside requests, and the README promises no tracking. Don't add external fonts, images, `@import url(...)` or any `https://` resource to `theme.css`. Use system fonts and inline or `data:` assets.

## Checklist
- Text stays readable: check contrast of light text on the background and on the doors.
- Doors still look clickable, and locked and unlocked doors look different.
- It works on a phone (the layout is mobile-first).
- Brand colors: use the hex codes the user gave; if they gave a website, look at it for the palette.
- `theme.css` ships with the deployed site, so keep anything private out of it.

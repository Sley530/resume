# Frontend

Static site served by Nginx. No build step, no third-party CDNs.

| File | |
| --- | --- |
| `index.html` | Home: hero, about, experience timeline, skills, infrastructure (live API panel), certs, Field Notes preview |
| `resume.html` | Resume document; `css/print.css` controls print/PDF output |
| `notes.html` | Field Notes index: deep dives + help desk stories, with reactions |
| `notes/*.html` | Individual deep-dive articles (served at `/notes/<name>`) |
| `404.html` | Not-found page |
| `css/site.css` | Design system (tokens, dark/light themes, components) |
| `js/theme.js` | Sets the theme before first paint |
| `js/app.js` | Theme toggle, nav, scroll reveal, counters, reactions, API status |
| `img/icons.svg` | SVG icon sprite (`<svg><use href="/img/icons.svg#name"/></svg>`) |
| `fonts/` | Inter + JetBrains Mono variable fonts (SIL OFL) |

When you change CSS/JS, bump the `?v=` query string in the HTML so Cloudflare and browsers fetch the
new file. To add a help desk story, copy an `<article class="card post">` block and give it a new
lowercase `id` (`a-z`, `0-9`, `-`); use the same id in the reaction buttons' `data-post`.

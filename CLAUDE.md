# Narrows website: notes for Claude Code

Static site for Narrows: ship traffic through six maritime chokepoints, and weekly forecasts of Asia–Europe container freight, scored in public. Owner: Ethan. Talk to him in French.

## Repos (all under the readingthenarrows GitHub org)

- `readingthenarrows.github.io` (this repo): templates, styles, build script, built pages.
- `Narrows` (public): data collection, model, public data. Clone next to this repo as `../narrows`.
- `narrows-data` (private): Drewry WCI data only. Clone as `../narrows-data`. Never copy anything from it into a public repo.

## Build and check

```
python3 scripts/build.py --data ../narrows --private ../narrows-data --out . --public
python3 -m http.server 8765    # then open http://localhost:8765/fr/
# a test build elsewhere: --out /tmp/site (never a folder holding a git repo)
```

- Pages: `templates/*.html` (Jinja2). `L(en, fr)` switches language. Jinja inside an `L()` string is NOT evaluated: concatenate outside `L()`.
- Data and texts for the templates: `scripts/build.py` (`ctx`), `scripts/outlook.py`, `data/notes.json` (news cards), `data/glossary.json`, `data/site.json`.
- Styles: `assets/narrows.css`, `assets/datapage.css`. Map: `assets/map.js`. Tooltips: `assets/gtips.js`. Buyer box: `assets/buyer.js`.
- Drewry WCI on the public pages: history as an index (2019 average = 100), real prices only for the last 12 weeks (`protect_drewry` in build.py). Never ship the raw series.
- Before any push, check both languages, desktop (1440 px) and phone (390 px), light and dark mode: no horizontal overflow, no overlapping text, no console errors.

## Deploy

- `.github/workflows/build.yml` rebuilds the site every hour and on Thursdays at 17:15 UTC, and commits the built pages when they change. Pull before pushing: `git fetch` then rebase; on a conflict in built pages take theirs, rebuild, commit "Rebuild pages".
- `main` is what visitors see. Work on bigger changes (V2) in a branch and merge when Ethan approves.
- Launched on 15 December 2026: pages at the root, indexable. `preview/` only holds redirects to the old addresses.
- `_config.yml` keeps working files (this file, templates, scripts, data) off the published site.

## Rules from Ethan

- Clean, professional look, perfect on desktop and phone.
- Never show the owner's full name anywhere on the site. Schools (SKEMA, MITx) only on the About page.
- No small-caps kicker words above titles ("Narrows · Méthode", "Et ensuite"…), no floating numbers, no uneven grids (2+2+1).
- No arrows on map routes.
- "mémoire" (EN "master's dissertation"), never "thèse".
- "Testé sur l'historique", never "Essai" or "Historique simulé".
- Colours: brand charte, "above normal" blue is #1F4E8C. Fonts: self-hosted Geist.

## Data rules

- Drewry data is licensed. It may be shown on the site with credit, never in downloads, never committed to a public repo.
- Never write or print `DATA_REPO_TOKEN` or any other secret.
- Cite IMF PortWatch once in the footer, few mentions elsewhere. Never invent a source.
- Prediction-market odds are shown for information only, with no links to betting platforms.

## Launch (done 15 December 2026)

- Pages are built at the root with `--public`: no noindex, robots.txt, sitemap.xml, redirect stubs in `preview/`.
- A build into the repo root only replaces what it writes (root pages, `fr/`, `notes/`, `glossary/`, `downloads/`, sitemap, robots); any other output folder is wiped first, so never point `--out` at a folder holding a git repo.
- Sitemap submitted in Google Search Console.

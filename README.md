# readingthenarrows.github.io

Website of [Narrows](https://github.com/readingthenarrows/Narrows): six maritime chokepoints and what they mean for Asia–Europe container freight.

Live at **https://readingthenarrows.github.io**. Launch planned for 17 December 2026; a holding page is online until then.

## Preview

The site in progress lives at **https://readingthenarrows.github.io/preview/** (French: `/preview/fr/`).

- `templates/` – pages (Jinja), shared header, market ticker and footer in `base.html`
- `assets/narrows.css` – brand guidelines VF (stone, ink, Geist + Geist Mono)
- `scripts/build.py` – builds `preview/` from the public data of [readingthenarrows/Narrows](https://github.com/readingthenarrows/Narrows)
- `.github/workflows/build.yml` – rebuilds every day after the data collection, and on Thursdays after the lock

Build locally: `python scripts/build.py --data ../Narrows --out preview`

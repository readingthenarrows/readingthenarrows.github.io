# readingthenarrows.github.io

Website of [Narrows](https://github.com/readingthenarrows/Narrows): ship traffic through six maritime chokepoints, and weekly forecasts of Asia–Europe container freight, scored in public.

Address: **https://readingthenarrows.github.io**. English at the root, French under `/fr/`.

## Pages

| Page | What it shows |
| --- | --- |
| Map | The six chokepoints this week against a normal week, routes, news cards |
| Data | Freight indices, futures and chokepoint traffic since 2019, with downloads |
| Outlook | This week's forecasts and their status, the official record of locked forecasts, the tests on past data |
| Glossary | Freight and traffic terms, each with its live value |
| Method | The seven steps behind the forecasts, and their limits |
| About · Sources | The project, and where every figure comes from |

## How it is built

- `scripts/build.py` renders the Jinja templates in `templates/` into static HTML, in both languages, from the public data of [readingthenarrows/Narrows](https://github.com/readingthenarrows/Narrows).
- `assets/` holds the styles (`narrows.css`), the map and the charts (plain JavaScript), and the self-hosted Geist fonts.
- `.github/workflows/build.yml` rebuilds the site every hour, after the daily data collection, and on Thursdays after the forecasts are locked. It commits only when a page changes.

Build locally:

```
python scripts/build.py --data ../Narrows --private ../narrows-data --out . --public
```

The official record on the Outlook page comes only from `forecast_log.csv`, `forecast_skipped.csv` and `forecast_scores.csv` in the Narrows repository (`scripts/official.py`). With an empty log the page shows zero scored forecasts; tests on past data never enter it. Tests: `python -m pytest -q tests`.

## Data

Traffic comes from IMF PortWatch. Drewry World Container Index values are shown with credit and are not redistributed in the downloads. Full source list and conditions: [Sources](https://readingthenarrows.github.io/sources.html).

Information only. Not investment advice.

## License

Code under the [MIT license](LICENSE). Texts, news cards and charts under [CC BY 4.0](LICENSE-TEXT.md). Third-party data keeps the terms of its source.

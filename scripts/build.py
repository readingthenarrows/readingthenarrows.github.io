"""Build the Narrows website (static pages) from the data in the Narrows repository.

Usage:
    python scripts/build.py --data ../narrows --out preview

Reads the public data of readingthenarrows/Narrows (data/clean, data/status.json) and writes one
folder per language: <out>/ (English, the reference) and <out>/fr/ (French).
Nothing here is invented: when a value is missing the ticker simply leaves it out.
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import json
import shutil
from pathlib import Path

from jinja2 import Environment, FileSystemLoader, select_autoescape

ROOT = Path(__file__).resolve().parents[1]
LAUNCH_FIRST_FORECAST = dt.date(2027, 1, 1)  # first official Friday forecast

# ---------------------------------------------------------------- texts
T = {
    "en": {
        "nav": {"map": "Map", "data": "Data", "outlook": "Outlook", "glossary": "Glossary",
                "method": "Method", "about": "About"},
        "tagline": "Reading the chokepoints",
        "next_forecast": "Next forecast",
        "week": "Wk",
        "vs_normal": "vs normal",
        "menu": "Menu",
        "skip": "Skip to content",
        "preview": "Preview of the site in progress · launch 17 December 2026 · figures are real, pages are being built one by one.",
        "foot_sources": "Sources",
        "foot_sources_txt": "IMF PortWatch · Drewry World Container Index · INE Shanghai via Sina · Yahoo Finance · Kalshi · Polymarket",
        "foot_all_sources": "All sources and their terms",
        "foot_notice": "Notice",
        "foot_notice_txt": "Information only. Not investment advice. Narrows offers no betting and links to no betting platform.",
        "foot_update": "Last update",
        "foot_traffic": "Traffic data: week",
        "foot_traffic_lag": "PortWatch publishes a few days late, so nothing here is real time.",
        "foot_code": "Code and locked forecasts on GitHub",
        "foot_by": "An independent research project by Ethan Breysse.",
        "lang_other": "fr", "lang_other_label": "FR", "lang_label": "EN",
        "straits": {"malacca": "Malacca", "hormuz": "Hormuz", "bab_el_mandeb": "Bab el-Mandeb",
                    "suez": "Suez", "cape": "Cape", "gibraltar": "Gibraltar"},
        "series": {"ec": "EC futures", "brent": "Brent", "maersk": "Maersk", "hapag": "Hapag-Lloyd"},
        "dow": ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"],
        "months": ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"],
    },
    "fr": {
        "nav": {"map": "Carte", "data": "Données", "outlook": "Prévisions", "glossary": "Lexique",
                "method": "Méthode", "about": "À propos"},
        "tagline": "Reading the chokepoints",
        "next_forecast": "Prochaine prévision",
        "week": "Sem.",
        "vs_normal": "vs normale",
        "menu": "Menu",
        "skip": "Aller au contenu",
        "preview": "Aperçu du site en construction · lancement le 17 décembre 2026 · les chiffres sont réels, les pages se construisent une par une.",
        "foot_sources": "Sources",
        "foot_sources_txt": "IMF PortWatch · Drewry World Container Index · INE Shanghai via Sina · Yahoo Finance · Kalshi · Polymarket",
        "foot_all_sources": "Toutes les sources et leurs conditions",
        "foot_notice": "Avertissement",
        "foot_notice_txt": "Information uniquement. Pas un conseil d'investissement. Narrows ne propose aucun pari et ne renvoie vers aucune plateforme de paris.",
        "foot_update": "Dernière mise à jour",
        "foot_traffic": "Trafic : données de la semaine",
        "foot_traffic_lag": "PortWatch publie avec quelques jours de retard : rien ici n'est en temps réel.",
        "foot_code": "Code et prévisions verrouillées sur GitHub",
        "foot_by": "Un projet de recherche indépendant d'Ethan Breysse.",
        "lang_other": "en", "lang_other_label": "EN", "lang_label": "FR",
        "straits": {"malacca": "Malacca", "hormuz": "Ormuz", "bab_el_mandeb": "Bab el-Mandeb",
                    "suez": "Suez", "cape": "Cap", "gibraltar": "Gibraltar"},
        "series": {"ec": "Futures EC", "brent": "Brent", "maersk": "Maersk", "hapag": "Hapag-Lloyd"},
        "dow": ["lun.", "mar.", "mer.", "jeu.", "ven.", "sam.", "dim."],
        "months": ["janv.", "févr.", "mars", "avr.", "mai", "juin", "juil.", "août", "sept.", "oct.", "nov.", "déc."],
        "translated": "Version française traduite automatiquement à partir de l'anglais, relue en cas de doute.",
    },
}

PAGES = [  # key, file, template
    ("map", "index.html", "map.html"),
    ("data", "data.html", "data.html"),
    ("outlook", "outlook.html", "outlook.html"),
    ("glossary", "glossary.html", "glossary.html"),
    ("method", "method.html", "method.html"),
    ("about", "about.html", "about.html"),
    ("sources", "sources.html", "sources.html"),
]
STRAIT_ORDER = ["suez", "bab_el_mandeb", "hormuz", "cape", "malacca", "gibraltar"]


# ---------------------------------------------------------------- formatting
def fmt_num(x: float, lang: str, dec: int = 0) -> str:
    s = f"{x:,.{dec}f}"
    if lang == "fr":
        s = s.replace(",", " ").replace(".", ",")
    return s


def fmt_pct(x: float, lang: str, dec: int = 1) -> str:
    x = round(x, dec) + 0.0
    sign = "+" if x > 0 else ("−" if x < 0 else "")
    s = f"{abs(x):.{dec}f}"
    if lang == "fr":
        s = s.replace(".", ",")
    return f"{sign}{s} %"


def fmt_date(d: dt.date, lang: str, with_dow: bool = True) -> str:
    t = T[lang]
    if lang == "fr":
        core = f"{d.day} {t['months'][d.month - 1]}"
        return f"{t['dow'][d.weekday()]} {core}" if with_dow else core
    core = f"{d.day} {t['months'][d.month - 1]}"
    return f"{t['dow'][d.weekday()]} {core}" if with_dow else core


# ---------------------------------------------------------------- data
def read_csv(path: Path) -> list[dict]:
    if not path.exists():
        return []
    with path.open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def last_two(rows: list[dict], series: str) -> tuple[float, float, str] | None:
    vals = [(r["date"], float(r["value"])) for r in rows if r.get("series") == series and r.get("value")]
    vals.sort()
    if len(vals) < 2:
        return None
    return vals[-1][1], vals[-2][1], vals[-1][0]


def load(data_dir: Path) -> dict:
    clean = data_dir / "data" / "clean"
    alerts = json.loads((clean / "alerts_latest.json").read_text(encoding="utf-8"))
    straits = {s["key"]: s for s in alerts["straits"]}
    markets = read_csv(clean / "markets.csv")
    ec = read_csv(clean / "ec_front.csv")
    status = json.loads((data_dir / "data" / "status.json").read_text(encoding="utf-8"))
    out = {"straits": straits, "markets": {}, "status": status}
    for key, series in [("brent", "brent_usd_bbl"), ("maersk", "maersk_b_dkk"), ("hapag", "hapag_lloyd_eur")]:
        v = last_two(markets, series)
        if v:
            out["markets"][key] = v
    if len(ec) >= 2:
        a, b = ec[-1], ec[-2]
        if a.get("front_contract") == b.get("front_contract"):
            out["markets"]["ec"] = (float(a["front_settle"]), float(b["front_settle"]), a["date"])
        else:
            out["markets"]["ec"] = (float(a["front_settle"]), float(a["front_settle"]), a["date"])
    return out


def traffic_state(gap: float, level: str) -> str:
    """Charte VF: below normal = red, normal = grey, above normal = ink."""
    if level == "green":
        return "normal"
    return "below" if gap < 0 else "above"


def ticker_items(d: dict, lang: str) -> list[dict]:
    t = T[lang]
    items = []
    for k in STRAIT_ORDER:
        s = d["straits"].get(k)
        if not s:
            continue
        state = traffic_state(s["gap_pct"], s["level"])
        icon = {"below": "▼", "normal": "●", "above": "▲"}[state]
        cls = {"below": "s-up", "normal": "s-normal", "above": "s-ink"}[state]
        items.append({"k": t["straits"][k], "v": fmt_num(s["n_total"], lang, 1) + "/j" if lang == "fr" else fmt_num(s["n_total"], lang, 1) + "/day",
                      "c": f"{icon} {fmt_pct(s['gap_pct'], lang, 0)} {t['vs_normal']}", "cls": cls})
    for k, dec, buyer_price in [("ec", 0, True), ("brent", 2, True), ("maersk", 0, False), ("hapag", 2, False)]:
        m = d["markets"].get(k)
        if not m:
            continue
        last, prev, _ = m
        chg = 100 * (last / prev - 1) if prev else 0.0
        if abs(chg) < 0.05:
            icon, cls = "●", "s-normal"
        elif buyer_price:  # a price a buyer pays: red = dearer, green = cheaper
            icon, cls = ("▲", "s-up") if chg > 0 else ("▼", "s-down")
        else:  # equities are context, never a signal: grey arrows
            icon, cls = ("▲" if chg > 0 else "▼"), "s-normal"
        items.append({"k": t["series"][k], "v": fmt_num(last, lang, dec), "c": f"{icon} {fmt_pct(chg, lang, 1)}", "cls": cls})
    return items


def next_forecast(today: dt.date) -> dt.date:
    d = max(today, LAUNCH_FIRST_FORECAST)
    while d.weekday() != 4:
        d += dt.timedelta(days=1)
    return d


# ---------------------------------------------------------------- build
def build(data_dir: Path, out: Path, today: dt.date | None = None) -> None:
    today = today or dt.date.today()
    d = load(data_dir)
    env = Environment(loader=FileSystemLoader(ROOT / "templates"), autoescape=select_autoescape(["html"]),
                      trim_blocks=True, lstrip_blocks=True)
    any_strait = next(iter(d["straits"].values()))
    week_end = dt.date.fromisoformat(any_strait["week_end"])
    last_run = d["status"].get("_last_run", "")
    try:
        lr = dt.datetime.fromisoformat(last_run.replace("Z", "+00:00"))
    except ValueError:
        lr = None
    if out.exists():
        shutil.rmtree(out)
    for lang in ("en", "fr"):
        t = T[lang]
        base = out if lang == "en" else out / "fr"
        base.mkdir(parents=True, exist_ok=True)
        iso = today.isocalendar()
        ctx = {
            "lang": lang, "t": t,
            "ticker": ticker_items(d, lang),
            "ticker_week": f"{t['week']} {iso[1]} · {fmt_date(today, lang)}".upper(),
            "next_forecast": fmt_date(next_forecast(today), lang) + (f" {next_forecast(today).year}" if next_forecast(today).year != today.year else ""),
            "traffic_week": f"{any_strait['iso_week']} ({fmt_date(week_end, lang, False)})",
            "last_update": (fmt_date(lr.date(), lang) + lr.strftime(" %H:%M UTC")) if lr else "",
            "pages": PAGES,
            "files": {k: f for k, f, _ in PAGES},
            "other_prefix": "fr/" if lang == "en" else "../",
            "L": (lambda en, fr, _l=lang: fr if _l == "fr" else en),
            "straits": [dict(d["straits"][k], name=t["straits"][k], state=traffic_state(d["straits"][k]["gap_pct"], d["straits"][k]["level"]),
                             gap_txt=fmt_pct(d["straits"][k]["gap_pct"], lang, 0), n_txt=fmt_num(d["straits"][k]["n_total"], lang, 1))
                        for k in STRAIT_ORDER if k in d["straits"]],
        }
        for key, fname, tpl in PAGES:
            html = env.get_template(tpl).render(page=key, file=fname, **ctx)
            (base / fname).write_text(html, encoding="utf-8")
    print(f"built {len(PAGES)} pages x 2 languages into {out}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", type=Path, required=True, help="path to a checkout of readingthenarrows/Narrows")
    ap.add_argument("--out", type=Path, default=ROOT / "preview")
    a = ap.parse_args()
    build(a.data.resolve(), a.out.resolve())

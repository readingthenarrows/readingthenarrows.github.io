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
        "corridors": {"red_sea_suez": "Red Sea–Suez", "cape": "Cape of Good Hope", "gulf_hormuz": "Gulf–Hormuz"},
        "corridor_role": {"red_sea_suez": "Direct route", "cape": "Detour around Africa", "gulf_hormuz": "Oil and gas"},
        "state": {"below": "Below normal", "normal": "Normal", "above": "Above normal"},
        "level": {"red": "Red alert", "orange": "Orange alert", "green": "No alert"},
        "since_week": "since week",
        "level_short": {"red": "Red", "orange": "Orange", "green": "None"},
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
        "corridors": {"red_sea_suez": "Mer Rouge–Suez", "cape": "Cap de Bonne-Espérance", "gulf_hormuz": "Golfe–Ormuz"},
        "corridor_role": {"red_sea_suez": "Route directe", "cape": "Contournement de l'Afrique", "gulf_hormuz": "Pétrole et gaz"},
        "state": {"below": "Sous la normale", "normal": "Normal", "above": "Au-dessus de la normale"},
        "level": {"red": "Alerte rouge", "orange": "Alerte orange", "green": "Pas d'alerte"},
        "since_week": "depuis la semaine",
        "level_short": {"red": "Rouge", "orange": "Orange", "green": "Aucune"},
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
# Corridors (note de cadrage): Malacca is the common entry and never sets a corridor's light.
CORRIDORS = {"red_sea_suez": ["bab_el_mandeb", "suez", "gibraltar"], "cape": ["cape"], "gulf_hormuz": ["hormuz"]}
SEVERITY = {"green": 0, "orange": 1, "red": 2}
# Map positions (lon, lat) and label placement (dx, dy, anchor) in screen pixels
GEO = {"malacca": (100.3, 3.2, -12, 22, "end"), "hormuz": (56.4, 26.5, 12, -10, "start"),
       "bab_el_mandeb": (43.4, 12.6, 12, 16, "start"), "suez": (32.4, 30.3, -12, -12, "end"),
       "cape": (18.6, -34.8, 12, 18, "start"), "gibraltar": (-5.6, 35.95, -12, 22, "end")}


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


def streak_start(rows: list[dict], key: str) -> dt.date | None:
    """Week-end date of the first week in the current run of orange/red weeks for a strait."""
    mine = sorted((r for r in rows if r["key"] == key), key=lambda r: r["week_end"])
    start = None
    sign = (float(mine[-1]["gap_pct"]) > 0) if mine else None
    for r in reversed(mine):  # same direction, outside the usual range, without a break
        if r["level"] == "green" or (float(r["gap_pct"]) > 0) != sign:
            break
        start = r
    return dt.date.fromisoformat(start["week_end"]) if start else None


def corridor_view(d: dict, lang: str) -> list[dict]:
    t, out = T[lang], []
    for c, keys in CORRIDORS.items():
        ss = [d["straits"][k] for k in keys if k in d["straits"]]
        if not ss:
            continue
        w = max(ss, key=lambda s: (SEVERITY[s["level"]], abs(s["gap_pct"])))
        state = traffic_state(w["gap_pct"], w["level"])
        out.append({"key": c, "name": t["corridors"][c], "role": t["corridor_role"][c], "state": state,
                    "state_txt": t["state"][state], "level": w["level"], "level_txt": t["level"][w["level"]],
                    "driver": t["straits"][w["key"]], "gap_txt": fmt_pct(w["gap_pct"], lang, 0),
                    "straits": ", ".join(t["straits"][k] for k in keys)})
    return out


def alert_view(d: dict, rows: list[dict], lang: str) -> list[dict]:
    t, out = T[lang], []
    for k in STRAIT_ORDER:
        s = d["straits"].get(k)
        if not s or s["level"] == "green":
            continue
        state = traffic_state(s["gap_pct"], s["level"])
        out.append({"key": k, "name": t["straits"][k], "state": state, "gap_txt": fmt_pct(s["gap_pct"], lang, 0),
                    "level": s["level"], "level_txt": t["level"][s["level"]], "level_short": t["level_short"][s["level"]],
                    "since": (lambda dd: f"{t['months'][dd.month - 1]} {dd.year}" if dd else "")(streak_start(rows, k)),
                    "sev": (SEVERITY[s["level"]], abs(s["gap_pct"]))})
    return sorted(out, key=lambda a: a["sev"], reverse=True)


CORRIDOR_OF = {"bab_el_mandeb": "red_sea_suez", "suez": "red_sea_suez", "gibraltar": "red_sea_suez",
               "cape": "cape", "hormuz": "gulf_hormuz", "malacca": None}


def history(rows: list[dict], key: str, n: int = 26) -> list[dict]:
    mine = sorted((r for r in rows if r["key"] == key), key=lambda r: r["week_end"])[-n:]
    return [{"w": int(r["iso_week"]), "d": r["week_end"], "v": float(r["n_total"]), "nl": float(r["normal"])} for r in mine]


def map_payload(d: dict, lang: str, rows: list[dict] | None = None) -> dict:
    t = T[lang]
    rows = rows or []
    pts = []
    for k, (lon, lat, dx, dy, anchor) in GEO.items():
        s = d["straits"].get(k)
        if not s:
            continue
        state = traffic_state(s["gap_pct"], s["level"])
        opt = lambda v: fmt_pct(v, lang, 0) if v not in (None, "") else "—"
        pts.append({"key": k, "name": t["straits"][k], "lon": lon, "lat": lat, "dx": dx, "dy": dy, "anchor": anchor,
                    "n": s["n_total"], "normal": s["normal"], "state": state, "signal": s["level"] != "green",
                    "level": s["level"], "level_txt": t["level"][s["level"]], "state_txt": t["state"][state],
                    "corridor": t["corridors"].get(CORRIDOR_OF[k]) if CORRIDOR_OF[k] else L_(lang, "Common entry to all three corridors", "Entrée commune aux trois corridors"),
                    "gap": fmt_pct(s["gap_pct"], lang, 0), "n_txt": fmt_num(s["n_total"], lang, 1),
                    "normal_txt": fmt_num(s["normal"], lang, 1), "box_txt": fmt_num(s["n_container"], lang, 1),
                    "wk": opt(s.get("gap_prev_week_pct")), "yr": opt(s.get("gap_prev_year_pct")),
                    "hist": history(rows, k)})
    return {"straits": pts, "lang": lang,
            "ports": [{"name": "Shanghai", "lon": 121.5, "lat": 31.2}, {"name": "Rotterdam", "lon": 4.1, "lat": 51.95},
                      {"name": L_(lang, "Genoa", "Gênes"), "lon": 8.9, "lat": 44.4}],
            "week": T[lang]["week"], "notes": [],
            "seas": [{"n": L_(lang, "INDIAN OCEAN", "OCÉAN INDIEN"), "lon": 78, "lat": -18}, {"n": L_(lang, "ATLANTIC", "ATLANTIQUE"), "lon": -13.5, "lat": 47.2},
                     {"n": L_(lang, "MEDITERRANEAN", "MÉDITERRANÉE"), "lon": 18.5, "lat": 34.2, "zoom": 1.6}, {"n": L_(lang, "ARABIAN SEA", "MER D'ARABIE"), "lon": 64, "lat": 7.5, "zoom": 1.6},
                     {"n": L_(lang, "BAY OF BENGAL", "GOLFE DU BENGALE"), "lon": 88.5, "lat": 15, "zoom": 1.6}, {"n": L_(lang, "SOUTH CHINA SEA", "MER DE CHINE MÉR."), "lon": 113, "lat": 12.5, "zoom": 1.6},
                     {"n": L_(lang, "RED SEA", "MER ROUGE"), "lon": 38.2, "lat": 21.5, "small": True}],
            "views": {"all": [-22, -41, 136, 58], "red_sea_suez": [24, 8, 52, 34], "gulf_hormuz": [46, 20, 64, 31], "cape": [5, -40, 40, -18]},
            "txt": {"ships": L_(lang, "ships/day", "navires/jour"), "vs": L_(lang, "vs normal", "vs normale"),
                    "kpi_ships": L_(lang, "Ships / day", "Navires / jour"), "kpi_normal": L_(lang, "Normal week", "Semaine normale"),
                    "kpi_gap": L_(lang, "vs normal", "vs normale"), "kpi_wk": L_(lang, "vs last week", "vs semaine préc."),
                    "kpi_yr": L_(lang, "vs last year", "vs l'an dernier"), "kpi_box": L_(lang, "Container ships / day", "Porte-conteneurs / jour"),
                    "hist": L_(lang, "Last 26 weeks · ships per day", "26 dernières semaines · navires par jour"),
                    "hist_leg": L_(lang, "this year", "cette année"), "hist_norm": L_(lang, "normal", "normale"),
                    "below": L_(lang, "below", "sous"), "above": L_(lang, "above", "au-dessus de"),
                    "plain": L_(lang, "{name} saw {n} ships a day in week {w}, {gap} against a normal week.", "{name} a vu passer {n} navires par jour en semaine {w}, soit {gap} par rapport à une semaine normale."),
                    "plain_lbl": L_(lang, "IN PLAIN WORDS", "EN CLAIR"), "close": L_(lang, "Close", "Fermer"),
                    "corridor_page": L_(lang, "Corridor data", "Données du corridor"), "src": "IMF PortWatch",
                    "hint": L_(lang, "Click a chokepoint for its detail · drag to move · Ctrl + scroll or pinch to zoom", "Cliquer sur un détroit pour son détail · glisser pour déplacer · Ctrl + molette ou pincer pour zoomer")},
            "aria": L_(lang, "Map of the six chokepoints and the Asia–Europe lanes", "Carte des six détroits et des routes Asie–Europe")}


def L_(lang: str, en: str, fr: str) -> str:
    return fr if lang == "fr" else en


def next_forecast(today: dt.date) -> dt.date:
    d = max(today, LAUNCH_FIRST_FORECAST)
    while d.weekday() != 4:
        d += dt.timedelta(days=1)
    return d


# ---------------------------------------------------------------- build
def build(data_dir: Path, out: Path, today: dt.date | None = None) -> None:
    today = today or dt.date.today()
    d = load(data_dir)
    alert_rows = read_csv(data_dir / "data" / "clean" / "alerts.csv")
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
            "ticker_week": (f"{t['week']} {(lr.date() if lr else today).isocalendar()[1]}" + (lr.strftime(" · %H:%M UTC") if lr else "")).upper(),
            "next_forecast": fmt_date(next_forecast(today), lang) + (f" {next_forecast(today).year}" if next_forecast(today).year != today.year else ""),
            "traffic_week": f"{any_strait['iso_week']} ({fmt_date(week_end, lang, False)})",
            "last_update": (fmt_date(lr.date(), lang) + lr.strftime(" %H:%M UTC")) if lr else "",
            "pages": PAGES,
            "files": {k: f for k, f, _ in PAGES},
            "other_prefix": "fr/" if lang == "en" else "../",
            "corridors": corridor_view(d, lang),
            "alerts": alert_view(d, alert_rows, lang),
            "map_json": json.dumps(map_payload(d, lang, alert_rows), ensure_ascii=False).replace("</", "<\\/"),
            "L": (lambda en, fr, _l=lang: fr if _l == "fr" else en),
            "straits": [dict(d["straits"][k], key=k, name=t["straits"][k], state=traffic_state(d["straits"][k]["gap_pct"], d["straits"][k]["level"]),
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

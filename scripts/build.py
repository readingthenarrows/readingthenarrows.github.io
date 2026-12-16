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
import gzip
import re
import datetime as dt
import json
import shutil
from pathlib import Path

import sys
sys.path.insert(0, str(Path(__file__).resolve().parent))
from outlook import traffic_live, current_bets, forecast_slots, live_forecasts, monthly_bars, perf_periods, score_history  # noqa: E402
from xlsx_export import export as xlsx_export  # noqa: E402
from method import method_view  # noqa: E402
from official import config as record_config, current_rows, official_view, status as record_status  # noqa: E402
from jinja2 import Environment, FileSystemLoader, select_autoescape

ROOT = Path(__file__).resolve().parents[1]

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
        "foot_sources": "Sources",
        "foot_sources_txt": "IMF PortWatch · Drewry World Container Index · INE Shanghai via Sina · Yahoo Finance · Kalshi · Polymarket",
        "foot_all_sources": "All sources and their terms",
        "foot_notice": "Notice",
        "foot_notice_txt": "Information only. Not investment advice. Narrows offers no betting and links to no betting platform.",
        "foot_update": "Updated",
        "foot_traffic": "Traffic data: week",
        "foot_traffic_lag": "Each new PortWatch release is added automatically.",
        "foot_code": "Code and locked forecasts on GitHub",
        "foot_by": "An independent project by a supply chain student.",
        "lang_other": "fr", "lang_other_label": "FR", "lang_label": "EN",
        "straits": {"malacca": "Malacca", "hormuz": "Hormuz", "bab_el_mandeb": "Bab el-Mandeb",
                    "suez": "Suez", "cape": "Cape", "gibraltar": "Gibraltar"},
        "series": {"ec": "EC futures", "brent": "Brent", "maersk": "Maersk", "hapag": "Hapag-Lloyd",
                   "shanghai_rotterdam": "WCI Shanghai–Rotterdam", "shanghai_genoa": "WCI Shanghai–Genoa", "composite": "WCI composite"},
        "corridors": {"red_sea_suez": "Suez route", "cape": "Cape route", "gulf_hormuz": "Gulf route", "asia": "Asian ports", "europe": "North Europe ports"},
        "corridor_role": {"red_sea_suez": "The shortest way, through the Red Sea and the Suez Canal", "cape": "The detour around Africa, about 8 days longer", "gulf_hormuz": "Oil and gas from the Gulf, through Hormuz"},
        "state": {"below": "Below normal", "normal": "Normal", "above": "Above normal"},
        "level": {"red": "Strong gap", "orange": "Marked gap", "green": "Usual range"},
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
        "vs_normal": "par rapport à la normale",
        "menu": "Menu",
        "skip": "Aller au contenu",
        "foot_sources": "Sources",
        "foot_sources_txt": "IMF PortWatch · Drewry World Container Index · INE Shanghai via Sina · Yahoo Finance · Kalshi · Polymarket",
        "foot_all_sources": "Toutes les sources et leurs conditions",
        "foot_notice": "Avertissement",
        "foot_notice_txt": "Information uniquement. Pas un conseil d’investissement. Narrows ne propose aucun pari et ne renvoie vers aucune plateforme de paris.",
        "foot_update": "Mis à jour",
        "foot_traffic": "Trafic : données de la semaine",
        "foot_traffic_lag": "Chaque nouvelle publication de PortWatch est ajoutée automatiquement.",
        "foot_code": "Code et prévisions verrouillées sur GitHub",
        "foot_by": "Un projet indépendant d’un étudiant en supply chain.",
        "lang_other": "en", "lang_other_label": "EN", "lang_label": "FR",
        "straits": {"malacca": "Malacca", "hormuz": "Ormuz", "bab_el_mandeb": "Bab el-Mandeb",
                    "suez": "Suez", "cape": "Cap", "gibraltar": "Gibraltar"},
        "series": {"ec": "Contrats à terme EC", "brent": "Brent", "maersk": "Maersk", "hapag": "Hapag-Lloyd",
                   "shanghai_rotterdam": "WCI Shanghai–Rotterdam", "shanghai_genoa": "WCI Shanghai–Gênes", "composite": "WCI composite"},
        "corridors": {"red_sea_suez": "Route de Suez", "cape": "Route du Cap", "gulf_hormuz": "Route du Golfe", "asia": "Ports d’Asie", "europe": "Ports d’Europe du Nord"},
        "corridor_role": {"red_sea_suez": "La plus courte, par la mer Rouge et le canal de Suez", "cape": "Le détour par l’Afrique, environ 8 jours de plus", "gulf_hormuz": "Le pétrole et le gaz du Golfe, par Ormuz"},
        "state": {"below": "Sous la normale", "normal": "Normal", "above": "Au-dessus de la normale"},
        "level": {"red": "Écart fort", "orange": "Écart marqué", "green": "Écart habituel"},
        "since_week": "depuis la semaine",
        "level_short": {"red": "Rouge", "orange": "Orange", "green": "Aucune"},
        "dow": ["lun.", "mar.", "mer.", "jeu.", "ven.", "sam.", "dim."],
        "months": ["janv.", "févr.", "mars", "avr.", "mai", "juin", "juil.", "août", "sept.", "oct.", "nov.", "déc."],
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
    ("notes", "notes.html", "notes.html"),
]
STRAIT_ORDER = ["suez", "bab_el_mandeb", "hormuz", "cape", "malacca", "gibraltar"]
# Corridors (note de cadrage): Malacca is the common entry and never sets a corridor's light.
CORRIDORS = {"red_sea_suez": ["bab_el_mandeb", "suez", "gibraltar"], "cape": ["cape"], "gulf_hormuz": ["hormuz"]}
SEVERITY = {"green": 0, "orange": 1, "red": 2}
# Map positions (lon, lat) and label placement (dx, dy, anchor) in screen pixels
GEO = {"malacca": (100.9, 2.75, -10, 18, "end"), "hormuz": (56.45, 26.5, 10, -10, "start"),
       "bab_el_mandeb": (43.45, 12.6, -10, 16, "end"), "suez": (32.32, 30.55, -10, -8, "end"),
       "cape": (18.47, -34.42, -10, 16, "end"), "gibraltar": (-5.6, 35.95, -10, 16, "end")}
PORTS = [  # name, lon, lat, min zoom (None = always), label side, dy. Zoom tiers follow 2025 container port calls (IMF PortWatch, data/clean/port_ranking.csv in Narrows).
    ("Shanghai", 121.5, 31.23, None, "r", 0), ("Singapore", 103.82, 1.27, None, "r", 12), ("Rotterdam", 4.05, 51.95, None, "l", -4),
    ("Genoa|Gênes", 8.93, 44.41, None, "r", -2), ("Hong Kong", 114.17, 22.29, 1.6, "r", 6), ("Ningbo", 121.85, 29.87, 1.6, "r", 8),
    ("Busan", 129.04, 35.1, 1.6, "r", 0), ("Shenzhen", 114.05, 22.5, 1.6, "l", 0), ("Qingdao", 120.32, 36.07, 1.6, "r", 0),
    ("Port Klang", 101.36, 3.0, 1.6, "l", 0), ("Jebel Ali", 55.03, 25.01, 1.6, "l", 10), ("Antwerp|Anvers", 4.4, 51.23, 1.6, "r", 8),
    ("Tanjung Pelepas", 103.55, 1.36, 1.6, "l", 12), ("Hamburg|Hambourg", 9.97, 53.55, 1.6, "r", 0), ("Tanger Med", -5.5, 35.88, 2.2, "r", 12),
    ("Colombo", 79.85, 6.94, 2.2, "l", 0), ("Algeciras|Algésiras", -5.44, 36.13, 2.2, "l", 10), ("Valencia|Valence", -0.32, 39.44, 2.2, "l", 0),
    ("Bremerhaven", 8.57, 53.55, 2.2, "l", -8), ("Ambarli", 28.68, 40.97, 2.2, "r", 0), ("Piraeus|Le Pirée", 23.62, 37.94, 2.2, "r", 0),
    ("Barcelona|Barcelone", 2.17, 41.35, 2.2, "r", 0), ("Le Havre", 0.11, 49.48, 2.2, "l", 0), ("Jeddah|Djeddah", 39.17, 21.48, 2.2, "r", 0),
    ("Gioia Tauro", 15.9, 38.44, 2.8, "r", 0), ("Mersin", 34.64, 36.8, 2.8, "r", 0), ("London Gateway", 0.48, 51.5, 2.8, "l", 6),
    ("Southampton", -1.4, 50.9, 2.8, "l", 0), ("Leixões", -8.7, 41.18, 2.8, "l", 0), ("Gdansk|Gdańsk", 18.67, 54.4, 2.8, "r", 0),
    ("Felixstowe", 1.35, 51.96, 2.8, "l", -8), ("Dammam", 50.2, 26.5, 2.8, "l", 0), ("Zeebrugge", 3.2, 51.33, 2.8, "l", 8),
    ("Sines", -8.87, 37.95, 2.8, "l", 0), ("Durban", 31.03, -29.87, 3.6, "r", 0), ("Wilhelmshaven", 8.15, 53.52, 3.6, "l", 6),
    ("Livorno", 10.3, 43.55, 3.6, "l", 0), ("Aarhus", 10.22, 56.15, 3.6, "r", 0), ("Gothenburg|Göteborg", 11.9, 57.7, 3.6, "r", 0),
    ("La Spezia", 9.83, 44.1, 3.6, "l", 0), ("Koper", 13.73, 45.55, 3.6, "r", 10), ("Trieste", 13.77, 45.65, 3.6, "r", 0),
    ("Constanța", 28.65, 44.17, 3.6, "r", 0), ("Bilbao", -3.05, 43.35, 3.6, "l", 0), ("Dunkirk|Dunkerque", 2.37, 51.05, 3.6, "l", 10),
    ("Port Said", 32.3, 31.26, 3.6, "l", 0), ("Marseille-Fos", 4.87, 43.4, 3.6, "r", 8),
]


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
    return f"{sign}{s}" + ("\u00a0%" if lang == "fr" else "%")


def fmt_date(d: dt.date, lang: str, with_dow: bool = True) -> str:
    t = T[lang]
    if lang == "fr":
        core = f"{'1er' if d.day == 1 else d.day} {t['months'][d.month - 1]}"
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


def load_drewry(private: Path | None) -> dict:
    """Last two weekly values per Drewry WCI route, from the private data repository (optional)."""
    if not private:
        return {}
    rows = read_csv(private / "data" / "clean" / "drewry_wci.csv")
    out = {}
    for route in ("shanghai_rotterdam", "shanghai_genoa", "composite"):
        v = sorted((r["date"], float(r["usd_per_40ft"])) for r in rows if r.get("route") == route and r.get("usd_per_40ft"))
        if len(v) >= 2:
            out[route] = (v[-1][1], v[-2][1], v[-1][0])
    return out


def drewry_history(private: Path | None) -> dict:
    """{route: {date: dollars}}: a forecast card starts from the price of its own week, not from the latest one."""
    out: dict = {}
    for r in read_csv(private / "data" / "clean" / "drewry_wci.csv") if private else []:
        if r.get("route") in ("shanghai_rotterdam", "shanghai_genoa") and r.get("usd_per_40ft"):
            out.setdefault(r["route"], {})[r["date"][:10]] = float(r["usd_per_40ft"])
    return out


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
    for k, (last, prev, _) in d.get("drewry", {}).items():  # freight first: a price a buyer pays
        chg = 100 * (last / prev - 1) if prev else 0.0
        icon, cls = ("\u25cf", "s-normal") if abs(chg) < 0.05 else (("\u25b2", "s-up") if chg > 0 else ("\u25bc", "s-down"))
        items.append({"k": t["series"][k], "v": (fmt_num(last, lang, 0) + "\u00a0$") if lang == "fr" else ("$" + fmt_num(last, lang, 0)), "c": f"{icon} {fmt_pct(chg, lang, 1)}", "cls": cls})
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


CORRIDOR_OF = {"bab_el_mandeb": "red_sea_suez", "suez": "red_sea_suez", "gibraltar": "red_sea_suez",
               "cape": "cape", "hormuz": "gulf_hormuz", "malacca": None}


def alert_view(d: dict, rows: list[dict], lang: str) -> list[dict]:
    t, out = T[lang], []
    for k in STRAIT_ORDER:
        s = d["straits"].get(k)
        if not s:
            continue
        state = traffic_state(s["gap_pct"], s["level"])
        ck = CORRIDOR_OF.get(k)
        out.append({"key": k, "name": t["straits"][k], "state": state, "gap_txt": fmt_pct(s["gap_pct"], lang, 0),
                    "n_txt": fmt_num(s["n_total"], lang, 1), "normal_txt": fmt_num(s["normal"], lang, 1), "gap": s["gap_pct"],
                    "corridor": t["corridors"][ck] if ck else L_(lang, "All routes", "Toutes les routes"),
                    "level": s["level"], "level_txt": t["level"][s["level"]], "level_short": t["level_short"][s["level"]],
                    "since": (lambda dd: f"{t['months'][dd.month - 1]} {dd.year}" if dd else "\u2014")(streak_start(rows, k)),
                    "sev": (SEVERITY[s["level"]], abs(s["gap_pct"])),
                    "w_now": round(100 * s["n_total"] / max(s["n_total"], s["normal"]), 1), "w_norm": round(100 * s["normal"] / max(s["n_total"], s["normal"]), 1)})
    return sorted(out, key=lambda a: a["sev"], reverse=True)


GTERMS = {"wci": (["WCI"], ["WCI"]), "spot-rate": (["spot"], ["spot"]), "normal-week": (["normal week"], ["semaine normale"]),
          "rps": (["RPS"], ["RPS"]), "cape-share": (["Cape share"], ["part du Cap"]), "ec-futures": (["EC futures"], ["contrat EC"]),
          "prediction-market": (["prediction market"], ["marché de prédiction"]), "feu": (["40-foot"], ["40 pieds"])}


def gtips(gl: list[dict], lang: str, up: str) -> str:
    by = {g["id"]: g for g in gl if g["status"] == "live"}
    out = []
    for gid, (en, fr) in GTERMS.items():
        g = by.get(gid)
        if not g:
            continue
        lv = g.get("live") or {}
        out.append({"t": (fr if lang == "fr" else en)[0], "n": g["name"], "s": g.get("short", ""), "v": lv.get("value", ""), "c": lv.get("chg", ""), "u": g["url"]})
    return json.dumps(out, ensure_ascii=False).replace("</", "<\\/")


TRANSIT = {"max": 35, "routes": [{"key": "rotterdam", "suez": 27, "cape": 35}, {"key": "genoa", "suez": 23, "cape": 35}]}  # days at sea, no port calls


def _day_span(a: dt.date, b: dt.date, lang: str) -> str:
    """'30 nov. – 6 déc.' : the days a weekly traffic reading covers."""
    return f"du {fmt_date(a, lang, False)} au {fmt_date(b, lang, False)}" if lang == "fr" else f"{fmt_date(a, lang, False)} – {fmt_date(b, lang, False)}"


def buyer_view(d: dict, lang: str, rows: list[dict], today: dt.date) -> dict:
    """Three short lines for a buyer (price, risk, lead time), computed from the latest data. A reading, not advice."""
    fc = {(r["target"], int(r["h"])): r for r in rows}  # logged values when the forecast is locked
    out = []
    r1 = fc.get(("shanghai_rotterdam", 1))
    any_s = next(iter(d["straits"].values()))
    wend = dt.date.fromisoformat(any_s["week_end"])
    span = _day_span(wend - dt.timedelta(days=6), wend, lang)
    pc = lambda x: fmt_pct(100 * x, lang, 0).lstrip("+")
    if r1:
        pu, pd_, ps = float(r1["p_up"]), float(r1["p_down"]), float(r1["p_stable"])
        tdate = fmt_date(dt.date.fromisoformat(r1["target_week"]), lang, False)
        if dt.date.fromisoformat(r1["target_week"]) < today:
            out.append({"k": "price", "icon": "●", "cls": "flat",
                        "h": L_(lang, "Price: no forecast running this week", "Prix : pas de prévision en cours cette semaine"),
                        "t": L_(lang, f"The latest one-week forecast ended on {tdate}. Wait for the next one before reading a direction.",
                                f"La dernière prévision à une semaine s’arrêtait au {tdate}. Attendez la suivante avant d’y lire une direction.")})
        elif pu >= .5:
            out.append({"k": "price", "icon": "▲", "cls": "up",
                        "h": L_(lang, "A spot quote about to expire? Compare it with a firm option", "Un devis spot arrive à échéance ? Comparez-le à une option ferme"),
                        "t": L_(lang, f"The model puts the probability of a rise by {tdate} at {pc(pu)} (stable {pc(ps)}, fall {pc(pd_)}). Weigh that against how much room your delivery date leaves.",
                                f"Le modèle estime à {pc(pu)} la probabilité d’une hausse d’ici le {tdate} (stable {pc(ps)}, baisse {pc(pd_)}). À mettre en balance avec la marge dont vous disposez sur la date de livraison.")})
        elif pd_ >= .5:
            out.append({"k": "price", "icon": "▼", "cls": "down",
                        "h": L_(lang, "If the delivery date allows, waiting can make sense", "Si la date de livraison le permet, attendre peut se justifier"),
                        "t": L_(lang, f"The model puts a fall at {pc(pd_)} by {tdate} (stable {pc(ps)}, rise {pc(pu)}).",
                                f"Le modèle estime la baisse à {pc(pd_)} d’ici le {tdate} (stable {pc(ps)}, hausse {pc(pu)}).")})
        else:
            top = max((("up", pu), ("down", pd_), ("stable", ps)), key=lambda x: x[1])
            name = {"up": L_(lang, "a rise", "la hausse"), "down": L_(lang, "a fall", "la baisse"), "stable": L_(lang, "stability", "la stabilité")}[top[0]]
            out.append({"k": "price", "icon": "=", "cls": "flat",
                        "h": L_(lang, "No clear direction in the forecast", "Pas de direction nette dans la prévision"),
                        "t": L_(lang, f"{name.capitalize()} is the most likely outcome by {tdate} ({pc(top[1])}), without a majority.",
                                f"{name.capitalize()} est l’issue la plus probable d’ici le {tdate} ({pc(top[1])}), sans majorité.")})
    bab = d["straits"].get("bab_el_mandeb")
    if bab and bab["gap_pct"] < -25:
        out.append({"k": "risk", "icon": "!", "cls": "risk",
                    "h": L_(lang, "Ask your forwarder which route the booking really uses", "Demandez à votre transitaire l’itinéraire réellement prévu"),
                    "t": L_(lang, f"Bab el-Mandeb: {fmt_pct(bab['gap_pct'], lang, 0)} passages against a normal week (week {span}).", f"Bab el-Mandeb : {fmt_pct(bab['gap_pct'], lang, 0)} de passages face à une semaine normale (semaine {span}).")})
    else:
        out.append({"k": "risk", "icon": "●", "cls": "flat", "h": L_(lang, "No sign of a Red Sea disruption", "Pas de signe de perturbation en mer Rouge"),
                    "t": L_(lang, f"Bab el-Mandeb traffic is close to a normal week (week {span}).", f"Le trafic à Bab el-Mandeb est proche d’une semaine normale (semaine {span}).")})
    c, su = d["straits"].get("cape"), d["straits"].get("suez")
    share = 100 * c["n_total"] / (c["n_total"] + su["n_total"]) if c and su else None
    tr = {r["key"]: r["cape"] - r["suez"] for r in TRANSIT["routes"]}
    if share and share > 55:
        out.append({"k": "lead", "icon": "⏱\ufe0e", "cls": "ink", "h": L_(lang, "Check the route behind your quote before adding delay", "Vérifiez l’itinéraire du devis avant d’ajouter du délai"),
                    "t": L_(lang, f"If the quote still assumes Suez, allow about {tr['rotterdam']} more days at sea to Rotterdam or {tr['genoa']} to Genoa should the ship go round the Cape. If it already goes by the Cape, do not add them again. The Cape carries {fmt_num(share, lang, 0)}% of the passages counted at the Cape and Suez.",
                            f"Si le devis repose encore sur Suez, prévoyez environ {tr['rotterdam']} jours de mer en plus vers Rotterdam, {tr['genoa']} vers Gênes, en cas de détour par le Cap. S’il passe déjà par le Cap, ne les ajoutez pas une seconde fois. Le Cap représente {fmt_num(share, lang, 0)} % des passages comptés au Cap et à Suez.")})
    else:
        out.append({"k": "lead", "icon": "⏱\ufe0e", "cls": "ink", "h": L_(lang, "Lead times close to normal", "Délais proches de la normale"),
                    "t": L_(lang, "Most counted passages go through Suez again.", "La plupart des passages comptés se font de nouveau par Suez.")})
    wk = None
    if r1:
        k = max(("p_up", "p_stable", "p_down"), key=lambda c_: float(r1[c_]))
        tgt = dt.date.fromisoformat(r1["target_week"])
        wk = {"pct": fmt_pct(100 * float(r1[k]), lang, 0).lstrip("+"), "date": fmt_date(tgt, lang, False), "date_full": f"{fmt_date(tgt, lang, False)} {tgt.year}",
              "of": {"p_up": L_(lang, f"Probability of a rise of more than {float(r1['band_pct']):g}%", f"Probabilité d’une hausse supérieure à {float(r1['band_pct']):g}".replace(".", ",") + " %"), "p_down": L_(lang, f"Probability of a fall of more than {float(r1['band_pct']):g}%", f"Probabilité d’une baisse supérieure à {float(r1['band_pct']):g}".replace(".", ",") + " %"), "p_stable": L_(lang, "Probability of stability", "Probabilité de stabilité")}[k],
              "cls": {"p_up": "up", "p_down": "down", "p_stable": "flat"}[k], "top": k, "expired": tgt < today, "st": record_status(lang, r1)}
    return {"rows": out, "week": wk, "span": span}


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
                    "corridor": t["corridors"].get(CORRIDOR_OF[k]) if CORRIDOR_OF[k] else L_(lang, "All routes", "Toutes les routes"),
                    "gap": fmt_pct(s["gap_pct"], lang, 0), "n_txt": fmt_num(s["n_total"], lang, 1),
                    "normal_txt": fmt_num(s["normal"], lang, 1), "box_txt": fmt_num(s["n_container"], lang, 1),
                    "wk": opt(s.get("gap_prev_week_pct")), "yr": opt(s.get("gap_prev_year_pct")),
                    "hist": history(rows, k)})
    routes = {c["key"]: c["state"] for c in corridor_view(d, lang)}
    return {"straits": pts, "lang": lang, "routes": routes,
            "ports": [{"name": (n.split("|")[1] if "|" in n and lang == "fr" else n.split("|")[0]), "lon": lo, "lat": la, "zoom": zm, "side": sd, "dy": dy}
                      for n, lo, la, zm, sd, dy in PORTS],
            "week": T[lang]["week"], "notes": notes_payload(lang, rows),
            "seas": [{"n": L_(lang, "INDIAN OCEAN", "OCÉAN INDIEN"), "lon": 78, "lat": -18}, {"n": L_(lang, "ATLANTIC", "ATLANTIQUE"), "lon": -13.5, "lat": 47.2},
                     {"n": L_(lang, "MEDITERRANEAN", "MÉDITERRANÉE"), "lon": 18.5, "lat": 34.2, "zoom": 1.6}, {"n": L_(lang, "ARABIAN SEA", "MER D’ARABIE"), "lon": 64, "lat": 7.5, "zoom": 1.6},
                     {"n": L_(lang, "BAY OF BENGAL", "GOLFE DU BENGALE"), "lon": 88.5, "lat": 15, "zoom": 1.6}, {"n": L_(lang, "SOUTH CHINA SEA", "MER DE CHINE MÉR."), "lon": 113, "lat": 12.5, "zoom": 1.6},
                     {"n": L_(lang, "PERSIAN GULF", "GOLFE PERSIQUE"), "lon": 51.8, "lat": 27.4, "zoom": 2.5, "rot": -28},
                     {"n": L_(lang, "GULF OF ADEN", "GOLFE D’ADEN"), "lon": 48, "lat": 12.9, "zoom": 2.6}],
            "views": {"all": [-22, -41, 136, 58], "phone": [-12, -38, 106, 54], "red_sea_suez": [24, 8, 52, 34], "gulf_hormuz": [46, 20, 64, 31], "cape": [5, -40, 40, -18]},
            "txt": {"ships": L_(lang, "ships/day", "navires/j"), "vs": L_(lang, "vs normal", "par rapport à la normale"),
                    "kpi_ships": L_(lang, "Ships / day", "Navires / jour"), "kpi_normal": L_(lang, "Normal week", "Semaine normale"),
                    "kpi_gap": L_(lang, "vs normal", "par rapport à la normale"), "kpi_wk": L_(lang, "vs last week", "sur une semaine"),
                    "kpi_yr": L_(lang, "vs last year", "vs l’an dernier"), "kpi_box": L_(lang, "Container ships / day", "Porte-conteneurs / jour"),
                    "hist": L_(lang, "Last 26 weeks · ships per day", "26 dernières semaines · navires par jour"),
                    "hist_leg": L_(lang, "this year", "cette année"), "hist_norm": L_(lang, "normal", "normale"),
                    "below": L_(lang, "below", "sous"), "above": L_(lang, "above", "au-dessus de"),
                    "plain": L_(lang, "{name} saw {n} ships a day in week {w}, {gap} against a normal week.", "{name} a vu passer {n} navires par jour en semaine {w}, soit {gap} par rapport à une semaine normale."),
                    "plain_lbl": L_(lang, "IN PLAIN WORDS", "EN CLAIR"), "close": L_(lang, "Close", "Fermer"),
                    "corridor_page": L_(lang, "Corridor data", "Données du corridor"), "src": "IMF PortWatch",
                    "traffic_fx": L_(lang, "Effect on traffic:", "Effet sur le trafic :"), "mark": L_(lang, "◆ Red line: date of the event", "◆ Trait rouge : date de l’événement"), "read": L_(lang, "Read the note", "Lire la fiche"),
                    "t_below": L_(lang, "{name}: {n} ships a day, {gap} below normal", "{name} : {n} navires par jour, {gap} sous la normale"),
                    "t_above": L_(lang, "{name}: {n} ships a day, {gap} above normal", "{name} : {n} navires par jour, {gap} au-dessus de la normale"),
                    "t_normal": L_(lang, "{name}: {n} ships a day, within its usual range", "{name} : {n} navires par jour, dans sa variation habituelle"),
                    "k_now": L_(lang, "Ships per day · week", "Navires par jour · semaine"), "k_norm": L_(lang, "Normal week", "Semaine normale"),
                    "k_norm_def": L_(lang, "average of the same week in 2019 and 2023, two years without a crisis (2019 alone in Nov.–Dec.)", "moyenne de la même semaine en 2019 et 2023, deux années sans crise (uniquement 2019 en nov.–déc.)"),
                    "k_gap": L_(lang, "Gap to normal", "Écart à la normale"),
                    "hint": L_(lang, "Click a chokepoint for its detail · drag to move · Ctrl + scroll or pinch to zoom", "Cliquer sur un passage pour son détail · glisser pour déplacer · Ctrl + molette ou pincer pour zoomer")},
            "aria": L_(lang, "Map of the six chokepoints and the Asia–Europe lanes", "Carte des six passages maritimes et des routes Asie–Europe")}


NOTES_FILE = ROOT / "data" / "notes.json"
FX = {"up": ("\u25b2", {"en": "Freight: up", "fr": "Fret : hausse"}), "down": ("\u25bc", {"en": "Freight: down", "fr": "Fret : baisse"}),
      "flat": ("\u25cf", {"en": "Freight: stable", "fr": "Fret : stable"})}


def load_notes() -> list[dict]:
    if not NOTES_FILE.exists():
        return []
    return sorted(json.loads(NOTES_FILE.read_text(encoding="utf-8")), key=lambda n: n["date"], reverse=True)


def note_hist(rows: list[dict], chart: dict) -> list[dict]:
    col = "n_container" if chart.get("series") == "container" else "n_total"
    mine = sorted((r for r in rows if r["key"] == chart["key"] and r["week_end"] >= chart["from"]), key=lambda r: r["week_end"])
    if col == "n_container":  # no container normal in the alerts table: the line is compared with its own level before the event
        first = mine[:4]
        nl = sum(float(r[col]) for r in first) / max(1, len(first))
        return [{"w": int(r["iso_week"]), "d": r["week_end"], "v": float(r[col]), "nl": round(nl, 1)} for r in mine]
    return [{"w": int(r["iso_week"]), "d": r["week_end"], "v": float(r[col]), "nl": float(r["normal"])} for r in mine]


_MKT: dict = {}
DATA_DIR = Path('.')
AREAS = {"traffic": ("Traffic", "Trafic"), "freight": ("Container freight", "Fret conteneur"), "cost": ("Costs", "Coûts"),
         "leadtime": ("Lead time", "Délais"), "energy": ("Energy", "Énergie"), "buyer": ("For a buyer", "Pour un acheteur")}
DIR_TXT = {"up": ("Up", "Hausse"), "down": ("Down", "Baisse"), "flat": ("No change", "Pas de changement"), "watch": ("Watch", "À surveiller")}
DIRS = {"up": "▲", "down": "▼", "flat": "●", "watch": "→"}


def market_moves(date: str, lang: str) -> list[dict]:
    """Brent and carrier shares from the day before a note to one week after: our own market data."""
    if not _MKT:
        f = DATA_DIR / "data" / "clean" / "markets.csv"
        if f.exists():
            with f.open(encoding="utf-8") as fh:
                for r in csv.DictReader(fh):
                    if r["value"]:
                        _MKT.setdefault(r["series"], []).append((r["date"], float(r["value"])))
    d0 = dt.date.fromisoformat(date)
    d1 = (d0 + dt.timedelta(days=7)).isoformat()
    out = []
    for key, lab in (("brent_usd_bbl", "Brent"), ("maersk_b_dkk", "Maersk"), ("hapag_lloyd_eur", "Hapag-Lloyd")):
        ser = _MKT.get(key, [])
        before = [v for dd, v in ser if dd < date]
        after = [v for dd, v in ser if date <= dd <= d1]
        if before and after:
            chg = 100 * (after[-1] / before[-1] - 1)
            out.append({"k": lab, "v": fmt_pct(chg, lang, 1), "cls": "ink"})
    return out


def _ref_label(rows: list[dict], chart: dict, lang: str) -> str:
    h = note_hist(rows, chart)[:4]
    if not h:
        return ""
    return L_(lang, f"average of weeks {h[0]['w']}–{h[-1]['w']}", f"moyenne des sem. {h[0]['w']} à {h[-1]['w']}")


def typo(page: str, lang: str) -> str:
    """French spacing: no line break before % $ : ? ! ; » or after «. Text between tags only, never scripts or styles."""
    if lang != "fr":
        return page
    parts = re.split(r"(<script\b.*?</script>|<style\b.*?</style>|<[^>]+>)", page, flags=re.S)
    return "".join(p if p.startswith("<") else re.sub(r" (?=[%$:?!;»])|(?<=«) ", "\u00a0", p) for p in parts)


def _src_date(v: str, lang: str) -> str:
    """Source dates like the rest of the site: 15 nov. 2026, or nov. 2026 when only the month is known."""
    if len(v) < 7:
        return v
    d = dt.date.fromisoformat((v + "-01")[:10])
    out = f"{fmt_date(d, lang, False)} {d.year}"
    return out if len(v) >= 10 else out.split(" ", 1)[1]


def note_view(n: dict, lang: str, rows: list[dict]) -> dict:
    t, d = T[lang], dt.date.fromisoformat(n["date"])
    icon, fx = FX[n["freight_fx"]["dir"]]
    series = n["chart"].get("series")
    chart_lbl = (L_(lang, "Container ships per day · ", "Porte-conteneurs par jour · ") if series == "container" else L_(lang, "Ships per day · ", "Navires par jour · ")) + t["straits"][n["chart"]["key"]]
    return {"id": n["id"], "url": f"notes/{n['id']}.html", "date": n["date"], "date_txt": f"{'1er' if d.day == 1 and lang == 'fr' else d.day} {t['months'][d.month - 1]} {d.year}",
            "strait": n["strait"], "corridor": t["corridors"][n["corridor"]], "corridor_key": n["corridor"], "lon": n["lon"], "lat": n["lat"], "own": n.get("anchor") == "own",
            "type": n["type"][lang], "title": n["title"][lang], "summary": n["summary"][lang], "happened": n["happened"][lang],
            "traffic_fx": n["traffic_fx"][lang], "fx_dir": n["freight_fx"]["dir"], "fx_txt": f"{icon} {fx[lang]}",
            "fx_strength": n["freight_fx"]["strength"][lang], "fx_delay": n["freight_fx"]["delay"][lang], "freight_fx": n["freight_fx"][lang],
            "goods": n["goods"][lang], "sources": [{**x, "date": _src_date(x.get("date", ""), lang)} for x in n["sources"]], "chart_lbl": chart_lbl,
            "chart_norm": _ref_label(rows, n["chart"], lang) if series == "container" else L_(lang, "normal week", "semaine normale"),
            "sources_line": L_(lang, "Sources: ", "Sources : ") + " · ".join(src["name"] for src in n["sources"]),
            "hist": note_hist(rows, n["chart"]),
            "brief": [b[lang] for b in n.get("brief", [])],
            "impacts": [{"area": AREAS[i["area"]][1 if lang == "fr" else 0], "key": i["area"], "dir": i["dir"], "icon": DIRS[i["dir"]], "dir_txt": DIR_TXT[i["dir"]][1 if lang == "fr" else 0], "text": i["text"][lang]} for i in n.get("impacts", [])],
            "moves": market_moves(n["date"], lang)}


def notes_payload(lang: str, rows: list[dict]) -> list[dict]:
    out = sorted((note_view(n, lang, rows) for n in load_notes()), key=lambda v: v["date"], reverse=True)
    cut = (dt.date.today() - dt.timedelta(weeks=8)).isoformat()
    for v in out:
        v["rose"] = True  # every note has its rose on the map
    return out


def L_(lang: str, en: str, fr: str) -> str:
    return fr if lang == "fr" else en


def week_label(week_end: dt.date, iso_week: int, lang: str) -> str:
    t, a = T[lang], week_end - dt.timedelta(days=6)
    if lang == "fr":
        span = f"du {'1er' if a.day == 1 else a.day} {t['months'][a.month - 1]} au {'1er' if week_end.day == 1 else week_end.day} {t['months'][week_end.month - 1]} {week_end.year}" if a.month != week_end.month else f"du {'1er' if a.day == 1 else a.day} au {week_end.day} {t['months'][week_end.month - 1]} {week_end.year}"
        return f"semaine {iso_week} \u00b7 {span}"
    span = f"{a.day} {t['months'][a.month - 1]} \u2013 {week_end.day} {t['months'][week_end.month - 1]} {week_end.year}" if a.month != week_end.month else f"{a.day}\u2013{week_end.day} {t['months'][week_end.month - 1]} {week_end.year}"
    return f"week {iso_week} \u00b7 {span}"


def map_title(d: dict, lang: str) -> str:
    st = d["straits"]
    gap = lambda k: st[k]["gap_pct"] if k in st else 0
    red_sea_down = gap("suez") < -10 or gap("bab_el_mandeb") < -10
    parts = []
    if red_sea_down and gap("cape") > 10:
        parts.append(L_(lang, "Ships still avoid the Red Sea and sail around the Cape", "Les navires évitent encore la mer Rouge et contournent l’Afrique"))
    elif red_sea_down:
        parts.append(L_(lang, "Red Sea traffic stays below normal", "Le trafic en mer Rouge reste sous la normale"))
    elif gap("cape") < 10 and gap("suez") > -10:
        parts.append(L_(lang, "Asia–Europe traffic is back to its usual routes", "Le trafic Asie–Europe a retrouvé ses routes habituelles"))
    if gap("hormuz") < -80:
        parts.append(L_(lang, "Hormuz remains almost closed", "Ormuz reste quasi fermé"))
    if not parts:
        parts.append(L_(lang, "Chokepoint traffic close to normal", "Trafic des passages maritimes proche de la normale"))
    return " ; ".join(parts) + "." if lang == "fr" else "; ".join(parts) + "."


def compare_title(d: dict, lang: str) -> str:
    n = sum(1 for s in d["straits"].values() if s["level"] == "red")
    if lang == "fr":
        return f"{n} passages sur 6 présentent un écart important à la normale" if n > 1 else ("1 passage sur 6 présente un écart important à sa normale" if n == 1 else "Les 6 passages dans leur variation habituelle")
    return f"{n} of the 6 chokepoints well outside their usual range" if n != 1 else "1 of the 6 chokepoints well outside its usual range"


def mini_chart(hist: list[dict], state: str, lang: str) -> str:
    """Small multiple: traffic as % of the normal week, same 0–200 % scale for every chokepoint."""
    if len(hist) < 2:
        return ""
    W, H, top, bot, left, right = 300, 96, 8, 16, 2, 40
    Y = lambda v: top + (H - top - bot) * (1 - min(200.0, max(0.0, v)) / 200)
    X = lambda i: left + (W - left - right) * i / (len(hist) - 1)
    vals = [100 * q["v"] / q["nl"] if q["nl"] else 100 for q in hist]
    col = {"below": "#C62828", "above": "#1F4E8C", "normal": "#737D8C"}[state]
    line = " ".join(f"{'M' if i == 0 else 'L'}{X(i):.1f},{Y(v):.1f}" for i, v in enumerate(vals))
    area = line + f" L{X(len(vals) - 1):.1f},{Y(100):.1f} L{X(0):.1f},{Y(100):.1f} Z"
    last = vals[-1]
    lab = fmt_num(last, lang, 0) + ("\u00a0%" if lang == "fr" else "%")
    norm = L_(lang, "normal", "normale")
    return (f'<svg viewBox="0 0 {W} {H}" class="mini" role="img" aria-label="{lab}">'
            f'<line x1="{left}" x2="{W - right}" y1="{Y(200):.1f}" y2="{Y(200):.1f}" stroke="#DCD5C8"/>'
            f'<line x1="{left}" x2="{W - right}" y1="{Y(0):.1f}" y2="{Y(0):.1f}" stroke="#DCD5C8"/>'
            f'<path d="{area}" fill="{col}" fill-opacity=".12"/>'
            f'<line x1="{left}" x2="{W - right}" y1="{Y(100):.1f}" y2="{Y(100):.1f}" stroke="#737D8C" stroke-dasharray="4 3"/>'
            f'<text x="{W - right + 4}" y="{Y(100) + 3:.1f}" font-size="10" font-family="Geist Mono, monospace" fill="#5B6474">{norm}</text>'
            f'<path d="{line}" fill="none" stroke="{col}" stroke-width="2" stroke-linejoin="round"/>'
            f'<circle cx="{X(len(vals) - 1):.1f}" cy="{Y(last):.1f}" r="3" fill="{col}"/>'
            f'<text x="{left}" y="{H - 3}" font-size="10" font-family="Geist Mono, monospace" fill="#5B6474">{T[lang]["week"]} {hist[0]["w"]}</text>'
            f'<text x="{W - right}" y="{H - 3}" text-anchor="end" font-size="10" font-family="Geist Mono, monospace" fill="#5B6474">{T[lang]["week"]} {hist[-1]["w"]}</text>'
            f'</svg>')


GLOSSARY_FILE = ROOT / "data" / "glossary.json"
GTYPES = {"traffic": ("Traffic", "Trafic"), "freight": ("Freight", "Fret"), "markets": ("Markets", "Marchés"), "concepts": ("Toolbox", "Boîte à outils")}


def line_chart(rows: list[dict], key: str, lang: str, n: int = 26, unit: str = "$") -> str:
    pts = [(r["week"], r[key]) for r in rows if r.get(key) is not None][-n:]
    if len(pts) < 2:
        return ""
    W, H, l, r_, t, b = 300, 130, 40, 6, 8, 20
    vals = [v for _, v in pts]
    lo, hi = min(vals) * 0.95, max(vals) * 1.05
    X = lambda i: l + (W - l - r_) * i / (len(pts) - 1)
    Y = lambda v: t + (H - t - b) * (1 - (v - lo) / (hi - lo or 1))
    path = " ".join(f"{'M' if i == 0 else 'L'}{X(i):.1f},{Y(v):.1f}" for i, (_, v) in enumerate(pts))
    g = [f'<svg viewBox="0 0 {W} {H}" class="lchart" role="img" aria-label="{L_(lang, "Last 26 weeks", "26 dernières semaines")}">']
    for v in (lo, (lo + hi) / 2, hi):
        g.append(f'<line x1="{l}" x2="{W - r_}" y1="{Y(v):.1f}" y2="{Y(v):.1f}" stroke="#DCD5C8"/><text x="{l - 6}" y="{Y(v) + 3:.1f}" text-anchor="end" font-size="10" font-family="Geist Mono, monospace" fill="#5B6474">{fmt_num(v, lang, 0)}</text>')
    for i in (0, len(pts) - 1):
        d = dt.date.fromisoformat(pts[i][0])
        g.append(f'<text x="{X(i):.1f}" y="{H - 5}" text-anchor="{"start" if i == 0 else "end"}" font-size="10" font-family="Geist Mono, monospace" fill="#5B6474">{fmt_date(d, lang, False)} {d.year}</text>')
    g.append(f'<path d="{path}" fill="none" stroke="#16233A" stroke-width="2" stroke-linejoin="round"/><circle cx="{X(len(pts) - 1):.1f}" cy="{Y(vals[-1]):.1f}" r="3.5" fill="#16233A"/></svg>')
    return "".join(g)


# Drewry WCI is licensed: the charts show the history as an index (2019 average = 100, rounded to whole points).
# The weekly table follows SHOW_FULL_DREWRY_TABLE below.
DREWRY_KEYS = ["rotterdam", "genoa", "los_angeles", "shanghai_new_york", "composite", "rotterdam_shanghai",
               "los_angeles_shanghai", "new_york_rotterdam", "rotterdam_new_york", "rotterdam_eur", "genoa_eur"]
RECENT_WEEKS = 12
# Ethan, 14 Dec, confirmed 16 Dec 2026: show every Drewry price in the weekly table (page only, never in the downloads).
# This puts the full licensed series in the page source. False = real prices for the last RECENT_WEEKS weeks only.
SHOW_FULL_DREWRY_TABLE = True


def protect_drewry(dpd: dict) -> dict:
    out = dict(dpd)
    wide = dpd.get("weekly_wide", [])
    base = {}
    for k in DREWRY_KEYS:
        vals = [r[k] for r in wide if r.get(k) is not None]
        y19 = [r[k] for r in wide if r.get(k) is not None and str(r["week"]).startswith("2019")]
        ref = y19 if len(y19) >= 10 else vals[:52]
        if ref:
            base[k] = sum(ref) / len(ref)
    idx = lambda k, v: None if v is None or k not in base else round(100 * v / base[k])
    weeks = sorted({r["week"] for r in wide})
    recent = set(weeks[-RECENT_WEEKS:])
    out["weekly_wide"] = [{k: (idx(k, v) if k in DREWRY_KEYS else v) for k, v in r.items()} for r in wide]
    pct = {f"{k}_{s}" for k in DREWRY_KEYS for s in ("wow", "4w", "13w")}

    def cell(k, v, rec):
        if rec or v is None or SHOW_FULL_DREWRY_TABLE:
            return v
        if k in DREWRY_KEYS:
            return None
        return round(v) if k in pct else v           # older weekly changes to the nearest whole %
    out["weekly_table"] = [{k: cell(k, v, r["week"] in recent) for k, v in r.items()} for r in dpd.get("weekly_table", [])]
    out["drewry_recent"] = [{k: r.get(k) for k in ["week"] + DREWRY_KEYS} for r in wide if r["week"] in recent]
    out["event_moves"] = [dict(r, base=idx(r["index"], r.get("base")) if r.get("index") in DREWRY_KEYS else r.get("base"))
                          for r in dpd.get("event_moves", [])]
    out["drewry_index_base"] = {k: (2019 if any(str(r["week"]).startswith("2019") and r.get(k) is not None for r in wide) else
                                    int(str(next(r["week"] for r in wide if r.get(k) is not None))[:4])) for k in base}
    return out


def _money(x: float, lang: str, dec: int = 0) -> str:
    return (fmt_num(x, lang, dec) + "\u00a0$") if lang == "fr" else ("$" + fmt_num(x, lang, dec))


def glossary_view(lang: str, dpd: dict, d: dict) -> list[dict]:
    if not GLOSSARY_FILE.exists():
        return []
    wide = [dict(r) for r in dpd.get("weekly_wide", [])]
    for r in wide:
        r["cape_share"] = 100 * r["cape"] / (r["cape"] + r["suez"]) if r.get("cape") and r.get("suez") else None
    out = []
    for e in json.loads(GLOSSARY_FILE.read_text(encoding="utf-8")):
        v = {"id": e["id"], "status": e["status"], "type": e["type"], "type_txt": GTYPES[e["type"]][1 if lang == "fr" else 0],
             "name": e["name"][lang], "url": f"glossary/{e['id']}.html"}
        if e["status"] != "live":
            out.append(v)
            continue
        for k in ("short", "definition", "why", "unit", "source", "frequency", "lag"):
            v[k] = e[k][lang]
        v["course"] = e.get("course", "")
        v["related"], v["seen"] = e.get("related", []), e.get("seen", [])
        if e.get("example"):
            v["example"] = e["example"][lang]
        lv = e.get("live", {})
        kind, lab = lv.get("kind"), (lv.get("label") or {}).get(lang, "")
        live = None
        if kind == "drewry" and d.get("drewry", {}).get(lv["key"]):
            last, prev, date = d["drewry"][lv["key"]]
            chg = 100 * (last / prev - 1)
            live = {"value": _money(last, lang), "chg": fmt_pct(chg, lang, 1) + " " + L_(lang, "vs last week", "sur une semaine"),
                    "cls": "dearer" if chg > 0 else "cheaper", "date": date, "label": lab or "Shanghai–Rotterdam", "pfx": L_(lang, "WCI of", "WCI du")}
            if "example" in e and "{rtm}" in e["example"][lang]:
                v["example"] = e["example"][lang].replace("{rtm}", live["value"]).replace("{per_item}", _money(last / 10000, lang, 2))
        elif kind in ("strait", "normal") and lv["key"] in d["straits"]:
            st = d["straits"][lv["key"]]
            if kind == "strait":
                gap = st["gap_pct"]
                live = {"value": fmt_num(st["n_total"], lang, 1) + L_(lang, "/day", "/j"), "chg": fmt_pct(gap, lang, 0) + " " + L_(lang, "vs normal", "par rapport à la normale"),
                        "cls": "below" if gap < 0 else "above", "date": st["week_end"], "label": lab, "pfx": L_(lang, "Week to", "Semaine au")}
            else:
                live = {"value": fmt_num(st["normal"], lang, 1) + L_(lang, "/day", "/j"),
                        "chg": L_(lang, "actual: ", "réel : ") + fmt_num(st["n_total"], lang, 1) + L_(lang, "/day", "/j"),
                        "cls": "normal", "date": st["week_end"], "label": lab + " · " + L_(lang, "normal for the latest week", "normale de la dernière semaine"), "pfx": L_(lang, "Week to", "Semaine au")}
        elif kind == "cape_share":
            c, su = d["straits"].get("cape"), d["straits"].get("suez")
            if c and su:
                live = {"value": fmt_num(100 * c["n_total"] / (c["n_total"] + su["n_total"]), lang, 0) + ("\u00a0%" if lang == "fr" else "%"),
                        "chg": "", "cls": "normal", "date": c["week_end"], "label": lab, "pfx": L_(lang, "Week to", "Semaine au")}
        elif kind == "ec" and d["markets"].get("ec"):
            last, prev, date = d["markets"]["ec"]
            chg = 100 * (last / prev - 1) if prev else 0
            live = {"value": fmt_num(last, lang, 0), "chg": fmt_pct(chg, lang, 1) + " " + L_(lang, "vs previous day", "vs veille"),
                    "cls": "dearer" if chg > 0 else "cheaper" if chg < 0 else "normal", "date": date, "label": lab, "pfx": L_(lang, "Close of", "Clôture du")}
        if live:
            dd = dt.date.fromisoformat(live["date"][:10])
            live["date"] = fmt_date(dd, lang, False) + " " + str(dd.year)
            v["live"] = live
            if lv.get("chart"):
                v["chart"] = line_chart(wide, lv["chart"], lang)
                lastp = next((r["week"] for r in reversed(wide) if r.get(lv["chart"]) is not None), None)
                if lastp and v["chart"]:
                    ld = dt.date.fromisoformat(lastp)
                    avg = lv["chart"] in ("suez", "bab_el_mandeb", "hormuz", "cape", "cape_share", "malacca", "gibraltar")
                    v["chart_note"] = L_(lang, "Curve: one point per week, on Thursday" + (" (7-day average)" if avg else "") + ", last point on ", "Courbe : un point par semaine, le jeudi" + (" (moyenne sur 7 jours)" if avg else "") + ", dernier point le ") + fmt_date(ld, lang, False) + " " + str(ld.year) + "."
        out.append(v)
    return out


def volume(data_dir: Path, lang: str, private: Path | None = None) -> dict:
    """Counts shown on the About page, measured from every collected table (public and private repositories)."""
    clean = data_dir / "data" / "clean"
    seen: dict[str, int] = {}  # a table present in both repositories is counted once (the larger copy)
    for base in [data_dir] + ([private] if private else []):
        for sub in ("clean", "raw", "model"):
            root = base / "data" / sub
            for f in sorted(root.rglob("*.csv*")):
                with (gzip.open if f.suffix == ".gz" else open)(f, "rt", encoding="utf-8") as fh:
                    r = csv.reader(fh)
                    next(r, None)
                    n = sum(1 for row in r for c in row if c.strip())
                key = str(f.relative_to(base))
                seen[key] = max(seen.get(key, 0), n)
    values = sum(seen.values())
    passages = days = 0
    with (clean / "portwatch_straits.csv").open(encoding="utf-8") as fh:
        for row in csv.DictReader(fh):
            if row["date"] >= "2019":
                days += 1
                passages += float(row["n_total"] or 0)
    src = [p for pat in ("scripts/*.py", "templates/*.html", "assets/*.js", "assets/*.css") for p in ROOT.glob(pat) if not p.name.startswith("d3.")]
    src += list((data_dir / "scripts").glob("*.py"))
    loc = sum(len(p.read_text(encoding="utf-8").splitlines()) for p in src)
    mill = lambda x: fmt_num(x / 1e6, lang, 1) + (" M")
    thou = lambda x, step: fmt_num(int(x // step * step), lang, 0)
    return {"passages": mill(passages), "points": mill(values), "days": thou(days, 1000), "loc": thou(loc, 100)}


def next_forecast(today: dt.date, first: dt.date) -> dt.date:
    """Next Friday, never before the first official publication (the day after the first locked Thursday)."""
    today = max(today, first)
    d = today + dt.timedelta(days=1) if today.weekday() == 4 else today
    while d.weekday() != 4:
        d += dt.timedelta(days=1)
    return d


# ---------------------------------------------------------------- build
SITE_URL = "https://readingthenarrows.github.io"


def build(data_dir: Path, out: Path, today: dt.date | None = None, private: Path | None = None, public: bool = False) -> None:
    global DATA_DIR
    DATA_DIR = data_dir
    today = today or dt.datetime.now(dt.timezone.utc).date()
    d = load(data_dir)
    d["drewry"] = load_drewry(private)
    prices = drewry_history(private)
    live_rows = current_rows(data_dir)
    first_locked = record_config(data_dir)["official_from"]
    import sys as _sys
    _sys.path.insert(0, str(ROOT / "scripts"))
    from datapage import build_data
    dpd = build_data(data_dir, private)
    data_json = json.dumps(protect_drewry(dpd), ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    data_body = (ROOT / "templates" / "_data_body.html").read_text(encoding="utf-8")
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
    import hashlib
    ver = hashlib.sha1(b"".join(f.read_bytes() for f in sorted((ROOT / "assets").rglob("*")) if f.is_file())).hexdigest()[:8]
    if out.resolve() == ROOT.resolve():   # launch build at the site root: remove only what the build writes
        for sub in ("fr", "notes", "glossary", "downloads"):
            if (out / sub).exists():
                shutil.rmtree(out / sub)
        for f in [*out.glob("*.html"), out / "sitemap.xml", out / "robots.txt"]:
            if f.exists():
                f.unlink()
    elif out.exists():
        if (out / ".git").exists() or ROOT.resolve().is_relative_to(out.resolve()):
            raise SystemExit(f"Refusing to wipe {out}: it holds a git repo or this site")
        shutil.rmtree(out)
    for lang in ("en", "fr"):
        t = T[lang]
        xname = "narrows_trafic_detroits.xlsx" if lang == "fr" else "narrows_traffic_chokepoints.xlsx"
        x0, x1 = xlsx_export(dpd.get("weekly_wide", []), out / "downloads" / xname, lang)
        _w = next((r for r in reversed(dpd.get("weekly_wide", [])) if r.get("suez") is not None), None)
        _su = d["straits"].get("suez")
        xinfo = {"file": xname, "from": x0, "to": x1, "map_file": "narrows_traffic_map_weeks.csv",
                 "ex": ({"thu": fmt_date(dt.date.fromisoformat(_w["week"]), lang, False), "csv": fmt_num(_w["suez"], lang, 1),
                         "sun": fmt_date(dt.date.fromisoformat(_su["week_end"]), lang, False), "map": fmt_num(_su["n_total"], lang, 1)} if _w and _su else None)}
        if lang == "en":  # public traffic download (no Drewry data: licence)
            cols = ["suez", "bab_el_mandeb", "hormuz", "cape", "malacca", "gibraltar"]
            (out / "downloads").mkdir(parents=True, exist_ok=True)
            with (out / "downloads" / "narrows_traffic_weekly.csv").open("w", newline="", encoding="utf-8") as f:
                w = csv.writer(f)
                w.writerow(["week_ending"] + [f"{c}_ships_per_day" for c in cols] + [f"{c}_vs_2019_pct" for c in cols])
                for r in dpd.get("weekly_wide", []):
                    if any(r.get(c) is not None for c in cols):
                        w.writerow([r["week"]] + [("" if r.get(c) is None else round(r[c], 1)) for c in cols]
                                   + [("" if r.get(c + "_vs19") is None else round(r[c + "_vs19"], 1)) for c in cols])
            with (out / "downloads" / "narrows_traffic_map_weeks.csv").open("w", newline="", encoding="utf-8") as f:   # same weeks and normal as the map
                w = csv.writer(f)
                w.writerow(["week_ending_sunday", "iso_year", "iso_week", "strait", "ships_per_day", "container_ships_per_day", "normal_ships_per_day", "gap_to_normal_pct", "level"])
                for r in sorted(alert_rows, key=lambda r: (r["key"], r["week_end"])):
                    w.writerow([r["week_end"], r["iso_year"], r["iso_week"], r["key"], r["n_total"], r["n_container"], r["normal"], r["gap_pct"], r["level"]])
        base = out if lang == "en" else out / "fr"
        base.mkdir(parents=True, exist_ok=True)
        nextf = next_forecast(today, first_locked)
        ctx = {
            "lang": lang, "t": t,
            "ticker": ticker_items(d, lang),
            "ticker_week": fmt_date(today, lang, False),
            "ticker_week_full": fmt_date(today, lang) + f" {today.year}",
            "next_forecast": fmt_date(nextf, lang) + (f" {nextf.year}" if nextf.year != today.year else ""),
            "traffic_week": f"{any_strait['iso_week']} ({_day_span(week_end - dt.timedelta(days=6), week_end, lang)})",
            "obs_span": _day_span(week_end - dt.timedelta(days=6), week_end, lang),
            "obs_week": int(any_strait["iso_week"]),
            "last_update": fmt_date(lr.date(), lang) if lr else "",
            "pages": PAGES,
            "files": {k: f for k, f, _ in PAGES},
            "other_prefix": "fr/" if lang == "en" else "../",
            "year": today.year, "obs_year": week_end.year, "hist_years": week_end.year - 2018, "public": public, "site_url": SITE_URL, "lang_path": "fr/" if lang == "fr" else "",
            "corridors": corridor_view(d, lang),
            "week_label": week_label(week_end, int(any_strait["iso_week"]), lang),
            "map_title": map_title(d, lang),
            "compare_title": compare_title(d, lang),
            "minis": {k: mini_chart(history(alert_rows, k), traffic_state(d["straits"][k]["gap_pct"], d["straits"][k]["level"]), lang) for k in STRAIT_ORDER if k in d["straits"]},
            "alerts": alert_view(d, alert_rows, lang),
            "cta": [{"k": lab, "v": ((fmt_num(v[0], lang, 0) + "\u00a0$") if lang == "fr" else ("$" + fmt_num(v[0], lang, 0))),
                     "c": ("▲ " if v[0] > v[1] else "▼ ") + fmt_pct(100 * (v[0] / v[1] - 1), lang, 1) + L_(lang, " in 1 wk", " sur 1 sem."),
                     "cls": "dearer" if v[0] > v[1] else "cheaper"}
                    for key, lab in (("shanghai_rotterdam", "Shanghai–Rotterdam"), ("shanghai_genoa", L_(lang, "Shanghai–Genoa", "Shanghai–Gênes")))
                    for v in [d["drewry"].get(key)] if v],
            "map_json": json.dumps(dict(map_payload(d, lang, alert_rows), v=ver), ensure_ascii=False).replace("</", "<\\/"),
            "up": "",
            "v": ver, "data_json": data_json, "data_body": data_body,
            "L": (lambda en, fr, _l=lang: fr if _l == "fr" else en),
            "straits": [dict(d["straits"][k], key=k, name=t["straits"][k], state=traffic_state(d["straits"][k]["gap_pct"], d["straits"][k]["level"]),
                             gap_txt=fmt_pct(d["straits"][k]["gap_pct"], lang, 0), n_txt=fmt_num(d["straits"][k]["n_total"], lang, 1))
                        for k in STRAIT_ORDER if k in d["straits"]],
        }
        notes = notes_payload(lang, alert_rows)
        ctx["notes"] = notes
        gl = glossary_view(lang, dpd, d)
        ctx["glossary"] = gl
        ctx["gtips"] = gtips(gl, lang, "")
        ctx["site"] = json.loads((ROOT / "data" / "site.json").read_text(encoding="utf-8")) if (ROOT / "data" / "site.json").exists() else {}
        ctx["xlsx"] = {**xinfo, "from_txt": _src_date(str(xinfo["from"]), lang), "to_txt": _src_date(str(xinfo["to"]), lang)}
        ctx["ol"] = {"slots": forecast_slots(lang, data_dir, d["straits"], d["drewry"]),
                     "bets": current_bets(lang, data_dir, d["straits"]),
                     "hist": score_history(lang, data_dir), "perf": perf_periods(lang, data_dir),
                     "bars": monthly_bars(lang, data_dir), "live": live_forecasts(lang, live_rows["freight"], prices, today), "traffic": traffic_live(lang, live_rows["traffic"])}
        ctx["rec"] = official_view(lang, data_dir)
        ctx["buyer"] = buyer_view(d, lang, live_rows["freight"], today)
        ctx["meth"] = method_view(lang, data_dir, live_rows)
        _st = max((k for k in STRAIT_ORDER if k in d["straits"]), key=lambda k: abs(d["straits"][k]["gap_pct"]))
        _px = d["drewry"].get("shanghai_rotterdam")
        ctx["hero"] = {"strait": t["straits"][_st], "n": fmt_num(d["straits"][_st]["n_total"], lang, 1), "gap": fmt_pct(d["straits"][_st]["gap_pct"], lang, 0),
                       "week_end": fmt_date(week_end, lang, False),
                       "price": _money(_px[0], lang) if _px else "", "price_date": fmt_date(dt.date.fromisoformat(str(_px[2])[:10]), lang, False) if _px and re.match(r"\d{4}-", str(_px[2])) else (str(_px[2]) if _px else "")}
        _k = ctx["ol"]["hist"].get("k") or {}
        ctx["score"] = {"gain": _k.get("gain", ""), "gain_abs": _k.get("gain", "").lstrip("+−-"), "hit": _k.get("hit", ""),
                        "n": _k.get("n", ""), "hits": _k.get("hits", ""), "rps": _k.get("rps", ""), "ref": _k.get("ref", ""),
                        "w": round(100 * float(_k["rps"].replace(",", ".")) / float(_k["ref"].replace(",", "."))) if _k.get("rps") else 70}
        _rows, _live = ctx["ol"]["hist"]["rows"], ctx["ol"]["live"]
        ctx["foc"] = {"f": next((x for x in _live if x["key"] == "shanghai_rotterdam" and x["h"] == 1), None),
                      "r": next((x for x in _rows if x["key"] == "shanghai_rotterdam" and x["h"] == 1 and x["kind"] == "freight"), None)}
        ctx["vol"] = volume(data_dir, lang, private)
        ctx["transit"] = {"max": TRANSIT["max"], "routes": [dict(r, name=L_(lang, "Shanghai–Rotterdam", "Shanghai–Rotterdam") if r["key"] == "rotterdam" else L_(lang, "Shanghai–Genoa", "Shanghai–Gênes")) for r in TRANSIT["routes"]]}
        ctx["gtypes"] = [(k, v[1 if lang == "fr" else 0]) for k, v in GTYPES.items()]
        for key, fname, tpl in PAGES:
            html = env.get_template(tpl).render(page=key, file=fname, **ctx)
            (base / fname).write_text(typo(html, lang), encoding="utf-8")
        (base / "notes").mkdir(exist_ok=True)
        for n in notes:
            mp = map_payload(d, lang, alert_rows)
            i = next(j for j, q in enumerate(mp["notes"]) if q["id"] == n["id"])
            lon, lat = (n["lon"], n["lat"]) if n["own"] else (GEO[n["strait"]][0], GEO[n["strait"]][1])
            mp["focus"] = [lon - 17, lat - 10, lon + 17, lat + 10]
            mp["compact"] = True
            mp["start"] = f"n{i}"
            mp["notes"][i]["rose"] = True
            mp["up"] = "../"
            mp["v"] = ver
            nctx = dict(ctx, file=f"notes/{n['id']}.html", other_prefix=("../fr/" if lang == "en" else "../../"), up="../",
                        map_json=json.dumps(mp, ensure_ascii=False).replace("</", "<\\/"))
            html = env.get_template("note.html").render(page="map", n=n, **nctx)
            (base / "notes" / f"{n['id']}.html").write_text(typo(html, lang), encoding="utf-8")
        (base / "glossary").mkdir(exist_ok=True)
        gnames = {g["id"]: g for g in gl}
        for g in gl:
            if g["status"] != "live":
                continue
            gctx = dict(ctx, file=f"glossary/{g['id']}.html", other_prefix=("../fr/" if lang == "en" else "../../"), up="../")
            html = env.get_template("glossary_entry.html").render(page="glossary", g=g, gnames=gnames, **gctx)
            (base / "glossary" / f"{g['id']}.html").write_text(typo(html, lang), encoding="utf-8")
    if public:
        write_launch_files(out)
    print(f"built {len(PAGES)} pages x 2 languages into {out}" + (" (public)" if public else ""))


def write_launch_files(out: Path) -> None:
    """Launch only: robots.txt, sitemap.xml, and redirects from the old /preview/ addresses."""
    pages = sorted(p.relative_to(out).as_posix() for p in out.rglob("*.html")
                   if not p.relative_to(out).as_posix().startswith(("preview/", "templates/", "assets/")))
    today = dt.datetime.now(dt.timezone.utc).date().isoformat()
    addr = lambda p: f"{SITE_URL}/" + (p[:-len("index.html")] if p in ("index.html", "fr/index.html") else p)   # same addresses as the canonical links
    urls = "".join(f"  <url><loc>{addr(p)}</loc><lastmod>{today}</lastmod></url>\n" for p in pages)
    (out / "sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n'
                                     '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + urls + "</urlset>\n", encoding="utf-8")
    (out / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {SITE_URL}/sitemap.xml\n", encoding="utf-8")
    old = ROOT / "preview"
    if out.resolve() == ROOT.resolve():          # launched site at the root: old /preview/ addresses redirect
        for p in pages:
            f = old / p
            f.parent.mkdir(parents=True, exist_ok=True)
            target = addr(p)
            f.write_text(f'<!doctype html><meta charset="utf-8"><meta name="robots" content="noindex">'
                         f'<link rel="canonical" href="{target}"><meta http-equiv="refresh" content="0; url={target}">'
                         f'<a href="{target}">{target}</a>', encoding="utf-8")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", type=Path, required=True, help="path to a checkout of readingthenarrows/Narrows")
    ap.add_argument("--out", type=Path, default=ROOT / "preview")
    ap.add_argument("--private", type=Path, default=None, help="optional checkout of readingthenarrows/narrows-data (Drewry)")
    ap.add_argument("--public", action="store_true", help="launch build: indexable pages, robots.txt, sitemap.xml, /preview/ redirects")
    ap.add_argument("--today", type=dt.date.fromisoformat, default=None, help="tests only: build as if on this date (YYYY-MM-DD)")
    a = ap.parse_args()
    priv = a.private.resolve() if a.private and (a.private / "data").exists() else None
    build(a.data.resolve(), a.out.resolve(), today=a.today, private=priv, public=a.public)

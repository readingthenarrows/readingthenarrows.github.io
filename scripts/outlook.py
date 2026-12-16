"""Data for the Outlook page: this week's forecast slots, current prediction markets, simulated score history."""
from __future__ import annotations

import csv
import datetime as dt
import json
import re
from pathlib import Path

from official import status


def _csv(p: Path) -> list[dict]:
    if not p.exists():
        return []
    with p.open(encoding="utf-8") as f:
        return list(csv.DictReader(f))


def _n(lang: str, x: float, dec: int = 0) -> str:
    s = f"{x:,.{dec}f}"
    if lang == "fr":
        s = s.replace(",", " ").replace(".", ",")
    return s


def _pct(lang: str, x: float, dec: int = 0, sign: bool = False) -> str:
    s = _n(lang, abs(x), dec)
    pre = ("+" if x > 0 else "−" if x < 0 else "") if sign else ("−" if x < 0 else "")
    return f"{pre}{s} %" if lang == "fr" else f"{pre}{s}%"


def _L(lang, en, fr):
    return fr if lang == "fr" else en


MONTHS_FR = ["janv.", "févr.", "mars", "avr.", "mai", "juin", "juil.", "août", "sept.", "oct.", "nov.", "déc."]


def _d(lang: str, d: dt.date) -> str:
    return f"{'1er' if d.day == 1 else d.day} {MONTHS_FR[d.month - 1]}" if lang == "fr" else d.strftime("%-d %b")


VARS = [  # key, en, fr, kind
    ("shanghai_rotterdam", "WCI Shanghai–Rotterdam", "WCI Shanghai–Rotterdam", "freight"),
    ("shanghai_genoa", "WCI Shanghai–Genoa", "WCI Shanghai–Gênes", "freight"),
    ("suez", "Suez transits", "Passages à Suez", "traffic"),
    ("bab", "Bab el-Mandeb transits", "Passages à Bab el-Mandeb", "traffic"),
    ("hormuz", "Hormuz transits", "Passages à Ormuz", "traffic"),
    ("cape_share", "Cape share", "Part du Cap", "traffic"),
]
TRAFFIC_KEY = {"suez": "suez", "bab": "bab_el_mandeb", "hormuz": "hormuz"}

MARKETS = [  # Kalshi weekly ladder prefix, our strait key
    ("KXSUEZWEEKLY", "suez", "Suez"),
    ("KXBABELMANDEBWEEKLY", "bab_el_mandeb", "Bab el-Mandeb"),
    ("KXHORMUZWEEKLY", "hormuz", "Hormuz|Ormuz"),
    ("KXMALACCAWEEKLY", "malacca", "Malacca"),
]


def _median_from_ladder(pts: list[tuple[float, float]]) -> tuple[float, float, float] | None:
    """Ladder of P(above x). Makes it non-increasing, then reads the 10/50/90 % points by interpolation."""
    pts = sorted(pts)
    if len(pts) < 3:
        return None
    clean, run = [], 1.0
    for x, p in pts:
        run = min(run, p)
        clean.append((x, run))

    def at(q):
        for (x0, p0), (x1, p1) in zip(clean, clean[1:]):
            if p0 >= q >= p1 and p0 != p1:
                return x0 + (x1 - x0) * (p0 - q) / (p0 - p1)
        return None
    m = at(0.5)
    return (at(0.9), m, at(0.1)) if m is not None else None


def current_bets(lang: str, data_dir: Path, straits: dict) -> dict:
    clean = data_dir / "data" / "clean"
    latest = clean / "prediction_markets_latest.csv"
    rows = _csv(latest if latest.exists() else clean / "prediction_markets.csv")
    if not rows:
        return {"cards": []}
    last = max(r["taken_at"] for r in rows)
    snap = [r for r in rows if r["taken_at"] == last]
    now = dt.datetime.fromisoformat(last.replace("Z", "+00:00"))
    items = []
    for prefix, key, name in MARKETS:
        evs = sorted({r["event"] for r in snap if r["event"].startswith(prefix + "-")})
        evs = [e for e in evs if any(dt.datetime.fromisoformat(r["close_time"].replace("Z", "+00:00")) > now for r in snap if r["event"] == e)]
        if not evs:
            continue
        ev = evs[-1]  # furthest open week
        g = [r for r in snap if r["event"] == ev]
        pts = []
        for r in g:
            m = re.search(r"([\d,]+)", r["outcome"])
            if m:
                pts.append((float(m.group(1).replace(",", "")), float(r["probability"])))
        q = _median_from_ladder(pts)
        mq = re.search(r"from (\w+ \d+, \d{4}) to (\w+ \d+, \d{4})", g[0]["question"])
        if not q or not mq:
            continue
        a = dt.datetime.strptime(mq.group(1), "%b %d, %Y").date()
        b = dt.datetime.strptime(mq.group(2), "%b %d, %Y").date()
        s = straits.get(key)
        last_week = round(s["n_total"] * 7) if s else None
        normal_week = round(s["normal"] * 7) if s else None
        lo, mid, hi = q
        items.append({
            "name": name.split("|")[-1] if lang == "fr" else name.split("|")[0],
            "period": f"{_d(lang, a)} – {_d(lang, b)}",
            "span": (f"du {a.day} au {_d(lang, b)}" if a.month == b.month else f"du {_d(lang, a)} au {_d(lang, b)}") if lang == "fr"
                    else f"from {_d(lang, a)} to {_d(lang, b)}",
            "mid": _n(lang, mid), "lo": _n(lang, lo) if lo else "", "hi": _n(lang, hi) if hi else "",
            "last": _n(lang, last_week) if last_week is not None else "–",
            "normal": _n(lang, normal_week) if normal_week is not None else "–",
            "vs_last": _pct(lang, 100 * (mid / last_week - 1), 0, True) if last_week else "",
            "venue": "Kalshi",
            "nweek": (dt.date.fromisoformat(s["week_end"]) if s else None),
        })
    # one long-range market: Hormuz back to normal by 31 Jan 2027 (Polymarket)
    pm = [r for r in snap if r["venue"] == "polymarket" and "Hormuz traffic returns to normal by January 31, 2027" in r["question"] and r["outcome"] == "Yes"]
    extra = None
    if pm:
        extra = {"p": _pct(lang, 100 * float(pm[0]["probability"]), 0),
                 "q": _L(lang, "Hormuz traffic back to normal by 31 January 2027", "Trafic d’Ormuz revenu à la normale avant le 31 janvier 2027"),
                 "venue": "Polymarket"}
    t = now.date()
    return {"cards": items, "extra": extra,
            "taken": f"{_d(lang, t)} {t.year}, {now.strftime('%H:%M')} UTC",
            "data_week": _d(lang, items[0]["nweek"]) if items and items[0]["nweek"] else ""}


def forecast_slots(lang: str, data_dir: Path, straits: dict, drewry: dict) -> list[dict]:
    cfg = json.loads((data_dir / "config" / "model.json").read_text(encoding="utf-8"))
    bands = cfg["stability_band_pct"]
    tb = {(r["target"], r["h"]): float(r["band"]) for r in _csv(data_dir / "data" / "model" / "traffic_backtest_summary.csv")}
    out = []
    for key, en, fr, kind in VARS:
        if kind == "freight":
            v = drewry.get(key)
            cur = ((_n(lang, v[0]) + " $") if lang == "fr" else "$" + _n(lang, v[0])) if v else "–"
        elif key == "cape_share":
            c, s = straits.get("cape"), straits.get("suez")
            cur = _pct(lang, 100 * c["n_total"] / (c["n_total"] + s["n_total"]), 0) if c and s else "–"
        else:
            s = straits.get(TRAFFIC_KEY[key])
            cur = (_n(lang, s["n_total"], 1) + _L(lang, "/day", "/j")) if s else "–"
        for h in (1, 4):
            b = bands[key][str(h)] if kind == "freight" else tb.get((key, str(h)))
            if key == "cape_share":
                band = _L(lang, f"± {_n(lang, b, 1)} pt", f"± {_n(lang, b, 1)} pt")
            else:
                band = f"± {_pct(lang, b, 1)}"
            out.append({"name": _L(lang, en, fr), "kind": kind, "h": h, "current": cur, "band": band})
    return out


def score_history(lang: str, data_dir: Path) -> dict:
    model = data_dir / "data" / "model"
    summ = _csv(model / "champion_record_summary.csv")
    rec = [r for r in _csv(model / "champion_record.csv") if r["version"] == "with EC"]
    tb = _csv(model / "traffic_backtest_summary.csv")
    names = {k: _L(lang, en, fr) for k, en, fr, _ in VARS}
    names["shanghai_los_angeles"] = _L(lang, "WCI Shanghai–Los Angeles (control)", "WCI Shanghai–Los Angeles (témoin)")
    rows = []
    for r in summ:
        if r["version"] != "with EC" or r["target"] == "ec_front":
            continue
        rows.append({"key": r["target"], "name": names[r["target"]], "h": int(r["h"]), "n": int(r["weeks"]),
                     "rps": float(r["rps"]), "ref": float(r["rps_no_change"]), "hit": float(r["hit"]),
                     "cov": float(r["coverage80"]), "start": r["start"], "end": r["end"],
                     "ctrl": r["target"] == "shanghai_los_angeles", "kind": "freight"})
    for r in tb:
        rows.append({"key": r["target"], "name": names[r["target"]], "h": int(r["h"]), "n": int(r["n"]), "rps": float(r["rps"]),
                     "ref": float(r["rps_no_change"]), "hit": float(r["hit"]), "cov": None, "start": "", "end": "", "ctrl": False, "kind": "traffic"})
    order = {k: i for i, (k, *_r) in enumerate(VARS)}
    for r in rows:
        r["gain"] = 100 * (1 - r["rps"] / r["ref"])
        r["gain_txt"] = _pct(lang, r["gain"], 0, True)
        r["gain_abs"] = _pct(lang, abs(r["gain"]), 0)
        r["cls"] = "good" if r["gain"] > 0 else "bad"
        r["rps_txt"], r["ref_txt"], r["hit_txt"] = _n(lang, r["rps"], 3), _n(lang, r["ref"], 3), _pct(lang, 100 * r["hit"], 0)
        r["hits"] = round(r["hit"] * r["n"])
        r["cov_txt"] = _pct(lang, 100 * r["cov"], 0) if r["cov"] is not None else ""
    rows.sort(key=lambda r: (r["ctrl"], r["kind"] != "freight", r["name"], r["h"]))
    # headline: WCI Rotterdam + Genoa, both horizons, pooled week by week
    wci = [r for r in rec if r["target"] in ("shanghai_rotterdam", "shanghai_genoa")]
    k = {}
    if wci:
        n = len(wci)
        rps = sum(float(r["rps"]) for r in wci) / n
        ref = sum(float(r["rps_no_change"]) for r in wci) / n
        hits = sum(int(r["hit"]) for r in wci)
        hit = hits / n
        k = {"rps": _n(lang, rps, 3), "ref": _n(lang, ref, 3), "gain": _pct(lang, 100 * (1 - rps / ref), 0, True),
             "hit": _pct(lang, 100 * hit, 0), "hits": hits, "n": n, "from": wci[0]["week"][:4], "to": max(r["week"] for r in wci)}
    # chart: 13-week rolling mean of RPS, WCI routes 1 week ahead
    by = {}
    for r in wci:
        if r["h"] == "1":
            by.setdefault(r["week"], []).append((float(r["rps"]), float(r["rps_no_change"])))
    weeks = sorted(by)
    ser = []
    for i in range(12, len(weeks)):
        win = [x for w in weeks[i - 12:i + 1] for x in by[w]]
        ser.append((weeks[i], sum(a for a, _ in win) / len(win), sum(b for _, b in win) / len(win)))
    return {"rows": rows, "k": k, "chart": _chart(ser, lang)}


def _chart(ser, lang):
    if len(ser) < 2:
        return ""
    W, H, l, r_, t, b = 420, 200, 34, 8, 12, 24
    vals = [v for _, a, c in ser for v in (a, c)]
    lo, hi = 0.0, max(vals) * 1.1
    X = lambda i: l + (W - l - r_) * i / (len(ser) - 1)
    Y = lambda v: t + (H - t - b) * (1 - (v - lo) / (hi - lo))
    p = lambda j: " ".join(f"{'M' if i == 0 else 'L'}{X(i):.1f},{Y(s[j]):.1f}" for i, s in enumerate(ser))
    g = [f'<svg viewBox="0 0 {W} {H}" class="lchart" role="img" aria-label="{_L(lang, "Score over time", "Score dans le temps")}">']
    step = 0.1
    v = 0.0
    while v <= hi:
        g.append(f'<line x1="{l}" x2="{W - r_}" y1="{Y(v):.1f}" y2="{Y(v):.1f}" stroke="#DCD5C8"/><text x="{l - 6}" y="{Y(v) + 3:.1f}" text-anchor="end" font-size="11" font-family="Geist Mono, monospace" fill="#5B6474">{_n(lang, v, 1)}</text>')
        v = round(v + step, 2)
    years = {}
    for i, (w, *_x) in enumerate(ser):
        years.setdefault(w[:4], i)
    for y, i in years.items():
        g.append(f'<line x1="{X(i):.1f}" x2="{X(i):.1f}" y1="{t}" y2="{H - b}" stroke="#DCD5C8" stroke-dasharray="2 3"/><text x="{X(i) + 4:.1f}" y="{H - 8}" font-size="11" font-family="Geist Mono, monospace" fill="#5B6474">{y}</text>')
    g.append(f'<path d="{p(2)}" fill="none" stroke="#737D8C" stroke-width="1.5" stroke-dasharray="5 3"/>')
    g.append(f'<path d="{p(1)}" fill="none" stroke="#16233A" stroke-width="2"/></svg>')
    return "".join(g)


def _pd_like_periods(rec: list[dict]):
    import datetime as _dt
    last = max(_dt.date.fromisoformat(r["week"][:10]) for r in rec)
    return last


def perf_periods(lang: str, data_dir: Path) -> dict:
    """Score over several look-back periods, like a fund's performance table (WCI routes, both horizons)."""
    rec = [r for r in _csv(data_dir / "data" / "model" / "champion_record.csv")
           if r["version"] == "with EC" and r["target"] in ("shanghai_rotterdam", "shanghai_genoa")]
    if not rec:
        return {}
    last = _pd_like_periods(rec)
    out = []
    for lab, days in ((_L(lang, "Last month", "Dernier mois"), 31), (_L(lang, "3 months", "3 mois"), 92),
                      (_L(lang, "6 months", "6 mois"), 183), (_L(lang, "1 year", "1 an"), 366), (_L(lang, "Since start", "Depuis le début"), 100000)):
        x = [r for r in rec if (last - dt.date.fromisoformat(r["week"][:10])).days < days]
        if not x:
            continue
        rps = sum(float(r["rps"]) for r in x) / len(x)
        ref = sum(float(r["rps_no_change"]) for r in x) / len(x)
        hit = sum(int(r["hit"]) for r in x) / len(x)
        g = 100 * (1 - rps / ref)
        out.append({"lab": lab, "gain": _pct(lang, g, 0, True), "cls": "good" if g > 0 else "bad", "rps": _n(lang, rps, 3),
                    "ref": _n(lang, ref, 3), "hit": _pct(lang, 100 * hit, 0), "hits": sum(int(r["hit"]) for r in x), "n": len(x)})
    first = min(r["week"][:10] for r in rec)
    return {"rows": out, "last": _d(lang, last) + " " + str(last.year), "first": first[:7]}


def _month_note(lang: str, m: str, x: list[dict], prev: list[dict] | None) -> tuple[str, list[str]]:
    """Plain facts for one month: what prices did, what the model announced, how often it was right."""
    import datetime as _dt
    words = [_L(lang, "down", "en baisse"), _L(lang, "stable", "stable"), _L(lang, "up", "en hausse")]
    real = [sum(1 for r in x if int(r["class"]) == i) for i in range(3)]
    said = [0, 0, 0]
    for r in x:
        p = [float(r["p_down"]), float(r["p_stable"]), float(r["p_up"])]
        said[p.index(max(p))] += 1
    n, hit = len(x), sum(int(r["hit"]) for r in x)
    top_r, top_s = real.index(max(real)), said.index(max(said))
    title = _dt.date.fromisoformat(m + "-01")
    months = {"en": "January February March April May June July August September October November December".split(),
              "fr": "Janvier Février Mars Avril Mai Juin Juillet Août Septembre Octobre Novembre Décembre".split()}[lang]
    lines = [_L(lang, f"Prices: {words[top_r]} in {real[top_r]} cases out of {n}.", f"Prix : {words[top_r]} {real[top_r]} fois sur {n}."),
             _L(lang, f"Model: mostly announced {words[top_s]} ({said[top_s]} out of {n}).", f"Modèle : surtout annoncé {words[top_s]} ({said[top_s]} fois sur {n})."),
             _L(lang, f"Right direction: {hit} out of {n}.", f"Bonne direction : {hit} fois sur {n}.")]
    prev_top = None
    if prev:
        c = [sum(1 for r in prev if int(r["class"]) == i) for i in range(3)]
        prev_top = c.index(max(c))
    if top_s != top_r and prev_top == top_s:
        lines.append(_L(lang, "Prices turned; the model carried on last month’s move.", "Le prix a changé de sens : le modèle a prolongé le mouvement du mois d’avant."))
    elif top_s != top_r:
        lines.append(_L(lang, "The model expected another move than the one that happened.", "Le modèle attendait un autre mouvement que celui qui a eu lieu."))
    elif hit * 3 >= n * 2:
        lines.append(_L(lang, "A clear move, and the model called it.", "Un mouvement net, que le modèle avait annoncé."))
    else:
        lines.append(_L(lang, "Right overall direction, but prices moved unevenly from week to week.", "Bon sens d’ensemble, mais des semaines irrégulières."))
    return f"{months[title.month - 1]} {title.year}", lines


def monthly_bars(lang: str, data_dir: Path) -> str:
    import html
    rec = [r for r in _csv(data_dir / "data" / "model" / "champion_record.csv")
           if r["version"] == "with EC" and r["target"] in ("shanghai_rotterdam", "shanghai_genoa")]
    by = {}
    for r in rec:
        by.setdefault(r["week"][:7], []).append(r)
    months = sorted(by)
    vals = []
    for m in months:
        x = by[m]
        rps = sum(float(r["rps"]) for r in x) / len(x)
        ref = sum(float(r["rps_no_change"]) for r in x) / len(x)
        vals.append((m, 100 * (1 - rps / ref)))
    if not vals:
        return ""
    g = []
    for cls, W, H, l in (("wide", 760, 280, 44), ("slim", 340, 250, 46)):
        r_, t, b = 6, 14, 30
        good = sum(1 for _, v in vals if v > 0)
        hi, lo = 100, min(-50, 50 * (min(v for _, v in vals) // 50))
        Y = lambda v: t + (H - t - b) * (hi - v) / (hi - lo)
        bw = (W - l - r_) / len(vals)
        g.append(f'<svg viewBox="0 0 {W} {H}" class="lchart bars {cls}" role="group" aria-label="{_L(lang, "Monthly gain of Narrows over the baseline", "Gain mensuel de Narrows face à la prévision de base")}">')
        v = lo
        while v <= hi:
            g.append(f'<line class="{"b0" if v == 0 else "bg"}" x1="{l}" x2="{W - r_}" y1="{Y(v):.1f}" y2="{Y(v):.1f}"/>'
                     f'<text x="{l - 8}" y="{Y(v) + 4:.1f}" text-anchor="end">{_pct(lang, v, 0, True)}</text>')
            v += 50
        short = {"en": "Jan Apr Jul Oct".split(), "fr": "janv. avr. juil. oct.".split()}[lang]
        w = bw * 0.68
        for i, (m, v) in enumerate(vals):
            x = l + i * bw + (bw - w) / 2
            y0, y1, rad = Y(0), Y(v), min(3, w / 2, abs(Y(v) - Y(0)))
            k = -1 if v > 0 else 1
            d = (f"M{x:.1f},{y0:.1f}V{y1 - k * rad:.1f}Q{x:.1f},{y1:.1f} {x + rad:.1f},{y1:.1f}H{x + w - rad:.1f}"
                 f"Q{x + w:.1f},{y1:.1f} {x + w:.1f},{y1 - k * rad:.1f}V{y0:.1f}Z")
            title, lines = _month_note(lang, m, by[m], by[months[i - 1]] if i else None)
            gain = _pct(lang, v, 0, True)
            g.append(f'<g class="mb {"good" if v > 0 else "bad"}" tabindex="0" data-t="{title}" data-g="{gain}" data-n="{html.escape("|".join(lines))}">'
                     f'<rect class="hit" x="{l + i * bw:.1f}" y="{t}" width="{bw:.1f}" height="{H - t - b}"/><path d="{d}"/>'
                     f'<title>{title} : {gain}. {" ".join(lines)}</title></g>')
            mm = int(m[5:])
            if mm in ((1, 4, 7, 10) if cls == "wide" else (1, 7)):
                g.append(f'<text x="{x + w / 2:.1f}" y="{H - 12}" text-anchor="middle">{short[(mm - 1) // 3]}{" " + m[2:4] if mm == 1 else ""}</text>')
        g.append("</svg>")
    head = _L(lang, f"Narrows did better than the baseline in {good} months out of {len(vals)}",
              f"Narrows a fait mieux que la prévision de base {good} mois sur {len(vals)}")
    hint = _L(lang, "Select a month to see why.", "Sélectionnez un mois pour voir pourquoi.")
    return f'<p class="bsum">{head}</p><p class="bhint">{hint}</p><div class="bwrap">' + "".join(g) + '<div class="btip" hidden></div></div>'


def _whole(ps: list[float]) -> list[int]:
    return [round(100 * v) for v in ps]


def _pn(lang: str, x: float) -> str:
    """Threshold without a useless decimal: 2 %, 1,5 %."""
    return _n(lang, x, 0 if float(x).is_integer() else 1)


def _event(lang: str, k: str, p: float, band: str) -> str:
    """The forecast event in words, with its own threshold: no 'very likely' without a published calibration."""
    pct = _pct(lang, 100 * p, 0)
    txt = {"up": _L(lang, f"Rise of more than {band}: {pct}", f"Hausse de plus de {band} : {pct}"),
           "down": _L(lang, f"Fall of more than {band}: {pct}", f"Baisse de plus de {band} : {pct}"),
           "stable": _L(lang, f"Move within ±{band}: {pct}", f"Variation comprise entre −{band} et +{band} : {pct}")}[k]
    return txt + ("" if p >= .5 else _L(lang, ", the most likely of the three but no majority", ", la plus probable des trois mais sans majorité"))


def live_forecasts(lang: str, rows: list[dict], prices: dict, today: dt.date) -> list[dict]:
    """Freight cards. `rows` come from official.current_rows: logged values when the forecast is locked.
    `prices`: {route: {date: dollars}}; the range in dollars starts from the price the forecast started from."""
    names = {"shanghai_rotterdam": "Shanghai–Rotterdam", "shanghai_genoa": _L(lang, "Shanghai–Genoa", "Shanghai–Gênes")}
    out = []
    for r in rows:
        p = {"down": float(r["p_down"]), "stable": float(r["p_stable"]), "up": float(r["p_up"])}
        k = max(p, key=p.get)
        band = _pn(lang, float(r["band_pct"])) + (" %" if lang == "fr" else "%")
        icon = {"up": "▲", "down": "▼", "stable": "="}[k]
        lab = {"up": _L(lang, "Up", "Hausse"), "down": _L(lang, "Down", "Baisse"), "stable": _L(lang, "Stable", "Stable")}[k]
        seen = {d: v for d, v in prices.get(r["target"], {}).items() if d <= (dt.date.fromisoformat(r["week"]) + dt.timedelta(days=1)).isoformat()}
        cur = (seen[max(seen)], None, max(seen)) if seen else None
        tw = dt.date.fromisoformat(r["target_week"]); wk = dt.date.fromisoformat(r["week"]); mk = dt.date.fromisoformat(r["made"])
        whole = _whole([p["down"], p["stable"], p["up"]])
        q10, q90 = float(r["q10"]), float(r["q90"])
        price = ""
        if cur:
            lo_p, hi_p = round(cur[0] * (1 + q10 / 100)), round(cur[0] * (1 + q90 / 100))
            price = (f"{_n(lang, lo_p)} à {_n(lang, hi_p)} $" if lang == "fr" else f"${_n(lang, lo_p)} to ${_n(lang, hi_p)}")
        cd = dt.date.fromisoformat(str(cur[2])[:10]) if cur else None
        out.append({"key": r["target"], "name": names.get(r["target"], r["target"]), "h": int(r["h"]), "dir": k, "icon": icon, "lab": lab, "event": _event(lang, k, p[k], band), "st": status(lang, r), "expired": tw < today,
                    "p": _pct(lang, 100 * p[k], 0), "pd": whole[0], "ps": whole[1], "pu": whole[2],
                    "p_sum": sum(whole), "p_dec": " · ".join(_pct(lang, 100 * p[c], 1) for c in ("down", "stable", "up")),
                    "pd_t": _pct(lang, 100 * p["down"], 0), "ps_t": _pct(lang, 100 * p["stable"], 0), "pu_t": _pct(lang, 100 * p["up"], 0),
                    "lo": _pct(lang, q10, 1, True), "hi": _pct(lang, q90, 1, True), "price_range": price,
                    "band": band, "target_week": f"{_d(lang, tw)} {tw.year}", "target_short": _d(lang, tw),
                    "data_week": _d(lang, wk), "made": _d(lang, mk),
                    "now": (((_n(lang, cur[0]) + " $") if lang == "fr" else "$" + _n(lang, cur[0])) if cur else ""),
                    "now_date": _d(lang, cd) if cd else ""})
    return out


def traffic_live(lang: str, rows: list[dict]) -> list[dict]:
    """Traffic cards, from official.current_rows (logged values when the forecast is locked)."""
    names = {"suez": "Suez", "bab": "Bab el-Mandeb", "hormuz": _L(lang, "Hormuz", "Ormuz"), "cape_share": _L(lang, "Share via the Cape", "Part du Cap")}
    order = ["suez", "bab", "cape_share", "hormuz"]
    out = []
    for r in sorted(rows, key=lambda r: (int(r["h"]), order.index(r["target"]) if r["target"] in order else 9)):
        p = {"down": float(r["p_down"]), "stable": float(r["p_stable"]), "up": float(r["p_up"])}
        k = max(p, key=p.get)
        share = r["unit"] == "pt"
        lvl = float(r["level"])
        out.append({"name": names.get(r["target"], r["target"]), "h": int(r["h"]), "dir": k,
                    "icon": {"up": "▲", "down": "▼", "stable": "="}[k],
                    "lab": {"up": _L(lang, "More ships", "Plus de navires"), "down": _L(lang, "Fewer ships", "Moins de navires"), "stable": _L(lang, "Stable", "Stable")}[k]
                    if not share else {"up": _L(lang, "More via the Cape", "Plus par le Cap"), "down": _L(lang, "Less via the Cape", "Moins par le Cap"), "stable": _L(lang, "Stable", "Stable")}[k],
                    "p": _pct(lang, 100 * p[k], 0), "pd": round(100 * p["down"]), "ps": round(100 * p["stable"]), "pu": round(100 * p["up"]),
                    "p_sum": round(100 * p["down"]) + round(100 * p["stable"]) + round(100 * p["up"]), "obs_end": _d(lang, dt.date.fromisoformat(r["week"])),
                    "now": _pct(lang, lvl, 0) if share else (_n(lang, lvl, 1) + _L(lang, " ships/d", " navires/j")),
                    "st": status(lang, r), "event": _event(lang, k, p[k], _pn(lang, float(r["band"])) + (" point" + ("s" if float(r["band"]) > (1 if lang == "en" else 1.99) else "") if share else _L(lang, "%", " %"))), "weak": float(r["skill_pct"]) < 5, "hz": r["target"] == "hormuz", "lvl": _n(lang, lvl, 0 if lvl >= 10 else 1), "few": lvl < 2, "norm": _n(lang, float(r["normal"]), 0), "target_week": f"{_d(lang, dt.date.fromisoformat(r['target_week']))} {r['target_week'][:4]}"})
    return out

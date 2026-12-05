"""Data for the Outlook page: this week's forecast slots, current prediction markets, simulated score history."""
from __future__ import annotations

import csv
import datetime as dt
import json
import re
from pathlib import Path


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
    return f"{d.day} {MONTHS_FR[d.month - 1]}" if lang == "fr" else d.strftime("%-d %b")


VARS = [  # key, en, fr, kind
    ("shanghai_rotterdam", "WCI Shanghai → Rotterdam", "WCI Shanghai → Rotterdam", "freight"),
    ("shanghai_genoa", "WCI Shanghai → Genoa", "WCI Shanghai → Gênes", "freight"),
    ("suez", "Suez transits", "Passages à Suez", "traffic"),
    ("bab", "Bab el-Mandeb transits", "Passages à Bab el-Mandeb", "traffic"),
    ("hormuz", "Hormuz transits", "Passages à Ormuz", "traffic"),
    ("cape_share", "Cape share", "Part du Cap", "traffic"),
]
TRAFFIC_KEY = {"suez": "suez", "bab": "bab_el_mandeb", "hormuz": "hormuz"}

MARKETS = [  # Kalshi weekly ladder prefix, our strait key
    ("KXSUEZWEEKLY", "suez", "Suez"),
    ("KXBABELMANDEBWEEKLY", "bab_el_mandeb", "Bab el-Mandeb"),
    ("KXHORMUZWEEKLY", "hormuz", "Hormuz"),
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
    rows = _csv(data_dir / "data" / "clean" / "prediction_markets.csv")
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
            "name": name,
            "period": f"{_d(lang, a)} – {_d(lang, b)}",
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
    names["shanghai_los_angeles"] = _L(lang, "WCI Shanghai → Los Angeles (control)", "WCI Shanghai → Los Angeles (témoin)")
    rows = []
    for r in summ:
        if r["version"] != "with EC" or r["target"] == "ec_front":
            continue
        rows.append({"name": names[r["target"]], "h": int(r["h"]), "n": int(r["weeks"]),
                     "rps": float(r["rps"]), "ref": float(r["rps_no_change"]), "hit": float(r["hit"]),
                     "ctrl": r["target"] == "shanghai_los_angeles", "kind": "freight"})
    for r in tb:
        rows.append({"name": names[r["target"]], "h": int(r["h"]), "n": int(r["n"]), "rps": float(r["rps"]),
                     "ref": float(r["rps_no_change"]), "hit": float(r["hit"]), "ctrl": False, "kind": "traffic"})
    order = {k: i for i, (k, *_r) in enumerate(VARS)}
    for r in rows:
        r["gain"] = 100 * (1 - r["rps"] / r["ref"])
        r["gain_txt"] = _pct(lang, r["gain"], 0, True)
        r["cls"] = "good" if r["gain"] > 0 else "bad"
        r["rps_txt"], r["ref_txt"], r["hit_txt"] = _n(lang, r["rps"], 3), _n(lang, r["ref"], 3), _pct(lang, 100 * r["hit"], 0)
    rows.sort(key=lambda r: (r["ctrl"], r["kind"] != "freight", r["name"], r["h"]))
    # headline: WCI Rotterdam + Genoa, both horizons, pooled week by week
    wci = [r for r in rec if r["target"] in ("shanghai_rotterdam", "shanghai_genoa")]
    k = {}
    if wci:
        n = len(wci)
        rps = sum(float(r["rps"]) for r in wci) / n
        ref = sum(float(r["rps_no_change"]) for r in wci) / n
        hit = sum(int(r["hit"]) for r in wci) / n
        k = {"rps": _n(lang, rps, 3), "ref": _n(lang, ref, 3), "gain": _pct(lang, 100 * (1 - rps / ref), 0, True),
             "hit": _pct(lang, 100 * hit, 0), "n": n, "from": wci[0]["week"][:4], "to": max(r["week"] for r in wci)}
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

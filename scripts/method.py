"""Data for the Method page. Every figure and every data-dependent sentence comes from the Narrows repository."""
from __future__ import annotations

import csv
import datetime as dt
from pathlib import Path

from official import status

ORDER = ["suez", "bab_el_mandeb", "cape", "hormuz", "malacca", "gibraltar"]
NAMES = {"suez": ("Suez", "Suez"), "bab_el_mandeb": ("Bab el-Mandeb", "Bab el-Mandeb"), "cape": ("The Cape", "Le Cap"),
         "hormuz": ("Hormuz", "Ormuz"), "malacca": ("Malacca", "Malacca"), "gibraltar": ("Gibraltar", "Gibraltar")}
SERIES = [  # key, en, fr, kind
    ("shanghai_rotterdam", "Shanghai–Rotterdam", "Shanghai–Rotterdam", "freight"),
    ("shanghai_genoa", "Shanghai–Genoa", "Shanghai–Gênes", "freight"),
    ("suez", "Suez", "Suez", "traffic"), ("bab", "Bab el-Mandeb", "Bab el-Mandeb", "traffic"),
    ("hormuz", "Hormuz", "Ormuz", "traffic"), ("cape_share", "Cape share", "Part du Cap", "traffic")]
MONTHS = {"en": "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split(),
          "fr": "janv. févr. mars avr. mai juin juil. août sept. oct. nov. déc.".split()}


def _csv(p: Path) -> list[dict]:
    if not p.exists():
        return []
    with p.open(encoding="utf-8") as f:
        return list(csv.DictReader(f))


def _mean(xs):
    xs = list(xs)
    return sum(xs) / len(xs) if xs else 0.0


def method_view(lang: str, data_dir: Path, live: dict) -> dict:
    """`live`: official.current_rows, so the twelve forecasts shown are the logged ones once locked."""
    fr = lang == "fr"
    L = lambda en, f: f if fr else en

    def num(x, d=1):
        s = f"{abs(x):,.{d}f}"
        if fr:
            s = s.replace(",", " ").replace(".", ",")
        return ("−" if x < 0 else "") + s

    def pct(x, d=1, sign=False):
        return ("+" if sign and x > 0 else "") + num(x, d) + (" %" if fr else "%")

    def day(d, year=True):
        d = dt.date.fromisoformat(d) if isinstance(d, str) else d
        return f"{'1er' if fr and d.day == 1 else d.day} {MONTHS[lang][d.month - 1]}" + (f" {d.year}" if year else "")

    def month(d):
        return f"{MONTHS[lang][int(d[5:7]) - 1]} {d[:4]}"

    clean, model = data_dir / "data" / "clean", data_dir / "data" / "model"

    # ---- 01 and 02: weekly traffic against a normal week
    alerts = _csv(clean / "alerts.csv")
    straits = []
    for k in ORDER:
        rows = sorted((r for r in alerts if r["key"] == k), key=lambda r: r["week_end"])[-52:]
        last, sigma, gap = rows[-1], float(rows[-1]["sigma_pct"]), float(rows[-1]["gap_pct"])
        state = "normal" if last["level"] == "green" else ("below" if gap < 0 else "above")
        straits.append({"key": k, "name": L(*NAMES[k]), "d": [r["week_end"] for r in rows],
                        "v": [float(r["n_total"]) for r in rows], "n": [float(r["normal"]) for r in rows],
                        "g": [float(r["gap_pct"]) for r in rows], "s": sigma, "gap": gap, "state": state,
                        "icon": {"below": "▼", "normal": "●", "above": "▲"}[state], "gap_txt": pct(gap, 1, True),
                        "range": pct(2 * sigma), "level": {"green": L("Usual", "Courant"), "orange": L("Marked", "Marqué"), "red": L("Strong", "Fort")}[last["level"]]})
    by_key = {s["key"]: s for s in straits}
    last_row = max((r for r in alerts if r["key"] == "suez"), key=lambda r: r["week_end"])
    end, iso_week = dt.date.fromisoformat(last_row["week_end"]), int(last_row["iso_week"])
    week_days = [end - dt.timedelta(days=i) for i in range(6, -1, -1)]

    daily: dict = {}
    for r in _csv(clean / "portwatch_straits.csv"):
        if r["strait"] in ("Suez Canal", "Cape of Good Hope") and r["n_total"]:
            daily.setdefault(r["strait"], {})[dt.date.fromisoformat(r["date"])] = float(r["n_total"])
    suez_d = [daily["Suez Canal"].get(d, 0) for d in week_days]
    cape_d = [daily["Cape of Good Hope"].get(d, 0) for d in week_days]
    n_suez, n_cape = round(sum(suez_d)), round(sum(cape_d))
    n_prev = round(sum(daily["Suez Canal"].get(d - dt.timedelta(days=7), 0) for d in week_days))
    normal, gap = float(last_row["normal"]), float(last_row["gap_pct"])
    weekly = 100 * (n_suez / n_prev - 1) if n_prev else 0.0
    span = L(f"{day(week_days[0], False)} to {day(end)}", f"{day(week_days[0], False)} au {day(end)}")
    if iso_week > 43:
        ref_txt = L(f"Week {iso_week} is compared with 2019 alone: {num(round(normal * 7), 0)} transits, or {num(normal)} a day.",
                    f"La semaine {iso_week} n’a que l’année 2019 pour référence : {num(round(normal * 7), 0)} passages, soit {num(normal)} par jour.")
    else:
        ref_txt = L(f"Week {iso_week} is compared with the average of 2019 and 2023: {num(normal)} ships a day.",
                    f"La semaine {iso_week} se compare à la moyenne de 2019 et 2023 : {num(normal)} navires par jour.")
    ref_txt += L(f" The gap is 100 × ({num(n_suez, 0)} ÷ {num(round(normal * 7), 0)} − 1), or {pct(gap, 1, True)}.",
                 f" L’écart vaut 100 × ({num(n_suez, 0)} ÷ {num(round(normal * 7), 0)} − 1), soit {pct(gap, 1, True)}.")
    week = {"num": iso_week, "end": day(end), "end_short": day(end, False), "span": span, "n": num(n_suez, 0), "per_day": num(n_suez / 7),
            "prev_day": num(n_prev / 7), "weekly": pct(weekly, 1, True), "gap": pct(gap, 1, True), "state": by_key["suez"]["state"],
            "icon": by_key["suez"]["icon"], "ref_txt": ref_txt, "normal": num(normal),
            "bars": [round(100 * v / max(suez_d)) for v in suez_d], "obs_w": n_suez / 7 / max(n_suez / 7, normal), "norm_w": normal / max(n_suez / 7, normal)}

    # takeaway sentences, built from the data
    cape, hz, sz = by_key["cape"], by_key["hormuz"], by_key["suez"]

    def lvl(s):
        return num(s["v"][-1])
    alert_intro = L(f"At Hormuz we count {lvl(hz)} ships a day, against {num(hz['n'][-1])} in a normal week. At the Cape, traffic is {pct(abs(cape['gap']))} {'above' if cape['gap'] > 0 else 'below'} normal.",
                    f"À Ormuz, on compte {lvl(hz)} navires par jour, contre {num(hz['n'][-1])} en semaine normale. Au Cap, le trafic est {'au-dessus' if cape['gap'] > 0 else 'en dessous'} de sa normale de {pct(abs(cape['gap']))}.")
    ratio = abs(sz["gap"]) / sz["s"] if sz["s"] else 0
    alert_note = L(f"At Suez, a gap of {pct(abs(sz['gap']))} is {num(ratio)} times the usual swing of {pct(sz['s'])}.",
                   f"À Suez, un écart de {pct(abs(sz['gap']))} représente {num(ratio)} fois la variation habituelle de {pct(sz['s'])}.")
    signals = sorted(straits, key=lambda s: s["gap"])

    # ---- 03: Cape or Suez
    share = 100 * n_cape / (n_cape + n_suez)
    top = max(cape_d + suez_d)
    routes = {"cape": num(n_cape, 0), "suez": num(n_suez, 0), "total": num(n_cape + n_suez, 0), "share": pct(share), "rest": pct(100 - share),
              "share_w": round(share, 2), "of100": num(share, 0), "span": span,
              "days": [{"d": day(d, False), "cape": num(c, 0), "suez": num(s, 0), "hc": round(100 * c / top), "hs": round(100 * s / top)}
                       for d, c, s in zip(week_days, cape_d, suez_d)]}

    # ---- 04: the Cape input of the freight model (same windows as narrows/model/features.py)
    freight, traffic = live["freight"], live["traffic"]
    origin = dt.date.fromisoformat(freight[0]["week"])
    cut = origin - dt.timedelta(days=10)
    cd = daily["Cape of Good Hope"]
    cut = max(d for d in cd if d <= cut)
    m28, m364 = (_mean(cd[d] for d in (cut - dt.timedelta(days=i) for i in range(n)) if d in cd) for n in (28, 364))
    r = 100 * (m28 / m364 - 1)
    cape_in = {"cut": day(cut), "m28": num(m28), "m364": num(m364), "w28": round(100 * m28 / max(m28, m364)), "w364": round(100 * m364 / max(m28, m364)),
               "made": day(freight[0]["made"]),
               "note": L(f"Recent Cape traffic is {pct(abs(r))} {'above' if r > 0 else 'below'} its 364-day average. On the map it is {pct(abs(cape['gap']))} {'above' if cape['gap'] > 0 else 'below'} a normal week: the dates and the yardstick differ.",
                         f"Le trafic récent du Cap est {'supérieur' if r > 0 else 'inférieur'} de {pct(abs(r))} à sa moyenne sur 364 jours. Sur la carte, il est {'au-dessus' if cape['gap'] > 0 else 'en dessous'} de la normale de la semaine de {pct(abs(cape['gap']))} : les dates et la base de comparaison diffèrent.")}

    # ---- 05: this week's twelve forecasts
    fc = {(x["target"], int(x["h"])): x for x in freight + traffic}
    horizons = []
    for h in (1, 4):
        rows = []
        for key, en, f_, kind in SERIES:
            x = fc.get((key, h))
            if not x:
                continue
            p = [float(x[c]) for c in ("p_down", "p_stable", "p_up")]
            best = p.index(max(p))
            band = float(x["band_pct"] if kind == "freight" else x["band"])
            unit = L(" pt", " pt") if x.get("unit") == "pt" else (" %" if fr else "%")
            b = num(band) + unit
            text = [L(f"The most likely outcome is a fall ({pct(100 * p[0])}): a change below −{b}.", f"Le scénario le plus probable est la baisse ({pct(100 * p[0])}) : une variation inférieure à −{b}."),
                    L(f"The most likely outcome is stability ({pct(100 * p[1])}): a change between −{b} and +{b}.", f"Le scénario le plus probable est la stabilité ({pct(100 * p[1])}) : une variation entre −{b} et +{b}."),
                    L(f"The most likely outcome is a rise ({pct(100 * p[2])}): a change above +{b}.", f"Le scénario le plus probable est la hausse ({pct(100 * p[2])}) : une variation au-delà de +{b}.")][best]
            rows.append({"name": L(en, f_), "kind": kind, "best": best, "band": L(f"−{b} to +{b}", f"−{b} à +{b}"), "text": text,
                         "from": day(x["week"]), "to": day(x["target_week"]), "st": status(lang, x)["label"], "left": status(lang, x)["left"], "p": [pct(100 * v) for v in p], "w": [round(100 * v, 1) for v in p]})
        horizons.append({"h": h, "rows": rows})

    # ---- 06 and 07: scores on past data
    rec = [x for x in _csv(model / "champion_record.csv") if x["version"] == "with EC" and x["target"] in ("shanghai_rotterdam", "shanghai_genoa")]
    tb = {(x["target"], int(x["h"])): x for x in _csv(model / "traffic_backtest_summary.csv")}
    fs = {(x["target"], int(x["h"])): x for x in _csv(model / "champion_record_summary.csv") if x["version"] == "with EC"}
    gain = lambda rows, col="rps": 100 * (1 - _mean(float(x[col]) for x in rows) / _mean(float(x["rps_no_change"]) for x in rows))
    n = len(rec)
    hits = sum(int(x["hit"]) for x in rec)
    total = {"n": num(n, 0), "rps": num(_mean(float(x["rps"]) for x in rec), 3), "ref": num(_mean(float(x["rps_no_change"]) for x in rec), 3),
             "trend": num(_mean(float(x["rps_trend"]) for x in rec), 3), "gain": pct(gain(rec)), "hit": pct(100 * hits / n), "hits": num(hits, 0),
             "bar": round(100 - gain(rec), 1), "from": month(min(x["week"] for x in rec)), "to": month(max(x["week"] for x in rec))}
    hz_gain = {h: gain([x for x in rec if int(x["h"]) == h]) for h in (1, 4)}
    total.update({"g1": pct(hz_gain[1]), "g4": pct(hz_gain[4]), "g1w": round(min(100, 100 * hz_gain[1] / max(hz_gain.values())), 1),
                  "g4w": round(min(100, 100 * hz_gain[4] / max(hz_gain.values())), 1), "g1v": hz_gain[1], "g4v": hz_gain[4], "fade": hz_gain[4] < hz_gain[1]})
    scores = []
    for key, en, f_, kind in SERIES:
        row = {"name": L(en, f_), "kind": kind, "h": []}
        for h in (1, 4):
            x = (fs if kind == "freight" else tb).get((key, h))
            if not x:
                continue
            rps, ref, hit = float(x["rps"]), float(x["rps_no_change"]), 100 * float(x["hit"])
            g = 100 * (1 - rps / ref)
            row["h"].append({"h": h, "gain": pct(g, 1, True), "g": g, "hit": pct(hit, 0), "hw": round(hit, 1),
                             "n": int(x["weeks" if kind == "freight" else "n"]), "rps": num(rps, 3), "ref": num(ref, 3)})
        scores.append(row)
    values = [v["g"] for s in scores for v in s["h"]]
    lo, hi = min(0, 10 * (min(values) // 10)), 10 * (max(values) // 10 + 1)
    at = lambda g: round(100 * (g - lo) / (hi - lo), 2)
    for s in scores:
        for v in s["h"]:
            v["x"] = at(v["g"])
    ticks = {"gain": [{"x": at(t), "lab": pct(t, 0, True)} for t in range(int(lo), int(hi) + 1, 10)],
             "hit": [{"x": t, "lab": pct(t, 0)} for t in (0, 25, 50, 75, 100)]}
    years = sorted({k[6:] for r_ in tb.values() for k in r_ if k.startswith("skill_2")})
    year = years[-1]
    losses = []
    for h in (1, 4):
        rows = [{"name": L(en, f_), "g": float(tb[(k, h)]["skill_" + year])} for k, en, f_, kind in SERIES if kind == "traffic" and tb[(k, h)]["skill_" + year]]
        big = max(abs(x["g"]) for x in rows)
        for x in rows:
            x["txt"], x["w"] = pct(x["g"], 1, True), round(34 * abs(x["g"]) / big, 1)
        bad = [x for x in rows if x["g"] < 0]
        names = L(" and ", " et ").join(f"{x['name']} ({x['txt']})" for x in bad)
        note = (L(f"In {year}, the model did worse than the baseline for {names}.", f"En {year}, le modèle a fait moins bien que la référence pour : {names}.")
                if bad else L(f"In {year}, the model did better than the baseline on all four series.", f"En {year}, le modèle a fait mieux que la référence sur les quatre séries."))
        losses.append({"h": h, "rows": rows, "note": note})
    halves = []
    for y in sorted({x["week"][:4] for x in rec}):
        for half, months in ((1, range(1, 7)), (2, range(7, 13))):
            part = [x for x in rec if x["week"][:4] == y and int(x["week"][5:7]) in months]
            if len(part) >= 60:
                halves.append({"g": gain(part), "lab": L(f"{'first' if half == 1 else 'second'} half of {y}", f"{'premier' if half == 1 else 'second'} semestre {y}"),
                               "rps": num(_mean(float(x['rps']) for x in part), 3), "ref": num(_mean(float(x['rps_no_change']) for x in part), 3)})
    worst, best = (min(halves, key=lambda x: x["g"]), max(halves, key=lambda x: x["g"])) if halves else (None, None)
    # first and last origin week, horizon by horizon: the four-week test starts later and ends earlier
    tbf = _csv(model / "traffic_backtest_forecasts.csv")
    def bounds(rows, h):
        w = [x["week"] for x in rows if int(x["h"]) == h]
        return {"from": day(min(w)), "to": day(max(w))}
    spans, t_spans = ({h: bounds(rows, h) for h in (1, 4)} for rows in (rec, tbf))
    traffic_dates = [x["week"] for x in _csv(model / "traffic_backtest_forecasts.csv")]
    return {"week": week, "straits": straits, "signals": signals, "alert_intro": alert_intro, "alert_note": alert_note, "routes": routes,
            "cape_in": cape_in, "horizons": horizons, "made": day(freight[0]["made"]), "st": status(lang, freight[0]), "spans": spans, "t_spans": t_spans,
            "total": total, "scores": scores, "ticks": ticks, "losses": losses, "year": year, "worst": worst, "best": best,
            "t_from": month(min(traffic_dates)), "t_to": month(max(traffic_dates))}

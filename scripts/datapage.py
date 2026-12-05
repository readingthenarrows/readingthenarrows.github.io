"""Data behind the Data page (same format as the validated Asia–Europe Freight Monitor).

build_data(code_repo, private_repo) returns a dict with:
  events, weekly_wide, weekly_table, kpi, leadlag, corr_matrix, event_moves, traffic_price
Weeks are Drewry's Thursdays. Without the private repository the freight columns are left empty.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
ROUTES = {"shanghai_rotterdam": "rotterdam", "shanghai_genoa": "genoa", "shanghai_los_angeles": "los_angeles",
          "composite": "composite", "rotterdam_shanghai": "rotterdam_shanghai", "los_angeles_shanghai": "los_angeles_shanghai",
          "new_york_rotterdam": "new_york_rotterdam", "rotterdam_new_york": "rotterdam_new_york", "shanghai_new_york": "shanghai_new_york"}
MARKETS = {"brent_usd_bbl": "brent", "heating_oil_usd_gal": "heating_oil", "eurusd": "eurusd", "maersk_b_dkk": "maersk", "hapag_lloyd_eur": "hapag"}
STRAITS = {"Suez Canal": "suez", "Bab el-Mandeb Strait": "bab_el_mandeb", "Cape of Good Hope": "cape", "Malacca Strait": "malacca",
           "Strait of Hormuz": "hormuz", "Gibraltar Strait": "gibraltar", "Bosporus Strait": "bosporus", "Taiwan Strait": "taiwan"}
COVID = (pd.Timestamp("2020-07-01"), pd.Timestamp("2022-06-30"))
PERIODS = {"pre": (None, "2020-06-30"), "covid": ("2020-07-01", "2022-06-30"), "post": ("2022-07-01", "2023-12-14"),
           "redsea": ("2023-12-15", "2026-08-24")}
CORR_SERIES = ["rotterdam", "genoa", "los_angeles", "ec_front", "brent", "heating_oil", "maersk", "hapag"]
LEAD_SERIES = ["ec_front", "brent", "heating_oil", "maersk", "hapag", "composite", "suez", "cape"]


def _r(x, nd=1):
    return None if x is None or (isinstance(x, float) and not np.isfinite(x)) or pd.isna(x) else round(float(x), nd)


def _asof(daily: pd.Series, weeks: pd.DatetimeIndex) -> pd.Series:
    """Last value on or before each week date."""
    s = daily.dropna().sort_index()
    return s.reindex(s.index.union(weeks)).ffill().reindex(weeks)


def build_data(code: Path, private: Path | None) -> dict:
    clean = code / "data" / "clean"
    # --- weeks: Drewry Thursdays (or plain Thursdays without the private data)
    if private and (private / "data" / "model" / "drewry_weekly.csv").exists():
        dw = pd.read_csv(private / "data" / "model" / "drewry_weekly.csv", parse_dates=["week"])
        dw = dw[dw["route"].isin(ROUTES)]
        weeks = pd.DatetimeIndex(sorted(dw["week"].unique()))
        price = dw.pivot_table(index="week", columns="route", values="usd_per_40ft").rename(columns=ROUTES).reindex(weeks)
        filled = dw.assign(f=dw["filled"].astype(str).str.lower().eq("true")).pivot_table(index="week", columns="route", values="f", aggfunc="max").rename(columns=ROUTES).reindex(weeks)
    else:
        weeks = pd.date_range("2019-01-03", pd.Timestamp.today().normalize(), freq="W-THU")
        price = pd.DataFrame(index=weeks, columns=list(ROUTES.values()), dtype=float)
        filled = pd.DataFrame(False, index=weeks, columns=list(ROUTES.values()))
    w = pd.DataFrame(index=weeks)
    for c in ROUTES.values():
        w[c] = price[c] if c in price else np.nan
    # --- EC futures (front contract) and markets, last value at each Thursday
    ec = pd.read_csv(clean / "ec_front.csv", parse_dates=["date"]).set_index("date").sort_index()
    w["ec_front"] = _asof(ec["front_settle"], weeks)
    w["ec_contract"] = _asof(ec["front_contract"], weeks).where(w["ec_front"].notna())
    mk = pd.read_csv(clean / "markets.csv", parse_dates=["date"])
    for src, k in MARKETS.items():
        w[k] = _asof(mk[mk["series"] == src].set_index("date")["value"], weeks)
    # --- straits: 7-day mean of daily transits ending on the Thursday
    pw = pd.read_csv(clean / "portwatch_straits.csv", parse_dates=["date"])
    pw = pw[pw["strait"].isin(STRAITS)].pivot_table(index="date", columns="strait", values="n_total").rename(columns=STRAITS).sort_index()
    roll = pw.rolling(7, min_periods=7).mean()
    last_day = pw.index.max()
    for k in STRAITS.values():
        s = roll[k].reindex(weeks)
        s[weeks > last_day] = np.nan
        w[k] = s
        iso = pd.Series(weeks.isocalendar().week.to_numpy(), index=weeks)
        base19 = s[weeks.year == 2019].groupby(iso[weeks.year == 2019]).mean()
        w[k + "_vs19"] = 100 * (s / iso.map(base19).to_numpy() - 1)
        w[k + "_yoy"] = 100 * (s / s.shift(52) - 1)
    # --- events under way each week
    events = json.loads((ROOT / "data" / "events.json").read_text(encoding="utf-8"))

    def active(e, d):
        start = pd.Timestamp(e["date"])
        if d < start:
            return False
        end = e.get("end_date")
        if end == "ongoing":
            return True
        if end is None:  # a dated shock: shown for the four weeks that follow it
            return d < start + pd.Timedelta(days=28)
        return d <= pd.Timestamp(end)

    def under_way(d):
        out = [e for e in events if e.get("date") and active(e, d)]
        return " · ".join(e["short_en"] for e in out) or None, " · ".join(e["short_fr"] for e in out) or None

    ev_txt = [under_way(d) for d in weeks]
    pct = lambda s, n: 100 * (s / s.shift(n) - 1)
    wide, table = [], []
    for i, d in enumerate(weeks):
        r = {"week": d.strftime("%Y-%m-%d")}
        for c in ["rotterdam", "genoa", "los_angeles"]:
            r[c] = _r(w.at[d, c], 0)
        r["ec_front"] = _r(w.at[d, "ec_front"], 1)
        r["ec_contract"] = w.at[d, "ec_contract"] if isinstance(w.at[d, "ec_contract"], str) else None
        for c, nd in [("brent", 2), ("heating_oil", 4), ("eurusd", 4), ("maersk", 0), ("hapag", 1)]:
            r[c] = _r(w.at[d, c], nd)
        for c in ["composite", "rotterdam_shanghai", "los_angeles_shanghai", "new_york_rotterdam", "rotterdam_new_york", "shanghai_new_york"]:
            r[c] = _r(w.at[d, c], 0)
        for k in STRAITS.values():
            r[k] = _r(w.at[d, k], 1)
        for k in STRAITS.values():
            r[k + "_vs19"] = _r(w.at[d, k + "_vs19"], 1)
        for k in STRAITS.values():
            r[k + "_yoy"] = _r(w.at[d, k + "_yoy"], 1)
        for c in ["los_angeles", "genoa", "rotterdam", "shanghai_new_york"]:
            r[c + "_interp"] = "yes" if (c in filled and bool(filled.at[d, c]) is True) else None
        wide.append(r)
        t = {"week": r["week"]}
        for c in ["rotterdam", "genoa", "los_angeles", "ec_front"]:
            t[c] = r[c]
            t[c + "_wow"] = _r(pct(w[c], 1).iloc[i], 1)
            t[c + "_interp"] = r.get(c + "_interp")
        for c in ["rotterdam", "genoa"]:
            t[c + "_4w"] = _r(pct(w[c], 4).iloc[i], 1)
            t[c + "_13w"] = _r(pct(w[c], 13).iloc[i], 1)
            t[c + "_eur"] = _r(w.at[d, c] / w.at[d, "eurusd"], 0) if pd.notna(w.at[d, c]) and pd.notna(w.at[d, "eurusd"]) else None
        # keep the column order of the validated page
        t = {k: t[k] for k in ["week", "rotterdam", "rotterdam_wow", "rotterdam_interp", "genoa", "genoa_wow", "genoa_interp",
                               "los_angeles", "los_angeles_wow", "los_angeles_interp", "ec_front", "ec_front_wow", "ec_front_interp",
                               "rotterdam_4w", "rotterdam_13w", "rotterdam_eur", "genoa_4w", "genoa_13w", "genoa_eur"]}
        for c in ["composite", "shanghai_new_york", "rotterdam_shanghai", "los_angeles_shanghai", "new_york_rotterdam", "rotterdam_new_york",
                  "brent", "heating_oil", "eurusd", "maersk", "hapag"]:
            t[c] = r[c]
        for k in ["suez", "bab_el_mandeb", "cape"]:
            t[k] = r[k]
            t[k + "_yoy"] = r[k + "_yoy"]
        t["event_en"], t["event_fr"] = ev_txt[i]
        table.append(t)

    # --- KPI tiles: last Drewry week for the routes, last daily value for EC and Brent
    kpi = []
    for c in ["rotterdam", "genoa", "los_angeles"]:
        s = w[c].dropna()
        if len(s) > 4:
            kpi.append({"series": c, "date": s.index[-1].strftime("%Y-%m-%d"), "value": _r(s.iloc[-1], 0), "chg1w": _r(s.iloc[-1] - s.iloc[-2], 0),
                        "chg1w_pct": _r(100 * (s.iloc[-1] / s.iloc[-2] - 1), 1), "chg4_pct": _r(100 * (s.iloc[-1] / s.iloc[-5] - 1), 1)})
    for c, daily in [("ec_front", ec["front_settle"]), ("brent", mk[mk["series"] == "brent_usd_bbl"].set_index("date")["value"])]:
        s = daily.dropna().sort_index()
        if len(s):
            d0 = s.index[-1]
            a1, a4 = s[s.index <= d0 - pd.Timedelta(days=7)], s[s.index <= d0 - pd.Timedelta(days=28)]
            nd = 1 if c == "ec_front" else 2
            kpi.append({"series": c, "date": d0.strftime("%Y-%m-%d"), "value": _r(s.iloc[-1], nd),
                        "chg1w": _r(s.iloc[-1] - a1.iloc[-1], nd) if len(a1) else None,
                        "chg1w_pct": _r(100 * (s.iloc[-1] / a1.iloc[-1] - 1), 1) if len(a1) else None,
                        "chg4_pct": _r(100 * (s.iloc[-1] / a4.iloc[-1] - 1), 1) if len(a4) else None})

    # --- statistics on weekly % changes, Covid regime excluded unless stated
    chg = pd.DataFrame({c: pct(w[c].astype(float), 1) for c in set(CORR_SERIES + LEAD_SERIES)})
    covid = (weeks >= COVID[0]) & (weeks <= COVID[1])
    leadlag = []
    for tgt in ["rotterdam", "genoa"]:
        for ser in LEAD_SERIES:
            for lag in range(-8, 9):
                a, b = chg[ser], chg[tgt].shift(-lag)
                m = (~covid) & a.notna().to_numpy() & b.notna().to_numpy()
                n = int(m.sum())
                cr = float(np.corrcoef(a[m], b[m])[0, 1]) if n > 10 else None
                leadlag.append({"id": f"{tgt}|{ser}|{lag}", "target": tgt, "series": ser, "lag": lag, "corr": _r(cr, 2), "n": n})
    corr = []
    for p in ["pre", "covid", "post", "redsea", "all"]:
        if p == "all":
            msk = ~covid
        else:
            a0, a1 = PERIODS[p]
            msk = np.ones(len(weeks), bool)
            if a0:
                msk &= weeks >= pd.Timestamp(a0)
            msk &= weeks <= pd.Timestamp(a1)
        for a in CORR_SERIES:
            for b in CORR_SERIES:
                m = msk & chg[a].notna().to_numpy() & chg[b].notna().to_numpy()
                n = int(m.sum())
                cr = 1.0 if a == b and n else (float(np.corrcoef(chg[a][m], chg[b][m])[0, 1]) if n > 10 else None)
                corr.append({"id": f"{p}|{a}|{b}", "period": p, "a": a, "b": b, "corr": _r(cr, 2), "n": n})
    moves = []
    for e in events:
        if not e.get("date"):
            continue
        d = pd.Timestamp(e["date"])
        idx = {"all": ["rotterdam", "genoa", "los_angeles", "ec_front"], "la": ["los_angeles"], "eu": ["rotterdam", "genoa", "ec_front"]}[e["scope"]]
        pos = int(np.searchsorted(weeks, d, side='right')) - 1  # last Drewry week before the event
        if pos < 0:
            continue
        for c in idx:
            if pos >= len(weeks) or pd.isna(w[c].iloc[pos]):
                continue
            base = w[c].iloc[pos]
            h = lambda k: _r(100 * (w[c].iloc[pos + k] / base - 1), 1) if pos + k < len(weeks) and pd.notna(w[c].iloc[pos + k]) else None
            moves.append({"id": f"{e['date']}|{c}", "date": e["date"], "event_en": e["short_en"], "event_fr": e["short_fr"], "index": c,
                          "base": _r(base, 0 if c != "ec_front" else 1), "h1": h(1), "h4": h(4), "h12": h(12)})
    tp = []
    since = weeks >= pd.Timestamp("2023-01-01")
    for k in ["suez", "cape", "bab_el_mandeb"]:
        a, b = w[k + "_vs19"], w["rotterdam"]
        m = since & a.notna().to_numpy() & b.notna().to_numpy()
        n = int(m.sum())
        tp.append({"strait": k, "corr": _r(float(np.corrcoef(a[m], b[m])[0, 1]), 2) if n > 10 else None, "n": n})

    # trim trailing weeks with no freight and no traffic (keeps the table honest)
    return {"events": events, "weekly_wide": wide, "kpi": kpi, "weekly_table": table, "leadlag": leadlag,
            "corr_matrix": corr, "event_moves": moves, "traffic_price": tp}


if __name__ == "__main__":
    import sys
    D = build_data(Path(sys.argv[1]), Path(sys.argv[2]) if len(sys.argv) > 2 else None)
    print({k: len(v) for k, v in D.items()})
    print(D["kpi"])
    print(D["weekly_wide"][-1])

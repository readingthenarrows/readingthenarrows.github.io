"""Official record on the site: which forecasts were really locked, and how they scored.

Everything comes from three files of the Narrows repository, written by narrows/model/record.py:
  data/model/forecast_log.csv      one row per locked forecast, never changed
  data/model/forecast_skipped.csv  forecasts that could not be locked, with the reason
  data/model/forecast_scores.csv   "scored" or "not_scored" for each locked forecast whose target is past
Dates, version and lock window come from config/model.json. A past-data test never enters this record: with
an empty log the site says so and counts zero evaluated forecasts.
"""
from __future__ import annotations

import csv
import datetime as dt
import json
from pathlib import Path

KEY = ("model", "kind", "target", "h", "week")
PROBS = ("p_down", "p_stable", "p_up")
LOGGED = (*PROBS, "p_ref_down", "p_ref_stable", "p_ref_up", "q10", "q50", "q90", "n_train", "made", "target_week")
SERIES = [  # key, en, fr, kind
    ("shanghai_rotterdam", "Shanghai–Rotterdam", "Shanghai–Rotterdam", "freight"),
    ("shanghai_genoa", "Shanghai–Genoa", "Shanghai–Gênes", "freight"),
    ("suez", "Suez", "Suez", "traffic"), ("bab", "Bab el-Mandeb", "Bab el-Mandeb", "traffic"),
    ("hormuz", "Hormuz", "Ormuz", "traffic"), ("cape_share", "Cape share", "Part du Cap", "traffic")]
MONTHS = {"en": "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split(),
          "fr": "janv. févr. mars avr. mai juin juil. août sept. oct. nov. déc.".split()}
RECENT = 24  # locked forecasts listed on the page; the full log is on GitHub


def _csv(p: Path) -> list[dict]:
    if not p.exists():
        return []
    with p.open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def _key(r: dict, kind: str | None = None) -> tuple:
    return tuple(str(r.get(c) or kind or "") if c == "kind" else str(r[c]) for c in KEY)


def _by_key(rows: list[dict], name: str) -> dict:
    out = {}
    for r in rows:
        if _key(r) in out:
            raise ValueError(f"{name}: the same forecast appears twice {_key(r)}")
        out[_key(r)] = r
    return out


def config(data_dir: Path) -> dict:
    c = json.loads((data_dir / "config" / "model.json").read_text(encoding="utf-8"))
    w = c.get("lock_window", {})
    first = c.get("official_from", "2026-12-17")
    return {"version": c["version"], "official_from": dt.date.fromisoformat(first), "opens": w.get("opens_thursday_utc", "15:30")}


def record(data_dir: Path) -> dict:
    """The three files, checked. A score without a locked forecast is refused: it would be an invented result."""
    m = data_dir / "data" / "model"
    log = _by_key(_csv(m / "forecast_log.csv"), "forecast_log.csv")
    scores = _by_key(_csv(m / "forecast_scores.csv"), "forecast_scores.csv")
    skipped = _by_key(_csv(m / "forecast_skipped.csv"), "forecast_skipped.csv")
    orphan = [k for k in scores if k not in log]
    if orphan:
        raise ValueError(f"forecast_scores.csv: no locked forecast for {orphan[0]}")
    return {"log": log, "scores": scores, "skipped": {k: r for k, r in skipped.items() if k not in log}}


def state_of(key: tuple, target_week: str, made: str, rec: dict, official_from: dt.date) -> str:
    if key in rec["log"]:
        s = rec["scores"].get(key)
        return "pending" if s is None else s["status"]
    if target_week < made:
        return "closed"
    if key in rec["skipped"]:
        return "skipped"
    return "trial" if dt.date.fromisoformat(made) < official_from else "unlocked"


def current_rows(data_dir: Path) -> dict[str, list[dict]]:
    """This week's forecasts with their state. For a locked one, every figure is the logged one, whatever was computed since."""
    rec, cfg, out = record(data_dir), config(data_dir), {}
    for kind, name, band in (("freight", "forecasts_week.csv", "band_pct"), ("traffic", "traffic_week.csv", "band")):
        rows = []
        for r in _csv(data_dir / "data" / "model" / name):
            r = dict(r, kind=kind)
            k = _key(r)
            got = rec["log"].get(k)
            if got:
                r.update({c: got[c] for c in LOGGED if got.get(c) not in (None, "")})
                r[band] = got["band"]
            r["state"] = state_of(k, r["target_week"], r["made"], rec, cfg["official_from"])
            r["locked_at"] = got.get("locked_at") or got["made"] if got else ""
            r["outcome"] = rec["scores"].get(k, {}).get("outcome", "")
            rows.append(r)
        out[kind] = rows
    return out


def _L(lang, en, fr):
    return fr if lang == "fr" else en


def day(lang: str, d: dt.date | str, year: bool = True) -> str:
    d = dt.date.fromisoformat(d[:10]) if isinstance(d, str) else d
    return f"{'1er' if lang == 'fr' and d.day == 1 else d.day} {MONTHS[lang][d.month - 1]}" + (f" {d.year}" if year else "")


def stamp(lang: str, s: str) -> str:
    """'17 déc. 2026, 15:47 UTC' from the lock time; the date alone if the log has no time."""
    return day(lang, s) + (f", {s[11:16]} UTC" if len(s) > 15 else "")


STATES = {  # en, fr
    "trial": ("Dry run, not scored", "Rodage, non notée"),
    "unlocked": ("Not locked, outside the record", "Non enregistrée, hors bilan"),
    "skipped": ("Not locked, outside the record", "Non enregistrée, hors bilan"),
    "closed": ("Retrospective estimate, outside the record", "Estimation rétrospective, hors bilan"),
    "pending": ("Locked, result pending", "Enregistrée, en attente"),
    "scored": ("Scored", "Évaluée"),
    "not_scored": ("Not scored", "Non notée")}
REASONS = {
    "outcome_not_published": ("no result published for that week", "aucun résultat publié pour cette semaine"),
    "locked_after_target": ("locked after the target date", "enregistrée après l’échéance"),
    "thursday_data_missing": ("Thursday price not published", "prix du jeudi non publié"),
    "target_closed": ("target week already over", "semaine visée déjà terminée"),
    "inconsistent_dates": ("inconsistent dates", "dates incohérentes")}
OUTCOMES = {"down": ("▼ Down", "▼ Baisse"), "stable": ("= Stable", "= Stable"), "up": ("▲ Up", "▲ Hausse")}


def left(lang: str, kind: str, target_week: str, made: str) -> str:
    """Days between the calculation and the end of the target: a '1 week' traffic forecast can have three days left."""
    t, m = dt.date.fromisoformat(target_week), dt.date.fromisoformat(made)
    n = (t - m).days
    if n < 0:
        return _L(lang, f"{-n} day{'s' if n < -1 else ''} after the end of the target week", f"{-n} jour{'s' if n < -1 else ''} après la fin de la semaine visée")
    if n == 0:
        return _L(lang, "on the target date itself", "le jour même de l’échéance")
    running = kind == "traffic" and m > t - dt.timedelta(days=7)
    return _L(lang, f"{n} day{'s' if n > 1 else ''} left when computed" + (", week already under way" if running else ""),
              f"{n} jour{'s' if n > 1 else ''} restant{'s' if n > 1 else ''} au moment du calcul" + (", semaine déjà commencée" if running else ""))


def status(lang: str, r: dict) -> dict:
    """What a forecast card says about its place in the record."""
    st = r["state"]
    out = {"state": st, "label": _L(lang, *STATES[st]), "left": left(lang, r["kind"], r["target_week"], r["made"]),
           "version": r["model"], "made": day(lang, r["made"]), "locked": stamp(lang, r["locked_at"]) if r["locked_at"] else "",
           "outcome": _L(lang, *OUTCOMES[r["outcome"]]) if r["outcome"] else ""}
    return out


def official_view(lang: str, data_dir: Path) -> dict:
    """The public record: counts and scores computed only from locked forecasts."""
    rec, cfg = record(data_dir), config(data_dir)
    log, scores = rec["log"], rec["scores"]
    num = lambda x, d=0: (f"{abs(x):,.{d}f}".replace(",", " ").replace(".", ",") if lang == "fr" else f"{abs(x):,.{d}f}")
    pc = lambda x, d=0, sign=False: (("+" if x > 0 else "−" if x < 0 else "") if sign else "") + num(x, d) + (" %" if lang == "fr" else "%")

    def tally(keys: list[tuple]) -> dict:
        done = [scores[k] for k in keys if k in scores and scores[k]["status"] == "scored"]
        n, hits = len(done), sum(int(float(s["hit"])) for s in done)
        rps, ref = sum(float(s["rps"]) for s in done), sum(float(s["rps_no_change"]) for s in done)
        gain = 100 * (1 - rps / ref) if n and ref else None
        return {"locked": len(keys), "n": n, "hits": hits, "not_scored": sum(1 for k in keys if k in scores and scores[k]["status"] == "not_scored"),
                "pending": sum(1 for k in keys if k not in scores), "hit": pc(100 * hits / n) if n else "",
                "gain": pc(gain, 0, True) if gain is not None else "", "cls": "" if gain is None else "good" if gain > 0 else "bad",
                "rps": num(rps / n, 3) if n else "", "ref": num(ref / n, 3) if n else ""}

    rows = []
    for key, en, fr, kind in SERIES:
        for h in ("1", "4"):
            rows.append({"name": _L(lang, en, fr), "kind": kind, "h": int(h),
                         **tally([k for k in log if k[1] == kind and k[2] == key and k[3] == h])})
    names = {k: _L(lang, en, fr) for k, en, fr, _ in SERIES}
    recent = []
    order = sorted(log, key=lambda k: (log[k].get("locked_at") or log[k]["made"]), reverse=True)
    for k in order[:RECENT]:
        r, s = log[k], scores.get(k)
        st = "pending" if s is None else s["status"]
        p = [float(r[c]) for c in PROBS]
        best = ("down", "stable", "up")[p.index(max(p))]
        recent.append({"name": names.get(k[2], k[2]), "h": int(k[3]), "model": k[0], "target": day(lang, r["target_week"]), "state": st,
                       "label": _L(lang, *STATES[st]), "why": _L(lang, *REASONS[s["reason"]]) if s and s.get("reason") in REASONS else "",
                       "said": _L(lang, *OUTCOMES[best]) + " " + pc(100 * max(p)), "outcome": _L(lang, *OUTCOMES[s["outcome"]]) if s and s.get("outcome") else "–",
                       "ok": bool(s) and s["status"] == "scored" and int(float(s["hit"])) == 1,
                       "locked": stamp(lang, r.get("locked_at") or r["made"])})
    skipped = [{"name": names.get(k[2], k[2]), "h": int(k[3]), "target": day(lang, r["target_week"]), "why": _L(lang, *REASONS.get(r["reason"], (r["reason"], r["reason"])))}
               for k, r in sorted(rec["skipped"].items(), key=lambda x: x[1]["noted_at"], reverse=True)[:RECENT]]
    first = cfg["official_from"]
    return {"version": cfg["version"], "first": day(lang, first), "first_short": day(lang, first, False), "opens": cfg["opens"],
            "friday": day(lang, first + dt.timedelta(days=1)), "started": bool(log), "total": tally(list(log)), "rows": rows,
            "freight": tally([k for k in log if k[1] == "freight"]), "traffic": tally([k for k in log if k[1] == "traffic"]),
            "recent": recent, "skipped": skipped, "n_skipped": len(rec["skipped"])}

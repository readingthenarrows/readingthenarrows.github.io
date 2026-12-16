"""The official record shown on the site. Synthetic files in a temporary folder: never the real log.

Run from the site repository:  python -m pytest -q tests
"""
import csv
import datetime as dt
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from build import next_forecast  # noqa: E402
from official import current_rows, left, official_view, status  # noqa: E402

KEY = ["model", "kind", "target", "h", "week"]
P = {"p_down": .2, "p_stable": .2, "p_up": .6, "p_ref_down": .4, "p_ref_stable": .3, "p_ref_up": .3, "q10": -3, "q50": 1, "q90": 9, "n_train": 100}


def write(path: Path, rows: list[dict], cols: list[str]):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, cols, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)


def key(target="shanghai_rotterdam", h=1, week="2026-12-17", kind="freight"):
    return dict(model="v0.2", kind=kind, target=target, h=h, week=week)


def logged(target_week="2026-12-24", locked_at="2026-12-17T16:58:03Z", **k):
    return {**key(**k), **P, "target_week": target_week, "stage": "before", "band": 2.0, "made": locked_at[:10], "locked_at": locked_at}


def scored(target_week="2026-12-24", status="scored", reason="", outcome="up", rps=.1, ref=.2, hit=1, **k):
    s = {**key(**k), "target_week": target_week, "status": status, "reason": reason, "outcome": "", "rps": "", "rps_no_change": "", "hit": ""}
    return {**s, "outcome": outcome, "rps": rps, "rps_no_change": ref, "hit": hit} if status == "scored" else s


@pytest.fixture
def repo(tmp_path):
    (tmp_path / "config").mkdir()
    (tmp_path / "config" / "model.json").write_text(json.dumps({"version": "v0.2", "official_from": "2026-12-17", "lock_window": {"opens_thursday_utc": "15:30"}}))

    def fill(log=(), scores=(), skipped=(), freight=(), traffic=()):
        m = tmp_path / "data" / "model"
        write(m / "forecast_log.csv", log, KEY + ["target_week", "stage", "band", *P, "made", "locked_at"])
        write(m / "forecast_scores.csv", scores, KEY + ["target_week", "status", "reason", "outcome", "rps", "rps_no_change", "hit"])
        write(m / "forecast_skipped.csv", skipped, KEY + ["target_week", "reason", "noted_at"])
        cur = ["model", "made", "week", "target", "h", "target_week", "status", *P]
        write(m / "forecasts_week.csv", freight, cur + ["band_pct"])
        write(m / "traffic_week.csv", traffic, cur + ["band"])
        return tmp_path
    return fill


def test_no_file_at_all_means_zero_result(repo):
    d = repo()
    for f in (d / "data" / "model").glob("forecast_*.csv"):
        f.unlink()
    v = official_view("fr", d)
    assert not v["started"] and v["total"] == {**v["total"], "locked": 0, "n": 0, "pending": 0, "not_scored": 0, "gain": "", "hit": ""}


def test_empty_log(repo):
    v = official_view("en", repo())
    assert not v["started"] and v["total"]["n"] == 0 and all(r["locked"] == 0 and r["gain"] == "" for r in v["rows"]) and len(v["rows"]) == 12


def test_counts_hits_and_gain_by_route_and_horizon(repo):
    w2 = dict(week="2026-12-24", target_week="2026-12-31")
    d = repo(log=[logged(), logged(**w2), logged(target="shanghai_genoa"), logged(h=4, target_week="2027-01-14")],
             scores=[scored(rps=.1, ref=.2, hit=1), scored(rps=.3, ref=.2, hit=0, outcome="down", **w2),
                     scored(target="shanghai_genoa", status="not_scored", reason="outcome_not_published")])
    v = official_view("en", d)
    rot1, rot4, gen1 = v["rows"][0], v["rows"][1], v["rows"][2]
    assert (rot1["locked"], rot1["n"], rot1["hits"], rot1["gain"]) == (2, 2, 1, "0%")       # 1 - .4/.4
    assert (rot4["locked"], rot4["n"], rot4["pending"], rot4["gain"]) == (1, 0, 1, "")
    assert (gen1["locked"], gen1["n"], gen1["not_scored"], gen1["hit"]) == (1, 0, 1, "")     # not scored: not in the denominator
    assert {k: v["total"][k] for k in ("locked", "n", "hits", "pending", "not_scored")} == {"locked": 4, "n": 2, "hits": 1, "pending": 1, "not_scored": 1}


def test_duplicate_or_orphan_rows_stop_the_build(repo):
    with pytest.raises(ValueError, match="twice"):
        official_view("en", repo(log=[logged(), logged()]))
    with pytest.raises(ValueError, match="no locked forecast"):
        official_view("en", repo(log=[], scores=[scored()]))


def test_a_locked_card_shows_the_logged_figures(repo):
    """The current file was recomputed after the lock: the card keeps the locked probabilities and band."""
    now = {**key(), "made": "2026-12-19", "target_week": "2026-12-24", "status": "locked", **P, "p_up": .9, "p_down": .05, "p_stable": .05, "band_pct": 7}
    r = current_rows(repo(log=[logged()], freight=[now]))["freight"][0]
    assert (float(r["p_up"]), float(r["band_pct"]), r["state"], r["made"]) == (.6, 2.0, "pending", "2026-12-17")
    assert "16:58 UTC" in status("fr", r)["locked"]


def test_status_follows_the_log_not_the_file(repo):
    row = {**key(), "made": "2026-12-17", "target_week": "2026-12-24", "status": "locked", **P, "band_pct": 2}
    assert current_rows(repo(freight=[row]))["freight"][0]["state"] == "unlocked"
    before = {**row, "week": "2026-12-10", "made": "2026-12-15", "target_week": "2026-12-17"}
    assert current_rows(repo(freight=[before]))["freight"][0]["state"] == "trial"
    d = repo(log=[logged()], scores=[scored()], freight=[row])
    assert current_rows(d)["freight"][0]["state"] == "scored"


def test_target_already_over_is_a_retrospective_estimate(repo):
    row = {**key(target="suez", week="2026-12-06", kind="traffic"), "made": "2026-12-15", "target_week": "2026-12-13", "status": "trial", **P, "band": 3}
    r = current_rows(repo(traffic=[row]))["traffic"][0]
    assert r["state"] == "closed" and status("fr", r)["label"] == "Estimation rétrospective, hors bilan"


def test_days_left_at_the_calculation():
    assert left("fr", "traffic", "2026-12-20", "2026-12-17") == "3 jours restants au moment du calcul, semaine déjà commencée"
    assert left("en", "freight", "2026-12-24", "2026-12-23") == "1 day left when computed"


def test_next_publication_is_never_before_the_first_one():
    first = dt.date(2026, 12, 17)
    assert next_forecast(dt.date(2026, 12, 8), first) == dt.date(2026, 12, 18)
    assert next_forecast(dt.date(2026, 12, 15), first) == dt.date(2026, 12, 18)
    assert next_forecast(dt.date(2026, 12, 18), first) == dt.date(2026, 12, 25)

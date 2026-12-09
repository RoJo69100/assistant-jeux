"""Tests des fonctions pures de pipelines/etudes/complement_match_basketvibe.py (09/12), sur données figées synthétiques.

  python -I pipelines/test_complement_match_basketvibe.py
"""
import datetime as dt
import sys
from pathlib import Path

ICI = Path(__file__).resolve().parent
sys.path.insert(0, str(ICI / "etudes"))
sys.path.insert(0, str(ICI))
import complement_match_basketvibe as cm  # noqa: E402

F = {"recup_fixe": 0.5, "recup_taux": 0.10, "seuil_remplacer": 22}
A = {"min_match": 12, "min_saison": 60, "derniers_matchs": 15, "tirages": 200, "graine": 20261116}
D = dt.datetime


def test_fatigue_coup_envoi():
    rel = [(D(2026, 12, 4, 9, 0), 30.0), (D(2026, 12, 5, 9, 0), 20.0), (D(2026, 12, 6, 9, 0), 5.0)]
    # dernier relevé avant 20:00 le 05/12 : 20,0 le jour même, 0 nuit
    assert cm.fatigue_coup_envoi(rel, D(2026, 12, 5, 20, 0), [], F) == 20.0
    # une nuit : 20 − (0,5 + 2) = 17,5
    assert cm.fatigue_coup_envoi(rel[:2], D(2026, 12, 6, 20, 0), [], F) == 17.5
    # match officiel entre le relevé et le coup d'envoi : inconnue
    assert cm.fatigue_coup_envoi(rel[:2], D(2026, 12, 6, 20, 0), [D(2026, 12, 5, 20, 0)], F) is None
    assert cm.fatigue_coup_envoi([], D(2026, 12, 6, 20, 0), [], F) is None


def test_ecarts_pts36_hors_match():
    s = [{"fixture_id": f, "season_id": "S", "player_id": "p", "name": "X", "min": 36, "pts": p} for f, p in (("a", 30), ("b", 20), ("c", 10))]
    e = {x["fixture_id"]: x for x in cm.ecarts_pts36(s, 12, 60)}
    assert round(e["c"]["base"], 1) == 25.0 and round(e["c"]["ecart"], 1) == -15.0  # (30 + 20) / 72 × 36
    assert cm.ecarts_pts36(s[:2], 12, 60) == []  # 36 min ailleurs < 60


def test_assoc_fatigue_pente_et_tranches():
    pts = [{"fixture_id": f"m{i}", "fatigue": float(f), "ecart": -0.5 * f + 3} for i, f in enumerate([0, 5, 10, 16, 18, 20, 23, 25, 30])]
    s = cm.assoc_fatigue(pts + [{"fixture_id": "mx", "fatigue": None, "ecart": 0.0}], (15, 22), 200, 1)
    assert round(s["pente10"], 6) == -5.0 and s["n"] == 9 and s["n_matchs"] == 9 and s["sans_fatigue"] == 1
    assert [t["n"] for t in s["tranches"]] == [3, 3, 3]
    assert s["ic"][0] <= -5.0 <= s["ic"][1] + 1e-9


def test_agress_fautes():
    nous = [{"fixture_id": "m1", "player_id": "a", "min": 36, "pf": 4}, {"fixture_id": "m1", "player_id": "b", "min": 36, "pf": 2},
            {"fixture_id": "m2", "player_id": "a", "min": 36, "pf": 1}, {"fixture_id": "m2", "player_id": "b", "min": 36, "pf": 1},
            {"fixture_id": "m3", "player_id": "a", "min": 0, "pf": 0}]
    reg = {"m1": {"a": 5, "b": 5}, "m2": {"a": 3, "b": 3}, "m3": {"a": 5}}
    eux = {"m1": {"fga": 60, "fta": 30}, "m2": {"fga": 60, "fta": 12}}
    r = cm.agress_fautes(nous, eux, reg, 100, 1)
    j = {x["agress"]: x for x in r["joueurs"]}
    assert j[5]["n"] == 2 and j[5]["pf36"] == 3.0 and j[3]["pf36"] == 1.0  # 0 min ignoré
    m = {x["tranche"]: x for x in r["matchs"]}
    assert m["deux tiers ou plus"]["n"] == 1 and m["deux tiers ou plus"]["fta"] == 30 and m["deux tiers ou plus"]["ft_rate"] == 50.0
    assert m["moins d'un tiers"]["fta"] == 12 and r["n_matchs"] == 2


def test_indice_avec_sans():
    cfg = {**A}
    L = []
    for k in range(6):
        fx = f"f{k}"
        L += [{"fixture_id": fx, "day": f"2026-11-{10 + k:02d}", "team": "G", "player_id": "g", "name": "g", "position": "C", "min": 30, "pts": 10},
              {"fixture_id": fx, "day": f"2026-11-{10 + k:02d}", "team": f"O{k}", "player_id": "o", "name": "Ob", "position": "SG",
               "min": 36, "pts": 0 if k == 5 else 20}]
    r = cm.indice_avec_sans({"lignes": L}, "G", "f5", cfg)
    # avec : 5 matchs à 20 pts/36 contre 16 hors match (+4) et f5 à 0 contre 20 (−20) → moyenne 0,0 sur 6
    # sans : f5 retiré partout ; 5 matchs à 20 contre 20 → 0,0 sur 5 ; le match retiré n'apparaît plus
    assert (r["avec"][0]["n"], r["avec"][0]["moyenne"]) == (6, 0.0) and (r["sans"][0]["n"], r["sans"][0]["moyenne"]) == (5, 0.0)
    assert min(d["ecart"] for d in r["avec"][0]["details"]) == -20.0 and min(d["ecart"] for d in r["sans"][0]["details"]) == 0.0
    assert all(d["day"] != "2026-11-15" for d in r["sans"][0]["details"])


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    ko = 0
    for n, f in sorted(globals().items()):
        if n.startswith("test_"):
            try:
                f()
                print("OK ", n)
            except AssertionError as x:
                ko += 1
                print("ECHEC", n, x)
    sys.exit(1 if ko else 0)

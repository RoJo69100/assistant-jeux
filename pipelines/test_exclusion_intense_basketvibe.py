"""Tests de pipelines/etudes/exclusion_intense_basketvibe.py (09/12) sur données figées synthétiques.

  python -I pipelines/test_exclusion_intense_basketvibe.py
"""
import sys
from pathlib import Path

ICI = Path(__file__).resolve().parent
sys.path.insert(0, str(ICI / "etudes"))
sys.path.insert(0, str(ICI))
import exclusion_intense_basketvibe as ex  # noqa: E402

D = {"derniers": 3, "joues_min": 2}


def r(fx, day, team, name, mn, fga):
    return {"fixture_id": fx, "day": day, "season_id": "S", "team_id": team, "name": name, "min": mn, "fga": fga}


def donnees():
    L = []
    # Adversaire T : 4 matchs avant le nôtre ; Cichy joue le 1er seulement (0 des 3 derniers) ; Banc ne joue que le 2e (1 des 3)
    for i, day in enumerate(["2026-12-01", "2026-12-02", "2026-12-03", "2026-12-04"]):
        fx = f"t{i}"
        L += [r(fx, day, "T", "A", 30, 10), r(fx, day, "T", "B", 30, 8), r(fx, day, "X", "Y", 30, 9)]
        if i == 0:
            L += [r(fx, day, "T", "Cichy", 30, 12), r(fx, day, "T", "Parti", 30, 12)]  # Parti : vendu, absent de notre match
        if i >= 2:
            L.append(r(fx, day, "T", "Nouveau", 0, 0))  # arrivant jamais entré en jeu (cas Cichy du 05/12 réel)
        if i == 2:
            L.append(r(fx, day, "T", "Banc", 5, 1))
    # notre match du 05/12 : Cichy 36 min, 7 tirs sur 29 (24,1 %) ; Banc 0 min
    L += [r("n", "2026-12-05", "T", "Cichy", 36, 7), r("n", "2026-12-05", "T", "A", 30, 12), r("n", "2026-12-05", "T", "B", 30, 10),
          r("n", "2026-12-05", "T", "Banc", 0, 0), r("n", "2026-12-05", "N", "Nous", 36, 20), r("n", "2026-12-05", "T", "Nouveau", 0, 0)]
    nous = [{"fixture_id": "n", "day": "2026-12-05", "season_id": "S", "my_side": "home", "home_id": "N", "away_id": "T",
             "home_team": "Nous", "away_team": "Naked"}]
    return {"nous": nous, "lignes": L}


def test_cichy_erreur_et_banc_pas_erreur():
    res = ex.mesurer(donnees(), D)
    c = {x["joueur"]: x for x in res["cas"]}
    assert set(c) == {"Cichy", "Banc", "Nouveau"}, c  # Parti (absent de notre match) n'est pas compté
    assert (c["Nouveau"]["joues"], c["Nouveau"]["erreur"]) == (0, False)
    assert c["Cichy"]["erreur"] and c["Cichy"]["part"] == 24.1 and (c["Cichy"]["joues"], c["Cichy"]["regardes"]) == (0, 3)
    assert not c["Banc"]["erreur"] and c["Banc"]["min"] == 0
    assert res["tous"] == {"n": 3, "erreurs": 1, "taux": 33.3}
    assert res["candidats"] == {"n": 0, "erreurs": 0, "taux": None}  # 1 match avant chacun : part inconnue


def test_lignes():
    t = "\n".join(ex.lignes(ex.mesurer(donnees(), D)))
    assert "1 sur 3 (33,3 %)" in t and "Cichy (0 des 3 derniers) → 36 min, 24,1 % des tirs" in t and "règle gardée" in t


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

"""Étude du moteur Hardwood : calculs sur des données figées, sans base.

  python -I pipelines/test_etude_me_hardwood.py   (code 1 si un cas se trompe)
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import etude_me_hardwood as e  # noqa: E402


def test_mi_temps_nous_en_second_avec_prolongation():
    lignes = [["Kenyon\xa0Lords", "40", "30", "5", "75", ""], [], ["Eureka\xa0Red\xa0Devils", "48", "30", "9", "87", ""]]
    assert e.mi_temps(lignes) == ((48, 40), (39, 35))
    assert e.mi_temps([]) is None


def test_saison_commence_en_octobre():
    assert e.saison("October 12th, 2055") == 2055 == e.saison("January 3rd, 2056")


def test_points_par_tir_et_possessions():
    t = [{"rim_m": 5, "rim_a": 10, "inside_m": 0, "inside_a": 0, "mid_m": 1, "mid_a": 4, "three_m": 2, "three_a": 6}]
    p = e.points_par_tir(t)
    assert p["rim"] == (1.0, 10) and p["three"] == (1.0, 6) and p["inside"] == (None, 0)
    f = e.facteurs([{"fga": 60, "fta": 25, "oreb": 11, "tov": 10, "pts": 70}])
    assert f["points pour 100 possessions"] == 100 and f["pertes pour 100"] == 100 * 10 / 70


def test_fatigue_et_tireurs_de_nos_joueurs_seulement():
    box = [{"team_full": "Eureka Red Devils", "player": "F.\xa0Howell", "min": 30, "fga": 50, "fta": 0, "pts": 60,
            "fatigue": "Mod"},
           {"team_full": "Kenyon Lords", "player": "X", "min": 30, "fga": 90, "fta": 0, "pts": 90, "fatigue": None}]
    assert e.fatigue_par_minutes(box) == [(29, 32, 1, 1.0, 0.0)]
    assert e.tireurs(box) == [("F. Howell", 50, 1.2, 50 / 30)]


def test_conclusion_ajustement_verifie_sur_les_scores():
    jeux = [{"game_id": 1, "my_second_half": "Offense Pace 0"}, {"game_id": 2, "my_second_half": "No Change"},
            {"game_id": 3, "my_second_half": "Offense Pace 0"}]
    scores = {1: ((45, 20), (40, 40)), 2: ((20, 40), (40, 40)), 3: ((30, 30), (30, 30))}
    assert e.verifier_mi_temps(jeux, scores, -10) == (3, 3)  # appliqué à partir de -10, pas en dessous
    assert e.avance_de(jeux, scores, 20) == 1


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    tests = [(n, f) for n, f in list(globals().items()) if n.startswith("test_") and callable(f)]
    ko = 0
    for n, f in tests:
        try:
            f()
            print("OK   ", n)
        except Exception as x:  # noqa: BLE001
            ko += 1
            print("ECHEC", n, ":", type(x).__name__, x)
    print(f"{len(tests) - ko}/{len(tests)}")
    sys.exit(1 if ko else 0)

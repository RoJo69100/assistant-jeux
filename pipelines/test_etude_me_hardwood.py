"""Étude du moteur Hardwood : calculs sur des données figées, sans base.

  python -I pipelines/test_etude_me_hardwood.py   (code 1 si un cas se trompe)
"""
import datetime as dt
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parent / "jeu_essai"))
import hardwood as essai  # noqa: E402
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
    un, deux = essai.ajustements(essai.AJUSTEMENT, dict(essai.AJUSTEMENT, lower_threshold=">=  20"))[:2]
    assert e.verifier_mi_temps(jeux, scores, [un]) == (3, 3)  # appliqué à partir de -10, pas en dessous
    assert e.verifier_mi_temps(jeux, scores, []) == (0, 0) == e.verifier_mi_temps(jeux, scores, [dict(un, trigger="Personal fouls")])
    # 30/12 : la même chose en clair, avant l'échange et après (l'étude ne donne pas de consigne : la fiche le fait)
    avant, = e.en_clair(jeux, [], scores, [un, deux])
    assert "vérifié sur 3 matchs" in avant and "Celui prévu quand on mène de 20 points ou plus" in avant and "il aurait dû servir 1 fois" in avant, avant
    apres, = e.en_clair(jeux, [], scores, [dict(deux, block=1), dict(un, block=2)])
    assert "vérifié sur 3 matchs" in apres and "jamais" not in apres, apres
    faux, = e.en_clair([dict(jeux[0], my_second_half="No Change")], [], scores, [un])
    assert "1 match sur 1" in faux


def test_un_seul_reglage_joue_ne_prouve_rien():
    j = lambda i, r, pace=0: {"game_id": i, "my_result": r, "my_pace": pace, "my_emphasis": "o", "my_zone_pct": 65, "my_pressure_pct": 15, "my_extend": 0}  # noqa: E731
    phrase, = e.en_clair([], [j(1, "W"), j(2, "L")], {}, [])
    assert "même réglage" in phrase
    phrase, = e.en_clair([], [j(1, "W"), j(2, "L"), j(3, "W", 2)], {}, [])
    assert "rythme 0, tirs extérieur, zone 65 %, pressing 15 %, défense étendue 0 : 1 V, 1 D ; rythme 2" in phrase and "1 V, 0 D" in phrase, phrase


def test_rapport_commence_par_le_clair():
    jeu = {"game_id": 1, "game_type": "Conference", "game_date": "December 1st, 2055", "opponent": "Coe", "my_result": "W", "my_margin": 5, "my_second_half": "Offense  Pace 0",
           "my_pace": 0, "my_emphasis": "o", "my_zone_pct": 65, "my_pressure_pct": 15, "my_extend": 0}
    b = {"game_id": 1, "min": 30, "fga": 50, "fta": 5, "oreb": 5, "tov": 9, "pts": 60, "fatigue": None, "player": "X"}
    equipe = {"game_id": 1, "weighted_si": 120, **{f"{z}_{x}": 5 for z in ("rim", "inside", "mid", "three") for x in "ma"}}
    d = {"games": [jeu, dict(jeu, game_id=2, my_result="L")], "ajustements": essai.ajustements(essai.AJUSTEMENT),
         "scores": [{"game_id": 1, "lignes": [["Eureka Red Devils", "40", "30", "70"], ["Coe Kohawks", "20", "30", "50"]]}],
         "teams": [dict(equipe, game_id=i, team=t) for i in (1, 2) for t in ("Eureka", "Coe")], "box": [dict(b, game_id=i, team_full=t) for i in (1, 2) for t in ("Eureka Red Devils", "Coe")]}
    r = e.rapport(d, dt.date(2026, 12, 30))
    clair = r.split("## En clair")[1].split("## 1.")[0]
    assert clair.count("\n- ") == 2 and "vérifié sur 1 match." in clair and "silver" not in r and "Inverser" not in r, r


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

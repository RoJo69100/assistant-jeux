"""Tests des réglages de ligue du 05/12/2026 (pipelines/reglages_ligue_basketvibe.py, yaml fiche_ligue.reglages). Sans base.
Lancer : python -I pipelines/test_reglages_ligue_basketvibe.py   (code 1 si un cas se trompe)
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fiche_ligue_basketvibe as fl  # noqa: E402
import reglages_ligue_basketvibe as rg  # noqa: E402

RG = fl.charger_config()["fiche"]["reglages"]


def test_agressivite_fatigue():
    assert rg.agressivite(15, RG) == 5 and rg.agressivite(10.3, RG) == 5  # cran 4 = écran 5
    assert rg.agressivite(15.1, RG) == 3 and rg.agressivite(22.8, RG) == 3 and rg.agressivite(None, RG) == 3


def test_off_focus_par_quart():
    j = [{"nom": n, "pts_ligue": p, "min_ligue": 360} for n, p in
         [("A", 200), ("B", 150), ("C", 100), ("D", 50), ("E", 120), ("F", 10), ("G", 300)]]
    cinq = {"Q1": dict(zip("abcde", "ABCDE")), "Q2": dict(zip("abcde", "ABCDE")), "Q3": dict(zip("abcde", "GBCEF")),
            "Q4": dict(zip("abcde", "ABCDE"))}
    r = rg.off_focus(j, cinq, ["Q1", "Q2", "Q3", "Q4"], RG)
    assert r["A"] == 5 and r["G"] == 5 and r["D"] == 1 and r["F"] == 1 and r["B"] == 3 and r["E"] == 3, r
    peu = [dict(x, min_ligue=30) for x in j]  # moins de 60 min : inconnu = Normal
    assert set(rg.off_focus(peu, cinq, ["Q1"], RG).values()) == {3}


def test_tir_ecart_trois_moins_deux():
    v = lambda t, d: rg.tir({"trois": t, "deux": d}, RG)  # noqa: E731
    assert (v(70, 60), v(65, 60), v(64, 60), v(56, 60), v(55, 60), v(50, 60)) == (5, 4, 3, 3, 2, 1)
    assert rg.tir({"trois": None, "deux": 60}, RG) == 3


def test_tir_plafond_pf_c():
    """09/12 (rétro 05/12 point 6) : Fournier (C, Trois − Deux +5 → 4 le 05/12) passe à 3 ; un C à Deux ≥ Trois plafonné à 2."""
    assert rg.tir({"poste": "C", "trois": 65, "deux": 60}, RG) == 3  # cas Fournier du 05/12
    assert rg.tir({"poste": "PF", "trois": 80, "deux": 60}, RG) == 3
    assert rg.tir({"poste": "C", "trois": 60, "deux": 61}, RG) == 2 and rg.tir({"poste": "C", "trois": 60, "deux": 60}, RG) == 2
    assert rg.tir({"poste": "PF", "trois": 40, "deux": 60}, RG) == 1  # sous le plafond : inchangé
    assert rg.tir({"poste": "SG", "trois": 70, "deux": 60}, RG) == 5  # arrières non plafonnés
    assert rg.tir({"poste": "C", "trois": None, "deux": 60}, RG) == 3


def adr(p2, p3, t2=100, t3=100):
    return {"r2": p2 * t2 / 2, "t2": t2, "r3": p3 * t3 / 3, "t3": t3}


def test_tir_mesure():
    """22/12 : écart de points par tir (3 pts − 2 pts) ; trop peu de tirs : compétences, jamais plus de 3."""
    v = lambda p2, p3, **k: rg.tir({"poste": "SG", "trois": 80, "deux": 60, "adresse": adr(p2, p3, **k)}, RG)  # noqa: E731
    assert (v(1.20, 1.04), v(1.20, 1.05), v(1.0, 1.0), v(1.0, 1.1), v(1.0, 1.11)) == (1, 1, 2, 2, 3)
    assert v(1.2, 0.6, t3=39) == 3 and v(1.2, 0.6, t3=40) == 1  # 39 tirs à 3 : compétences (+20 → 5), plafonné à 3
    assert rg.tir({"poste": "SG", "trois": 40, "deux": 60, "adresse": {}}, RG) == 1  # jamais tiré : compétences
    assert rg.tir({"poste": "C", "trois": 50, "deux": 60, "adresse": adr(0.9, 1.3)}, RG) == 2  # plafond des intérieurs gardé


def test_role_mesure():
    """22/12 : deux meilleurs points par tir 5 et 4, deux plus faibles 2, meneur passeur 1, trop peu de tirs = 3."""
    noms = dict(P=1.3, A=1.25, B=1.2, C=1.1, D=1.0, E=0.9)
    j = [{"nom": n, "poste": "PG", "passe": 90 if n == "P" else 50, "adresse": adr(p, p)} for n, p in noms.items()]
    j += [{"nom": "F", "poste": "C", "adresse": adr(1.5, 1.5, t2=20, t3=20)}, {"nom": "X", "poste": "C", "adresse": adr(2, 2)}]
    cinq = {"Q1": {"PG": "P", "SG": "A", "SF": "B", "PF": "C", "C": "D"}, "Q2": {"PG": "A", "SG": "E", "SF": "B", "PF": "C", "C": "F"}}
    r = rg.role(j, cinq, ["Q1", "Q2"], {}, RG)
    assert r == {"P": 1, "A": 5, "B": 4, "C": 3, "D": 2, "E": 2, "F": 3, "X": 3}, r  # X hors composition : ne prend pas de rang
    seul = rg.role(j[1:2], {"Q1": {"SG": "A"}}, ["Q1"], {}, RG)
    assert seul == {"A": 5}, seul


def test_role_passeur_et_scoreur():
    j = [{"nom": "P1", "poste": "PG", "passe": 70}, {"nom": "P2", "poste": "PG", "passe": 75}, {"nom": "S", "poste": "SG"},
         {"nom": "F", "poste": "SF"}, {"nom": "B", "poste": "C"}, {"nom": "X", "poste": "PG", "passe": 99}]
    cinq = {"Q1": {"PG": "P1", "SG": "S", "SF": "F", "PF": "B", "C": "B"}, "Q2": {"PG": "P2", "SG": "S", "SF": "F", "PF": "B", "C": "B"}}
    off = {"P1": 3, "P2": 3, "S": 5, "F": 3, "B": 1, "X": 3}
    r = rg.role(j, cinq, ["Q1", "Q2"], off, RG)
    assert r == {"P1": 3, "P2": 1, "S": 5, "F": 3, "B": 3, "X": 3}, r  # X (hors composition) n'est pas le passeur
    assert rg.role(j, cinq, ["Q1", "Q2"], dict(off, P2=5), RG)["P2"] == 3  # passeur et Primary à la fois = neutre
    sans = [dict(x, passe=None) for x in j]
    assert rg.role(sans, cinq, ["Q1", "Q2"], off, RG)["P2"] == 3  # Passe inconnue : aucun passeur


def test_zone_bascules_depuis_les_effets():
    haut, bas = rg.bascules(RG["zone"])
    assert (haut, bas) == (0.40, 0.10)  # 22/12 : effets mesurés ; sans `seuils`, bascules du manuel
    h, b = rg.bascules({k: x for k, x in RG["zone"].items() if k != "seuils"})
    assert round(h, 3) == 0.526 and round(b, 3) == 0.286  # 0,10 / 0,19 et 0,06 / 0,21
    assert rg.zone((100, 41), RG["zone"]) == "Perimeter" and rg.zone((100, 9), RG["zone"]) == "Rim"
    assert rg.zone((100, 40), RG["zone"]) == "Middle" and rg.zone((100, 20), RG["zone"]) == "Middle" and rg.zone((19, 15), RG["zone"]) == "Middle"
    assert rg.zone(None, RG["zone"]) == "Middle"


if __name__ == "__main__":
    echecs = 0
    for nom, f in sorted(globals().items()):
        if nom.startswith("test_"):
            try:
                f()
                print("OK ", nom)
            except AssertionError as e:
                echecs += 1
                print("ECHEC", nom, e)
    sys.exit(1 if echecs else 0)

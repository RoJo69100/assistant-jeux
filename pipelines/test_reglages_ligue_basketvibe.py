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


def test_zone_bascules_depuis_les_effets():
    haut, bas = rg.bascules(RG["zone"])
    assert round(haut, 3) == 0.526 and round(bas, 3) == 0.286  # 0,10 / 0,19 et 0,06 / 0,21
    assert rg.zone((100, 60), RG["zone"]) == "Perimeter" and rg.zone((100, 20), RG["zone"]) == "Rim"
    assert rg.zone((100, 40), RG["zone"]) == "Middle" and rg.zone((19, 15), RG["zone"]) == "Middle"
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

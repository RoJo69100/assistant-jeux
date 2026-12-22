"""Choix du sponsor et départage par les matchs joués (22/12/2026). Sans base. python -I pipelines/test_sponsor_basketvibe.py"""
import datetime as dt
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fiche_ligue_basketvibe as fl  # noqa: E402
import plan_court as pc  # noqa: E402
import sponsor_basketvibe as sp  # noqa: E402

C = dict(sp.config(), tirages=400)
M = dt.datetime(2026, 12, 22, 15, 0)
# offres réelles de la saison 2 (page Sponsor du 27/10)
OFFRES = [dict(variant=v, guaranteed_full_season=g, max_full_season=m) for v, g, m in (
    ("championship", 560000, 1200000), ("balance", 640000, 970000), ("top_half", 680000, 1000000), ("stability", 800000, 800000),
    ("win_bonus", 400000, 1060000), ("podium", 600000, 1120000))]


def donnees(attente="true", offres=None, moi=55, debut="2026-12-28T20:00:00"):
    return {"sponsor_nav": (["attente", "releve"], [[attente, "2026-12-22T14:49:32"]]),
            "sponsor_page": (["offres", "limite", "releve"], [[json.dumps(offres or []), None, "2026-12-22T14:00:00"]]),
            "sponsor_forces": (["club", "valeur", "nous"], [[str(i), moi if i == 0 else 55, i == 0] for i in range(12)]),
            "sponsor_debut": (["debut"], [[debut]])}


def test_valeurs():
    v = {x[3]: x[0] for x in sp.valeurs(OFFRES, 14, {1: 0.0, 3: 0.5, 6: 1.0}, C)}
    assert v == {"championship": 560000, "balance": 850000, "top_half": 1000000, "stability": 800000, "win_bonus": 820000, "podium": 860000}, v


def test_simulation():
    w, p = sp.simuler([55] * 12, 0, C)
    assert 9.5 < w < 12.5 and 0.35 < p[6] < 0.65 and p[12] == 1, (w, p)
    fort = sp.simuler([60] + [55] * 11, 0, C)
    assert fort[0] > 18 and fort[1][1] > 0.6 and sp.simuler([55] * 12, 0, C) == (w, p)  # graine fixe


def test_lignes():
    t = pc.ligne_sponsor(donnees(), M)
    assert t.startswith("Sponsor : 🟥 choix de la saison à faire avant le 28/12 19:45 — exporte la page Finances, onglet Sponsor"), t
    f = pc.ligne_sponsor(donnees(offres=OFFRES, moi=60), M)
    avec = donnees(offres=OFFRES, moi=60)
    avec["sponsor_page"][1][0][1] = "2026-12-27T00:00:00"  # limite de la page réelle du 22/12
    assert "avant le 27/12 00:00" in pc.ligne_sponsor(avec, M) and pc.ligne_sponsor(avec, dt.datetime(2026, 12, 27, 0, 1)) == ""
    assert "signe " in f and "choix définitif" in f, f
    assert pc.ligne_sponsor(donnees(attente="false"), M) == ""
    assert pc.ligne_sponsor(donnees(), dt.datetime(2026, 12, 28, 19, 50)) == ""  # délai passé : Stability d'office
    assert pc.ligne_sponsor({}, M) == ""  # jamais lu : rien d'inventé


def test_bonus_matchs_joues():
    CFG = fl.charger_config()
    h = lambda e, n=8: [dict(min=36, eval=e)] * n  # noqa: E731
    d = {"joueurs": [dict(nom="Bonnet", historique=h(17)), dict(nom="Bourdon", historique=h(11)), dict(nom="Neuf")]}
    b = fl.bonus_matchs(d, CFG)
    assert b["Bonnet"] > b["Bourdon"] and b["Neuf"] == 0, b
    fort = fl.bonus_matchs({"joueurs": [dict(nom="Fort", historique=h(60)), dict(nom="Faible", historique=h(0))]}, CFG)
    assert fort == {"Fort": 2, "Faible": -2}, fort  # borné
    assert fl.bonus_matchs({"joueurs": [dict(nom="A")]}, CFG) == {}


if __name__ == "__main__":
    ko = 0
    for nom, f in sorted(globals().items()):
        if nom.startswith("test_"):
            try:
                f()
                print("OK ", nom)
            except Exception as e:  # noqa: BLE001
                ko += 1
                print("ECHEC", nom, type(e).__name__, str(e)[:500])
    sys.exit(1 if ko else 0)

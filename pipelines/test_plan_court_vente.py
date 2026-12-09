"""Vente « remplaçable » dans le plan court (09/12, consigne de l'utilisateur ; règle aujourdhui.vendre_remplacable inchangée) :
la ligne donne le remplaçant au poste, l'économie par semaine, et « joue ce soir (fiche) » quand le joueur est dans une fiche des 24 h.
Le 09/12, « Vendre Étienne Bourdon : police d'abord » ne disait ni Bonnet (remplaçant SG, écart 0,6 ≤ 1,0), ni 23 174 par semaine,
ni qu'il joue 36 min ce soir contre BC Gelrode (fiche du 09/12). Données figées.

  python -I pipelines/test_plan_court_vente.py
"""
import datetime as dt
import sys
from pathlib import Path

ICI = Path(__file__).resolve().parent
sys.path.insert(0, str(ICI))
import aujourdhui as auj  # noqa: E402
import plan_court as pc  # noqa: E402

JOUR, MAINTENANT = dt.date(2026, 12, 9), dt.datetime(2026, 12, 9, 15, 20)
REM = ["player_id", "name", "best_slot", "fit_best", "replacement_name", "replacement_fit", "gap", "weekly_salary", "on_transfer_list",
       "available", "available_players"]
VEN = ["player_id", "name", "position", "age", "ps", "salary", "best_slot", "rank_in_slot", "league_min_last4", "on_transfer_list"]
FICHE_LIGUE = ("- [ ] Min : Richard, Bourdon, Lefebvre, Legrand, Bernard, Fournier 36 ; Boyer 24 ; Baron, Bonnet, Leclerc, Gimenez 0\n"
               "- Bonnet : fatigue estimée 25,9 → Agress. 3 ; pts/36 26,1 → Off. focus 3\n"
               "- Bourdon : fatigue estimée 12,8 → Agress. 5 ; pts/36 12,7 → Off. focus 3\n"
               "- Exclus : Bonnet (fatigue estimée 25.9 > 22); Gimenez (fatigue estimée 22.6 > 22).\n")  # fiche BC Gelrode du 09/12
FICHE_AMICAL = "- [ ] Min : Baron, Boyer, Leclerc, Bourdon, Legrand, Bernard 36 ; Lefebvre, Fournier 12 ; Richard, Bonnet, Gimenez 0\n"


def donnees(prix_case=400000):
    return {"tolerance_vente": (["value"], [[1.0]]),
            "gold.bv_sell_replacement": (REM, [["b1", "Étienne Bourdon", "SG", 53.0, "Thibault Bonnet", 52.4, 0.6, 23174, False, True, 11]]),
            "vendre": (VEN, [["b1", "Étienne Bourdon", "SG", 24, 53.0, 23174, "SG", 1, 30, False]]),
            "prix_cases": (["ps_band", "age_band", "n", "p25", "median", "p75", "last_sale"], [[50, "22-25", 9, 300000, prix_case, 500000, "2026-12-01"]])}


def ligne_vente(d, police=""):
    A = []
    auj.vendre_remplacable(d, lambda *a: A.append(a), police)
    return A


def test_police_d_abord_dit_remplacant_et_economie():
    A = ligne_vente(donnees())
    assert len(A) == 1 and "police d'abord" in A[0][2], A
    assert "remplaçant Thibault Bonnet au poste SG" in A[0][2] and "économie 23 174 par semaine" in A[0][2], A


def test_sans_police_meme_contenu():
    A = ligne_vente(donnees(prix_case=100000))
    assert len(A) == 1 and "remplaçant Thibault Bonnet au poste SG" in A[0][2] and "économie 23 174 par semaine" in A[0][2], A


def _jeune(tests):
    d = donnees()
    d["vendre"] = (VEN, [["b1", "Étienne Bourdon", "SF", 16, 53.0, 23174, "SG", 1, 30, False]])
    d["tests_marche"] = (["player_id", "potentiel", "etoiles"], tests)
    return d


def test_regle_14_jeune_solid_ou_sans_test_jamais_vendu():
    """Base réelle du 09/12 18:43 : « Vendre Étienne Bourdon » (16 ans, test potential_bucket decent à 3 étoiles = Solid à l'écran).
    Règle 14 (19/11) : un 16-18 ans n'est vendu que si son test est Low ou Decent ; Solid se mise (règle du 09/12), il ne se vend pas."""
    assert ligne_vente(_jeune([["b1", "decent", "3"]])) == [], "Solid vendu"
    assert ligne_vente(_jeune([])) == [], "jeune sans test vendu"
    assert len(ligne_vente(_jeune([["b1", "decent", "2"]]))) == 1, "Fair (decent, 2 étoiles) : vente possible"


def test_joue_ce_soir_dans_le_plan_court():
    A = ligne_vente(donnees())
    fiches = [(dt.datetime(2026, 12, 9, 20, 0), FICHE_LIGUE), (dt.datetime(2026, 12, 10, 8, 0), FICHE_AMICAL)]
    t = pc.construire({"actions": A}, {}, JOUR, MAINTENANT, police="", fiches=fiches)
    l = next(x for x in t.splitlines() if "Vendre Étienne Bourdon" in x)
    assert "joue ce soir (fiche)" in l and "Thibault Bonnet" in l and "23 174" in l, l


def test_fatigue_du_remplacant_ce_soir():
    """09/12 (utilisateur) : la ligne dit la fatigue du remplaçant ce soir, lue dans la fiche (Bonnet 25,9, exclu au-delà de 22)."""
    A = ligne_vente(donnees())
    t = pc.construire({"actions": A}, {}, JOUR, MAINTENANT, police="", fiches=[(dt.datetime(2026, 12, 9, 20, 0), FICHE_LIGUE)])
    l = next(x for x in t.splitlines() if "Vendre Étienne Bourdon" in x)
    assert "Bonnet : fatigue estimée 25,9 ce soir (fiche ; exclu du match, fatigue > 22)" in l, l


def test_fatigue_du_remplacant_inconnue_sans_fiche():
    A = ligne_vente(donnees())
    t = pc.construire({"actions": A}, {}, JOUR, MAINTENANT, police="", fiches=[])
    l = next(x for x in t.splitlines() if "Vendre Étienne Bourdon" in x)
    assert "fatigue de Bonnet ce soir inconnue (aucune fiche des 24 h)" in l, l


def test_rouge_vente_sans_montant():
    """La ligne 🟥 du 09/12 disait « cumul 0 » pour la seule vente de Bourdon (police d'abord, sans montant affiché)."""
    A = ligne_vente(donnees())
    r = pc.alerte_police([a[2] for a in A], "")
    assert r is not None and "vente sans montant" in r and "cumul 0" not in r, r


def test_joue_demain_matin_date():
    fiches = [(dt.datetime(2026, 12, 10, 8, 0), FICHE_AMICAL)]
    assert pc.joue_dans_fiche("Étienne Bourdon", fiches, JOUR) == "joue le 10/12 08:00 (fiche)"


def test_hors_fiche_ou_zero_minute():
    assert pc.joue_dans_fiche("Thibault Bonnet", [(dt.datetime(2026, 12, 9, 20, 0), FICHE_LIGUE)], JOUR) is None
    A = ligne_vente(donnees())
    t = pc.construire({"actions": A}, {}, JOUR, MAINTENANT, police="", fiches=[])
    assert "joue" not in next(x for x in t.splitlines() if "Vendre Étienne Bourdon" in x)


if __name__ == "__main__":
    n = 0
    for nom, f in list(globals().items()):
        if nom.startswith("test_") and callable(f):
            try:
                f()
                print("OK ", nom)
            except (AssertionError, AttributeError, TypeError, StopIteration) as e:
                n += 1
                print("ÉCHEC", nom, type(e).__name__, str(e)[:600])
    print(f"{n} échec(s)")
    sys.exit(1 if n else 0)

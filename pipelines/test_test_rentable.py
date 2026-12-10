"""Règle de l'utilisateur du 10/12 : « chaque test coûte 25 000 et cet argent est perdu. Ne propose plus « tester » par défaut,
seulement si le jeune vaut le coup. »

Un jeune du marché n'est « tester » que si (plafond − prix) ≥ multiple × coût du test (offres.jeunes.test_gain_multiple = 5,
SUPPOSÉ : la mesure du 10/12 sur 17 tests n'est pas assez solide pour le remplacer) ET si son profil visible avant test remplit la
règle de signature (taille dans la plage du poste, règle du 17/11). Sinon « ignorer » avec la raison. Un seul endroit :
etat_jour.offres_du_jour (lu par decisions_achat), donc le plan court, le détail et la routine disent la même chose.

Inventaire du 10/12 (grep de tout « tester » d'un jeune, hors tests) :
  etat_jour.py   offres_du_jour : jeune du marché sans test → candidat « tester » (seul point de décision, la règle s'y applique)
  jeunes_d_abord.py  fenetre_jeune / choisir_tests : fenêtre 3 h / 70 % puis limite du jour, sur les seuls candidats ci-dessus
  etat_jour.py   decisions_achat : « tester » par annonce → table « Qui acheter » du détail (que_faire_blocs.py:539, 565)
  etat_jour.py   lignes_transferts : « tester-<nom> » → détail, « Offres et ventes du jour » ; texte de police (tester le potentiel)
  jeunes_d_abord.py  lignes_du_jour → plan court (aujourdhui.py, res["jeunes"]) et routine (passage_quotidien.plan_court_du_passage)
  plan_court.py  JEUNE_DECIDE : lit les lignes de lignes_du_jour, ne décide rien
  aujourdhui.py  verdict_prospect / academie : prospects d'ACADÉMIE (hors de cette règle, qui vise le marché)

Données figées du 09/12 15:20 : Estrada (PG 16, prix 2 750, plafond 14 625) : 14 625 − 2 750 = 11 875 < 125 000 → ignorer.

  python -I pipelines/test_test_rentable.py
"""
import sys
from pathlib import Path

ICI = Path(__file__).resolve().parent
sys.path.insert(0, str(ICI))
import etat_jour as ej  # noqa: E402
import test_coherence_achats as TA  # noqa: E402
import test_coherence_jeunes as TJ  # noqa: E402

RACINE = ICI.parent


def test_regle_ecrite_yaml_et_regles_utilisateur():
    o = ej.charger_offres()
    assert float(o["jeunes"]["test_gain_multiple"]) == 5, o["jeunes"]
    assert str(o["jeunes"]["test_gain_statut"]).startswith("supposé"), o["jeunes"]
    regles = (RACINE / "docs/regles-utilisateur.md").read_text(encoding="utf-8")
    assert "offres.jeunes.test_gain_multiple" in regles


def test_calcul_du_test_rentable():
    o = ej.charger_offres()
    ok, raison = ej.test_rentable(o, 300000, 50000)
    assert ok, raison
    ok, raison = ej.test_rentable(o, 14625, 2750)
    assert not ok and "11 875 < 125 000" in raison, raison
    ok, raison = ej.test_rentable(o, None, 2750)
    assert not ok and "plafond" in raison, raison


def decisions_fige():
    d = TA.charger()
    cap = ej.capacite_restante(d, TA.S, TA.MAINTENANT)
    return ej.decisions_achat(d, cap, TA.S, TA.MAINTENANT)["decisions"]


def test_estrada_ignore_dans_le_moteur():
    e = next(v for v in decisions_fige().values() if v["nom"] == "Fernando Estrada")
    assert e["decision"] == "ignorer", e
    assert "125 000" in str(e["raison"]), e


def test_tout_tester_du_marche_est_rentable():
    o = ej.charger_offres()
    seuil = float(o["jeunes"]["test_gain_multiple"]) * float(o["cout_test"])
    for v in decisions_fige().values():
        if v["decision"] == "tester":
            assert v["plafond"] is not None and v["plafond"] - v["prix"] >= seuil, v


def test_coherence_plan_court_detail_routine():
    court, detail, routine = TJ.sorties(TA.charger())
    c, d, r = TJ.decisions(court), TJ.decisions(detail), TJ.decisions(routine)
    assert c == r == d, f"plan court {c} ; détail {d} ; routine {r}"
    assert "Fernando Estrada" not in c, c
    ligne = next((l for l in court.splitlines() if "Estrada" in l), "")
    assert "ignorer" in ligne and "125 000" in ligne, ligne


if __name__ == "__main__":
    ko = 0
    tests = [(k, v) for k, v in dict(globals()).items() if k.startswith("test_") and callable(v)]
    for nom, f in tests:
        try:
            f()
            print("OK  ", nom)
        except Exception as e:  # noqa: BLE001
            ko += 1
            print("ÉCHEC", nom, ":", f"{type(e).__name__}: {str(e)[:600]}")
    print(f"{len(tests) - ko}/{len(tests)}")
    sys.exit(1 if ko else 0)

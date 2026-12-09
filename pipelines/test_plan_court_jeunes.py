"""Plan court (09/12) : chaque jeune de 16 à 18 ans du jour a sa place avec son plafond (règle du 04/12 « une ligne par jeune ») ;
au-delà de 8 lignes, les « trop tôt » sont regroupés en une ligne qui garde chaque nom et son plafond (le plan du 09/12 14:15 coupait
à 8 lignes : Aguinaldo, Gajić, Brambilla… absents). Une échéance d'un autre jour est datée (« 10/12 12:51 », pas « 12:51 »).
Le détail (bloc 4) passe l'heure à lignes_transferts : sans elle, la fenêtre des 3 h sautait et le détail disait « tester » des
jeunes que le plan court ignore (« trop tôt »). Données figées du 09/12 14:15.

  python -I pipelines/test_plan_court_jeunes.py
"""
import datetime as dt
import sys
from pathlib import Path

ICI = Path(__file__).resolve().parent
sys.path.insert(0, str(ICI))
import plan_court as pc  # noqa: E402

JOUR, MAINTENANT = dt.date(2026, 12, 9), dt.datetime(2026, 12, 9, 14, 15)
JEUNES = ["Édouard Aubert (PG, 17 ans) : tester — TSP max 381, besoin de poste 50.8",
          "Raphaël Leroy (SF, 17 ans) : tester — TSP max 363, besoin de poste 47.2",
          "Malik Masson (SF, 16 ans) : tester — TSP max 343, besoin de poste 47.2",
          "Fernando Estrada (16 ans) : ignorer — 3 tests du jour déjà pris, plafond 14 625 (médiane de référence)",
          "Carlo Moretti (17 ans) : ignorer — prix au-dessus de 70% du plafond, plafond 370 000 (médiane de référence)",
          "Amadeo Ferraro (17 ans) : ignorer — trop tôt, test à partir de 06:28, plafond 78 500 (médiane de référence)",
          "Valentín Bolaños (16 ans) : ignorer — trop tôt, test à partir de 15:45, plafond 26 375 (médiane de référence)",
          "Volodymyr Babii (17 ans) : ignorer — trop tôt, test à partir de 07:10, plafond 26 375 (médiane de référence)",
          "Blažo Gajić (18 ans) : ignorer — trop tôt, test à partir de 06:39, plafond 274 999 (médiane de référence)",
          "Conrad Aguinaldo (17 ans) : ignorer — trop tôt, test à partir de 12:54, plafond 378 494 (médiane de référence)",
          "Cesare Brambilla (17 ans) : ignorer — trop tôt, test à partir de 06:28, plafond 378 494 (médiane de référence)",
          "Renzo Suárez (16 ans) : ignorer — trop tôt, test à partir de 19:24, plafond inconnu",
          "Carmine Bianchi (17 ans) : ignorer — prix au-dessus de la capacité, plafond 378 494 (médiane de référence)"]


def plan(actions=(), jeunes=JEUNES):
    return pc.construire({"actions": list(actions)}, {}, JOUR, MAINTENANT, lignes_jeunes=jeunes, police="")


def test_chaque_jeune_a_sa_place_avec_son_plafond():
    t = plan()
    for j in JEUNES:
        nom = j.split(" (")[0]
        plafond = j.split("plafond ")[-1].split(" (")[0] if "plafond" in j else None
        ligne = next((l for l in t.splitlines() if nom in l), None)
        assert ligne is not None, (nom, t)
        if plafond:
            assert plafond in ligne.split(nom, 1)[1][:120], (nom, plafond, ligne)


def test_prospect_academie_garde_sa_raison():
    t = plan(jeunes=[j for j in JEUNES if "Aubert" not in j] + ["Édouard Aubert (PG, 17 ans) : ignorer — taille 183 cm (plage du poste 172-191) ; test : decent"])
    ligne = next(l for l in t.splitlines() if "Édouard Aubert" in l)
    assert "test : decent" in ligne.split("Édouard Aubert", 1)[1][:120], ligne


def test_plan_court_reste_court():
    assert len(plan().splitlines()) <= pc.LIGNES_MAX


def test_echeance_d_un_autre_jour_datee():
    t = plan([(dt.datetime(2026, 12, 10, 12, 51), 2, "Enchère maximale 378 494 sur Alessandro Gentile (PG, PS 55.4)", "", "s"),
              (dt.datetime(2026, 12, 9, 20, 56), 2, "Acheter un SG de note ≥ 53,4", "", "s")])
    assert "- 10/12 12:51 Enchère maximale 378 494" in t and "- 20:56 Acheter un SG" in t, t


def test_detail_passe_l_heure_aux_offres():
    import etat_jour as ej
    import que_faire_blocs as qfb
    vu = []
    orig = ej.lignes_transferts
    ej.lignes_transferts = lambda *a, **k: vu.append(a[4] if len(a) > 4 else k.get("maintenant")) or []
    try:
        qfb.bloc_4({}, {}, 300000, 1.0, (), "", MAINTENANT)
    finally:
        ej.lignes_transferts = orig
    assert vu == [MAINTENANT], vu


if __name__ == "__main__":
    ok = n = 0
    for nom, f in [(k, v) for k, v in dict(globals()).items() if k.startswith("test_")]:
        n += 1
        try:
            f()
            ok += 1
            print("OK  ", nom)
        except Exception as e:  # noqa: BLE001
            print("ÉCHEC", nom, str(e)[:300])
    print(f"{ok}/{n}")
    sys.exit(0 if ok == n else 1)

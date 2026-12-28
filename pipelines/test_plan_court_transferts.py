"""Un seul moteur pour les transferts (09/12, consigne de l'utilisateur) : les lignes d'achat du plan court viennent uniquement de
que_faire_blocs.lignes_transferts_du_jour (etat_jour : jeunes, revente, amélioration avec gain_ajustement_min, motif_achat,
offres.amelioration 25 % de la capacité et 1 par jour, jeunes d'abord). L'ancien bloc « Acheter un {poste} de note ≥ X »
(plafond = médiane, « la capacité ne borne pas ») ne produit plus de ligne nommée avec un prix ; un poste mince = une info.
Le 09/12 il proposait Mohit Saxena (SG, 1 499 999, plafond de besoin 1 574 999) et déclenchait le 🟥 Transferts. Données figées.

  python -I pipelines/test_plan_court_transferts.py
"""
import datetime as dt
import sys
from pathlib import Path

ICI = Path(__file__).resolve().parent
sys.path.insert(0, str(ICI))
import plan_court as pc  # noqa: E402
import test_aujourdhui as ta  # noqa: E402
import test_etat_jour as te  # noqa: E402

auj = ta.auj
CAPACITE = 1_513_977  # capacité réelle du 09/12 15:15 (capacite_invest de gold.finance_health, aucune enchère décidée ouverte)
SAXENA = ["s1", "Mohit Saxena", "SG", 26, 60.2, 1_499_999, "2026-11-07T18:00:00"]
TOM = ["a1", "Tom Gain", "SF", 23, 52, 55000, "2026-11-07T09:00:00"]  # note 52 > 48 du titulaire SF : gain ≥ 1,0, max 60 000 ≤ 25 %


def donnees(annonces, mince=True):
    d = ta.figees()
    d["gold.finance_health"] = (["capacite_invest"], [(CAPACITE,)])
    if mince:  # SG à 2 joueurs : l'ancien bloc cherchait « un SG de note ≥ 52,6 » et nommait Saxena avec son prix
        d["gold.bv_position_summary"] = (["position", "depth", "ps_avg", "ps_max"], [("PG", 3, 49.4, 56.2), ("SG", 2, 46.4, 51.6)])
        d["gold.bv_market_candidates"] = (["name", "position", "ps", "price_now", "current_price", "ref_median", "ends_paris"],
                                          [("Mohit Saxena", "SG", 60, 1_499_999, 1_499_999, 1_574_999, "2026-11-07T18:00:00")])
    m = te.marche(annonces=annonces, **te.effectif())
    m["gold.bv_exports_state"] = (m["gold.bv_exports_state"][0], [r[:3] + [ta.SOIR - dt.timedelta(hours=1)] + r[4:]
                                                                  for r in m["gold.bv_exports_state"][1]])
    d.update(m)
    d["tolerance_vente"] = (["value"], [[1.0]])
    return d


def court(d):
    res = auj.plan(d, {}, ta.JOUR, ta.SOIR)
    return res, pc.construire(res, d, ta.JOUR, ta.SOIR, police="")


def test_saxena_n_est_pas_propose():
    res, t = court(donnees([SAXENA]))
    # 28/12 : le tableau Transferts peut nommer Saxena, mais seulement écarté (🟩 SUIVI), jamais proposé (aucun montant d'enchère max)
    assert all(l.startswith("| 🟩 SUIVI") and "écarté" in l for l in t.splitlines() if "Saxena" in l), t
    assert not any(a[2].startswith("Acheter un") or "Saxena" in a[2] for a in res["actions"]), res["actions"]
    assert not any(l.startswith("🟥 Transferts") for l in t.splitlines()), t


def test_poste_mince_est_une_info_sans_joueur_ni_prix():
    res, _ = court(donnees([SAXENA]))
    info = [i for i in res["infos"] + res["garder"] if "SG" in i and "mince" in i]
    assert info and not any("Saxena" in i or "499" in i for i in info), (res["infos"], res["garder"])


def test_amelioration_sous_25_pourcent_est_proposee():
    res, t = court(donnees([TOM, SAXENA]))
    # 28/12 : la proposition est une ligne du tableau Transferts (🟧 IMPORTANT, enchère max, accord écrit requis)
    assert any(l.startswith("| 🟧 IMPORTANT | Tom Gain |") and "accord écrit" in l for l in t.splitlines()), t
    assert "- voir le tableau Transferts ci-dessous" in t.splitlines(), t
    assert all(l.startswith("| 🟩 SUIVI") for l in t.splitlines() if "Saxena" in l), t


def test_affaires_hors_moteur_absentes_du_plan_court():
    # gold.bv_market_bargains (Martin, Yuma Fujita) : ancien bloc d'affaires, pas une ligne de lignes_transferts_du_jour
    _, t = court(donnees([TOM]))
    assert "Martin" not in t and "Fujita" not in t, t


if __name__ == "__main__":
    n = 0
    for nom, f in list(globals().items()):
        if nom.startswith("test_") and callable(f):
            try:
                f()
                print("OK ", nom)
            except AssertionError as e:
                n += 1
                print("ÉCHEC", nom, str(e)[:900])
    print(f"{n} échec(s)")
    sys.exit(1 if n else 0)

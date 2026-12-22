"""Prospective des jeunes (règles de l'utilisateur du 21/12/2026) : pipelines/prospective.py et ses branchements dans etat_jour.
Lancer : python -I pipelines/test_prospective.py"""
import sys
from pathlib import Path

ICI = Path(__file__).resolve().parent
sys.path.insert(0, str(ICI))
import aujourdhui as auj  # noqa: E402
import etat_jour as ej  # noqa: E402
import plan_court as pc  # noqa: E402
import prospective as P  # noqa: E402
import test_coherence_achats as TA  # noqa: E402

C = P.COMPETENCES
EGAL = dict.fromkeys(C, 0.125)
CFG = ej.charger_prospective()
POIDS = [dict(zip(("skill", "pg", "sg", "sf", "pf", "c"), (c, 0.125, 0.125, 0.125, 0.125, 0.125))) for c in C]


def plat(x):
    return dict.fromkeys(C, float(x))


def table(lignes):
    return (list(lignes[0]), [tuple(l.values()) for l in lignes])


def donnees(titulaire=50, age=26):
    return {"ps_poids": table(POIDS), "effectif_competences": table([dict(name="Tit Ulaire", position="PG", age=age, **plat(titulaire))])}


def test_modele_contre_les_carrieres_du_manuel():
    """Skill basketvibe-entrainement 06 [M§8.6] : TSP au début des 31 ans d'un junior de 16 ans, à 2 % près."""
    for depart, pot, sommet in ((304, 6, 463), (320, 7, 496), (336, 8, 524), (360, 9, 577), (360, 10, 623)):
        tsp = 8 * P.trajectoire(plat(depart / 8), 16, pot, EGAL, 15)[-1]
        assert abs(tsp - sommet) / sommet <= 0.02, (pot, tsp, sommet)


def test_gain_d_une_saison_du_manuel():
    """[M§8.3] : potentiel 8, principale + secondaire ≈ 19 points à 16 ans ; 1,6 par semaine, mesuré 10 semaines sur Leclerc."""
    v = P.saison(plat(40), 16, 8, EGAL)
    assert abs(sum(v.values()) - 320 - 8 * 1.6 * 1.5) < 1e-6


def test_declin_et_plateau():
    assert P.trajectoire(plat(60), 30, 10, EGAL, 1)[1] == 60
    assert P.trajectoire(plat(60), 31, 10, EGAL, 1)[1] == 59 and P.perte_ps(31) == 1 and P.perte_ps(30) == 0


def test_garder_remplace_monstre_ou_ni_l_un_ni_l_autre():
    t = ("T", 26, plat(50))
    j = P.juger(plat(46), 16, 8, EGAL, t, CFG)
    assert j["garder"] and j["quand"] in (1, 2, 3, 4), j
    j = P.juger(plat(50), 16, 10, EGAL, ("T", 26, plat(90)), CFG)
    assert j["garder"] and j["quand"] is None and j["monstre"], j
    j = P.juger(plat(30), 16, 8, EGAL, ("T", 26, plat(70)), CFG)
    assert not j["garder"], j


def test_donnee_manquante_aucune_prospective():
    l = dict(position="PG", age=16, **plat(40))
    assert P.evaluer(POIDS, [], l, "high", CFG) is None
    assert ej.prospective_de(donnees(), dict(l, passing=None), "high", CFG) is None
    assert ej.prospective_de({}, l, "high", CFG) is None


def test_fourchettes_de_l_academie_au_milieu():
    l = {k: v for c in C for k, v in ((c + "_min", 35), (c + "_max", 55))}
    assert P.valeurs(l) == plat(45)


def test_academie_age_maximum_et_test_inutile():
    l = dict(position="PG", age=18, ps_mid=45, **plat(45))
    ok, raison = ej.test_academie_rentable(l, donnees())
    assert not ok and raison == "18 ans, maximum 17", raison
    ok, raison = ej.test_academie_rentable(dict(l, age=17, **plat(25)), donnees(titulaire=70))
    assert not ok and raison.startswith("même High, il ne vaut pas le coup, potentiel 8"), raison


def marche(**champs):
    """Décision du moteur sur Estrada (PG 16 ans, données figées du 09/12) avec des compétences."""
    d = dict(TA.charger())
    cols, rangs = d["annonces_actives"]
    rangs = [tuple(champs.get(c, x) if r[cols.index("name")] == "Fernando Estrada" else x for c, x in zip(cols, r)) for r in rangs]
    sup = [c for c in C if c not in cols]
    d["annonces_actives"] = (list(cols) + sup, [tuple(r) + tuple(champs.get(c, 25) for c in sup) for r in rangs])
    d.update(donnees(titulaire=70))
    cap = ej.capacite_restante(d, TA.S, TA.MAINTENANT)
    return next(v for v in ej.decisions_achat(d, cap, TA.S, TA.MAINTENANT)["decisions"].values() if v["nom"] == "Fernando Estrada")


def test_marche_jeune_sans_avenir_pas_de_test():
    v = marche()
    assert v["decision"] == "ignorer" and v["raison"].startswith("ne pas tester : même High"), v


def test_marche_jusqu_a_25_ans_projection_affichee_puis_effet_direct():
    assert "prospective (potentiel inconnu, supposé)" in marche(age=25)["raison"]
    assert "prospective" not in marche(age=26)["raison"]


def test_plan_court_regroupe_les_non_testes():
    L = [f"Nom {i} (PG, 16 ans) : ne pas tester — raison {i}" for i in range(pc.JEUNES_MAX + 3)]
    r = pc.lignes_jeunes_court(L)
    assert len(r) == pc.JEUNES_MAX and "raison" in r[-1] and r[-1].startswith("- Autres jeunes ignorés"), r


def test_joueur_sans_competences_ne_plante_pas_le_plan():
    """22/12 : 4 joueurs de l'effectif sans note en base ; la table « Qui vendre » plantait et aurait arrêté le passage de 10:40."""
    import que_faire_blocs as qfb
    v = dict(player_id="p1", name="Sans Note", position="C", age=27, ps=None, salary=19160, best_slot="C", rank_in_slot=1,
             league_min_last4=0, on_transfer_list=False)
    L = qfb._table_vente({"vendre": table([v])}, 3.0)
    assert any("Sans Note" in l and "| inconnue |" in l for l in L), L
    assert auj.palier_note(None) is None and auj.palier_note(52.8) == 50


def test_requetes_portent_les_competences():
    assert all(f"{c}_min" in auj.REQUETES["prospects"] and f"c.{c}" in auj.REQUETES["annonces_actives"]
               and c in auj.REQUETES["effectif_competences"] for c in C)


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

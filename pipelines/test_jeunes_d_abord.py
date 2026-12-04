"""Jeunes d'abord et plan court (04/12/2026) : priorité des achats, fenêtre des 3 h / 70 %, plan court. Données figées du 03/12."""
import datetime as dt
import sys
from pathlib import Path

ICI = Path(__file__).resolve().parent
sys.path.insert(0, str(ICI))
import etat_jour as ej  # noqa: E402
import jeunes_d_abord as jd  # noqa: E402
import plan_court as pc  # noqa: E402

O = ej.charger_offres()
CAP = 600000.0
FIN = dt.datetime(2026, 12, 4, 22, 27)  # Meyer
PLAFOND = 1596543.0


def test_yaml():
    assert O["tests_par_jour"] == 3 and O["tests_budget"] == 75000
    assert O["motif_achat"] == ["jeune", "revente", "amélioration"]
    assert O["amelioration"] == {"part_capacite": 0.25, "par_jour": 1}


def test_priorite_jeune_revente_amelioration():  # offres figées du 03/12
    offres = [{"type": "amélioration", "nom": "Baran", "max": 100000, "gain": 90000},
              {"type": "revente", "nom": "Al-Zoubi", "max": 50000, "gain": 80000},
              {"type": "jeune", "nom": "Cousin", "max": 120000, "gain": 10000},
              {"type": "amélioration", "nom": "Deuxième", "max": 100000, "gain": 70000}]
    r = jd.trier_offres(offres, O, CAP)
    assert [x["nom"] for x in r] == ["Cousin", "Al-Zoubi", "Baran"]  # 1 amélioration par jour


def test_amelioration_25_pour_cent_capacite():
    assert jd.trier_offres([{"type": "amélioration", "nom": "Gros", "max": 150001, "gain": 1}], O, CAP) == []
    assert len(jd.trier_offres([{"type": "amélioration", "nom": "Ok", "max": 150000, "gain": 1}], O, CAP)) == 1


def test_meyer_trop_tot():
    v, raison = jd.fenetre_jeune(O, FIN, 500000, PLAFOND, dt.datetime(2026, 12, 4, 10, 52))
    assert v == "ignorer" and "19:27" in raison and len(raison.split()) <= 10


def test_meyer_fenetre_3h_et_70_pour_cent():
    dans = dt.datetime(2026, 12, 4, 19, 27)  # exactement fin − 3 h
    assert jd.fenetre_jeune(O, FIN, 1117580, PLAFOND, dans)[0] == "tester"  # 70 % de 1 596 543 = 1 117 580,1
    assert jd.fenetre_jeune(O, FIN, 1117581, PLAFOND, dans)[0] == "ignorer"
    assert jd.fenetre_jeune(O, FIN, 100000, PLAFOND, dt.datetime(2026, 12, 4, 19, 26))[0] == "ignorer"
    assert jd.fenetre_jeune(O, FIN, 100000, PLAFOND, dt.datetime(2026, 12, 4, 22, 30))[0] == "ignorer"  # terminée
    assert jd.fenetre_jeune(O, FIN, 100000, None, dans)[0] == "ignorer"


def test_aucune_enchere_avant_fin_moins_10_min():
    assert jd.enchere_des(O, FIN) == dt.datetime(2026, 12, 4, 22, 17)


def test_tests_tri_tsp_max_puis_besoin_et_limites():
    c = [{"nom": n, "tsp_max": t, "besoin": b, "prix": 1, "cout": 25000, "age": 17} for n, t, b in
         [("A", 60, 0), ("B", 70, 0), ("C", 70, 1), ("D", 65, 5)]]
    assert [t["nom"] for t in jd.limiter_tests(c, O, CAP)] == ["C", "B", "D"]  # 3 par jour, TSP max puis besoin
    assert len(jd.limiter_tests(c, O, 40000)) == 1  # capacité


def test_choisir_tests_filtre_la_fenetre():
    t = {"nom": "Meyer", "age": 17, "prix": 1000000, "plafond": PLAFOND, "fin": FIN, "tsp_max": 70, "besoin": 0, "cout": 25000}
    r, ign = jd.choisir_tests([t], O, CAP, dt.datetime(2026, 12, 4, 10, 52))
    assert r == [] and ign[0]["verdict"] == "ignorer"
    r, ign = jd.choisir_tests([t], O, CAP, dt.datetime(2026, 12, 4, 20, 0))
    assert len(r) == 1 and ign == []


def test_une_ligne_par_jeune():
    L = jd.lignes_jeunes([{"type": "jeune", "nom": "Cousin", "age": 17, "fin": FIN}], [], [{"nom": "Meyer", "age": 17, "raison": "trop tôt"}])
    assert len(L) == 2 and L[0].startswith("Cousin (17 ans) : signer") and L[1].startswith("Meyer (17 ans) : ignorer")


def test_plan_court_sans_texte_perime():
    jour = dt.date(2026, 12, 4)
    res = {"actions": [(dt.datetime(2026, 12, 4, 20, 0), 2, "Enchère maximale 100 000 sur Meyer (SG)", "", None)], "exports": ["Marché"]}
    t = pc.construire(res, {}, jour, dt.datetime(2026, 12, 4, 10, 52), detail="outputs/basketvibe/plan-detail-2026-12-04.md")
    assert len(t.splitlines()) <= 40
    assert "agent tactique" not in t and "ce soir" not in t and "une fois joué" not in t
    assert "plan-detail-2026-12-04.md" in t and "https://github.com/RoJo69100/assistant-jeux/blob/main/" in t
    assert "Meyer" in t


def test_prochain_match_j15():
    m = {"kind": "league", "manche": 15, "jour": dt.date(2026, 12, 5), "adv": "Hannover Gamblers"}
    s = pc.ligne_prochain_match(m, dt.date(2026, 12, 4))
    assert s == "Prochain match : ligue J15 le 05/12 contre Hannover Gamblers" and "ce soir" not in s


def test_plan_ne_dit_plus_agent_tactique():
    for f in ("que_faire_blocs.py", "aujourdhui.py", "etat_jour.py"):
        code = [l for l in (ICI / f).read_text(encoding="utf-8").splitlines() if not l.lstrip().startswith("#")]
        assert not [l for l in code if "lancer l'agent tactique" in l or "lance l'agent tactique" in l], f
        assert not [l for l in code if "analyste ce soir" in l], f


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

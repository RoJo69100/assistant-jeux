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
    assert O["amelioration"] == {"part_capacite": 1.0, "par_jour": 1}  # 22/12 (utilisateur) : plus de part de 25 %


def test_priorite_jeune_revente_amelioration():  # offres figées du 03/12
    offres = [{"type": "amélioration", "nom": "Baran", "max": 100000, "gain": 90000},
              {"type": "revente", "nom": "Al-Zoubi", "max": 50000, "gain": 80000},
              {"type": "jeune", "nom": "Cousin", "max": 120000, "gain": 10000},
              {"type": "amélioration", "nom": "Deuxième", "max": 100000, "gain": 70000}]
    r = jd.trier_offres(offres, O, CAP)
    assert [x["nom"] for x in r] == ["Cousin", "Al-Zoubi", "Baran"]  # 1 amélioration par jour


def test_amelioration_toute_la_capacite():
    """22/12 (utilisateur) : plus de part de 25 % ; la capacité, réserve d'une semaine de charges déjà retirée, borne seule."""
    assert jd.trier_offres([{"type": "amélioration", "nom": "Gros", "max": CAP + 1, "gain": 1}], O, CAP) == []
    assert len(jd.trier_offres([{"type": "amélioration", "nom": "Ok", "max": CAP, "gain": 1}], O, CAP)) == 1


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


def test_une_ligne_par_jeune():  # 10/12 : lignes_jeunes supprimée ; la ligne par jeune est lignes_du_jour (test_coherence_jeunes)
    garde = dict(jd.ETAT)
    jd.ETAT.update(offres=[{"type": "jeune", "nom": "Cousin", "age": 17, "fin": FIN, "max": 100000}], tests=[],
                   ignores=[{"nom": "Meyer", "age": 17, "raison": "trop tôt"}], academie=[])
    try:
        L = jd.lignes_du_jour(O, CAP)
    finally:
        jd.ETAT.update(garde)
    assert len(L) == 2 and L[0].startswith("Cousin (17 ans) : signer") and L[1].startswith("Meyer (17 ans) : ignorer"), L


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


def test_academie_et_marche_trois_tests():
    """5 prospects d'académie + 3 jeunes du marché : exactement 3 tests, TSP max puis besoin ; Aubert (Decent déclaré) ignoré."""
    import aujourdhui as auj
    decl = jd.tests_declares("- 11:13 : fait\n  test académie : édouard aubert = decent\n")
    assert decl == {"édouard aubert": "decent"}
    assert auj.verdict_prospect({"position": "PG", "age": 17, "height_cm": 185, "test_potentiel": decl["édouard aubert"]})[0] == "ignorer"
    assert auj.verdict_prospect({"position": "PG", "age": 17, "height_cm": 185, "test_potentiel": "high"})[0] == "signer"
    pro = lambda n, tsp, b, v="tester": {"nom": n, "poste": "SF", "age": 17, "verdict": v, "raison": "r", "tsp_max": tsp, "besoin": b}  # noqa: E731
    marche = lambda n, ps: {"nom": n, "poste": "SG", "age": 17, "prix": 1.0, "cout": 25000.0, "tsp_max": ps, "besoin": 0.0}  # noqa: E731
    jd.ETAT.update(offres=[], ignores=[], tests=[marche("M1", 55), marche("M2", 60), marche("M3", 50)],
                   academie=[pro("Leroy", 363, 10), pro("Masson", 343, 5), pro("Aubert", 381, 0, "ignorer"), pro("P4", 363, 20), pro("P5", 300, 1)])
    jd.ETAT["academie"][2]["raison"] = "test Decent, ne pas signer"
    L = jd.lignes_du_jour(O, 600000)
    tester = [l for l in L if " : tester" in l]
    assert len(tester) == 3
    assert [l.split(" (")[0] for l in tester] == ["P4", "Leroy", "Masson"]  # TSP 363 (besoin 20 puis 10), puis 343
    assert any(l.startswith("Aubert") and " : ignorer — test Decent" in l for l in L)
    assert all(len(l.split(" — ")[1].split()) <= 10 for l in L if " — " in l)
    assert sum(1 for l in L if l.startswith("M1 ") or l.startswith("M2 ") or l.startswith("M3 ")) == 3  # une ligne par jeune, ignorés compris


MEYER = {"name": "Meyer", "position": "PF", "age": 18, "ps": 52.3, "height_cm": 201}
CAP_M = 6000000.0


def _ventes_meyer(prix=None):
    """Ventes figées : 12 PF de 18 ans, notes 51,5 à 53,05 (± 1 de 52,3), prix 300 000 à 1 400 000 par pas de 100 000."""
    prix = prix or [300000 + 100000 * i for i in range(12)]
    return {"prix_cases_revente": (["position", "ps", "age_band", "fee"], [["PF", 51.5 + 0.14 * i, "18", p] for i, p in enumerate(prix)])}


def test_age_max_18_inclus():
    assert int(O["jeune_age_min"]) <= 16 and int(O["jeune_age_max"]) == 18
    assert ej.tranche_revente(18) == "18" and ej.tranche_revente(17) == "16-17"
    assert O["jeune"]["percentile"] == 0.75 and O["jeune"]["part_capacite"] == 1.0


def test_plafond_meyer_p75_des_ventes():
    cases = ej.cases_revente(_ventes_meyer())
    attendu = ej.percentile([300000 + 100000 * i for i in range(12)], 0.75)  # 1 125 000
    assert jd.plafond_jeune(MEYER, O, cases, CAP_M) == attendu == 1125000
    assert jd.plafond_jeune(MEYER, O, cases, 750000.0) == 750000  # borné par la capacité (22/12 : plus de part de 25 %)
    assert jd.plafond_jeune(MEYER, O, cases, None) is None
    assert jd.plafond_jeune(dict(MEYER, age=19), O, cases, CAP_M) is None  # autre tranche d'âge : pas de comparable
    assert jd.plafond_jeune(MEYER, O, ej.cases_revente(_ventes_meyer([500000] * 9)), CAP_M) is None  # moins de 10 ventes


def test_meyer_a_une_ligne_avec_plafond_du_code():
    """Marché figé : Meyer (18 ans, 201 cm, note 52,3, prix 300 000, fin 22:27) à 11:32 → UNE ligne « ignorer », plafond calculé."""
    d = {"gold.bv_exports_state": (["ordre", "ecran", "pour_quoi", "dernier_paris", "age_h", "statut"],
                                   [[3, "Marché (enchères)", "x", "2026-12-04T11:00:00", 0.5, "s"]]),
         "prix_cases": (["ps_band", "age_band", "n", "p25", "median", "p75", "date"], []),
         "annonces_actives": (["auction_id", "name", "position", "age", "ps", "price_now", "ends_paris", "est_weekly_salary", "height_cm", "player_id"],
                              [["m1", "Meyer", "PF", 18, 52.3, 300000, "2026-12-04T22:27:00", 10000, 201, "pm"]]),
         "rotation": (["player_id", "name", "position", "ps", "min_moy", "matchs_joues"], [["p1", "Titulaire", "PF", 60, 30, 4]])}
    d.update(_ventes_meyer())
    r = ej.offres_du_jour(d, O, CAP_M, dt.datetime(2026, 12, 4, 11, 32))
    assert [x for x in jd.ETAT["ignores"] + jd.ETAT["tests"] if x["nom"] == "Meyer"], r
    L = [l for l in jd.lignes_du_jour(O, CAP_M) if l.startswith("Meyer")]
    assert len(L) == 1 and "plafond 1 125 000" in L[0] and "ignorer" in L[0], L


def _marche_meyer(**plus):
    d = {"gold.bv_exports_state": (["ordre", "ecran", "pour_quoi", "dernier_paris", "age_h", "statut"],
                                   [[3, "Marché (enchères)", "x", "2026-12-04T11:00:00", 0.5, "s"]]),
         "prix_cases": (["ps_band", "age_band", "n", "p25", "median", "p75", "date"], []),
         "prix_cases_poste": (["position", "ps_band", "age_band", "n", "p25", "median", "p75", "mini", "maxi"],
                              [["PF", 50, "≤21", 12, 250000, 345000, 500000, 200000, 700000]]),
         "annonces_actives": (["auction_id", "name", "position", "age", "ps", "price_now", "ends_paris", "est_weekly_salary", "height_cm", "player_id"],
                              [["m1", "Meyer", "PF", 18, 52.3, 300000, "2026-12-04T22:27:00", 10000, 201, "pm"]]),
         "rotation": (["player_id", "name", "position", "ps", "min_moy", "matchs_joues"], [["p1", "Titulaire", "PF", 60, 30, 4]]),
         "prix_cases_revente": (["position", "ps", "age_band", "fee"], [])}
    d.update(plus)
    return d


def test_repli_mediane_de_reference_sans_ventes_comparables():
    """Meyer figé : aucune vente comparable → plafond = médiane de référence 345 000 ; test dès 19:27 si prix ≤ 345 000 ; enchère dès 22:17."""
    cases_ref = ej.cases_poste(_marche_meyer())
    assert jd.plafond_et_source(MEYER, O, ej.cases_revente(_marche_meyer()), CAP_M, cases_ref) == (345000.0, jd.SOURCE_MEDIANE)
    assert jd.plafond_et_source(MEYER, O, ej.cases_revente(_marche_meyer()), 250000.0, cases_ref) == (250000.0, jd.SOURCE_MEDIANE)
    assert jd.plafond_et_source(MEYER, O, ej.cases_revente(_marche_meyer()), CAP_M, None) == (None, None)
    avec = ej.cases_revente(_ventes_meyer())  # quand les ventes existent, le p75 reste la règle
    assert jd.plafond_et_source(MEYER, O, avec, CAP_M, cases_ref) == (1125000.0, jd.SOURCE_P75)
    ouvre = dt.datetime(2026, 12, 4, 19, 27)
    assert jd.fenetre_jeune(O, FIN, 300000, 345000.0, ouvre)[0] == "ignorer"  # 300 000 > 70 % de 345 000 (règle des 70 % conservée)
    assert jd.fenetre_jeune(O, FIN, 345000, 345000.0, ouvre)[0] == "ignorer"
    assert jd.fenetre_jeune(O, FIN, 241499, 345000.0, ouvre)[0] == "tester"  # 70 % de 345 000 = 241 500
    assert jd.fenetre_jeune(O, FIN, 241501, 345000.0, ouvre)[0] == "ignorer"
    assert jd.enchere_des(O, FIN) == dt.datetime(2026, 12, 4, 22, 17)
    ej.offres_du_jour(_marche_meyer(), O, CAP_M, dt.datetime(2026, 12, 4, 11, 32))
    L = [l for l in jd.lignes_du_jour(O, CAP_M) if l.startswith("Meyer")]
    # 10/12 (utilisateur) : 345 000 − 300 000 = 45 000 < 125 000 (5 × coût du test) → ignorer, avant même la fenêtre de 19:27
    assert len(L) == 1 and "plafond 345 000 (médiane de référence)" in L[0] and "test non rentable" in L[0], L


def test_heure_d_ouverture_datee_si_autre_jour():
    """09/12 (utilisateur) : « dès 07:10 » d'un jeune qui ouvre le lendemain prend la date (« dès 07:10 le 10/12 »)."""
    m = dt.datetime(2026, 12, 9, 15, 20)
    demain = dt.datetime(2026, 12, 10, 10, 10)  # ouverture 07:10 le 10/12
    assert jd.fenetre_jeune(O, demain, 1000, 26375.0, m) == ("ignorer", "trop tôt, test à partir de 07:10 le 10/12")
    ce_soir = dt.datetime(2026, 12, 9, 21, 45)  # ouverture 18:45 le 09/12 : sans date
    assert jd.fenetre_jeune(O, ce_soir, 1000, 26375.0, m) == ("ignorer", "trop tôt, test à partir de 18:45")
    lignes = [f"Jeune {i} (17 ans) : ignorer — trop tôt, test à partir de 18:{i:02d}, plafond 26 375 (médiane de référence)" for i in range(9)]
    lignes.append("Volodymyr Babii (17 ans) : ignorer — trop tôt, test à partir de 07:10 le 10/12, plafond 26 375 (médiane de référence)")
    court = " ".join(pc.lignes_jeunes_court(lignes))
    assert "Volodymyr Babii (trop tôt, dès 07:10 le 10/12, plafond 26 375)" in court, court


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

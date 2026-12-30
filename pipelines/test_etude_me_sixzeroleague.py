"""Étude du moteur Six Zero League : calculs et phrases sur une saison inventée (jeu_essai/sixzeroleague.py), sans base.

  python -I pipelines/test_etude_me_sixzeroleague.py   (code 1 si un cas se trompe)

Le même jeu passe par le vrai SQL dans test_sixzeroleague_sql.py.
"""
import contextlib
import datetime as dt
import io
import json
import sys
import tempfile
import time
from pathlib import Path
from zoneinfo import ZoneInfo

ICI = Path(__file__).resolve().parent
sys.path.insert(0, str(ICI))
sys.path.insert(0, str(ICI / "jeu_essai"))
import aujourdhui_sixzeroleague as sz  # noqa: E402
import etude_me_sixzeroleague as e  # noqa: E402
import forme  # noqa: E402
import sixzeroleague as essai  # noqa: E402

PARIS = ZoneInfo("Europe/Paris")
DEMAIN = dt.datetime(2026, 12, 30, 0, 31, tzinfo=PARIS)       # J1 à J12 jouées, J13 le soir même
FIN = dt.datetime(2027, 1, 17, 12, 0, tzinfo=PARIS)           # J1 à J18 jouées


def etudier(maintenant, joues, feuilles, change=None, illisibles=()):
    """(phrases, rapport) ; `change(lectures)` modifie les données lues avant l'étude."""
    d, plan = essai.saison_etude(maintenant, joues, feuilles), essai.saison_vues(maintenant, joues, feuilles)
    if change:
        change(d)
    return e.etudier(d, sz.contexte_etude(plan, maintenant), maintenant, illisibles)


def regler(d, journees, **valeurs):
    for x in d["tactiques"]:
        if x["match_id"] in {essai.id_saison(j) for j in journees}:
            x["tactique"] = {**essai.reglages_saison(1), **x["tactique"], **valeurs}


# ---- Compter, sans rien inventer ------------------------------------------------------------------------------------

def test_aucune_feuille_une_seule_phrase():                   # u 29/12 « code cette étude quand il y aura les matchs »
    dites, rapport = etudier(DEMAIN, 12, [])
    assert dites == ["0 feuille de match sur 12 : l'étude démarre dès que tu exportes les pages"], dites
    assert "| Avant la 0.6.8 |" in rapport and "Aucune feuille" not in rapport, rapport


def test_chaque_feuille_arrivee_est_comptee():
    dites, _ = etudier(DEMAIN, 12, [5, 6, 7])
    assert dites[0] == ("Étude : 3 feuilles de ligue sur 12 cette saison, 1 match avec le moteur actuel (0.6.8) ; il en faut 8 pour conclure"), dites


def test_page_recue_mais_illisible_dite():                    # la page du jeu peut changer sans prévenir
    dites, _ = etudier(DEMAIN, 12, [11, 12], lambda d: d.update(feuilles=[]))
    assert len(dites) == 1 and dites[0].startswith("Étude : 2 pages de match reçues mais illisibles") and "ne réexporte rien" in dites[0], dites


def test_feuille_prise_pendant_le_match_ecartee():
    d, plan = essai.saison_etude(DEMAIN, 12, [11, 12]), essai.saison_vues(DEMAIN, 12, [11, 12])
    for f in (d["feuilles"][-1], plan["matchs"][-1]):
        f.update(goals=10, opp_goals=12, captured_at=essai.utc(essai.coup_d_envoi(12) + dt.timedelta(minutes=30)))
    contexte = sz.contexte_etude(plan, DEMAIN)
    assert [m["round"] for m in e.preparer(d, contexte)] == [11]
    assert not any("illisible" in p for p in e.etudier(d, contexte, DEMAIN)[0])   # elle est redemandée, ce n'est pas le code


# ---- Deux moteurs, jamais mélangés ----------------------------------------------------------------------------------

def test_moteur_de_chaque_date():
    def m(*x):
        return e.moteur(dt.datetime(*x, tzinfo=PARIS))
    assert m(2026, 12, 5, 19) == "avant" and m(2026, 12, 9, 21) == "actuel"
    assert m(2026, 12, 8, 21) is None and m(2026, 10, 20) is None and e.moteur(None) is None


def test_les_deux_moteurs_ne_sont_jamais_melanges():
    def autre_passe(d):                                        # l'ancien moteur change : rien ne bouge dans l'actuel
        for f in d["feuilles"]:
            if f["round"] <= 6:
                f.update(shot_pct=99.0, turnovers=40)
    d1, r1 = etudier(FIN, 18, range(1, 19))
    d2, r2 = etudier(FIN, 18, range(1, 19), autre_passe)
    actuel, avant = (r.split("## Moteur d'avant")[0] for r in (r1, r2)), (r.split("## Moteur d'avant")[1] for r in (r1, r2))
    assert d1 == d2 and len(set(actuel)) == 1 and len(set(avant)) == 2
    assert "## Moteur actuel (depuis la 0.6.8, 08/12/2026) : 12 matchs" in r1 and "(08/11/2026 au 07/12/2026) : 6 matchs" in r1, r1


def test_saison_suivante_les_matchs_gardent_leur_date():       # le calendrier du jeu ne montre que la saison en cours
    d, plan = essai.saison_etude(FIN, 18, range(1, 19)), essai.saison_vues(FIN, 18, range(1, 19))
    for s in plan["calendrier"]:                               # nouvelle saison : autres matchs, rien de joué
        s.update(match_id=essai.uid(8000 + s["round"]), status="pending",
                 scheduled_at=essai.utc(essai.coup_d_envoi(s["round"]) + dt.timedelta(days=70)))
    d["horaires"] += [{"round": s["round"], "scheduled_at": s["scheduled_at"]} for s in plan["calendrier"]]
    d["ligue"], plan["rencontres"] = [], []
    dites, rapport = e.etudier(d, sz.contexte_etude(plan, FIN), FIN)
    assert dites[0] == "Étude : 12 matchs avec le moteur actuel (0.6.8)", dites
    assert "(08/11/2026 au 07/12/2026) : 6 matchs" in rapport and any("garde 3-2-1" in p for p in dites), dites


def test_seulement_l_ancien_moteur_aucun_conseil():
    dites, rapport = etudier(DEMAIN, 12, range(1, 7))
    assert len(dites) == 1 and "0 match avec le moteur actuel" in dites[0], dites
    assert "### Victoires (3) et défaites (3)" in rapport


# ---- Victoires et défaites, postes ----------------------------------------------------------------------------------

def test_rien_n_est_sur_sous_le_minimum():
    dites, rapport = etudier(DEMAIN, 12, range(7, 13))          # 6 matchs, écart pourtant énorme
    assert not any("Sûr" in p for p in dites) and "trop peu de matchs (3 et 3)" in rapport, dites


def test_ce_qui_separe_victoires_et_defaites():
    dites, rapport = etudier(FIN, 18, range(1, 19))
    assert "Sûr (12 matchs) : notre réussite au tir, 62 % en victoire, 47 % en défaite" in dites, dites
    ligne = next(l for l in rapport.splitlines() if l.startswith("| nos pertes de balle"))
    assert ligne.endswith("| pas encore sûr |"), ligne


def test_sur_veut_dire_que_l_intervalle_exclut_zero():
    def bruit(d):                                              # même moyenne ou presque, très dispersé
        for i, f in enumerate(d["feuilles"]):
            f["shot_pct"] = 40.0 + 25 * (i % 4 in (0, 1))
    dites, _ = etudier(FIN, 18, range(1, 19), bruit)
    assert not any("réussite au tir," in p for p in dites), dites


def test_poste_qui_marque_le_plus():
    dites, rapport = etudier(FIN, 18, range(1, 19))
    assert "- Sûr (192 tirs) : le poste P marque 88 % de ses tirs, 44 % ailleurs." in rapport, dites
    assert "| P | 84/96, 88 %" in rapport and "| Gil Portier | GK | 12,0 | 12 |" in rapport, rapport


def test_fatigue_jamais_inventee():
    _, rapport = etudier(FIN, 18, range(1, 19))
    assert "la feuille ne donne ni la fatigue ni les minutes, pas mesurable par joueur" in rapport
    assert "2e mi-temps moins 1re : " in rapport


def test_note_inconnue_dite():                                 # notes relevées depuis le 13/01 seulement
    _, rapport = etudier(FIN, 18, range(1, 19))
    assert "corrélation" not in rapport.split("## Moteur d'avant")[1] and "pas mesurable (0 match avec des notes connues" in rapport


# ---- Réglages et prochain test --------------------------------------------------------------------------------------

def test_reglage_jamais_varie_pas_mesurable():
    dites, rapport = etudier(DEMAIN, 12, range(7, 13))
    assert "Aucun réglage n'a été changé seul depuis la 0.6.8 : l'effet de la tactique n'est pas encore mesurable" in dites, dites
    assert rapport.split("## Moteur d'avant")[0].count("jamais varié, donc pas mesurable") == 4, rapport


def test_reglage_change_seul_est_juge():
    dites, _ = etudier(FIN, 18, range(1, 19))
    assert ("Sûr (6 et 6 matchs) : Formation de défense 3-2-1, la réussite au tir de l'adversaire est à 44 % contre 59 % avec 5-1 : "
            "garde 3-2-1") in dites, dites


def test_reglage_qui_fait_pire_revenir_et_rien_d_autre():
    def pire(d):
        for f in d["feuilles"]:
            f["opp_shot_pct"] = 100 - f["opp_shot_pct"]
    dites, _ = etudier(FIN, 18, range(1, 19), pire)
    assert any(p.startswith("Reviens à Formation de défense 5-1 : sûr (6 et 6 matchs)") for p in dites), dites
    assert not any(p.startswith(e.TEST) for p in dites), dites  # un seul changement à la fois


def test_deux_reglages_changes_ensemble_pas_separables():
    def deux(d):
        regler(d, range(7, 13), aggression="hard")
    dites, rapport = etudier(FIN, 18, range(1, 19), deux)
    assert not any("Formation de défense 3-2-1, la réussite" in p for p in dites), dites
    assert "changé en même temps qu'un autre réglage : pas séparable" in rapport


def test_reglage_lu_sur_la_feuille_sinon_enregistre_avant_le_match():
    d, plan = essai.saison_etude(FIN, 18, range(1, 19)), essai.saison_vues(FIN, 18, range(1, 19))
    joues = {m["round"]: m["reglages"]["defenseFormation"] for m in e.preparer(d, sz.contexte_etude(plan, FIN))}
    assert joues[11] == "5-1" and joues[13] == "3-2-1", joues   # J11 : feuille vide, réglage du 21/12
    d["enregistres"] = d["enregistres"][1:]                     # plus aucun relevé d'avant J11 : inconnu, jamais deviné
    joues = {m["round"]: m["reglages"]["defenseFormation"] for m in e.preparer(d, sz.contexte_etude(plan, FIN))}
    assert joues[11] is None, joues


def test_prochain_test_un_seul_reglage_contre_qui_et_combien():
    dites, _ = etudier(DEMAIN, 12, range(7, 13))
    test = dites[-1]
    assert test.startswith("Prochain test, seulement avec ton accord : Direction d'attaque right-center au lieu de left-center, "
                           "rien d'autre ne change, contre "), test
    assert "(J13)" in test and "puis les suivants" in test and "(6 déjà joués avec left-center)" in test, test
    assert sum(r[0] in test for r in e.REGLAGES.values()) == 1, test


def test_nombre_de_matchs_du_test_suit_la_dispersion():
    d, plan = essai.saison_etude(DEMAIN, 12, range(7, 13)), essai.saison_vues(DEMAIN, 12, range(7, 13))
    ms = e.preparer(d, sz.contexte_etude(plan, DEMAIN))
    n = e.besoin(ms, "defenseFormation")
    assert 7 <= n <= 11, n                                     # le hasard des tirs seul : 47 tirs, 7,3 points par match
    for i, m in enumerate(ms):
        m["opp_shot_pct"] = 40 + 20 * (i % 2)
    assert e.besoin(ms, "defenseFormation") > n


def test_test_commence_va_au_bout():
    dites, _ = etudier(dt.datetime(2027, 1, 7, 12, tzinfo=PARIS), 15, range(7, 14),
                       lambda d: regler(d, [13], defenseFormation="3-2-1"))
    assert dites[-1].startswith("Prochain test : continue celui en cours, Formation de défense 3-2-1 au lieu de 5-1 (1 match sur "), dites
    assert "ne change rien d'autre" in dites[-1]


def test_test_commence_continue_meme_quand_il_depasse_l_ancien_reglage():
    def egal(d):
        for i, f in enumerate(d["feuilles"]):
            f["opp_shot_pct"] = 50 + 3 * (i % 2)
        regler(d, range(7, 11), defenseFormation="5-1")
        regler(d, range(11, 19), defenseFormation="3-2-1")
    dites, _ = etudier(FIN, 18, range(1, 19), egal)            # 8 matchs contre 4 : il en faut encore un
    assert "continue celui en cours, Formation de défense 3-2-1 au lieu de 5-1 (8 matchs sur 9)" in dites[-1], dites


def test_test_fini_sans_ecart_net_dit_et_passe_au_suivant():
    def egal(d):
        for i, f in enumerate(d["feuilles"]):
            f["opp_shot_pct"] = 50 + 3 * (i % 2)
        regler(d, (7, 8), defenseFormation="3-2-1")
        regler(d, (9, 10, 11, 12), defenseFormation="5-1")
        regler(d, range(13, 19), defenseFormation="3-2-1")
    vrai, e.EFFET_UTILE = e.EFFET_UTILE, 12
    try:
        dites, _ = etudier(FIN, 18, range(1, 19), egal)
    finally:
        e.EFFET_UTILE = vrai
    assert "Testé (8 et 4 matchs) : Formation de défense 3-2-1 ou 5-1, pas d'écart net, garde 3-2-1" in dites, dites
    assert dites[-1].startswith(e.TEST) and "Formation de défense" not in dites[-1], dites


def test_reglages_absents_demandes_jamais_devines():
    dites, rapport = etudier(DEMAIN, 12, range(7, 13), lambda d: d.update(enregistres=[], tactiques=[]))
    assert "exporte Équipe → Tactique" in dites[-1] and "réglage inconnu sur ces matchs" in rapport, dites

    def renommes(d):                                           # le jeu a changé ses clés : dit, pas deviné
        d["enregistres"] = d["enregistres"][-1:]
        d["tactiques"] = [dict(x, tactique={"defence": "5-1", "attackFormation2": ["5-1"]}) for x in d["tactiques"]]
    dites, rapport = etudier(DEMAIN, 12, range(1, 7), renommes)
    assert "réglages de la feuille non reconnus (attackFormation2, defence)" in rapport, rapport[-400:]


# ---- Test accepté (u 30/12 « lancer le test, c'est bien ») ---------------------------------------------------------------

def accepte(**valeurs):
    return {"accepte_le": "2026-12-30", "cle": "attackDirection", "reglage": "Direction d'attaque", "avant": "left-center",
            "valeur": "right-center", "des": "J13", "matchs": 10, **valeurs}


def joue(tests, maintenant, journees, change=None):
    """Phrases de l'étude après `journees` jouées, direction right-center depuis J13 ; défense 5-1 partout."""
    d, plan = essai.saison_etude(maintenant, journees, range(7, journees + 1)), essai.saison_vues(maintenant, journees, range(7, journees + 1))
    regler(d, range(7, 13), defenseFormation="5-1")
    regler(d, range(13, 19), defenseFormation="5-1", attackDirection="right-center")
    for x in d["enregistres"]:
        x["defenseFormation"] = "5-1"
    if journees > 12:
        d["enregistres"][-1]["attackDirection"] = "right-center"
    if change:
        change(d)
    return e.etudier(d, sz.contexte_etude(plan, maintenant), maintenant, tests=tests)[0]


def test_test_accepte_plus_jamais_propose_et_compte():
    dites = joue([accepte()], DEMAIN, 12)
    assert dites[1].startswith("Test accepté le 30/12 : Direction d'attaque right-center au lieu de left-center dès J13, 0 match sur 10 (6 avec "
                               "left-center)"), dites
    assert not any("accord" in p or p.startswith(e.TEST) or "pas encore mesurable" in p for p in dites), dites
    un = joue([accepte()], dt.datetime(2026, 12, 31, 12, tzinfo=PARIS), 13)
    assert un[1] == ("Test en cours : Direction d'attaque right-center au lieu de left-center, 1 match sur 10 (6 avec left-center) ; "
                     "ne change aucun autre réglage"), un


def test_verdict_rendu_seul_au_dernier_match():
    def tir(valeur):
        def change(d):
            for i, f in enumerate(d["feuilles"]):
                f["shot_pct"] = 50.0 + i % 2 + (valeur if f["round"] >= 13 else 0)
        return change
    for valeur, verdict, garde, dit in ((12, "garder", "right-center", "écart sûr : garde right-center"),
                                        (-12, "revenir", "left-center", "écart sûr : reviens à left-center"),
                                        (0, "garder", "right-center", "pas d'écart net : garde right-center")):
        t = [accepte(matchs=6)]
        pas_fini = [accepte(matchs=7)]
        joue(pas_fini, FIN, 18, tir(valeur))
        assert "verdict" not in pas_fini[0], pas_fini
        dites = joue(t, FIN, 18, tir(valeur))
        assert (t[0]["verdict"], t[0]["garde"], t[0]["juge_le"]) == (verdict, garde, "2027-01-17"), t
        assert dites[1].startswith("Test fini : Direction d'attaque right-center, notre réussite au tir est à ") and dites[1].endswith(dit), dites
        assert sum("Direction d'attaque" in p for p in dites) == 1, dites                 # un seul avis sur ce réglage
        assert any(p.startswith(e.TEST) for p in dites) == (verdict == "garder"), dites  # un seul changement à la fois
        fige = dict(t[0])
        joue(t, FIN, 18, tir(-valeur))
        assert t[0] == fige, "le verdict ne change plus"


def test_verdict_ecrit_dans_le_registre_des_tests():
    d = essai.saison_etude(FIN, 18, range(7, 19))
    regler(d, range(7, 13), defenseFormation="5-1")
    regler(d, range(13, 19), defenseFormation="5-1", attackDirection="right-center")
    d["enregistres"][-1].update(defenseFormation="5-1", attackDirection="right-center")
    with tempfile.TemporaryDirectory() as tmp:
        f = Path(tmp) / e.TESTS
        f.write_text(json.dumps([accepte(matchs=6)]), encoding="utf-8")
        passer(lecteur(d), tmp, FIN, 18, range(7, 19))
        assert json.loads(f.read_text(encoding="utf-8"))[0]["verdict"] in ("garder", "revenir") and b"\r" not in f.read_bytes()
        f.write_text("{cassé", encoding="utf-8")                                         # fichier illisible : l'étude sort quand même
        assert passer(lecteur(d), tmp, FIN, 18, range(7, 19))[0].startswith("Étude : ")


def test_le_test_accepte_du_depot_se_lit():
    tests = e.lire_tests(ICI.parent / "outputs/sixzeroleague")
    assert tests and all(x["cle"] in e.REGLAGES and x["reglage"] == e.REGLAGES[x["cle"]][0] and x["avant"] != x["valeur"]
                         and x["matchs"] >= e.COTE_MIN and dt.date.fromisoformat(x["accepte_le"]) for x in tests), tests


# ---- Ligue entière --------------------------------------------------------------------------------------------------

def test_le_plus_fort_gagne_plus_souvent_depuis_la_mise_a_jour():  # veille du 29/12, sans la note des autres clubs
    d, plan = essai.saison_etude(FIN, 18, range(1, 19)), essai.saison_vues(FIN, 18, range(1, 19))
    r = e.le_plus_fort(d["ligue"], sz.contexte_etude(plan, FIN)["dates"])
    (ka, na), (kd, nd) = r["avant"], r["actuel"]
    assert na == 30 and nd == 60 and ka / na < 0.6 and kd / nd > 0.8, r
    assert "- Sûr (toute la ligue) : le plus fort gagne " in etudier(FIN, 18, range(1, 19))[1]


# ---- Pannes : jamais bloquante --------------------------------------------------------------------------------------

def passer(executer, base, maintenant=DEMAIN, joues=12, feuilles=range(7, 13)):
    with contextlib.redirect_stderr(io.StringIO()):
        return e.passer(executer, sz.contexte_etude(essai.saison_vues(maintenant, joues, feuilles), maintenant), maintenant, base)


def lecteur(d, pannes=()):
    def executer(sql):
        nom = next(n for n, q in e.REQUETES.items() if q == sql)
        if nom in pannes:
            sys.exit("erreur SQL (https 500) : canceling statement due to statement timeout")   # comme sql.py
        return ["v"], [(json.dumps(x),) for x in d[nom]]
    return executer


def test_lecture_impossible_une_phrase_et_le_rapport_reste():
    with tempfile.TemporaryDirectory() as tmp:
        (Path(tmp) / "etude-me.md").write_text("hier", encoding="utf-8")
        assert passer(lecteur({}, e.REQUETES), tmp) == ["Étude : lecture impossible aujourd'hui"]
        assert (Path(tmp) / "etude-me.md").read_text(encoding="utf-8") == "hier"


def test_requete_pendue_n_attend_pas():
    t = time.monotonic()
    lus, erreurs = e.lire(lambda sql: time.sleep(5), delai=0.2)
    assert not lus and set(erreurs) == set(e.REQUETES) and time.monotonic() - t < 2, erreurs


def test_lecture_partielle_dite_et_le_reste_mesure():
    d = essai.saison_etude(DEMAIN, 12, range(7, 13))
    with tempfile.TemporaryDirectory() as tmp:
        dites = passer(lecteur(d, ("notes", "joueurs")), tmp)
        assert "Étude : lecture impossible aujourd'hui pour les joueurs, les notes, le reste est à jour" in dites, dites
        assert dites[-1].startswith("Prochain test")


def test_rapport_ecrit_a_chaque_passage():
    with tempfile.TemporaryDirectory() as tmp:
        d = essai.saison_etude(DEMAIN, 12, range(7, 13))
        dites = passer(lecteur(d), tmp)
        texte = (Path(tmp) / "etude-me.md").read_bytes()
        assert b"\r" not in texte and texte.decode().startswith("# Six Zero League — étude du moteur de match, 30/12/2026 00:31"), texte[:90]
        assert all(f"- {p}." in texte.decode() for p in dites)


# ---- Calculs et forme -----------------------------------------------------------------------------------------------

def test_intervalles_connus():
    for risque, ddl, attendu in ((0.05, 3, 3.182), (0.05, 10, 2.228), (0.05, 30, 2.042), (0.01, 10, 3.169)):
        assert abs(e.student(risque, ddl) - attendu) < 0.03, (risque, ddl, e.student(risque, ddl))
    p, bas, haut = e.part(15, 20)                              # Wilson, valeurs publiées : 0,531 et 0,888
    assert abs(p - 0.75) < 1e-9 and abs(bas - 0.531) < 0.001 and abs(haut - 0.888) < 0.001, (bas, haut)
    d, bas, haut = e.ecart_parts(56, 70, 48, 80)               # Newcombe 1998, exemple (a) : 0,0524 et 0,3339
    assert abs(d - 0.2) < 1e-9 and abs(bas - 0.0524) < 0.001 and abs(haut - 0.3339) < 0.001, (bas, haut)
    assert e.ecart([3, 3, 3], [2, 2, 2]) is None and not e.exclut_zero(None)   # sans dispersion : rien n'est mesuré


def test_chiffres_impossibles_ignores_pas_de_panne():         # plus de buts que de tirs hors 7 m : pas mesurable, jamais une erreur
    def faux(d):
        for j in d["joueurs"]:
            if j["role"] == "P":
                j["shots"] = 1
    dites, rapport = etudier(FIN, 18, range(1, 19), faux)
    assert "| P | — | — | — points | trop peu de tirs |" in rapport and dites[-1].startswith(e.TEST), rapport


def test_forme_des_phrases_et_des_tableaux():
    for maintenant, joues, feuilles in ((DEMAIN, 12, []), (DEMAIN, 12, range(1, 13)), (FIN, 18, range(1, 19))):
        dites, rapport = etudier(maintenant, joues, feuilles)
        assert len(dites) <= e.PHRASES_MAX and not any("|" in p or p.endswith(".") for p in dites), dites
        assert not forme.fautes_de("\n".join(dites), "sixzeroleague"), forme.fautes_de("\n".join(dites), "sixzeroleague")
        for bloc in rapport.split("\n\n"):
            tailles = {l.count("|") for l in bloc.splitlines() if l.startswith("|")}
            assert len(tailles) <= 1, bloc


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    tests = [(n, f) for n, f in list(globals().items()) if n.startswith("test_") and callable(f)]
    ko = 0
    for nom, f in tests:
        try:
            f()
            print("OK   ", nom)
        except Exception as x:  # noqa: BLE001
            ko += 1
            print("ECHEC", nom, ":", type(x).__name__, str(x)[:900])
    print(f"{len(tests) - ko}/{len(tests)}")
    sys.exit(1 if ko else 0)

"""Que faire Tennis Web Manager : un cas par règle, sans base ni réseau.

  python -I pipelines/test_aujourdhui_tenniswebmanager.py   (code 1 si un cas se trompe)
"""
import contextlib
import copy
import datetime as dt
import io
import json
import sys
import tempfile
from pathlib import Path
from zoneinfo import ZoneInfo

sys.path.insert(0, str(Path(__file__).resolve().parent))
import aujourdhui_tenniswebmanager as twm  # noqa: E402
import fiche_html_tenniswebmanager as page  # noqa: E402

ETAT = {"moulinette": None, "releves": [{"date": "2026-12-23", "tour": 29, "joueurs": {
    "Rami": {"forme": 89.6, "usure": 14, "mental_max": 109.6, "energie": 70, "xp_en_attente": {"Puissance": 10},
             "competences": dict(zip(twm.NOMS, (24, 24, 61, 61, 0, 24, 0, 0))), "dispositions": {"Indoor": 0, "Dernier carré": 6}},
    "Ragnheiður": {"forme": 89.9, "usure": 18, "mental_max": 111.7, "energie": 67, "xp_en_attente": {"Retour": 10},
                   "competences": dict(zip(twm.NOMS, (24, 0, 43, 0, 0, 56, 0, 58))), "dispositions": {"Sang froid": 6, "Dernier carré": 6}}}}]}


def paris(jour, heure="10:00"):
    return dt.datetime.combine(dt.date.fromisoformat(jour), dt.time.fromisoformat(heure), ZoneInfo("Europe/Paris"))


def etat(**k):
    e = copy.deepcopy(ETAT)
    e.update(k)
    return e


PLAN = twm.programme(ETAT)


def etat_du_23():
    """L'état du dépôt tel qu'il était avant le premier export réel : les cas datés restent vérifiables."""
    e = twm.lire_etat()
    return e | {"releves": e["releves"][:1], "poses": {"32": ["Ragnheiður"]}}


def test_tour_a_preparer_change_a_8_h_de_paris():
    assert twm.tour_a_preparer(paris("2026-12-29")) == 32
    assert twm.tour_a_preparer(paris("2026-12-31", "07:59")) == 32
    assert twm.tour_a_preparer(paris("2026-12-31", "08:23")) == 33      # la tâche du jeudi prépare lundi
    assert twm.echeance(33) == "lundi 04/01 8 h"


def test_dates_des_deux_saisons():
    assert twm.date_tour(47) == dt.date(2027, 2, 22) and twm.nom_tour(51) == "S1" and twm.nom_tour(50) == "S0"
    for s in range(1, 49):
        assert f"{twm.date_tour(s + twm.DEBUT_S2 - 1):%d/%m}" == twm.saison2.date_de(s), s


def test_chaque_semaine_jusqu_a_la_fin_de_la_saison_2():
    for nom, lignes in PLAN.items():
        assert [x["tour"] for x in lignes] == list(range(32, twm.DEBUT_S2 + 48)), nom
        for x in lignes:
            assert x["action"] and x["detail"], (nom, x["tour"])
            if x["type"] == "tournoi":
                assert x["style"] and x["mise"] != "" and x["forme"] and x["energie"], (nom, x["tour"])


def test_energie_gardee_et_rien_mise_en_saison_1():
    for nom, attendu in (("Rami", 90), ("Ragnheiður", 87)):
        lignes = {x["tour"]: x for x in PLAN[nom]}
        assert all(lignes[t]["mise"] == "0" for t in range(32, 49))
        assert lignes[48]["energie"] == attendu and round(lignes[51]["energie"]) == attendu


def test_un_style_jamais_deux_tournois_de_suite():
    for nom, lignes in PLAN.items():
        joues = [set(x["style"].split(" puis ")) for x in lignes if x["type"] == "tournoi"]
        assert all(not a & b for a, b in zip(joues, joues[1:])), nom


def test_plan_de_fin_de_saison_1_selon_les_simulations():
    etat = etat_du_23()
    plan = {nom: twm.saison1(nom, etat["releves"][-1], etat["moulinette"], choix=etat["choix"])[0] for nom in twm.JOUEURS}
    rami, wta = plan["Rami"], plan["Ragnheiður"]
    assert [x["tour"] for x in rami if x["type"] == "coaching"] == [32, 33], rami      # Indoor 8 après intersaison
    assert [x["tour"] for x in wta if x["type"] == "coaching"] == [32], wta      # seul celui du 31/12, saisi par erreur


def test_point_du_coaching_en_cours_a_placer_et_compte():
    etat = etat_du_23()
    plan = twm.programme(etat)
    assert plan["Rami"][0]["detail"] == "+1 Indoor (1 → 2)", plan["Rami"][0]          # le point du 28/12 est compté
    assert plan["Ragnheiður"][0]["detail"] == "+1 Premiers tours (3 → 4)", plan["Ragnheiður"][0]    # coaching réel du 31/12
    lignes = twm.construire(etat, dt.datetime(2026, 12, 29, 13, 0, tzinfo=dt.timezone.utc))["lignes"]
    textes = " | ".join(x[2] for x in lignes)
    assert "Ragnheiður : place le point de coaching sur Dernier carré" in textes, textes
    assert "Rami : place le point de coaching sur Indoor" in textes, textes


def test_regles_moulinette_120_et_30_points_de_disposition():
    c = twm.coaching_ou_xp
    assert sum(c.moulinette([30] * 8, "A")) == 136 and sum(c.moulinette([30] * 8, "B")) == 136     # (240 - 200) / 2,5 + 120
    assert sum(c.moulinette([24] * 8, "B")) == 192 and round(sum(c.moulinette([24] * 8, "A")), 1) == 116.8
    assert sum(c.dispositions(40).values()) == 30
    etat = twm.lire_etat()
    for lecture in (None, "B"):
        for nom in twm.JOUEURS:
            lignes = twm.saison1(nom, etat["releves"][-1], lecture, choix=etat["choix"])[0]
            faits = sum(x["type"] == "coaching" for x in lignes)
            assert 19 + faits <= 27, (nom, lecture, faits)          # 30, moins les 3 points d'intersaison
            if lecture == "B":
                assert sum(twm.saison1(nom, etat["releves"][-1], lecture, choix=etat["choix"])[1].values()) < 200, nom


def test_lecture_b_total_sous_200_et_coaching_apres_les_xp():
    assert sum(twm.saison1("Rami", ETAT["releves"][0], "B")[1].values()) < 200
    lignes, v, _ = twm.saison1("Ragnheiður", ETAT["releves"][0], "B")
    types = [x["type"] for x in lignes if x["type"] != "repos"]
    assert sum(v.values()) < 200 and "coaching" in types
    n = types.index("coaching")
    assert n >= 5 and set(types[:n]) == {"entrainement"} and set(types[n:]) == {"coaching"}, types   # ne rien regretter avant la réponse


def test_meilleur_nombre_de_coachings_selon_la_lecture():
    for lecture, tete, coachings in (("A", True, 0), ("B", True, 7), ("A", False, 4), ("B", False, 7)):
        r = twm.coaching_ou_xp.comparer(lecture, tete)
        assert max(r, key=lambda x: x[2] + x[3])[0] == coachings, (lecture, tete)
        assert r[15][2] < r[coachings][2] and r[15][3] < r[coachings][3], (lecture, tete)


def test_depart_de_saison_2_selon_la_formule_des_regles():
    import saison2_moulinette as m
    for joueur, fin in m.fins_de_saison().items():
        depart = m.depart(fin, joueur)
        assert depart == m.s2.DEPART[joueur], (joueur, depart)          # tableaux et chances partent de la formule
        assert sum(depart) == round((sum(fin) - 200) / 2.5 + 120), joueur
        assert all(d <= f for d, f in zip(depart, fin)), joueur


def test_inscription_cinq_semaines_avant_jamais_les_finales():
    rami = {x["tour"]: x for x in PLAN["Rami"]}
    assert rami[twm.DEBUT_S2]["inscription"] == "Rotterdam 500"
    assert not any("Finals" in x["inscription"] for l in PLAN.values() for x in l)


def test_que_faire_question_actions_et_export():
    plan = twm.construire(ETAT, paris("2026-12-29"))
    texte = "\n".join(" | ".join(l) for l in plan["lignes"])
    assert "Moulinette" in texte and "Rami : Coaching mental, +1 Indoor (0 → 1)" in texte and "avant jeudi 31/12 8 h" in texte
    assert "la page joueur de Rami et celle de Ragnheiður" in texte and "23/12" in texte
    assert "rien à exporter pour les tournois ni le calendrier" in texte and "journal" not in texte
    assert "Moulinette" not in "\n".join(l[2] for l in twm.construire(etat(moulinette="A"), paris("2026-12-29"))["lignes"])


def test_deja_fait_jamais_redemande():
    fait = "- [09:00 utc] [cle=entrainement] rami coaching indoor saisi — source : déclaré par l'utilisateur\n- [09:01 utc] question moulinette posée"
    texte = "\n".join(l[2] for l in twm.construire(ETAT, paris("2026-12-29"), fait)["lignes"] if l[1] != "Export")
    assert "Rami" not in texte and "Moulinette" not in texte and "Ragnheiður" in texte


def test_export_absent_si_le_releve_est_du_tour_en_cours():
    e = etat()
    e["releves"][0]["tour"] = 31
    assert twm.exports(e, 32) == [] and twm.exports(ETAT, 32)


def test_forme_sous_70_repos_a_la_place():
    e = etat()
    e["releves"][0]["joueurs"]["Rami"]["forme"] = 66
    lignes = [l[2] for l in twm.construire(e, paris("2026-12-29"))["lignes"]]
    assert any("Rami : forme 66, sous 70 : repos" in l for l in lignes) and not any("Rami : Coaching" in l for l in lignes)


def test_point_prevu_contre_reel():
    e = etat()
    suivant = copy.deepcopy(e["releves"][0]) | {"date": "2027-01-04", "tour": 33}
    suivant["joueurs"]["Rami"]["energie"] = 70
    e["releves"].append(suivant)
    assert "70 (prévu 75)" in "\n".join(twm.suivi(e))


def test_fiche_rouge_seulement_au_tour_a_saisir_et_page():
    fiche = twm.construire(ETAT, paris("2026-12-29"))["fiche"]
    html, n = page.page(fiche)
    assert n == 6 and "<title>Programme Tennis Web Manager</title>" in html and "football" not in html   # 3 cases par joueur
    assert all(x in fiche for x in ("## Rami : fin de la saison 1", "## Intersaison", "## Ragnheiður : saison 2", "Roland-Garros ★", "| S48 |"))


def test_commande_ecrit_que_faire_fiche_et_page():
    with tempfile.TemporaryDirectory() as tmp:
        base = Path(tmp)
        (base / "etat.json").write_text(json.dumps(ETAT), encoding="utf-8")
        sortie = io.TextIOWrapper(io.BytesIO(), encoding="utf-8")
        with contextlib.redirect_stdout(sortie), contextlib.redirect_stderr(io.StringIO()) as err:
            assert twm.main(["--jour", "2026-12-29", "--heure", "10:00"], base) == 0
        assert (base / "que-faire-2026-12-29.md").exists() and (base / "fiche-2026-12-29.md").exists()
        assert (base / "pages" / "fiche.html").exists() and "Page à publier" in err.getvalue()


def test_coaching_un_point_ou_un_deplacement_jamais_les_deux():
    etat = etat_du_23()
    for jour in ("2026-12-29", "2026-12-31"):
        textes = " | ".join(x[2] for x in twm.construire(etat, paris(jour))["lignes"])
        assert "Indoor" in textes and "un déplacement" not in textes and "vers Indoor" not in textes, textes


def test_coaching_fait_a_la_place_de_l_entrainement_compte():
    e = etat(choix={"32": {"Ragnheiður": "Premiers tours"}})
    lignes, v, _ = twm.saison1("Ragnheiður", e["releves"][0], None, choix=e["choix"])
    assert lignes[0]["type"] == "coaching" and "Premiers tours" in lignes[0]["detail"], lignes[0]
    assert sum(v.values()) < sum(twm.saison1("Ragnheiður", ETAT["releves"][0], None)[1].values())    # 8 XP de moins


def test_point_deja_pose_jamais_redemande():
    etat = etat_du_23()
    textes = " | ".join(x[2] for x in twm.construire(etat, paris("2026-12-31", "11:14"))["lignes"])
    assert "Ragnheiður : place le point" not in textes and "Ragnheiður : Entraînement" in textes, textes
    assert twm.saison1("Ragnheiður", etat["releves"][-1], None, choix=etat["choix"])[0][0]["detail"] == "+1 Premiers tours (3 → 4)"


def test_releve_reel_du_31_12():
    lignes = [x[2] for x in twm.construire(twm.lire_etat(), paris("2026-12-31", "11:30"))["lignes"]]
    textes = " | ".join(lignes)
    assert "Rami : place le point" not in textes, textes                                   # Indoor déjà choisi dans le jeu
    assert "Ragnheiður : place le point" not in textes, textes                          # posé le 31/12 à 11:38 (export joint)
    sans = twm.lire_etat() | {"poses": {}}
    assert "Premiers tours (4 → 5)" in " | ".join(x[2] for x in twm.construire(sans, paris("2026-12-31", "11:30"))["lignes"])
    assert "Exporte" not in textes and "Rami : Coaching mental, +1 Indoor (2 → 3)" in textes, textes


def _page(perte="0,10", forme=80.0):
    noms = {k: k for k in twm.veille.EN_JEU}
    donnees = {f: [[s, "aucun", forme, 1, 0.5] for s in twm.veille.EN_JEU] for f, _ in twm.veille.FORMATS}
    return (f"baisse de {perte} par jeu joué (Prudence 0,08, En avant 0,12)\nconst NOMS = {json.dumps(noms)}\n"
            f"const DONNEES = {json.dumps(donnees)}\n")


def test_veille_page_des_styles_signale_un_changement():
    with tempfile.TemporaryDirectory() as tmp:
        base = Path(tmp)
        assert twm.veille.verifier(base, lambda: _page()) == (None, None)                 # sans relevé : aucune lecture
        (base / "veille").mkdir()
        (base / twm.veille.RELEVE).write_text(json.dumps(twm.veille.extraire(_page()) | {"lu": "31/12"}), encoding="utf-8")
        assert twm.veille.verifier(base, lambda: _page())[1] is None
        releve, message = twm.veille.verifier(base, lambda: _page(forme=75.0))
        assert "a changé" in message and releve["tableaux"]["gc"]["prudence"][0] == 75.0
        assert "illisible" in twm.veille.verifier(base, lambda: "autre page")[1]
        assert "| prudence |" in twm.veille.section(releve)


def test_simulateur_perd_la_forme_comme_la_page():
    releve = json.loads((twm.BASE / twm.veille.RELEVE).read_text(encoding="utf-8"))
    styles = twm.saison2.STYLES
    assert styles["sprinter"][1] == styles["acier"][1] == releve["perte"]["standard"]
    assert styles["prudence"][1] == releve["perte"]["Prudence"] and styles["avant"][1] == releve["perte"]["En avant"]


def test_etat_du_depot_lisible():
    e = twm.lire_etat()
    assert e["moulinette"] in (None, "A", "B", "C")
    for r in e["releves"]:
        assert set(r["joueurs"]) == set(twm.JOUEURS) and all(set(j["competences"]) == set(twm.NOMS) for j in r["joueurs"].values())


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    ko = 0
    for nom, f in list(globals().items()):
        if nom.startswith("test_"):
            try:
                f()
                print("OK   ", nom)
            except Exception as x:  # noqa: BLE001
                ko += 1
                print("ECHEC", nom, ":", type(x).__name__, str(x)[:500])
    sys.exit(1 if ko else 0)

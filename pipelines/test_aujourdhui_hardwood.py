"""Que faire Hardwood : un cas par règle, sans base (données de jeu_essai/hardwood.py).

  python -I pipelines/test_aujourdhui_hardwood.py   (code 1 si un cas se trompe)

Chaque fonction cite la règle qu'elle garde (R-, A- = docs/attentes/attentes.md ; « u JJ/MM » = docs/regles-utilisateur.md,
docs/fiches/hardwood/resume.md ou consigne Hardwood). Une remarque de l'utilisateur sur Hardwood = un cas ajouté ici.
"""
import contextlib
import copy
import datetime as dt
import io
import re
import sys
import tempfile
from pathlib import Path
from zoneinfo import ZoneInfo

ICI = Path(__file__).resolve().parent
RACINE = ICI.parent
sys.path.insert(0, str(ICI))
sys.path.insert(0, str(ICI / "jeu_essai"))
import aujourdhui_hardwood as hw  # noqa: E402
import forme  # noqa: E402
import hardwood as essai  # noqa: E402

PARIS = ZoneInfo("Europe/Paris")
MAINTENANT = dt.datetime(2026, 12, 28, 12, 0, tzinfo=PARIS)  # lundi : match ce soir 18:00, le précédent hier


def donnees(maintenant=MAINTENANT):
    return essai.vues(maintenant)


def plan(d=None, maintenant=MAINTENANT, fait="", erreurs=None):
    p = hw.construire(d if d is not None else donnees(), maintenant, fait, erreurs)
    p["rendu"] = hw.rendre(p, maintenant, "lien" if p["fiche"] else None)
    return p


def actions(p, categorie=None):
    return [a for _, c, a in p["lignes"] if categorie is None or c == categorie]


def texte(p, categorie=None):
    return " | ".join(actions(p, categorie))


def tout(p):
    return p["rendu"] + (p["fiche"] or "")


def debut(p, prefixe):
    return [(prio, a) for prio, _, a in p["lignes"] if a.startswith(prefixe)]


def notes(p):
    return " ".join(p["notes"])


def vieillir(d, page_type, jours=0, heures=0):
    for page in d["pages"]:
        if page["page_type"] == page_type:
            page["captured_at"] = essai.utc(MAINTENANT - dt.timedelta(days=jours, hours=heures))


def section(p, titre):
    return next((b for b in re.split(r"(?m)^## ", p["fiche"] or "")[1:] if b.startswith(titre)), "")


def rangees(p, titre):
    return [[c.strip() for c in l.strip("|").split("|")] for l in section(p, titre).splitlines() if l.startswith("| ")][1:]


def recrue(d, nom):
    return next(r for r in d["board"] if r["prospect"] == nom)


# ---- Exports ----------------------------------------------------------------------------------------------------------------

def test_tout_est_frais_aucun_export():
    """u : ne jamais demander un export sans besoin."""
    assert hw.exports(donnees(), MAINTENANT) == [], hw.exports(donnees(), MAINTENANT)
    assert not actions(plan(), "Export")


def test_base_vide_demande_le_minimum_et_ne_decide_rien():
    """R-9 : sans club, effectif ni calendrier, aucune décision."""
    p = plan({})
    for page in ("Team", "Schedule", "Roster", "Recruiting", "Depth Chart", "Game Tactics"):
        assert f"Exporte {page}" in texte(p, "Export"), (page, texte(p))
    assert "J'attends les exports" in texte(p, "Question")
    assert not actions(p, "Composition") and not actions(p, "Tactique") and p["fiche"] is None


def test_match_joue_alerts_et_page_du_match_jamais_schedule():
    """u 30/12 : « schedule […] apres plus besoin » ; « il faut que tu me demandes les alerts » ; Roster inutile avec Alerts."""
    soir = MAINTENANT.replace(hour=19)  # le match de 18:00 est passé
    p = plan(maintenant=soir)
    for page in ("Alerts : les blessés du dernier match", "la page du match contre Wartburg, le 28/12", "Recruiting"):
        assert f"Exporte {page}" in texte(p, "Export"), (page, texte(p, "Export"))
    assert not debut(p, "Exporte Schedule") and not debut(p, "Exporte Roster"), texte(p, "Export")
    assert not debut(p, "Depth Chart") and "j'attends Alerts d'après le dernier match" in texte(p, "Question")
    assert not debut(p, "Recruiting : dépense") and "attendent l'export Recruiting" in notes(p)
    assert all(prio == hw.URGENT for prio, a in debut(p, "Exporte Alerts"))
    # sans Schedule frais, le reste suit l'heure : le match suivant est Coe, la défaite d'hier reste lue
    assert "Prochain match : chez Coe" in notes(p) and debut(p, "Défaite chez Western")


def test_score_lu_sur_la_page_du_match():
    """u 30/12 : sans Schedule, le résultat vient de la page du match (dernier match, analyse, bilan du réglage)."""
    soir, d = MAINTENANT.replace(hour=20), donnees()
    d["saison"].append(dict(d["saison"][-1], game_id=7006, game_day="2054-12-28", opponent="Wartburg", my_result="L", my_margin=-9))
    assert "page du match" not in texte(plan(d, soir), "Export"), texte(plan(d, soir), "Export")
    assert debut(plan(d, soir), "Défaite contre Wartburg de 9 points")
    g = hw.a_l_heure(d, soir)["calendrier"][6]
    assert g["my_result"] == "L" and hw.joue(g) and d["calendrier"][6]["my_result"] is None  # les données lues ne sont pas touchées
    # un match joué sans page compte dans les matchs attendus : trois feuilles sur cinq ne suffisent pas à juger le plan
    sans = hw.a_l_heure(dict(donnees(), saison=[]), soir)
    assert sum(hw.joue(g) for g in sans["calendrier"]) == 7


def test_chaque_match_recent_sans_page_est_nomme():
    """u 30/12 : « un match tu devrais savoir l'equipe »."""
    apres = MAINTENANT + dt.timedelta(days=4)
    seuls = [x[2] for x in hw.exports(donnees(), apres) if "match" in x[2]]
    assert seuls == ["la page du match chez Coe, le 29/12", "la page du match contre Wartburg, le 28/12"], seuls
    d = dict(donnees(), pannes=["saison"])
    assert not [x for x in hw.exports(d, apres) if "match" in x[2]]          # pages illisibles : on ne redemande pas ce qu'on a
    # registre : « page du match » vaut pour un match d'avant aujourd'hui ; le nom de l'équipe vaut toujours
    fait = "- [00:30] exports : alerts, page du match\n"
    assert [x for x in hw.exports(donnees(), MAINTENANT.replace(hour=19), fait) if "Wartburg" in x[2]]
    assert not [x for x in hw.exports(donnees(), MAINTENANT + dt.timedelta(hours=22), fait) if "Wartburg" in x[2]]
    assert not [x for x in hw.exports(donnees(), apres, "- exports : page wartburg\n") if "Wartburg" in x[2]]


def test_exports_courts_et_sans_jargon():
    """u 30/12 : un pourquoi se lit d'un coup d'œil, huit mots au plus."""
    for d, quand in ((donnees(), MAINTENANT.replace(hour=19)), (donnees(), MAINTENANT + dt.timedelta(days=30)), ({k: [] for k in hw.REQUETES}, MAINTENANT)):
        for _, _, page, pourquoi, _ in hw.exports(d, quand):
            assert len(pourquoi.split()) <= 8, (page, pourquoi)


def test_avant_le_coup_d_envoi_rien_n_est_perime():
    """Le match est simulé à 9 h Pacifique (18 h à Paris l'hiver) : à 17 h 59 les pages valent encore."""
    assert not [x for x in hw.exports(donnees(), MAINTENANT.replace(hour=17, minute=59)) if x[2] in ("Schedule", "Roster", "Alerts")]
    assert hw.dernier_sim(MAINTENANT).astimezone(PARIS) == dt.datetime(2026, 12, 27, 18, 0, tzinfo=PARIS)


def test_recrutement_d_avant_la_mise_a_jour_du_jour_redemande():
    """Le recrutement bouge après chaque journée."""
    d = donnees()
    vieillir(d, "recruiting_id", heures=20)  # avant le 9 h Pacifique d'hier
    p = plan(d)
    assert "Exporte Recruiting" in texte(p, "Export") and not debut(p, "Recruiting : dépense")


def test_reglages_demandes_seulement_quand_ils_sont_vieux():
    """u : Depth Chart après 7 jours, Game Tactics et Game Management après 14 ; les autres après leur délai."""
    for page_type, jours, nom in (("depth_chart_id", 7, "Depth Chart"), ("game_tactics_id", 14, "Game Tactics"),
                                  ("management", 14, "Game Management"), ("statistics_id", 7, "Statistics"),
                                  ("conference_id", 3, "Conference"), ("prospect_results", 7, "Prospect Search")):
        d = donnees()
        vieillir(d, page_type, jours=jours - 1)
        assert nom not in texte(plan(d), "Export"), (nom, "trop tôt")
        vieillir(d, page_type, jours=jours + 1)
        assert f"Exporte {nom}" in texte(plan(d), "Export"), (nom, "pas demandé")


def test_coachs_demandes_seulement_quand_on_peut_les_changer():
    """Assistants remplaçables avant la conférence ou après la saison seulement."""
    d = donnees()
    vieillir(d, "coaches_id", jours=30)
    assert "Coaches" not in texte(plan(d), "Export")
    for g in d["calendrier"]:
        g["game_type"] = "Non-Conference"
    assert "Exporte Coaches puis Coach Search" in texte(plan(d), "Export")


def test_page_du_dernier_match_demandee_si_recente_et_absente():
    d = donnees()
    d["saison"] = [s for s in d["saison"] if s["game_id"] != 7005]
    assert "Exporte la page du match chez Western, le 27/12 : pour l'analyser" in texte(plan(d), "Export"), texte(plan(d), "Export")
    plus_tard = MAINTENANT + dt.timedelta(days=10)
    assert not [x for x in hw.exports(d, plus_tard) if "Western" in x[2]]    # score connu, plus de trois jours : inutile


def test_export_declare_au_registre_pas_redemande():
    """R-7."""
    d = donnees()
    vieillir(d, "depth_chart_id", jours=10)
    assert "Depth Chart" not in texte(plan(d, fait="- [09:00] exports depth chart, roster — vérifié en base\n"), "Export")


def test_calendrier_demande_en_debut_de_saison_seulement():
    """u 30/12 : « schedule oki pour cette fois mais apres plus besoin, redemander au debut de saison »."""
    schedule = lambda d, quand: [x for x in hw.exports(d, quand) if x[2] == "Schedule"]  # noqa: E731
    d = donnees()
    vieillir(d, "schedule_id", jours=40)
    assert not schedule(d, MAINTENANT) and not schedule(d, MAINTENANT + dt.timedelta(days=1))
    assert schedule(d, MAINTENANT + dt.timedelta(days=2))              # dernier match connu joué : tournoi ou nouvelle saison ?
    d["calendrier"] = [g for g in d["calendrier"] if not g["not_played"]]
    vieillir(d, "schedule_id", jours=1)
    assert not schedule(d, MAINTENANT)                                 # vu fini : une fois par semaine, pas chaque jour
    vieillir(d, "schedule_id", jours=8)
    assert schedule(d, MAINTENANT)
    assert schedule(dict(d, calendrier=[]), MAINTENANT)


# ---- Blessés : Alerts --------------------------------------------------------------------------------------------------------

SOIR = MAINTENANT.replace(hour=20)
JOUR = "December 28th, 2054"


def le_soir(*phrases, page=None, **autres):
    """Données de 20 h : match de 18 h joué, Alerts pris à 19 h."""
    d = donnees()
    d["alertes"] = [page or essai.alerte(SOIR, *phrases, **autres)]
    return d


def test_blesse_d_alerts_sort_du_depth_chart_sans_roster():
    """u 30/12 : « les alerts, c'est la qu'il y a les joueurs blessés » ; le depth chart et la fiche en tiennent compte."""
    p = plan(le_soir(f"{JOUR} Gus Howell was injured during the game (9 days)"), SOIR)
    a = debut(p, "Depth Chart :")[0][1]
    assert "C titulaire : Ian McCleary (au lieu de G. Howell (blessé)) ; C 2e : Ned Chance" in a, a
    assert "Gus Howell" not in section(p, "Depth Chart") and "Max McDowell" in section(p, "Depth Chart")
    assert "Blessés, d'après Alerts du 28/12 19:00 : Jay Adkins (7 jours), Gus Howell (9 jours)." in notes(p), notes(p)
    assert not debut(p, "Exporte Roster") and not debut(p, "Exporte Alerts"), texte(p, "Export")


def test_remplacant_d_un_poste_vide_pris_ailleurs():
    """Un poste sans joueur prend un remplaçant d'un autre poste s'il le maîtrise, jamais un walk-on."""
    p = plan(le_soir("Max McDowell is out for 2 weeks"), SOIR)
    assert [l[1] for l in rangees(p, "Depth Chart")][1] == "**Kit Wilkerson**", section(p, "Depth Chart")
    p = plan(le_soir("Max McDowell is out for 2 weeks", "Kit Wilkerson is out for 1 week"), SOIR)
    assert "aucun boursier disponible qui maîtrise SG" in texte(p, "Composition") and "Joe Doe" not in tout(p)


def test_alerts_lu_sous_plusieurs_formes():
    """La vraie page n'a jamais été vue : tableau, phrase, nom abrégé, lien du joueur, « +7 »."""
    lu = lambda **k: hw.alertes.lire([essai.alerte(SOIR, **k)], donnees()["roster"], dt.date(2054, 12, 30))  # noqa: E731
    formes = [dict(rangs=[("Dec 28", "Gus Howell", "Injured: sprained ankle, 9 days")]), dict(rangs=[("Gus Howell +9", "C", "ok")]),
              dict(code='<ul><li><a href="/player/111">Howell</a> is <b>injured</b> (9 days)</li></ul>'),
              dict(code='<p><a href="/player/111" title="Injured: 9 days">G. Howell</a></p>')]
    for f in formes:
        res = lu(**f)
        assert res["comprise"] and res["blesses"] == {"Gus Howell": "9 jours", "Jay Adkins": "7 jours"}, (f, res)
    for phrase, attendu in (("G. Howell suffered a hamstring injury and will miss 2 weeks", "2 semaines"),
                            ("Howell, Gus: day-to-day", ""), ("Gus Howell is out for 3 games", "3 matchs")):
        res = hw.alertes.lire([essai.alerte(SOIR, phrase)], donnees()["roster"])
        assert res["comprise"] and res["blesses"] == {"Gus Howell": attendu}, (phrase, res)
    # deux joueurs sur une ligne : chacun avec ce qui suit son nom ; sinon la page est incomprise
    for phrase, attendu in (("Gus Howell replaced Jay Adkins (injured, 7 days)", {"Jay Adkins": "7 jours"}),
                            ("Injuries: Jay Adkins (7 days), Gus Howell (2 days)", {"Jay Adkins": "7 jours", "Gus Howell": "2 jours"}),
                            ("Injured players: Jay Adkins, Gus Howell", None)):
        res = hw.alertes.lire([essai.alerte(SOIR, phrase)], donnees()["roster"])
        assert (res["blesses"] if res["comprise"] else None) == attendu, (phrase, res)


def test_alerts_vieille_ligne_ou_joueur_remis():
    lu = lambda *l: hw.alertes.lire([essai.alerte(SOIR, *l)], donnees()["roster"], dt.date(2054, 12, 30))  # noqa: E731
    assert lu("December 10th, 2054 Gus Howell was injured (9 days)")["blesses"] == {}
    assert lu("December 10th, 2054 Gus Howell was injured (9 days)", "December 28th, 2054 Gus Howell was injured (4 days)")["blesses"] \
        == {"Gus Howell": "4 jours"}
    assert lu("December 28th, 2054 Gus Howell was injured (2 days)")["blesses"] == {}       # revenu avant le prochain match, le 30
    res = lu("December 27th, 2054 Gus Howell has recovered from his injury", "December 20th, 2054 Gus Howell was injured (9 days)")
    assert res["blesses"] == {} and res["remis"] == {"Gus Howell"} and res["comprise"], res
    assert lu("Al Corey fouled out in 12 minutes", "Al Corey scored 30 points")["blesses"] == {}


def test_alerts_incomprise_jamais_aucun_blesse():
    """Au moindre doute : une phrase le dit et Roster est redemandé ; la composition attend."""
    for phrase in ("An injury was reported: starter out for 9 days", "Gus Howell was injured\nGus Howell has recovered", ""):
        p = plan(le_soir(page=dict(essai.alerte(SOIR), texte="Alerts\n" + phrase)), SOIR)
        assert "Exporte Roster : Alerts pas comprise" in texte(p, "Export"), (phrase, texte(p, "Export"), notes(p))
        assert "je n'ai pas compris Alerts" in notes(p) and not debut(p, "Depth Chart :"), notes(p)
        assert "aucun" not in notes(p).split("Blessés")[1].split(".")[0]


def test_alerts_sans_blessure_ne_dit_que_ce_qu_elle_montre():
    d = le_soir("Al Corey was named player of the game")
    for r in d["roster"]:
        r.update(injured=False, injury_days=0)
    p = plan(d, SOIR)
    assert "Alerts du 28/12 19:00 n'en cite aucun parmi tes boursiers" in notes(p) and not debut(p, "Exporte Roster"), notes(p)
    # la page du match nomme un blessé qu'Alerts ne montre pas : notre lecture d'Alerts est fausse, Roster tranche
    d["saison"].append(dict(d["saison"][-1], game_id=7006, game_day="2054-12-28", opponent="Wartburg"))
    d["fatigue"].append({"game_id": 7006, "noms": "none", "blesses": "Gus Howell (9 days)"})
    p = plan(d, SOIR)
    assert "Exporte Roster : Alerts pas comprise" in texte(p, "Export") and "Gus Howell, blessé au dernier match" in notes(p), notes(p)


def test_roster_seulement_quand_il_sert():
    """u 30/12 : « roster je pense pas interessant s'il y a news » : changement d'effectif, joueur remis, ou une fois par semaine."""
    roster = lambda d, quand=SOIR: [x[3] for x in hw.exports(d, quand) if x[2] == "Roster"]  # noqa: E731
    calme = f"{JOUR} Jay Adkins was injured (7 days)"
    assert roster(le_soir(calme)) == []
    assert roster(le_soir(calme, "Abe Rush has left the team")) == ["Alerts annonce un changement d'effectif"]
    assert roster(le_soir(calme, "Jo Junior has joined the team")) == ["Alerts annonce un changement d'effectif"]
    assert roster(le_soir(calme, "Coach Bob Schmidt has joined your staff")) == []
    assert roster(le_soir("Jay Adkins has recovered from his injury")) == ["Jay Adkins n'est plus blessé"]
    d = le_soir(calme)
    vieillir(d, "roster_id", jours=8)
    assert roster(d) == ["une fois par semaine"]
    assert roster(dict(donnees(), pannes=["alertes"])) == ["les blessés du dernier match"]


# ---- Player Development ------------------------------------------------------------------------------------------------------

def test_development_apres_chaque_mise_a_jour_du_coaching():
    """Règles du jeu : jeudi et dimanche matin, heure du Pacifique (sûr à midi, 21 h à Paris l'hiver)."""
    demande = lambda quand: any(x[2] == "Player Development" for x in hw.exports(donnees(), quand))  # noqa: E731
    jeudi = dt.datetime(2026, 12, 31, 20, 59, tzinfo=PARIS)
    assert not demande(MAINTENANT) and not demande(jeudi) and demande(jeudi + dt.timedelta(minutes=2))
    e = hw.entrainement
    assert e.dernier_coaching(MAINTENANT).astimezone(PARIS) == dt.datetime(2026, 12, 27, 21, 0, tzinfo=PARIS)
    assert e.prochain_coaching(MAINTENANT).astimezone(PARIS) == dt.datetime(2026, 12, 31, 9, 0, tzinfo=PARIS)


def test_reglages_d_entrainement_seulement_ceux_qui_changent():
    """u 30/12 : « player development nouvelle chose a faire ». Une compétence clé du poste sous 13, sinon la suivante."""
    p = plan()
    (prio, a), = debut(p, "Player Development")
    assert prio == hw.IMPORTANT and "6 joueurs avant jeudi 31/12 09:00" in a, a
    rangs = {l[0]: l[1:] for l in rangees(p, "Player Development")}
    assert rangs["Cal Young"] == ["Fitness", "Ball Handling & Passing", "PG : passe/dribble à 9"], rangs
    assert rangs["Ben McCormick"][0] == "aucun" and rangs["Kit Wilkerson"][1] == "Shooting"
    assert rangs["Jay Adkins"][1:] == ["Defense", "SG : défense extérieure à 8"]             # tir extérieur à 15 : compétence suivante
    assert not {"Al Corey", "Max McDowell", "Abe Rush", "Sam Wallace", "Joe Doe"} & set(rangs)  # déjà bons, et walk-ons
    assert p["details"]["faire"][0] == "| Joueur | Réglage actuel | À mettre | Pourquoi |" and len(p["details"]["faire"]) == 8
    assert all(len(l[2].replace(" :", "").split()) <= 5 for l in rangs.values()), rangs
    assert not forme.fautes_tableaux(p["fiche"], "hardwood")


def test_reglage_actuel_illisible_dit_et_cible_donnee():
    d = donnees()
    d["reglages"] = [{"captured_at": d["pages"][0]["captured_at"], "champs": [], "code": "<table></table>"}]
    p = plan(d)
    a = debut(p, "Player Development")[0][1]
    assert "la page ne montre pas ton réglage actuel" in a and "13 joueurs" in a, a
    assert {l[1] for l in rangees(p, "Player Development")} == {"?"}
    d["developpement"] = []
    p = plan(d)
    assert not debut(p, "Player Development") and "il me manque Player Development" in notes(p)


def test_reglage_actuel_lu_dans_le_html_ou_sans_numero():
    """Les menus de Hardwood n'ont pas toujours de nom : le HTML, puis l'ordre des lignes ; un second menu ne trompe pas."""
    e, equipe = hw.entrainement, hw.entrainement.joueurs(essai.rangs_developpement(0))
    ids = {str(p): n for p, n in essai.NOMS.items()}
    attendu = {essai.NOMS[p]: "" if t == "None" else t for p, t in essai.REGLE.items()}
    lu = lambda page: {n: o for n, (o, _) in e.reglages(page, equipe, ids)[0].items()}  # noqa: E731
    assert lu({"champs": essai.champs_entrainement()}) == attendu
    assert lu({"champs": [], "code": essai.html_entrainement()}) == attendu
    assert lu({"champs": [{"name": "training", "text": t} for t in essai.REGLE.values()]}) == attendu
    focus = [{"key": f"primary_focus_{p}", "text": "Defense"} for p in essai.REGLE]
    page = {"champs": focus + essai.champs_entrainement()}
    assert lu(page) == attendu and e.reglages(page, equipe, ids)[1] == ["primary focus"]
    assert e.reglages({"champs": focus[:4]}, equipe, {})[0] == {}                        # moins de menus que de joueurs : on n'invente pas


def test_entrainement_declare_saisi_pas_redit():
    for fait in ("- entraînement saisi\n", "- player development : réglé\n"):
        p = plan(fait=fait)
        assert not debut(p, "Player Development") and "déjà saisi (registre), vérifié au prochain export" in notes(p), notes(p)
    vu = hw.instant(donnees()["developpement"][0]["captured_at"])
    p = hw.construire(donnees(), MAINTENANT, "", entraine=vu + dt.timedelta(hours=1))      # saisi un jour d'avant, après l'export
    assert not [a for _, c, a in p["lignes"] if c == "Entraînement"]
    p = hw.construire(donnees(), MAINTENANT, "", entraine=vu - dt.timedelta(hours=1))      # export plus récent : on relit la page
    assert [a for _, c, a in p["lignes"] if c == "Entraînement"]


def test_evolution_des_joueurs():
    """u 30/12 : « voir l'evolution des joueurs aussi » ; une baisse affichée n'est pas forcément réelle (±20 %)."""
    p = plan()
    assert p["etude"][0] == "Progression depuis le 24/12 : 3 en hausse, 9 sans changement, 1 en baisse affichée.", p["etude"]
    assert "| Cal Young | 90 | +2 | +5 | IQ +2 |" in p["details"]["etude"], p["details"]["etude"]
    assert p["details"]["etude"][0] == "| Joueur | SI | Depuis le 24/12 | Depuis le 10/12 | Sur quoi |"
    assert any("Tom Harkins (-1) ; pas forcément réelle" in x for x in p["etude"]) and "Doe" not in " ".join(p["etude"])
    d = donnees()
    d["developpement"] = d["developpement"][:1]
    p = plan(d)
    assert p["etude"][0].startswith("Player Development : première mesure, l'évolution au prochain export.") and not p["details"]["etude"]
    # deux exports entre deux mises à jour du coaching sont la même mesure ; une autre saison (classes changées) ne se compare pas
    d["developpement"] = [d["developpement"][0], dict(donnees()["developpement"][1], captured_at=essai.utc(MAINTENANT - dt.timedelta(hours=5)))]
    assert "première mesure" in plan(d)["etude"][0]
    ancien = donnees()["developpement"][2]
    d["developpement"] = [d["developpement"][0], dict(ancien, rangs=[["HS SR", *l[1:]] for l in ancien["rangs"]])]
    assert "première mesure" in plan(d)["etude"][0]


# ---- Depth chart ------------------------------------------------------------------------------------------------------------

def test_seulement_les_changements():
    """u 28/12 : garder la composition enregistrée, ne donner que les changements."""
    (prio, a), = debut(plan(), "Depth Chart :")
    assert prio == hw.URGENT
    assert "SG titulaire : Max McDowell (au lieu de J. Adkins (blessé))" in a and "SG 2e : Kit Wilkerson" in a
    assert not any(f"{p} titulaire" in a for p in ("PG", "SF", "PF", "C"))


def test_depth_chart_identique_rien_a_saisir():
    d = donnees()
    for r in d["depth"]:
        if r["controle"].startswith("🟧"):
            r["controle"] = "✔"
    p = plan(d)
    assert not debut(p, "Depth Chart") and "Depth chart : rien (le proposé est déjà enregistré)" in notes(p)


def test_changement_de_remplacant_seul_important():
    d = donnees()
    for r in d["depth"]:
        r["controle"] = "🟧 à changer" if (r["pos"], r["depth"]) == ("C", 2) else "✔"
    (prio, _), = debut(plan(d), "Depth Chart :")
    assert prio == hw.IMPORTANT


def test_rien_d_enregistre_on_renvoie_a_la_fiche():
    d = donnees()
    for r in d["depth"]:
        r["actuel"] = None
        r["controle"] = "🟧 à saisir" if r["propose"] else r["controle"]
    assert "saisis celui de la fiche" in texte(plan(d), "Composition")


def test_saisi_au_registre_mais_pas_un_simple_export():
    """R-7 ; « export Depth Chart » dit que la page est arrivée, pas que le changement est fait."""
    assert not debut(plan(fait="- depth chart saisi\n"), "Depth Chart :")
    assert not debut(plan(fait="- composition : fait\n"), "Depth Chart :")
    assert debut(plan(fait="- [21:00] exports depth chart — vérifié en base\n"), "Depth Chart :")


def test_poste_sans_boursier_disponible_dit():
    d = donnees()
    next(r for r in d["depth"] if (r["pos"], r["depth"]) == ("PF", 1))["propose"] = None
    assert "aucun boursier disponible qui maîtrise PF" in texte(plan(d), "Composition")


def test_fiche_cinq_postes_trois_rangs():
    lignes = rangees(plan(), "Depth Chart")
    assert [l[0] for l in lignes] == ["PG", "SG", "SF", "PF", "C"] and all(len(l) == 4 for l in lignes)
    assert lignes[1][1] == "**Max McDowell**" and lignes[0][1] == "Al Corey"


def test_walk_ons_jamais_alignes():
    """u 30/10 : ni export ni depth chart pour les walk-ons."""
    p = plan()
    for nom in ("Wallace", "Doe"):
        assert nom not in tout(p), nom


def test_exhibition_les_jeunes_et_pas_de_changement_de_ligue():
    """u : exhibition = compo de test."""
    d = donnees()
    next(g for g in d["calendrier"] if g["not_played"])["game_type"] = "Exhibition"
    p = plan(d)
    (prio, a), = debut(p, "Exhibition contre Wartburg")
    assert prio == hw.IMPORTANT and "Kit Wilkerson" in a and "Ben McCormick" in a
    assert not any(n in a for n in ("Al Corey", "Jay Adkins", "Sam Wallace", "Joe Doe"))
    assert not debut(p, "Depth Chart :")


# ---- Game Management -------------------------------------------------------------------------------------------------------

def test_titulaire_sous_15_minutes_et_redshirt_avec_minutes():
    d = donnees()
    next(g for g in d["gestion"] if g["name"] == "Gus Howell")["max_minutes"] = 10
    next(g for g in d["gestion"] if g["name"] == "Sam Wallace")["max_minutes"] = 12
    a = texte(plan(d), "Composition")
    assert "Gus Howell (titulaire) : Playing Time 32 (actuel 10)" in a
    assert "Sam Wallace (redshirt) : Playing Time 0 (actuel 12)" in a
    assert "Game Management" not in texte(plan(d, fait="- game management réglé\n"), "Composition")


def test_game_management_conforme_se_dit():
    assert "Game Management : rien" in notes(plan())


# ---- Tactique ---------------------------------------------------------------------------------------------------------------

def test_tactique_seulement_ce_qui_differe_du_plan_valide():
    """L-004, L-005 : on ne change pas un réglage qui gagne."""
    (prio, a), = debut(plan(), "Game Tactics")
    assert prio == hw.URGENT and "Extend 0 (actuel -2)" in a and "Zone" not in a.split("—")[0]
    d = donnees()
    d["tactique"][0]["extend"] = "0"
    p = plan(d)
    assert not debut(p, "Game Tactics") and "Tactique : rien" in notes(p)


def test_emphasis_majuscule_differente_et_mode_court_accepte():
    """« O » (très extérieur) n'est pas « o » ; « C » vaut « Staggered C »."""
    d = donnees()
    d["tactique"][0].update({"extend": "0", "emphasis": "O", "sub_mode": "C"})
    a = texte(plan(d), "Tactique")
    assert "Inside/Outside Emphasis o (actuel O)" in a and "Substitution" not in a


def test_fiche_tactique_dans_l_ordre_de_l_ecran():
    """u : Réglage | Actuel | À mettre, ordre Pace, Inside/Outside, Zone, Pressure, Extend."""
    lignes = rangees(plan(), "Game Tactics")
    assert [l[0] for l in lignes][:5] == ["Pace", "Inside/Outside Emphasis", "Zone %", "Pressure %", "Extend"]
    assert not forme.fautes_tableaux(plan()["fiche"], "hardwood")


def test_une_defaite_ne_change_pas_le_plan():
    assert hw.plan_reference(donnees())[0] == hw.REFERENCE


def autres_matchs(d, reglage, resultats, zone=65):
    jour = dt.date(2054, 11, 1)
    for i, r in enumerate(resultats):
        d["saison"].append({"game_id": 8000 + len(d["saison"]), "game_day": str(jour + dt.timedelta(days=i)),
                            "game_type": "Conference", "opponent": "X", "my_result": r, "my_pace": reglage,
                            "my_emphasis": "o", "my_zone_pct": zone, "my_pressure_pct": 15, "my_extend": 0})


def test_plan_change_seulement_si_les_matchs_le_condamnent():
    d = donnees()
    d["saison"] = []
    autres_matchs(d, 0, "WLLL")          # le plan validé : 1 V, 3 D
    autres_matchs(d, 2, "WWW")           # Pace +2 : 3 V
    d["calendrier"] = []
    ref, motif = hw.plan_reference(d)
    assert ref == (2, "o", 65, 15, 0) and "3 V, 0 D" in motif
    d["saison"] = []
    autres_matchs(d, 0, "WLLL")
    autres_matchs(d, 2, "WW")            # deux matchs ne suffisent pas
    assert hw.plan_reference(d)[0] == hw.REFERENCE


def test_feuilles_incompletes_on_garde_le_plan():
    """Exporter surtout les défaites ne doit pas faire changer de plan."""
    d = donnees()
    d["saison"] = []
    autres_matchs(d, 0, "LLL")
    autres_matchs(d, 2, "WWW")
    d["calendrier"] = d["calendrier"] * 3   # bien plus de matchs joués que de feuilles en base
    assert hw.plan_reference(d)[0] == hw.REFERENCE


def test_tactique_saisie_au_registre():
    p = plan(fait="- tactique saisie\n")
    assert not debut(p, "Game Tactics") and "registre" in notes(p)


# ---- Recrutement ------------------------------------------------------------------------------------------------------------

def test_quatre_lignes_departs_d_abord():
    """u : toujours 4 lignes Priorité | Poste (qui part) | Cible | Remplaçant 1 | Remplaçant 2."""
    lignes = rangees(plan(), "Recrues")
    assert [l[1] for l in lignes] == ["PG (Al Corey part)", "SF (Tom Harkins part)", "Grand (Ugo Barbieri part)", "SG (renfort)"]
    assert lignes[0][0] == hw.URGENT and lignes[3][0] == hw.SUIVI
    assert not forme.fautes_tableaux(plan()["fiche"], "hardwood")


def test_au_moins_un_grand_meme_sans_depart():
    d = donnees()
    for n in d["notes"]:
        n["part_fin_saison"] = False
    for n in d["notes"]:
        if n["groupe"] == "Grand":
            n["note"] = 5.0
    assert "Grand" in [g for g, _ in hw.emplacements(d)] and len(hw.emplacements(d)) == 4


def test_jamais_high():
    """u : jamais de niveau High, ni colonne ni mention."""
    d = donnees()
    for r in d["board"]:
        r["our_interest"] = "High"
    assert "high" not in tout(plan(d)).lower()


def test_grand_de_2m02_au_moins():
    """u : un grand mesure au moins 2,02 m."""
    d = donnees()
    assert "Lee Little" not in tout(plan(d))
    recrue(d, "Lee Little")["height_m"] = 2.02
    assert "Lee Little" in tout(plan(d))


def test_recrue_prise_ailleurs_ou_non_engageable_retiree():
    """u 30/10 : recrues déjà prises retirées ; HS JR pas engageable."""
    d = donnees()
    assert not any(n in tout(plan(d)) for n in ("Gone Guy", "Fil Future", "Pat Junk"))
    d["board"] = [r for r in d["board"] if r["prospect"] != "Lyle Tolliver"]
    assert "Tolliver" not in tout(plan(d))


def test_chaque_recrue_une_seule_fois():
    noms = [c.split(" (")[0] for l in rangees(plan(), "Recrues") for c in l[2:] if c != "aucune en base"]
    assert len(noms) == len(set(noms)), noms


def test_note_de_la_page_joueur_ou_page_a_ouvrir():
    d = donnees()
    p = plan(d)
    assert "Lyle Tolliver (HS SR, Ohio, 1,9 m, note 2,5 → 4,5, 2 éq., offerte)" in section(p, "Recrues")
    ouvrir = debut(p, "Recruiting : ouvre la page joueur")[0][1]
    assert "Vic Norris" in ouvrir and "Lyle Tolliver" not in ouvrir and "Don Woodling" not in ouvrir


def test_points_repartis_sur_les_cibles():
    """Plafond 45 : urgent à 40, sans rien sous 10."""
    (prio, a), = debut(plan(), "Recruiting : dépense tes 42 points")
    assert prio == hw.URGENT and sum(int(x) for x in re.findall(r" (\d+)(?: ·|$)", a)) == 42, a
    d = donnees()
    d["recrutement"][0]["points"] = 20
    assert debut(plan(d), "Recruiting : dépense tes 20 points")[0][0] == hw.IMPORTANT
    d["recrutement"][0]["points"] = 9
    p = plan(d)
    assert not debut(p, "Recruiting : dépense") and "points gardés (9" in notes(p)


def test_points_pas_redonnes_sur_une_capture_perimee():
    """u 29/12 « corrige les points » : export Recruiting dit fait (ou refusé) mais aucune capture depuis la mise à jour."""
    d = donnees()
    vieillir(d, "recruiting_id", heures=20)  # avant le 9 h Pacifique d'hier
    p = plan(d, fait="- export recruiting\n")
    assert not debut(p, "Recruiting : dépense") and "attendent l'export Recruiting" in notes(p), texte(p)


def test_points_places_un_jour_d_avant_pas_redonnes_avant_nouvelle_capture():
    """u 29/12 : points placés après la capture = le solde en base est faux, même le lendemain."""
    capture = hw.instant(next(x["captured_at"] for x in donnees()["pages"] if x["page_type"] == "recruiting_id"))
    with tempfile.TemporaryDirectory() as tmp:
        apres = (capture + dt.timedelta(hours=1)).astimezone(dt.timezone.utc)
        jour = apres.astimezone(PARIS).date()
        (Path(tmp) / f"fait-{jour}.md").write_text(
            f"- [{apres:%H:%M} UTC] [clé=Recruiting] Points de recrutement placés — source : déclaré\n", encoding="utf-8")
        place = hw.dernier_placement(Path(tmp), MAINTENANT)
        assert place == apres.replace(second=0, microsecond=0), (place, apres)
        p = hw.construire(donnees(), MAINTENANT, "", placement=place)
        assert not [a for _, _, a in p["lignes"] if a.startswith("Recruiting : dépense")], p["lignes"]
        assert any("après le dernier export Recruiting" in n for n in p["notes"]), p["notes"]
    # une capture plus récente que le placement redonne les points
    p = hw.construire(donnees(), MAINTENANT, "", placement=capture - dt.timedelta(hours=1))
    assert [a for _, _, a in p["lignes"] if a.startswith("Recruiting : dépense")], p["lignes"]


AJUSTEMENTS = [  # écran réel du 28/12
    {"block": 1, "trigger": "Point differential", "lower_threshold": ">=  -10", "upper_threshold": "none"},
    {"block": 2, "trigger": "Point differential", "lower_threshold": ">=  20", "upper_threshold": "none"},
    {"block": 3, "trigger": "Inactive", "lower_threshold": ">=  0", "upper_threshold": "<=  0"},
]


def test_ajustement_de_mi_temps_qui_ne_peut_jamais_partir():
    """u 29/12, étude ME : seul le premier ajustement rempli s'applique, donc « ≥ 20 » après « ≥ -10 » ne part jamais."""
    assert hw.ajustements_morts(AJUSTEMENTS) == [(AJUSTEMENTS[1], AJUSTEMENTS[0])]
    assert hw.ajustements_morts([dict(AJUSTEMENTS[1], block=1), dict(AJUSTEMENTS[0], block=2)]) == []  # bon ordre
    d = donnees()
    d["ajustements"] = AJUSTEMENTS
    (prio, a), = debut(plan(d), "Game Tactics, ajustements")
    assert prio == hw.URGENT and "≥ 20" in a and "≥ -10" in a, a
    assert not debut(plan(d, fait="- ajustements de mi-temps inversés\n"), "Game Tactics, ajustements")
    vu = hw.instant(next(x["captured_at"] for x in d["pages"] if x["page_type"] == "game_tactics_id"))
    p = hw.construire(d, MAINTENANT, "", ajustes=vu + dt.timedelta(hours=1))  # saisi un jour d'avant, pas réexporté
    assert not [x for _, _, x in p["lignes"] if x.startswith("Game Tactics, ajustements")]
    assert any("exporte Game Tactics" in n for n in p["notes"]), p["notes"]


def test_offres_seulement_aux_cibles_non_offertes():
    (_, a), = debut(plan(), "Recruiting : offre de bourse")
    assert "Vic Norris" in a and "Lyle Tolliver" not in a and "Kay Simon" not in a


def test_aucune_bourse_prochaine_les_points_vont_aux_juniors():
    d = donnees()
    d["recrutement"][0].update(bourses=0, suivante="1 - 10")
    d["board"] = [b for b in d["board"] if b["class"] not in ("HS JR", "JC FR")]
    p = plan(d)
    (a,) = actions(p, "Académie/Draft")
    assert "42 points" in a and "next year only" in a and "Class Jr puis JC Fr" in a and "1 - 10" in a, a
    assert "offre de bourse" not in a and rangees(p, "Recrues")

    def junior(nom, etat="Ohio", pot=12, si=100, classe="HS JR", **autres):
        return dict(d["board"][0], prospect=nom, **{"class": classe}, pot=pot, si=si, state=etat,
                    **{"stars": 2, "teams_interested": 1, "pos": "SG", "height_m": 1.9, **autres})

    d["board"] += [junior("Jo Junior", si=103), junior("Al Juco", classe="JC FR", si=102)]
    (a,) = actions(plan(d), "Académie/Draft")
    assert "Jo Junior 16" in a and "Al Juco 16" in a and "garde 10" in a, a
    # 28/12 : USA Central d'abord ; 4-5 étoiles hors de portée ; plus de 2 équipes dessus = pas jouable ; un PF/C de moins
    # de 2,02 m jamais ; « le nombre de recrutement est lié au nombre de joueurs qui part » : autant de cibles que de places,
    # à 7 contacts chacune (32 points dépensables = 4 cibles), grands d'abord
    d["board"] += [junior("Tex Loin", etat="Texas", pot=16), junior("Sam Star", pot=16, stars=5),
                   junior("Dick Couru", pot=14, si=120, teams_interested=9), junior("Kit Bas", pot=13, si=81),
                   junior("Petit Pivot", pot=14, si=130, pos="C", height_m=1.98),
                   junior("Big Indiana", etat="Indiana", pot=11, si=109, pos="C", height_m=2.04)]
    (a,) = actions(plan(d), "Académie/Draft")
    assert all(n not in a for n in ("Tex Loin", "Sam Star", "Dick Couru", "Petit Pivot")), a
    assert all(f"{n} 8" in a for n in ("Big Indiana", "Jo Junior", "Al Juco", "Kit Bas")), a
    assert a.count(" · ") == 3, a
    # un boursier JR redshirté reste : une place de moins
    avant = t_places(d)
    jr = next(r for r in d["roster"] if r["scholarship"] and str(r["class"]).endswith("JR"))
    d["gestion"] = [g for g in d["gestion"] if g["name"] != jr["name"]] + [{"name": jr["name"], "red_shirt": "oui",
                                                                           "max_minutes": 0}]
    assert t_places(d) == avant - 1, (avant, t_places(d))


def t_places(d):
    import aujourdhui_hardwood as hw
    return hw.places_saison_suivante(d)


def test_points_et_offres_faits_au_registre():
    p = plan(fait="- points de recrutement dépensés\n- offre de bourse faite à norris\n")
    assert not debut(p, "Recruiting : dépense") and not debut(p, "Recruiting : offre")


# ---- Coachs -----------------------------------------------------------------------------------------------------------------

def test_coachs_figes_pendant_la_conference():
    p = plan()
    assert not actions(p, "Finances") and "figés pendant la conférence" in notes(p)


def test_assistant_nomme_contre_un_meilleur_libre():
    """A-4 : un coach nommé ou la raison chiffrée de ne rien faire ; jamais le head coach."""
    d = donnees()
    for g in d["calendrier"]:
        g["game_type"] = "Non-Conference"
    (_, a), = [(p, a) for p, c, a in plan(d)["lignes"] if c == "Finances"]
    assert "remplace Brady (total 25) par Schmidt (total 44" in a and "McNair" not in a
    next(c for c in d["coachs"] if c["coach"] == "Schmidt")["total"] = 30
    p = plan(d)
    assert not actions(p, "Finances") and "meilleur libre à +5" in notes(p)


# ---- Analyse ----------------------------------------------------------------------------------------------------------------

def test_defaite_chiffree_contre_nos_victoires():
    """u : défaite = analyse chiffrée contre toute la saison."""
    (_, a), = debut(plan(), "Défaite chez Western de 12 points")
    assert "eux à 3 points 45 % (dans nos victoires 31 %)" in a and "près du cercle 84 % (66 %)" in a


def test_victoire_ou_vieux_match_pas_d_analyse():
    d = donnees()
    d["calendrier"][5].update({"my_result": "W", "visitor_pts": 90, "home_pts": 80})
    assert not debut(plan(d), "Défaite")
    assert not debut(plan(maintenant=MAINTENANT + dt.timedelta(days=5)), "Défaite")


def test_fatigue_excessive_dite_avec_les_noms():
    d = donnees()
    next(x for x in d["fatigue"] if x["game_id"] == 7005)["noms"] = "Abe Rush, Gus Howell"
    assert "Fatigue excessive au dernier match : Abe Rush, Gus Howell" in texte(plan(d), "Analyse")
    assert "Fatigue" not in texte(plan(), "Analyse")


# ---- Calendrier -------------------------------------------------------------------------------------------------------------

def test_match_de_janvier_capture_en_decembre():
    g = {"sim_time": "Sat Jan 2nd @ 9:00 am PST", "captured_at": "2026-12-30T10:00:00+00:00"}
    assert hw.simulation(g).year == 2027
    assert hw.simulation({"sim_time": "", "captured_at": None}) is None


def test_prochain_match_avec_heure_de_paris():
    n = notes(plan())
    assert "Prochain match : contre Wartburg (Conference), lundi 28/12 18:00 ; eux : 2e, 4-1 en conférence, +8,5" in n, n


def test_derniere_capture_dite():
    assert "Dernière capture il y a 1 h." in notes(plan())
    assert "Dernière capture il y a 5 h." in notes(plan(maintenant=MAINTENANT + dt.timedelta(hours=4)))


# ---- Format et robustesse ---------------------------------------------------------------------------------------------------

def test_forme_commune_et_le_lien():
    """u 29/12 : la même forme que les autres jeux, avec le lien de la fiche, jamais les compositions."""
    import forme_commune
    r = plan()["rendu"]
    assert forme_commune.fautes(r) == [] and "| Sujet | Action |" in r and "lien" in r, forme_commune.fautes(r)
    suite = r.split(f"### {forme_commune.DEMAIN}")[1].split("### ")[0]
    assert suite.count("- **") >= 1 and "18:00" in suite, suite
    assert "Depth Chart (boursiers" not in r


def test_controle_de_forme_sur_tous_les_scenarios():
    scenarios = [donnees(), {}]
    exhibition = donnees()
    next(g for g in exhibition["calendrier"] if g["not_played"])["game_type"] = "Exhibition"
    scenarios.append(exhibition)
    for d in scenarios:
        for maintenant in (MAINTENANT, MAINTENANT.replace(hour=19)):
            p = plan(copy.deepcopy(d), maintenant)
            fautes = forme.fautes_tableaux(p["rendu"], "hardwood") + forme.fautes_tableaux(p["fiche"] or "", "hardwood")
            assert not fautes, fautes
            assert "rien à faire" not in p["rendu"].lower()


def test_lecture_en_echec_rien_n_est_decide():
    p = plan(erreurs={"roster": "panne"})
    assert len(p["lignes"]) == 1 and "relance « que faire hardwood »" in texte(p) and p["fiche"] is None


def test_lecture_facultative_en_echec_le_plan_sort():
    d = donnees()
    d["fiches"], d["saison"] = None, None
    p = plan(d, erreurs={"fiches": "trop long", "saison": "trop long"})
    assert debut(p, "Depth Chart :") and debut(p, "Game Tactics")
    assert "Fiches recrues illisibles" in notes(p) and "Feuilles de match illisibles" in notes(p)


def test_la_commande_ecrit_le_plan_et_la_fiche():
    d = donnees()

    def executer(sql):
        nom = next(n for n, q in hw.REQUETES.items() if q == sql)
        return ["v"], [(v,) for v in d[nom]]

    with tempfile.TemporaryDirectory() as tmp:
        sortie = io.StringIO()
        sortie.reconfigure = lambda **_: None
        with contextlib.redirect_stdout(sortie):
            code = hw.main(["--jour", "2026-12-28", "--heure", "12:00"], executer=executer, base=Path(tmp))
        r = sortie.getvalue()
        assert code == 0 and r.startswith("## 🎓 Hardwood · lundi 28 décembre\n"), r[:200]
        assert (Path(tmp) / "que-faire-2026-12-28.md").read_text(encoding="utf-8").startswith(r.rstrip())
        assert "## Recrues" in (Path(tmp) / "fiche-2026-12-28.md").read_text(encoding="utf-8")
        assert "outputs/hardwood/fiche-2026-12-28.md" in r
        sortie.seek(0), sortie.truncate()
        with contextlib.redirect_stdout(sortie):
            hw.main(["--exports", "--jour", "2026-12-28", "--heure", "12:00"], executer=executer, base=Path(tmp))
        assert "« fait »" in sortie.getvalue() and "Composition" not in sortie.getvalue()


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    tests = [(n, f) for n, f in list(globals().items()) if n.startswith("test_") and callable(f)]
    ko = 0
    for nom, f in tests:
        try:
            f()
            print("OK   ", nom)
        except Exception as e:  # noqa: BLE001
            ko += 1
            print("ECHEC", nom, ":", type(e).__name__, str(e)[:700])
    print(f"{len(tests) - ko}/{len(tests)}")
    sys.exit(1 if ko else 0)

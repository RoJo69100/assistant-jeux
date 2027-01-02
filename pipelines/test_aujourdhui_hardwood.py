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
import hardwood_30_decembre as j30  # noqa: E402

PARIS = ZoneInfo("Europe/Paris")
MAINTENANT = dt.datetime(2026, 12, 28, 12, 0, tzinfo=PARIS)  # lundi : match ce soir 18:00, le précédent hier


def donnees(maintenant=MAINTENANT):
    return essai.vues(maintenant)


def plan(d=None, maintenant=MAINTENANT, fait="", erreurs=None, **registres):
    p = hw.construire(d if d is not None else donnees(), maintenant, fait, erreurs, **registres)
    p["rendu"] = hw.rendre(p, maintenant, "lien" if p["fiche"] else None)
    return p


def le_30(d=None, fait="", **registres):
    """Le plan du 30/12 à 10:46, la journée commentée par l'utilisateur (jeu_essai/hardwood_30_decembre.py)."""
    return plan(d if d is not None else j30.vues(), j30.MAINTENANT, fait, **{"declare": j30.DECLARE, **registres})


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


def test_news_demandee_une_fois_par_semaine():
    """u 01/01 : « tu dois demander news aussi » ; u 02/01 : pas la même chose qu'Alerts, mais pas tous les jours."""
    d = donnees()
    d["pages"] = [p for p in d["pages"] if p["page_type"] != "news_id"]
    assert any(x[2] == "News" for x in hw.exports(d, MAINTENANT))
    d["pages"].append({"page_type": "news_id", "captured_at": (MAINTENANT - dt.timedelta(days=2)).isoformat()})
    assert not any(x[2] == "News" for x in hw.exports(d, MAINTENANT))


def test_game_tactics_pas_redemande_chaque_jour():
    """u 02/01 : « encore une fois game tactics ? tu vas me demander tous les jours »."""
    d = donnees()
    d["tactique"][0]["pace"] = "Slow"
    vieillir(d, "game_tactics_id", jours=1)
    assert not [x for x in hw.exports(d, MAINTENANT) if x[2] == "Game Tactics"]


def test_match_joue_demande_meme_si_les_feuilles_ne_se_lisent_pas():
    """u 02/01 : « tu m'as pas demandé le match joué ? »."""
    d = dict(donnees(), pannes=["saison"])
    assert [x for x in hw.exports(d, MAINTENANT.replace(hour=19)) if "Wartburg" in x[2]]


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
    assert not debut(p, "Recruiting : place") and "attendent l'export Recruiting" in notes(p)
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
    assert "Exporte Recruiting" in texte(p, "Export") and not debut(p, "Recruiting : place")


def test_reglages_demandes_seulement_quand_ils_sont_vieux():
    """u : Depth Chart après 7 jours, Game Tactics et Game Management après 14 ; les autres après leur délai."""
    for page_type, jours, nom in (("depth_chart_id", 7, "Depth Chart"), ("game_tactics_id", 14, "Game Tactics"),
                                  ("management", 14, "Game Management"), ("statistics_id", 7, "Statistics"),
                                  ("conference_id", 3, "Conference"), ("prospect_results", 7, "Prospect Search")):
        d = donnees()
        vieillir(d, page_type, jours=jours - 1)
        assert nom not in texte(plan(d, fait="- depth chart saisi\n- game tactics saisie\n- game management saisi\n"), "Export"), (nom, "trop tôt")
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
    assert [l[1] for l in rangees(p, "Depth Chart")][1] == "Kit Wilkerson (2) 🔁", section(p, "Depth Chart")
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


def test_un_seul_entrainement_pour_l_equipe():
    """u 30/12 : « malheuresement il n'y a qu'un additional training qu'on peut faire, la actuelelment shooting » : un réglage pour toute
    l'équipe, jamais un par joueur ; case rouge seulement s'il change."""
    p = plan()
    (prio, a), = debut(p, "Player Development")
    assert prio == hw.IMPORTANT and "passe Additional Training de Shooting (tir extérieur) à Post Moves (jeu sous le panier : tir intérieur) avant jeudi 31/12 09:00" in a, a
    assert "Ned Chance (tir intérieur 9)" in a, a
    s = section(p, "Entraînement supplémentaire")
    assert s.count("🔁") == 1 and "| Additional Training | Post Moves 🔁 | C'est ce qui manque" in s, s
    assert "Un seul réglage pour toute l'équipe. En ce moment : Shooting, lu sur la page du 28/12." in s, s
    assert "| Joueur |" not in p["rendu"] and "Wallace" not in s and "Doe" not in s                  # ni tableau par joueur, ni walk-on
    d = donnees()                                                                                    # déjà le bon : rien à faire, rien en rouge
    d["reglages"][0]["champs"] = essai.champs_entrainement("Post Moves")
    p = plan(d)
    assert not debut(p, "Player Development") and "garde Post Moves" in notes(p) and "🔁" not in section(p, "Entraînement"), notes(p)


def test_entrainement_choisi_pour_ceux_qui_jouent():
    """Le besoin est pesé par les minutes ; à moins d'une fois et demie de mieux, on garde ; un joueur à son plafond ne compte plus."""
    e = hw.entrainement
    j = lambda nom, pos, si=100, **notes: {"name": nom, "pos": pos, "si": si, "pot": 11, "scholarship": True, **{c: 13 for c in e.COLONNES}, **notes}  # noqa: E731
    equipe = [j("Al Tir", "SG", os=9), j("Bo Pivot", "C", ins=5), j("Cy Plafond", "C", si=154, ins=1)]
    liste = e.besoins(equipe, {"Al Tir": 300, "Bo Pivot": 20, "Cy Plafond": 300})
    assert liste[0][:2] == ("Shooting", 1200) and dict((o, u) for o, u, _ in liste)["Post Moves"] == 160, liste
    assert e.choisir("Shooting", liste)[0] == "Shooting" and e.choisir("Post Moves", liste)[0] == "Shooting"
    presque = [("Post Moves", 140.0, [("Bo Pivot", "tir intérieur", 5)]), ("Shooting", 100.0, [("Al Tir", "tir extérieur", 9)])]
    opt, raison = e.choisir("Shooting", presque)
    assert opt == "Shooting" and "à peine mieux" in raison, raison
    assert e.choisir("Fitness", presque) == ("Post Moves", "c'est ce qui manque le plus à ceux qui jouent : Bo Pivot (tir intérieur 5) ; Fitness n'aide aucun d'eux")
    # sans la page Statistics, les minutes viennent du depth chart
    assert e.minutes(equipe, [], [{"propose": "Al Tir", "depth": 1}]) == {"Al Tir": 32.0, "Bo Pivot": 0.0, "Cy Plafond": 0.0}
    assert e.minutes(equipe, [{"name": "A. Tir", "g": 10, "min": 30}], [])["Al Tir"] == 300


def test_reglage_actuel_lu_puis_declare():
    """« actuellement shooting, tu as du le voir dans l'export » : la page si elle le montre, sinon ce que l'utilisateur a dit."""
    e = hw.entrainement
    vu = essai.utc(MAINTENANT)
    for page in ({"champs": essai.champs_entrainement("Defense")}, {"code": essai.html_entrainement("Defense")},
                 {"champs": [{"name": "x", "key": "x", "text": "Defense"}, {"name": "sort", "text": "Name"}]},
                 {"texte": "Player Development\nAdditional Training: Defense\nSave"}):
        assert e.reglage_lu(page) == "Defense", page
        assert e.actuel(dict(page, captured_at=vu), ("Shooting", dt.date(2026, 12, 27), "déclaré par toi"), lambda q: "28/12") == ("Defense", "lu sur la page du 28/12")
    assert e.reglage_lu({"champs": essai.champs_entrainement("None")}) == ""
    assert e.actuel({"champs": [], "texte": "Post Moves Shooting Defense", "captured_at": vu}, j30.DECLARE, str) == ("Shooting", "déclaré par toi le 30/12")
    assert e.actuel(None, None, str)[0] is None
    # le fichier du dépôt porte la déclaration du 30/12, un registre plus récent la remplace
    assert e.reglage_declare(hw.BASE)[0] in e.OPTIONS
    with tempfile.TemporaryDirectory() as tmp:
        (Path(tmp) / "entrainement.json").write_text('{"reglage": "Shooting", "le": "2026-12-30"}', encoding="utf-8")
        assert e.reglage_declare(tmp) == ("Shooting", dt.date(2026, 12, 30), "déclaré par toi")
        (Path(tmp) / "fait-2026-12-31.md").write_text("- [08:00 UTC] Entraînement : de Shooting à Post Moves — source : déclaré\n", encoding="utf-8")
        assert e.reglage_declare(tmp)[:2] == ("Post Moves", dt.date(2026, 12, 31))
        (Path(tmp) / "fait-2027-01-02.md").write_text("- export Player Development fait, Defense à voir\n", encoding="utf-8")
        assert e.reglage_declare(tmp)[0] == "Post Moves"


def test_reglage_inconnu_dit_et_cible_donnee():
    d = donnees()
    d["reglages"] = []
    p = plan(d)
    assert "règle Additional Training sur Post Moves" in debut(p, "Player Development")[0][1]
    assert "En ce moment : pas connu, la page exportée ne le montre pas." in section(p, "Entraînement")
    d["developpement"] = []                               # le choix vient de l'effectif et des minutes : il ne dépend pas de cette page
    assert debut(plan(d), "Player Development") and not section(plan(d), "Progression")


def test_entrainement_declare_saisi_pas_redit():
    for fait in ("- entraînement saisi\n", "- player development : réglé\n"):
        p = plan(fait=fait)
        assert not debut(p, "Player Development") and "saisi aujourd’hui (registre)" in notes(p), notes(p)
        assert "Post Moves |" in section(p, "Entraînement") and "🔁" not in section(p, "Entraînement")


def test_boursier_mal_lu_sur_la_page_reste_lu():
    """30/12 : six boursiers sur treize seulement étaient lus ; une case comme « 13 ↑ » ne fait plus disparaître le joueur."""
    e = hw.entrainement
    rangs = essai.rangs_developpement(0)
    rangs[0][e.COLONNES["os"]], rangs[1][e.SI], rangs[2][e.COLONNES["iq"]] = "13 ↑", "100 (+2)", "-"
    lus = e.joueurs([[str(c) for c in r] for r in rangs])
    assert len(lus) == 15 and lus["Al Corey"]["notes"]["os"] == 13 and lus["Ben McCormick"]["si"] == 100 and lus["Cal Young"]["notes"]["iq"] is None
    assert e.non_lus([["", "", "Al Corey", "x"]], ["Al Corey", "Bo Absent"]) == ["Al Corey (ligne de 4 cases)", "Bo Absent (pas dans le tableau)"]


def test_progression_dit_a_quoi_elle_sert():
    """u 30/12 : « pas compris ton joueur a quoi ca sert cette section » : plus dans la réponse ; dans la fiche, elle le dit d'abord."""
    p = plan()
    s = section(p, "Progression des joueurs")
    assert "À quoi ça sert : voir si l'entraînement choisi fait monter la bonne compétence. Avec Shooting, on regarde : tir extérieur." in s, s
    assert "| Cal Young | 90 | +2 | +5 | IQ +2 |" in s and "Depuis le 10/12" in s, s
    assert "Tom Harkins (-1) ; pas forcément réelle" in s and "Doe" not in s
    assert "| SI" not in p["rendu"] and "Cal Young" not in p["rendu"] and not p.get("details")
    d = donnees()
    d["developpement"] = d["developpement"][:1]
    assert not section(plan(d), "Progression")                          # une seule mesure : pas de section vide
    # deux exports entre deux mises à jour du coaching sont la même mesure ; une autre saison (classes changées) ne se compare pas
    d["developpement"] = [d["developpement"][0], dict(donnees()["developpement"][1], captured_at=essai.utc(MAINTENANT - dt.timedelta(hours=5)))]
    assert not section(plan(d), "Progression")
    ancien = donnees()["developpement"][2]
    d["developpement"] = [d["developpement"][0], dict(ancien, rangs=[["HS SR", *l[1:]] for l in ancien["rangs"]])]
    assert not section(plan(d), "Progression")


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
    assert lignes[1][1:] == ["Max McDowell (3) 🔁", "Kit Wilkerson (2) 🔁", "—"] and lignes[0][1] == "Al Corey (4,5)", lignes
    assert "🔁" not in section(plan(fait="- depth chart saisi\n"), "Depth Chart")        # déjà saisi : plus rien en rouge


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


def test_game_management_joueur_par_joueur():
    d = donnees()
    next(g for g in d["gestion"] if g["name"] == "Gus Howell").update(max_minutes=10, green_light=5, off_positioning=1)
    lignes = {l[0]: l[1:] for l in rangees(plan(d), "Game Management")}
    assert lignes["Gus Howell"] == ["++", "I", "32 au lieu de 10 🔁", "average", "non cochée"] and len(lignes) == 13, lignes
    assert lignes["Al Corey"] == ["neutre", "neutre", "32", "average", "non cochée"]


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
    """u : ordre Pace, Inside/Outside, Zone, Pressure, Extend ; u 30/12 « tout est colle, dur a lire » : un réglage par ligne, « o » expliqué."""
    lignes = rangees(plan(), "Game Tactics : Game Start")
    assert [l[0] for l in lignes][:5] == ["Pace", "Inside/Outside Emphasis", "Zone %", "Pressure %", "Extend"]
    assert [l[1] for l in lignes][:5] == ["0", "o (extérieur)", "65 %", "15 %", "0 au lieu de -2 🔁"], lignes
    assert all(l[2] for l in lignes) and "🔁" not in section(plan(fait="- tactique saisie\n"), "Game Tactics : Game Start")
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
    lignes = rangees(plan(), "Recrutement : les recrues")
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
    """u : jamais de niveau High dans les tableaux de recrues ; seul le tableau « combien de High par saison » du 30/12 en parle."""
    d = donnees()
    for r in d["board"]:
        r["our_interest"] = "High"
    assert "high" not in re.sub(r"(?ms)^## Recrutement : combien de High.*?(?=^## |\Z)", "", tout(plan(d))).lower()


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
    noms = [c.split(" (")[0] for l in rangees(plan(), "Recrutement : les recrues") for c in l[2:] if c != "aucune en base"]
    assert len(noms) == len(set(noms)), noms


def test_note_de_la_page_joueur_ou_page_a_ouvrir():
    d = donnees()
    p = plan(d)
    assert "Lyle Tolliver (HS SR, Ohio, 1,9 m, note 2,5 → 4,5, 2 éq., offerte)" in section(p, "Recrutement : les recrues")
    ouvrir = debut(p, "Recruiting : ouvre la page joueur")[0][1]
    assert "Vic Norris" in ouvrir and "Lyle Tolliver" not in ouvrir and "Don Woodling" not in ouvrir


def test_le_meilleur_joueur_a_chaque_poste():
    """u 30/12 : « s'il y a meilleur, prends le meilleur joueur » ; un poste sans autre joueur est doublé, et c'est dit."""
    joueur = lambda nom, pos, note, pm=0: {"name": nom, "pos": pos, "note": note, "pm": pm}  # noqa: E731
    d = {"roster": [], "depth": [{"pos": "PG", "depth": 1, "actuel": "A. Vieux"}],
         "vivier": [joueur("Al Vieux", "PG", 3.0, 5), joueur("Bo Neuf", "PG", 3.5), joueur("Cy Ailier", "SG", 4.0), joueur("Cy Ailier", "SF", 4.0),
                    joueur("Di Trois", "SF", 2.0), joueur("Ed Grand", "PF", 3.0), joueur("Fu Centre", "C", 3.0)]}
    depth = {(r["pos"], r["depth"]): r for r in hw.meilleur_depth(d)["depth"]}
    assert [depth[p, 1]["propose"] for p in hw.POSTES] == ["Bo Neuf", "Cy Ailier", "Di Trois", "Ed Grand", "Fu Centre"]
    assert depth["PG", 1]["controle"] == "🟧 à changer" and depth["PG", 2]["propose"] == "Al Vieux"
    assert (depth["SF", 2]["propose"], depth["SF", 2]["double"]) == ("Cy Ailier", "SG") and depth["SF", 3]["propose"] is None
    assert depth["SG", 1]["note"] == 4.0 and "Cy Ailier (4)" in hw.fiche_md.depth_chart(list(depth.values()), {"Cy Ailier": 1.0})
    assert hw.meilleur_depth({"depth": d["depth"]})["depth"] == d["depth"]  # sans vivier lu : l'ordre de la vue


def test_pronostic_victoire_ou_defaite_et_bilan():
    """u 30/12 : « tu peux faire expected défaite ou win et on voit » : un pronostic par match, comparé au résultat."""
    g = {"game_no": 3, "sim_time": "x", "game_type": "Conference", "home": "Nous", "visitor": "Eux", "is_home": True, "not_played": True}
    d = {"classement": [{"team": "Nous", "pf": 70, "pa": 60}, {"team": "Eux", "pf": 60, "pa": 66}], "calendrier": [g]}
    assert hw.pronostic(d, g) == ("V", False) and hw.dit_pronostic(hw.pronostic(d, g)) == "victoire attendue"
    assert hw.pronostic(dict(d, classement=[]), g) is None
    loin = dict(g, is_home=False, home="Eux", visitor="Nous")
    assert hw.dit_pronostic(hw.pronostic(dict(d, classement=[{"team": "Nous", "pf": 60, "pa": 60}, {"team": "Eux", "pf": 60, "pa": 60}]), loin)) == "défaite attendue, serré"
    gardes, bilan = hw.suivi_pronostics(dict(d, calendrier=[dict(g, my_result="W")]), MAINTENANT, {hw.cle_match(g): "V"})
    assert gardes == {hw.cle_match(g): "V"} and bilan == "Mes pronostics jusqu'ici : 1 juste sur 1.", bilan


def test_recrue_hors_region_avec_un_high_ecartee():
    """u 30/12 : « s'il y a déjà quelqu'un en High et qu'il n'est pas de notre région, quasi impossible » ; combien de High ici et ailleurs."""
    dehors = {"state": "New Jersey", "teams_high": 1, "class": "HS JR", "pot": 13, "prospect": "Cal Loin", "contacts": 2}
    assert hw.recrues.hors_portee(dehors) and not hw.recrues.hors_portee(dict(dehors, state="Illinois"))
    assert not hw.recrues.hors_portee(dict(dehors, teams_high=0))
    assert hw.recrues.repartir(10, [dehors]) == {}
    tableau = "\n".join(hw.recrues.simulation_high({"board": [dehors, dict(dehors, state="Ohio", teams_high=0)]}))
    assert "| Notre région | 14 à 49 | 2 à 9 | 1 |" in tableau and "| Ailleurs | 70 à 105 | 1 | 0 |" in tableau, tableau


def test_entrainement_dit_en_francais():
    """u 30/12 : « tu me parles de post moves ? problème de traduction » : le nom du jeu est toujours suivi de sa traduction."""
    assert set(hw.entrainement.EN_FRANCAIS) == set(hw.entrainement.OPTIONS)
    (a,) = actions(plan(), "Entraînement")
    assert "de Shooting (tir extérieur) à Post Moves (jeu sous le panier : tir intérieur)" in a, a


def test_points_repartis_sur_les_cibles():
    """Plafond 45 : urgent à 40, sans rien sous 10."""
    (prio, a), = debut(plan(), "Recruiting : place 42 points sur 4 recrues pour 2055")
    assert prio == hw.URGENT and sum(int(x) for x in re.findall(r" \+(\d+)(?: ·|$)", a)) == 42, a
    d = donnees()
    d["recrutement"][0]["points"] = 20
    assert debut(plan(d), "Recruiting : place 20 points")[0][0] == hw.IMPORTANT
    d["recrutement"][0]["points"] = 9
    p = plan(d)
    assert not debut(p, "Recruiting : place") and "On attend d'en avoir 10" in section(p, "Recrutement : les points")


def test_points_pas_redonnes_sur_une_capture_perimee():
    """u 29/12 « corrige les points » : export Recruiting dit fait (ou refusé) mais aucune capture depuis la mise à jour."""
    d = donnees()
    vieillir(d, "recruiting_id", heures=20)  # avant le 9 h Pacifique d'hier
    p = plan(d, fait="- export recruiting\n")
    assert not debut(p, "Recruiting : place") and "attendent l'export Recruiting" in notes(p), texte(p)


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
        assert not [a for _, _, a in p["lignes"] if a.startswith("Recruiting : place")], p["lignes"]
        assert any("après le dernier export Recruiting" in n for n in p["notes"]), p["notes"]
    # une capture plus récente que le placement redonne les points
    p = hw.construire(donnees(), MAINTENANT, "", placement=capture - dt.timedelta(hours=1))
    assert [a for _, _, a in p["lignes"] if a.startswith("Recruiting : place")], p["lignes"]


AJUSTEMENTS = j30.AJUSTEMENTS       # n° 1 et condition du n° 2 : écran réel du 28/12 ; réglages du n° 2 inventés


def test_ajustement_de_mi_temps_qui_ne_peut_jamais_partir():
    """u 29/12, étude ME : seul le premier ajustement rempli s'applique, donc « ≥ 20 » après « ≥ -10 » ne part jamais."""
    morts, voulu = hw.jeu.ajustements_morts, hw.jeu.ordre_voulu
    assert morts(AJUSTEMENTS) == [(AJUSTEMENTS[1], AJUSTEMENTS[0])] and voulu(AJUSTEMENTS) == [AJUSTEMENTS[1], AJUSTEMENTS[0]]
    assert morts([dict(AJUSTEMENTS[1], block=1), dict(AJUSTEMENTS[0], block=2)]) == []                       # bon ordre
    pareils = [AJUSTEMENTS[0], dict(AJUSTEMENTS[0], block=2)]
    assert voulu(pareils) == pareils                                                                         # rien ne les sépare : on n'échange pas
    d = donnees()
    d["ajustements"] = AJUSTEMENTS
    (prio, a), = debut(plan(d), "Game Tactics, Half Time")
    assert prio == hw.URGENT and "mets « ≥ 20 » en n° 1 et « ≥ -10 » en n° 2" in a, a
    vu = hw.instant(next(x["captured_at"] for x in d["pages"] if x["page_type"] == "game_tactics_id"))
    # saisi aujourd'hui, ou un jour d'avant sans nouvel export : plus d'action, plus de rouge, et la fiche montre le bon ordre
    for p in (plan(d, fait="- ajustements de mi-temps inversés\n"), plan(d, ajustes=vu + dt.timedelta(hours=1))):
        s = section(p, "Game Tactics : Half Time")
        assert not debut(p, "Game Tactics, Half Time") and "🔁" not in s and "| Lower Threshold | ≥ 20 | ≥ -10 |" in s, s
    assert any("exporte Game Tactics" in n for n in p["notes"]), p["notes"]
    # 30/12 : la déclaration « Game Tactics saisies » était ignorée et la mi-temps redemandée
    ligne = "- [13:00 UTC] Game Tactics saisies — source : déclaré par l'utilisateur\n"
    assert not debut(plan(d, fait=ligne), "Game Tactics, Half Time")
    with tempfile.TemporaryDirectory() as dossier:
        Path(dossier, "fait-2026-12-30.md").write_text(ligne, encoding="utf-8")
        assert hw.dernier_placement(dossier, dt.datetime(2026, 12, 31, 10, tzinfo=dt.timezone.utc), hw.MOTS_MI_TEMPS)


def test_points_declares_places_reportes_dans_la_fiche():
    """u 30/12 : « j'ai mis le recrutement aussi, change dans la fiche » : la fiche montrait encore 26 points et 0 mis."""
    import inspect
    d = j30.vues()
    vu = hw.instant(next(x["captured_at"] for x in d["pages"] if x["page_type"] == "recruiting_id"))
    points = d["recrutement"][0]["points"]
    deux = [b["prospect"] for b in d["board"] if b["class"] in hw.recrues.JUNIORS and not b.get("contacts")][:2]
    t = vu + dt.timedelta(hours=1)
    ligne = (f"- [{t:%H:%M} UTC] [clé=Recruiting] Points de recrutement placés : {deux[0].split()[-1]} 7, {deux[1].split()[-1]} 7 "
             "— source : déclaré par l'utilisateur\n")
    with tempfile.TemporaryDirectory() as dossier:
        Path(dossier, f"fait-{t.astimezone(ZoneInfo('Europe/Paris')):%Y-%m-%d}.md").write_text(ligne, encoding="utf-8")
        mis = hw.points_declares(dossier, t + dt.timedelta(hours=1), vu)
        assert mis == {n.split()[-1]: 7 for n in deux}, mis
        assert hw.points_declares(dossier, t + dt.timedelta(hours=1), t + dt.timedelta(hours=1)) == {}      # capture d'après : elle fait foi
    e = hw.avec_points(d, mis)
    assert e["recrutement"][0]["points"] == points - 14 and d["recrutement"][0]["points"] == points
    s = section(hw.construire(e, j30.MAINTENANT, declare=j30.DECLARE, placement=t), "Recrutement : les recrues")
    assert all(re.search(rf"\| {n} \|[^|]+\|[^|]+\| 7 \| 0 \|", s) for n in deux), s
    assert "avec_points" in inspect.getsource(hw.main)
    assert "Solde calculé" in section(hw.construire(e, j30.MAINTENANT, declare=j30.DECLARE, placement=t), "Recrutement : les points")
    # deux recrues du même nom : rien n'est ajouté au hasard, et c'est dit
    homonymes = hw.avec_points({**d, "board": d["board"] + [dict(d["board"][0], prospect="Zed " + deux[0].split()[-1])]}, {deux[0].split()[-1]: 7})
    assert homonymes["a_preciser"] == [deux[0].split()[-1]] and homonymes["recrutement"][0]["points"] == points


def test_mi_temps_recopiee_dans_la_fiche():
    """u 30/12 : « tu devrais reproduire les games start half time adjustement avec les parametres et si tu veux les changer tu les changes dans
    la fiche » ; « j'ai rien compris au changement » : cases rouges, et une seule phrase qui dit pourquoi."""
    s = section(le_30(), "Game Tactics : Half Time Adjustments")
    lignes = {l[0].strip("*"): l[1:] for l in rangees(le_30(), "Game Tactics : Half Time")}
    assert list(lignes) == ["Il s'applique si", "Threshold Type", "Lower Threshold", "Upper Threshold", "Pace", "Inside/Outside Emphasis", "Zone %", "Pressure %",
                            "Extend", "Man % (reste, calculé par le jeu)", "Substitution Mode"], lignes
    assert lignes["Il s'applique si"] == ["on mène de 20 points ou plus", "sinon, si on mène, ou on perd de 10 points au plus"]
    assert lignes["Lower Threshold"] == ["≥ 20 au lieu de ≥ -10 🔁", "≥ -10 au lieu de ≥ 20 🔁"] and lignes["Upper Threshold"] == ["none", "none"]
    assert lignes["Zone %"][1] == "55 % au lieu de 65 % 🔁" and lignes["Inside/Outside Emphasis"] == ["o (extérieur)"] * 2
    assert s.count("Pourquoi") == 1 and "« ≥ 20 » ne sert jamais." in s and "n° 3, 4, 5 : Inactive." in s, s
    d = j30.vues()                                        # un réglage que la base n'a pas : case blanche, jamais inventé
    d["ajustements"] = [dict(a, zone_pct=None) if a["block"] == 1 else a for a in d["ajustements"]]
    assert "| Zone % | 65 % 🔁 |" in section(le_30(d), "Game Tactics : Half Time") and "⬜" in section(le_30(d), "Game Tactics : Half Time")
    d["ajustements"] = []
    assert "⬜ Pas lus" in section(le_30(d), "Game Tactics : Half Time") and not debut(le_30(d), "Game Tactics, Half Time")


def test_conditions_de_mi_temps_en_francais():
    q = lambda bas, haut="none", t="Point differential": hw.jeu.quand({"trigger": t, "lower_threshold": bas, "upper_threshold": haut})  # noqa: E731
    assert q("none", "<=  -5") == "on perd de 5 points ou plus" and q(">=  0") == "on mène ou on est à égalité"
    assert q(">=  -19", "<=  -1") == "on est entre derrière de 19 et derrière de 1"
    assert q(">=  6", t="Opponent 3-pointers made") == "tirs à 3 points de l'adversaire : ≥ 6"


def test_offres_seulement_aux_cibles_non_offertes():
    (_, a), = debut(plan(), "Recruiting : offre de bourse")
    assert "Vic Norris" in a and "Lyle Tolliver" not in a and "Kay Simon" not in a


def test_aucune_bourse_prochaine_les_points_vont_aux_juniors():
    d = donnees()
    d["recrutement"][0].update(bourses=0, suivante="1 - 10")
    d["board"] = [b for b in d["board"] if b["class"] not in ("HS JR", "JC FR")]
    p = plan(d)
    (a,) = actions(p, "Académie/Draft")
    assert "next year only" in a and "Class Jr puis JC Fr" in a and "aucune recrue en base" in a, a
    assert "offre de bourse" not in a

    def junior(nom, etat="Ohio", pot=12, si=100, classe="HS JR", **autres):
        return dict(d["board"][0], prospect=nom, **{"class": classe}, pot=pot, si=si, state=etat, contacts=None,
                    **{"stars": 2, "teams_interested": 1, "pos": "SG", "height_m": 1.9, **autres})

    # 28/12 : USA Central d'abord ; 4-5 étoiles hors de portée ; plus de 2 équipes dessus = pas jouable ; un PF/C de moins de 2,02 m jamais ;
    # « le nombre de recrutement est lié au nombre de joueurs qui part » : trois places (SG, SF, grand), trois noms
    d["board"] += [junior("Jo Junior", si=103), junior("Al Juco", classe="JC FR", si=102), junior("Tex Loin", etat="Texas", pot=16), junior("Sam Star", pot=16, stars=5),
                   junior("Dick Couru", pot=14, si=120, teams_interested=9), junior("Petit Pivot", pot=14, si=130, pos="C", height_m=1.98),
                   junior("Big Indiana", etat="Indiana", pot=11, si=109, pos="C", height_m=2.04)]
    (a,) = actions(plan(d), "Académie/Draft")              # recherche faite il y a une heure : la fiche dit le trou, on ne redemande pas
    assert "Big Indiana +" in a and "Jo Junior +" in a and "Il manque encore un nom pour : SF (1)." in section(plan(d), "Recrutement : les recrues"), a
    assert sum(int(x) for x in re.findall(r" \+(\d+)", a)) == 42, a
    assert all(n not in a for n in ("Tex Loin", "Sam Star", "Dick Couru", "Petit Pivot", "Al Juco")), a
    vieillir(d, "prospect_results", heures=30)
    assert "aucune recrue en base pour SF" in actions(plan(d), "Académie/Draft")[1]
    assert len(actions(plan(d, fait="- prospect search refaite\n"), "Académie/Draft")) == 1
    # un boursier JR redshirté reste : une place de moins
    avant = t_places(d)
    d["gestion"] = [dict(g, red_shirt="oui", max_minutes=0) if g["name"] == "Abe Rush" else g for g in d["gestion"]]
    assert (avant, t_places(d)) == (3, 2)


def t_places(d):
    return hw.recrues.plan_par_saison(d)[1]["places"]


def test_points_sur_toutes_les_recrues_utiles():
    """u 30/12 : « pk tu m'as parler simplement de tanner riggins et kaminski […] il me reste 26 points, ne doit on pas les mettre pour nos
    futur recrues ?? » : tous les points, dans l'ordre, sept par recrue ; les neuf recrues visées sont dans la fiche, avec la raison."""
    p = le_30()
    (a,) = actions(p, "Académie/Draft")
    mises = {n: int(x) for n, x in re.findall(r"([A-Z][\w ]+) \+(\d+)", a.split(" : ", 2)[2])}
    assert "place 26 points sur 4 des 9 recrues visées pour 2057" in a and sum(mises.values()) == 26 and max(mises.values()) == 7, a
    lignes = rangees(p, "Recrutement : les recrues de 2057")
    assert len(lignes) == 9 and [l[0] for l in lignes[:3]] == ["Curt Kaminski", "Mario Ochoa", "Tanner Riggins"], lignes
    assert all(l[3] == "7" and l[4] == "0" and l[5].startswith("déjà suivie") for l in lignes[:3]), lignes
    assert sum(l[4].endswith("🔁") for l in lignes) == 4 and all("potentiel" in l[5] for l in lignes)
    s = section(p, "Recrutement : les points")
    assert "| 26 sur 45 | 0 | 26 | 2 |" in s and "Rien à garder" in s and "Ça suffit." in s, s
    fini = j30.vues()
    fini["recrutement"] = [dict(fini["recrutement"][0], tour=51)]                    # deux mises à jour avant la fin : 6 + 4 = les 10 qui passent
    assert "| 26 sur 45 | 6 | 20 | 2 |" in section(le_30(fini), "Recrutement : les points")


def test_plan_de_recrutement_etale_sur_les_saisons():
    """u 30/12 : « est ce que tu as garder le plan de faire en sorte qu'on lisse les recrutements et pas 0 ou 9 ? »"""
    d = j30.vues()
    plan6 = hw.recrues.plan_par_saison(d)
    assert [l["places"] for l in plan6] == [0, 9, 1, 3, 3, 3], plan6
    assert plan6[1]["types"] == {"lycéen": 3, "lycéen redshirté": 3, "JC": 3}        # le même partage que le plan écrit le 28/12
    s = section(le_30(d), "Recrutement : le plan par saison")
    assert "| 2056 (la prochaine) | personne | 0 | 0 |" in s and "9 : 3 JC FR, 6 HS JR (dont 3 à mettre en redshirt à l'arrivée)" in s, s
    assert "| 2058 | K.J. Simon | 1 | 1 |" in s and "Pourquoi 0 puis 9" in s and "ni vente ni coupe" in s and "1 à 3 par an" in s, s
    # un JR remplaçant pas encore redshirté peut l'être : la fiche le dit ; un effectif déjà étalé : pas d'explication
    d["gestion"] = [dict(g, red_shirt="non") if g["name"] == "Larry Chance" else g for g in d["gestion"]]
    assert "cocher Red Shirt pour Larry Chance" in section(le_30(d), "Recrutement : le plan par saison")
    assert "à peu près le même nombre de recrues chaque année" in section(plan(), "Recrutement : le plan par saison")


def test_reserve_seulement_en_fin_de_saison():
    r = hw.recrues.reserve
    assert [r({"tour": t, "tours": 53}) for t in (11, 47, 48, 50, 53)] == [0, 0, 0, 4, 10] and r({}) == 0
    assert hw.recrues.repartir(26, [{"prospect": n} for n in "ABCDEFGHI"]) == {"A": 7, "B": 7, "C": 7, "D": 5}
    assert hw.recrues.repartir(11, [{"prospect": "A", "contacts": 7}, {"prospect": "B", "contacts": 6}, {"prospect": "C"}]) == {"A": 1, "B": 2, "C": 8}
    assert hw.recrues.repartir(0, [{"prospect": "A"}]) == {}


def test_points_et_offres_faits_au_registre():
    p = plan(fait="- points de recrutement dépensés\n- offre de bourse faite à norris\n")
    assert not debut(p, "Recruiting : place") and not debut(p, "Recruiting : offre")


# ---- Coachs -----------------------------------------------------------------------------------------------------------------

def test_coachs_figes_pendant_la_conference():
    p = plan()
    assert not actions(p, "Coachs") and "figés pendant la conférence" in notes(p)
    lignes = {l[1]: l[-1] for l in rangees(p, "Coachs")}
    assert lignes["Brady"] == "garde : ne se change pas pendant la conférence" and "intérêt des recrues" in lignes["McNair"], lignes


def test_assistant_nomme_contre_un_meilleur_libre():
    """A-4 : un coach nommé ou la raison chiffrée de ne rien faire ; jamais le head coach."""
    d = donnees()
    for g in d["calendrier"]:
        g["game_type"] = "Non-Conference"
    p = plan(d)
    (a,) = actions(p, "Coachs")
    assert "remplace Brady (total 25) par Schmidt (total 44" in a and "McNair" not in a
    assert "remplace par Schmidt (total 44) 🔁" in section(p, "Coachs")
    next(c for c in d["coachs"] if c["coach"] == "Schmidt")["total"] = 30
    p = plan(d)
    assert not actions(p, "Coachs") and "meilleur libre à +5" in notes(p)


def test_quand_chaque_decision_est_prise():
    """u 30/12 : « Composition/finances et analyse ok ? quand est ce que tu decides ? […] entraineur et entraineur adjoint quand est ce que tu
    decides ? » : une ligne par décision, sa prochaine date, ce qui est regardé et l'export demandé."""
    lignes = {l[0]: l[1:] for l in rangees(le_30(), "Calendrier des contrôles")}
    for nom in ("Composition et minutes", "Tactique (début du match, mi-temps)", "Analyse", "Entraînement supplémentaire", "Points de recrutement",
                "Entraîneurs adjoints", "Entraîneur principal", "Étude du moteur", "Finances"):
        assert nom in lignes and all(lignes[nom]), (nom, lignes)
    assert lignes["Composition et minutes"][0] == "avant le match de mercredi 30/12 18:00, puis avant chaque match"
    assert lignes["Entraînement supplémentaire"][0].startswith("avant jeudi 31/12 09:00") and "03/01" in lignes["Points de recrutement"][0]
    assert "après la saison" in lignes["Entraîneurs adjoints"][0] and lignes["Finances"][0] == "jamais", lignes
    d = donnees()
    d["recrutement"][0]["points"] = 6                                       # 10 points deux mises à jour après celle d'hier
    assert "le 29/12 (10 points)" in section(plan(d), "Calendrier"), section(plan(d), "Calendrier")


def test_jamais_transferts_ni_finances():
    """u 30/12 : « rien a signalir transferts, il n'y a pas de transferts dans ce jeu c'est seulment des drafts »."""
    for p in (plan(), le_30(), plan(maintenant=MAINTENANT.replace(hour=19)), plan({})):
        assert "transfert" not in p["rendu"].lower() and "finance" not in p["rendu"].lower(), p["rendu"]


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
    assert "Depth Chart |" not in r and "| Titulaire |" not in r


def test_que_faire_court_et_clair():
    """u 30/12 : une ligne par action, le lien de la fiche, ce qu'on apprend en deux phrases au plus que quelqu'un qui ne connaît pas le code comprend."""
    import forme_commune
    r = le_30()["rendu"]
    actions_ = [l for l in r.split("### Ensuite")[0].splitlines() if l.startswith("| 🟥") or l.startswith("| 🟧")]
    assert len(actions_) == 3 and len(r.splitlines()) < 32 and r.count("|---|") == 1, r
    appris = r.split(f"### {forme_commune.ETUDE}")[1]
    assert not re.search(r"silver|gold|SQL|L-0|section \d|n° ?\d|SI pondéré", appris), appris
    assert [l for l in appris.splitlines() if "Étude du moteur du" in l and "](http" in l], appris


def test_etude_en_clair_deux_phrases_et_le_lien():
    with tempfile.TemporaryDirectory() as tmp:
        assert hw.etude(tmp) == []
        (Path(tmp) / "etude-me.md").write_text("# Hardwood — étude du moteur, 30/12/2026\n\n## En clair\n\n- Un.\n- Deux.\n- Trois.\n\n## 1. Suite\n\n- Quatre.\n", encoding="utf-8")
        e = hw.etude(tmp)
        assert e[:2] == ["Un.", "Deux."] and len(e) == 3 and e[2].startswith("Étude du moteur du 30/12 : http"), e


ORDRE = ("À faire", "Prochains matchs", "Depth Chart", "Game Tactics : Game Start", "Game Tactics : Half Time Adjustments", "Game Management",
         "Entraînement supplémentaire", "Progression des joueurs", "Recrutement : les points", "Recrutement : le plan par saison", "Recrutement : les recrues", "Recrutement : combien de High",
         "Coachs", "Calendrier des contrôles", "Exports de la semaine")


def test_fiche_complete_dans_l_ordre():
    """u 30/12 : « la fiche est mauvaise, il faut la retravailler pour qu'elle fasse comme sixzero » : tout ce qui se recopie, écran par écran."""
    for p in (plan(), le_30()):
        titres = re.findall(r"(?m)^## (.+)$", p["fiche"])
        assert len(titres) == len(ORDRE) and all(t.startswith(o) for t, o in zip(titres, ORDRE)), titres
        a_faire = [l[1:] for l in rangees(p, "À faire")]
        assert len(a_faire) == len([x for x in p["lignes"] if x[1] != "Analyse"]) and all(len(l) == 2 for l in a_faire), a_faire
    # une saisie déclarée ne laisse rien en rouge
    p = le_30(fait="- ajustements inversés\n- entraînement réglé\n- points placés\n")
    assert "🔁" not in p["fiche"], [l for l in p["fiche"].splitlines() if "🔁" in l]
    # en attente des blessés : le depth chart le dit au lieu de manquer
    assert "⬜ En attente : Alerts" in section(plan(maintenant=MAINTENANT.replace(hour=19)), "Depth Chart")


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
        sortie, consigne = io.StringIO(), io.StringIO()
        sortie.reconfigure = lambda **_: None
        with contextlib.redirect_stdout(sortie), contextlib.redirect_stderr(consigne):
            code = hw.main(["--jour", "2026-12-28", "--heure", "12:00"], executer=executer, base=Path(tmp))
        assert "Page à publier : " in consigne.getvalue() and "fiche_html_hardwood.py --publiee" in consigne.getvalue(), consigne.getvalue()
        r = sortie.getvalue()
        assert code == 0 and r.startswith("## 🎓 Hardwood · lundi 28 décembre\n"), r[:200]
        assert (Path(tmp) / "que-faire-2026-12-28.md").read_text(encoding="utf-8").startswith(r.rstrip())
        assert "## Recrutement : les recrues de 2055" in (Path(tmp) / "fiche-2026-12-28.md").read_text(encoding="utf-8")
        assert '<td class="chg">' in (Path(tmp) / "pages" / "fiche.html").read_text(encoding="utf-8")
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


# ---- 31/12 : écran périmé et points illisibles --------------------------------------------------------------------------------

def test_changement_jamais_donne_sur_un_export_d_avant_aujourd_hui():
    """u 31/12 : « c'est bien la compo que j'ai actuellement ? » : les changements venaient d'un Depth Chart du 28 au 31."""
    d = donnees()
    assert debut(plan(d), "Depth Chart :")
    vieillir(d, "depth_chart_id", jours=3)
    p = plan(d)
    assert not debut(p, "Depth Chart :") and debut(p, "Exporte Depth Chart"), texte(p)
    assert "dernier export date du 25/12" in p["rendu"]
    for r in d["depth"]:
        r["controle"] = "✔"
    assert not debut(plan(d), "Exporte Depth Chart")  # rien à changer : aucun export demandé


def test_recrutement_dit_toujours_ce_qu_on_attend():
    """u 31/12 : « pk tu fais rien ? pk tu demandes pas ? qu'est-ce qu'on attend ? »."""
    d = donnees()
    d["recrutement"][0]["points"] = 7
    assert "7 points sur 45, rien à placer aujourd'hui : on attend d'en avoir 10" in plan(d)["rendu"], plan(d)["rendu"]
    d["recrutement"][0]["points"] = None  # page exportée sans la ligne « Recruiting Point(s) »
    p = plan(d)
    assert "n'affiche pas tes points" in p["rendu"] and debut(p, "Exporte Recruiting"), p["rendu"]


def test_seuil_au_signe_inverse_jamais_un_echange():
    """u 31/12 : « tu reviens pas en arriere ???? » : « -20 » lu pour « 20 » faisait proposer d'échanger les deux ajustements."""
    base = dict(AJUSTEMENTS[0], trigger="Point differential", upper_threshold="none")
    lus = [dict(base, block=1, lower_threshold=">=  -20"), dict(base, block=2, lower_threshold=">=  -10")]
    phrase = hw.jeu.phrase_mi_temps(lus)
    assert "n° 1, Lower Threshold lu « ≥ -20 » : mets 20, rien d'autre ne change" in phrase and "n° 2" not in phrase, phrase
    s = hw.jeu.half_time(lus)
    assert "≥ 20 au lieu de ≥ -20" in s and "≥ -10 au lieu de" not in s, s
    d = donnees()
    d["ajustements"] = lus
    assert "mets 20" in texte(plan(d), "Tactique")
    d["mi_temps_garde"] = [-20, -10]  # « je garde les réglages courants » : plus jamais redemandé, rien en rouge
    p = plan(d)
    assert "Half Time" not in texte(p, "Tactique") and "au lieu de" not in section(p, "Game Tactics : Half Time")
    d["a_dire"] = ["- **Mon erreur** : dite."]
    assert "Mon erreur" in plan(d)["rendu"]

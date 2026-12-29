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


def test_match_joue_depuis_l_export_redemande_et_fige_le_depth_chart():
    """Après un match, les blessures ne sont pas connues : pas de depth chart sur une page d'avant."""
    soir = MAINTENANT.replace(hour=19)  # le match de 18:00 est passé
    p = plan(maintenant=soir)
    for page in ("Schedule", "Roster", "la page du dernier match joué", "Recruiting"):
        assert f"Exporte {page}" in texte(p, "Export"), (page, texte(p, "Export"))
    assert not debut(p, "Depth Chart") and "j'attends Roster et Schedule" in texte(p, "Question")
    assert not debut(p, "Recruiting : dépense") and "attendent l'export Recruiting" in notes(p)
    assert all(prio == hw.URGENT for prio, a in debut(p, "Exporte Schedule") + debut(p, "Exporte Roster"))


def test_avant_le_coup_d_envoi_rien_n_est_perime():
    """Le match est simulé à 9 h Pacifique (18 h à Paris l'hiver) : à 17 h 59 les pages valent encore."""
    assert not [x for x in hw.exports(donnees(), MAINTENANT.replace(hour=17, minute=59)) if x[2] in ("Schedule", "Roster")]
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
    assert "Exporte la page du dernier match joué" in texte(plan(d), "Export")
    assert "chez Western" in texte(plan(d), "Export")
    plus_tard = MAINTENANT + dt.timedelta(days=10)
    assert not [x for x in hw.exports(d, plus_tard) if "dernier match" in x[2] and "Western" in x[3]]


def test_export_declare_au_registre_pas_redemande():
    """R-7."""
    d = donnees()
    vieillir(d, "depth_chart_id", jours=10)
    assert "Depth Chart" not in texte(plan(d, fait="- [09:00] exports depth chart, roster — vérifié en base\n"), "Export")


def test_saison_finie_redemande_le_calendrier_une_fois_par_semaine():
    d = donnees()
    d["calendrier"] = [g for g in d["calendrier"] if not g["not_played"]]
    assert not [x for x in hw.exports(d, MAINTENANT) if x[2] == "Schedule"]
    vieillir(d, "schedule_id", jours=8)
    assert [x for x in hw.exports(d, MAINTENANT) if x[2] == "Schedule"]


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
    assert forme_commune.fautes(r) == [] and "| Priorité | Catégorie | Action |" in r and "lien" in r, forme_commune.fautes(r)
    suite = r.split(forme_commune.DEMAIN)[1].split("## ")[0]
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
        assert code == 0 and r.startswith("# Que faire — Hardwood — lundi 28/12/2026, 12:00"), r[:200]
        assert (Path(tmp) / "que-faire-2026-12-28.md").read_text(encoding="utf-8") == r
        assert "## Recrues" in (Path(tmp) / "fiche-2026-12-28.md").read_text(encoding="utf-8")
        assert "outputs/hardwood/fiche-2026-12-28.md" in r
        sortie.seek(0), sortie.truncate()
        with contextlib.redirect_stdout(sortie):
            hw.main(["--exports", "--jour", "2026-12-28", "--heure", "12:00"], executer=executer, base=Path(tmp))
        assert "Exports à faire" in sortie.getvalue() and "Composition" not in sortie.getvalue()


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

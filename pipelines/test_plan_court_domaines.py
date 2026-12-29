"""Une ligne par domaine dans le plan court, même quand il n'y a rien à faire, avec la preuve de ce qui a été examiné ; jamais le
silence (15/12/2026, consigne de l'utilisateur : transferts, entraînement et finances manquaient au que-faire du 15/12).
Cas figés, puis base réelle en lecture seule (--sans-base pour s'en passer).
  python -I pipelines/test_plan_court_domaines.py [--sans-base]   (code 1 si un cas se trompe, 2 si la base est injoignable)
"""
import datetime as dt
import sys
import time
from pathlib import Path

ICI = Path(__file__).resolve().parent
sys.path.insert(0, str(ICI))
import amical_auto  # noqa: E402
amical_auto.actif = lambda: True  # 18/12 (étape 2) : ce test affirme le comportement d'avant, amical_auto vrai ; le mode faux est dans test_amical_auto
import plan_court as pc  # noqa: E402

JOUR, MAINT = dt.date(2026, 12, 15), dt.datetime(2026, 12, 15, 15, 42)
TECHNIQUE = ("gold.", "bv_", "illisible", "annonces_actives", "délai", "sql")


def dec(nom, decision, raison, plafond=None):
    return {"nom": nom, "poste": "PG", "age": 25.0, "note": 50.0, "prix": 1000.0, "fin": None, "decision": decision,
            "plafond": plafond, "motif": None, "raison": raison, "gain_fit": None}


def cas_transferts():
    inconnu = {"inconnu": "inconnu : annonces_actives illisible, aucun plafond d'achat", "decisions": {}}
    l = pc.ligne_transferts({"achats": inconnu})
    yield "15/12 : lecture des annonces en échec → « Transferts : non évalué », en clair", \
        l.startswith("Transferts : non évalué") and not any(t in l.lower() for t in TECHNIQUE), l
    perime = {"inconnu": "inconnu : export de 30 h, à refaire (Marché périmé dès 6 h)", "decisions": {}}
    l = pc.ligne_transferts({"achats": perime})
    yield "Marché périmé → non évalué avec l'âge de l'export", l.startswith("Transferts : non évalué") and "30 h" in l, l
    d = {str(i): dec(f"J{i}", "ignorer", "gain d'ajustement < 1,0 au poste") for i in range(5)}
    d["x"] = dec("Vieux", "ignorer", "31 ans ou plus")
    l = pc.ligne_transferts({"achats": {"inconnu": None, "decisions": d}})
    yield "rien à acheter → « rien », nombre d'annonces examinées et motifs comptés", \
        l.startswith("Transferts : rien") and "6 annonces du Marché examinées" in l and "5 × gain d'ajustement" in l \
        and "1 × 31 ans ou plus" in l, l
    d["y"] = dec("Achat", "acheter", "amélioration", plafond=60000)
    l = pc.ligne_transferts({"achats": {"inconnu": None, "decisions": d}})
    yield "une décision d'achat → comptée et renvoyée aux Décisions", "1 à acheter (Décisions)" in l and "7 annonces" in l, l
    l = pc.ligne_transferts({})
    yield "décisions d'achat absentes du plan → non évalué, jamais le silence", l.startswith("Transferts : non évalué"), l
    texte = pc.construire({"actions": [], "achats": inconnu}, {}, JOUR, MAINT, police="")
    yield "le plan court porte toujours une ligne Transferts", any(x.startswith("Transferts : ") for x in texte.splitlines()), texte


def _kw(fin=dt.datetime(2026, 12, 15, 17, 10), plafond=445880):
    return {"nom": "Mirosław Kwiatkowski", "poste": "SF", "age": 18.0, "note": 40.0, "prix": 150000.0, "fin": fin, "decision": "tester",
            "plafond": plafond, "motif": "jeune", "raison": None, "gain_fit": None}


def texte_seuil_ok(o):
    """Le seuil de la ligne Transferts suit la même part du plafond que la ligne de jeune (offres.jeunes.marche_part_plafond)."""
    return "si le prix reste sous 600 (plafond 1 000)" in pc.texte_tester(_kw(plafond=1000.0), MAINT, o)


def cas_tester():
    """16/12 (point 2) : « Transferts : rien — 115 annonces examinées » alors que Décisions disait « Kwiatkowski : tester ». Copies
    comparées : plan_court.actions_transferts (seule liste), ligne_transferts et la section Décisions de construire."""
    d = {str(i): dec(f"J{i}", "ignorer", "prix au-dessus de la capacité") for i in range(114)}
    d["kw"] = _kw()
    res = {"actions": [], "achats": {"inconnu": None, "decisions": d}}
    l = pc.ligne_transferts(res, MAINT)
    yield "16/12 : une décision « tester » ne donne jamais « rien »", not l.startswith("Transferts : rien"), l
    yield "16/12 : ligne « 1 à tester — joueur (âge), jusqu'à fin, si le prix reste sous seuil (plafond) ; N annonces examinées »", \
        l.startswith("Transferts : 1 à tester — Mirosław Kwiatkowski (18 ans), jusqu'à 17:10, si le prix reste sous 312 116 "
                     "(plafond 445 880) ; 115 annonces examinées"), l
    o = __import__("etat_jour").charger_offres()
    yield "seuil = offres.jeunes.marche_part_plafond × plafond (une seule source, le yaml)", \
        f"{round(float(o['jeunes']['marche_part_plafond']) * 445880):,}".replace(",", " ") in l, l
    d["kw"] = _kw(fin=None)
    l = pc.ligne_transferts(res, MAINT)
    yield "fin d'enchère absente → « heure de fin inconnue », rien deviné", "heure de fin inconnue" in l and "jusqu'à" not in l, l
    d["kw"] = _kw(fin=dt.datetime(2026, 12, 15, 15, 0))
    l = pc.ligne_transferts(res, MAINT)
    yield "fin d'enchère passée → « trop tard »", "trop tard" in l and "1 à tester" in l, l
    d["kw"] = _kw(fin=dt.datetime(2026, 12, 16, 9, 5))
    l = pc.ligne_transferts(res, MAINT)
    yield "fin un autre jour → datée (JJ/MM HH:MM)", "jusqu'à 16/12 09:05" in l, l
    d["kw"] = _kw()
    d["ach"] = dec("Achat", "acheter", "amélioration", plafond=60000)
    l = pc.ligne_transferts(res, MAINT)
    yield "achat et test : les deux comptés", "1 à acheter (Décisions)" in l and "1 à tester — Mirosław" in l and "116 annonces" in l, l
    del d["ach"]
    # cohérence : la section Décisions et la ligne Transferts lisent la même liste
    jeune = "Mirosław Kwiatkowski (18 ans) : tester — dans les 3 dernières heures, prix sous 70 % du plafond, plafond 445 880 (médiane de référence)"
    for nom, jeunes in (("ligne de jeune présente", [jeune]), ("ligne de jeune absente", [])):
        texte = pc.construire(dict(res, jeunes=jeunes), {}, JOUR, MAINT, police="", fiches=[])
        # 28/12 (utilisateur) : les actions du Marché sont les lignes du tableau Transferts (une fois chacune), plus dans Décisions
        sec = texte.split("Transferts : ", 1)[1].split("\n\n\n", 1)[0]
        lignes_t = [x for x in sec.splitlines() if x.startswith("| 🟧 IMPORTANT")]
        n_dec = sum(1 for x in pc.actions_transferts(res) if any(x["nom"] in l for l in lignes_t))
        lt = next(x for x in texte.splitlines() if x.startswith("Transferts : "))
        yield f"cohérence ({nom}) : nombre d'actions du Marché = nombre de lignes du tableau Transferts, une fois chacune", \
            n_dec == len(pc.actions_transferts(res)) == len(lignes_t) == 1 and "1 à acheter ou tester" in lt \
            and texte.count("Kwiatkowski") == 1 and "tester le potentiel" in lignes_t[0], texte
    import copy
    import jeunes_d_abord as jd
    o2 = copy.deepcopy(o)
    o2["jeunes"].update(marche_heures=4, marche_part_plafond=0.6)
    sauve = dict(jd.ETAT)
    try:
        jd.ETAT.update(offres=[], ignores=[], academie=[], tests=[{"nom": "Kw", "age": 18, "prix": 1.0, "plafond": 1000.0, "tsp_max": 1, "cout": 25000.0}])
        lj = jd.lignes_du_jour(o2, 10 ** 9)
    finally:
        jd.ETAT.update(sauve)
    yield "ligne de jeune : 3 h et 70 % lus dans le yaml (une seule source), jamais en dur", \
        any("4 dernières heures" in x and "60 %" in x for x in lj) and texte_seuil_ok(o2), lj
    vrai = pc.actions_transferts
    try:
        pc.actions_transferts = lambda *a, **k: 1 / 0
        l = pc.ligne_transferts(res, MAINT)
        yield "repli : exception → ancienne ligne et mention rouge, jamais d'exception", "🟥" in l and l.startswith("Transferts : "), l
        texte = pc.construire(res, {}, JOUR, MAINT, police="", fiches=[])
        yield "repli : le plan court se construit quand même", "Transferts : " in texte, texte
    finally:
        pc.actions_transferts = vrai


FH = (["weekly_salaries", "weekly_result_est"], [(251939, 170056)])
PROJ = (["season_end", "balance_end_projected", "tickets_left", "sponsor_left", "costs_left"], [("2026-12-21", 2125522, 262000, 80000, 411939)])


def cas_finances():
    res = {"actions": [], "capacite": 1783522.0,
           "garder": ["finances : seuil non atteint (résultat hebdo estimé +170 056, la réduction de charges commence sous 0)"]}
    d = {"gold.bv_finance_health": FH, "gold.bv_finance_projection": PROJ}
    l = pc.ligne_finances(res, d)
    yield "15/12 : rien à faire → « Finances : rien » avec résultat hebdo, solde projeté et capacité restante", \
        l.startswith("Finances : rien") and "+170 056" in l and "2 125 522" in l and "21/12" in l and "1 783 522" in l, l
    act = dict(res, actions=[(None, 1, "Finances : solde projeté au 21/12 de -5 000, sous une semaine de salaires (251 939)", "",
                              "gold.bv_finance_projection, gold.bv_finance_health")])
    l = pc.ligne_finances(act, d)
    yield "une action de finances → reprise telle quelle", l == "Finances : solde projeté au 21/12 de -5 000, sous une semaine de salaires (251 939)", l
    l = pc.ligne_finances({"actions": [(None, 3, "il me manque gold.bv_finance_health (délai) — export Finances", "", "")]},
                          {"gold.bv_finance_health": None})
    yield "finances illisibles → non évalué, en clair", l.startswith("Finances : non évalué") \
        and not any(t in l.lower() for t in TECHNIQUE), l
    texte = pc.construire(dict(res, achats={"inconnu": None, "decisions": {}}), d, JOUR, MAINT, police="")
    yield "le plan court porte toujours une ligne Finances", any(x.startswith("Finances : ") for x in texte.splitlines()), texte


EXPORTS = ["ecran", "dernier_paris"]


def cas_entrainement():
    """15/12 : la page Entraînement du 15/12 10:24 n'a lancé aucun rapport — l'événement du dimanche 13/12 04:00 sortait de l'horizon
    de 48 h (60 h à 15:42, aucun jours_decision) : plus de ligne d'état, plus de générateur, rien au plan depuis le 30/11."""
    import tempfile
    import etat_jour as ej
    cfg = ej.charger_config()
    ev = {"type": "entrainement", "id": "entrainement-2026-12-13", "quand": dt.datetime(2026, 12, 13, 4, 0), "maj_at": None,
          "page_at": dt.datetime(2026, 12, 15, 10, 24), "saisi": False, "fiche": None}
    yield "15/12 15:42 : le traitement du 13/12 non saisi reste dans l'horizon (jours_decision)", ej.dans_horizon(ev, cfg, MAINT), ""
    ligne = ej.etat_evenement(ev, cfg, MAINT)
    with tempfile.TemporaryDirectory() as d:
        base = Path(d)
        (base / "briefs").mkdir()
        prevus = ej.agents_a_lancer([ligne], cfg, base, JOUR)
        yield "sans rapport de la semaine : le rapport d'entraînement est lancé", \
            [(e["agent"], e["statut"]) for e in prevus] == [("rapport_entrainement", "a_lancer")], prevus
        (base / "briefs" / "2026-12-15-entrainement.md").write_text(
            "# Rapport\n\n## 1. Fiche de saisie (aujourd'hui, ordre de l'écran) : aucun changement\n\n| a |\n", encoding="utf-8")
        ev2 = dict(ev, fiche=ej.fiche_entrainement(base, dt.date(2026, 12, 16), dt.date(2026, 12, 13)))
        prevus = ej.agents_a_lancer([ej.etat_evenement(ev2, cfg, MAINT + dt.timedelta(days=1))], cfg, base, dt.date(2026, 12, 16))
        yield "rapport de la semaine présent : pas de nouveau rapport le lendemain (déjà fait)", \
            [e["statut"] for e in prevus] == ["deja_fait"], prevus
        don = {"gold.bv_exports_state": (EXPORTS, [("Entraînement", "2026-12-15T10:24:01")])}
        l = pc.ligne_entrainement(don, JOUR, MAINT, base)
        yield "rapport de la semaine → verdict et date du rapport", l.startswith("Entraînement : aucun changement") and "15/12" in l, l
        (base / "briefs" / "2026-12-15-entrainement.md").unlink()
        l = pc.ligne_entrainement(don, JOUR, MAINT, base)
        yield "page exportée après le traitement, aucun rapport → non évalué + commande du générateur", \
            l.startswith("Entraînement : non évalué") and "13/12" in l and "rapport_entrainement_basketvibe.py" in l, l
        don = {"gold.bv_exports_state": (EXPORTS, [("Entraînement", "2026-12-11T10:24:01")])}
        l = pc.ligne_entrainement(don, JOUR, MAINT, base)
        yield "page antérieure au traitement → non évalué, exporte la page Entraînement", \
            l.startswith("Entraînement : non évalué") and "exporte la page Entraînement" in l, l
        texte = pc.construire({"actions": [], "achats": {"inconnu": None, "decisions": {}}}, don, JOUR, MAINT, police="", base=base)
        yield "le plan court porte toujours une ligne Entraînement", any(x.startswith("Entraînement : ") for x in texte.splitlines()), texte


def cas_match_engine():
    """15/12 (point 3) : UNE ligne « Match Engine » : (a) règles d'étude appliquées dans les fiches du jour, chiffre, IC, date de
    l'étude ; (b) E1 à E5 comptés / requis par niveau dans la version du prochain amical, lus par experiences_deduites.etats via
    choix (aucun recomptage), « non concluable par amicaux » ; (c) date des études et version du moteur de nos matchs de ligue.
    Rejeu du plan du 15/12 (base figée du 15/12 : test_experiences_deduites.REELS), aucun fichier du jour écrit."""
    import aujourdhui as auj
    import experiences_deduites as xd
    import test_experiences_deduites as ted
    from aujourdhui_sources import lire_experiences
    sortie = sorted(p.name for p in pc.SORTIE.iterdir())
    reels = ted.reels()
    cols = ["day", "competition_kind", "opponent", "coup_envoi_paris", "verrou_paris"]
    donnees = {"calendrier": (cols, [("2026-12-16", "amical", "New York Nobles", "2026-12-16T08:00:00", "2026-12-16T07:45:00")]),
               "amical_reglage": (list(reels[0]), [tuple(r.values()) for r in reels])}
    ex = lire_experiences(pc.SORTIE, JOUR)
    res = auj.plan(donnees, {}, JOUR, MAINT, "", {"experiences": ex})
    ligue = (pc.RACINE / "outputs/basketvibe/briefs/2026-12-15-tactique-aguias-do-guadiana-16-12.md").read_text(encoding="utf-8")
    fiches = [(dt.datetime(2026, 12, 16, 20, 0), ligue)]
    texte = pc.construire(res, donnees, JOUR, MAINT, police="", fiches=fiches)
    me = [x for x in texte.splitlines() if x.startswith("Match Engine")]
    l = me[0] if me else ""
    yield "une seule ligne « Match Engine » dans le plan court", len(me) == 1, texte
    yield "(a) plafond de 36 min appliqué (fiche de ligue du 16/12) : −2,62 [−3,63 ; −1,58], étude du 02/12", \
        "plafond de 36 min" in l and "−2,62" in l and "[−3,63 ; −1,58]" in l and "étude du 02/12" in l, l
    yield "(a) Intense sur Azevedo : −9,79 [−13,53 ; −6,20], étude du 09/12", \
        "Intense sur Azevedo" in l and "−9,79" in l and "[−13,53 ; −6,20]" in l and "étude du 09/12" in l, l
    st = xd.etats([r for r in reels if str(r["match_day"]) < "2026-12-16"], ex, dt.date(2026, 12, 16))
    yield "(b) comptés = experiences_deduites.etats (v6 amical : E1 A 5, E3 B 5)", \
        st["E1"]["etat"]["par_niveau"] == {"A": 5} and "E1 A 5/176, B 0/176" in l and "E3 A 0/14, B 5/14" in l, l
    yield "(b) E1 et E5 « non concluable par amicaux », E5 requis > 500 par niveau", \
        "E1 A 5/176, B 0/176 (non concluable par amicaux : n requis ≈ 352 (v5 amical))" in l \
        and "non concluable par amicaux : n requis > 1 000 (v5 amical)" in l and "/>500" in l, l
    yield "(b) version du prochain amical (16/12 : v6 amical) et test proposé E3 niveau A", \
        "prochain amical 16/12, v6 amical" in l and "→ test E3 niveau A" in l and "E4 habituel 5/16" in l, l
    yield "(c) études datées (02/12, 09/12, 15/12) et version de nos matchs de ligue (v5 ligue, moteur-versions.yaml)", \
        "15/12" in l and "nos matchs de ligue : v5 ligue" in l and "moteur-versions.yaml" in l, l
    sans = pc.construire(res, donnees, JOUR, MAINT, police="", fiches=[])
    l0 = next((x for x in sans.splitlines() if x.startswith("Match Engine")), "")
    yield "(a) sans fiche du jour : « aucune fiche du jour », aucune règle citée", \
        "aucune fiche du jour" in l0 and "plafond de 36 min" not in l0, l0
    trop = ligue.replace("Fournier 36", "Fournier 40")
    l40 = next((x for x in pc.construire(res, donnees, JOUR, MAINT, police="", fiches=[(fiches[0][0], trop)]).splitlines()
                if x.startswith("Match Engine")), "")
    yield "(a) fiche à 40 min : le plafond n'est pas cité comme appliqué", trop != ligue and "plafond de 36 min" not in l40, l40
    yield "rejeu sans fichier du jour écrit (outputs/basketvibe inchangé)", sorted(p.name for p in pc.SORTIE.iterdir()) == sortie, ""


COLS_EM = ["fixture_id", "competition_kind", "day", "opponent", "home", "played", "my_result", "coup_envoi_paris", "verrou_paris",
           "apercu_paris", "page_paris", "sauvegarde", "saisie_export_paris", "joueurs_saisis"]
M16 = dt.datetime(2026, 12, 16, 10, 40)


def em(*lignes):
    return {"etat_match": (COLS_EM, list(lignes))}


AGUIAS = ("l1", "ligue", "2026-12-16", "Águias do Guadiana", False, False, None, "2026-12-16T20:00:00", "2026-12-16T19:45:00",
          None, None, None, None, None)
NOBLES = ("a1", "amical", "2026-12-16", "New York Nobles", True, True, "W", "2026-12-16T08:00:00", "2026-12-16T07:45:00",
          "2026-12-16T09:48:51", "2026-12-16T09:48:51", None, None, None)
BENYO = ("a2", "amical", "2026-12-17", "Benyo Fighters", True, False, None, "2026-12-17T08:00:00", "2026-12-17T07:45:00",
         None, None, None, None, None)


def cas_prochain_match():
    """16/12 (point 3) : « Prochain match : inconnu (aperçu adverse absent de la base) » alors que « Matchs des 24 h » listait la
    ligue Águias 16/12 20:00. Copies comparées : plan_court.matchs_a_venir (seule lecture du calendrier, gold.bv_etat_match),
    lue par matchs_24h, fiches_24h et la ligne « Prochain match »."""
    d = em(NOBLES, AGUIAS, BENYO)
    l = pc.ligne_prochain(d, M16.date(), M16)
    yield "16/12 : ligue au calendrier sans aperçu → adversaire, heure et « preset adverse non exporté », jamais « inconnu »", \
        l == "Prochain match : ligue aujourd'hui 20:00 contre Águias do Guadiana (preset adverse non exporté)", l
    rond = (["fixture_id", "competition_kind", "round_no", "day", "opponent", "capture_paris", "adverse"],
            [("l1", "ligue", 20, "2026-12-16", "Águias do Guadiana", None, None)])
    l = pc.ligne_prochain(dict(d, apercus_matchs=rond), M16.date(), M16)
    yield "numéro de journée connu → « ligue J20 aujourd'hui 20:00 contre … »", \
        l == "Prochain match : ligue J20 aujourd'hui 20:00 contre Águias do Guadiana (preset adverse non exporté)", l
    avec = tuple("2026-12-16T09:51:54" if i == 9 else x for i, x in enumerate(AGUIAS))
    l = pc.ligne_prochain(em(NOBLES, avec, BENYO), M16.date(), M16)
    yield "aperçu présent → pas de mention", l == "Prochain match : ligue aujourd'hui 20:00 contre Águias do Guadiana", l
    l = pc.ligne_prochain(dict(d, apercus_matchs=None), M16.date(), M16)
    yield "requête des aperçus en échec (délai, cas du 16/12) → la ligne vient quand même du calendrier", "Águias do Guadiana" in l, l
    l = pc.ligne_prochain(em(NOBLES, BENYO), M16.date(), M16)
    yield "pas de ligue ni de coupe à venir → le prochain amical, jamais « inconnu »", \
        l == "Prochain match : amical le 17/12 08:00 contre Benyo Fighters", l
    l = pc.ligne_prochain(em(NOBLES), M16.date(), M16)
    yield "« inconnu » seulement si le calendrier n'a aucun match à venir", l.startswith("Prochain match : inconnu") and "aucun match à venir" in l, l
    texte = pc.construire({"actions": [], "achats": {"inconnu": None, "decisions": {}}}, d, M16.date(), M16, police="", fiches=[])
    m24 = texte.split("Matchs d’aujourd’hui et de demain :", 1)[1].split("\n\n", 1)[0]
    pm = next(x for x in texte.splitlines() if x.startswith("Prochain match"))
    yield "cohérence : le prochain match est celui que « Matchs des 24 h » liste (même source)", \
        "Águias do Guadiana" in m24 and "Águias do Guadiana" in pm and "inconnu" not in pm, texte
    yield "cohérence : matchs_24h et fiches_24h lisent matchs_a_venir", \
        [m["adv"] for m in pc.matchs_a_venir(d, M16, heures=24)] == ["Águias do Guadiana", "Benyo Fighters"], ""
    vrai = pc.matchs_a_venir
    try:
        pc.matchs_a_venir = lambda *a, **k: 1 / 0
        l = pc.ligne_prochain(d, M16.date(), M16)
        yield "repli : exception → ancienne ligne et mention rouge, jamais d'exception", l.startswith("Prochain match") and "🟥" in l, l
    finally:
        pc.matchs_a_venir = vrai


def cas_reel():
    """Base réelle : la lecture des annonces du Marché (annonces_actives) répond dans le délai et donne le joueur de chaque annonce
    comme core.market_listing (15/12 : sous-requête corrélée sur une vue, 18,8 s seule, « statement timeout » en parallèle)."""
    import aujourdhui as auj
    import sql as sqlmod
    t = time.time()
    try:
        cols, rows = sqlmod.executer(auj.REQUETES["annonces_actives"])
    except SystemExit as e:
        yield f"annonces_actives répond ({e})", False, ""
        return
    duree = time.time() - t
    yield f"annonces_actives répond en {duree:.1f} s (< 8 s)", duree < 8, ""
    _, ref = sqlmod.executer("select listing_id, player_id from core.market_listing where game = 'basketvibe'")
    joueurs = {}
    for lid, pid in ref:
        joueurs.setdefault(str(lid), set()).add(pid)
    r = [dict(zip(cols, x)) for x in rows]
    faux = [x["name"] for x in r if x["player_id"] is not None and x["player_id"] not in joueurs.get(str(x["auction_id"]), set())]
    absents = [x["name"] for x in r if x["player_id"] is None and joueurs.get(str(x["auction_id"]))]
    yield f"joueur de chaque annonce = core.market_listing ({len(r)} annonces)", not faux and not absents, f"{faux} {absents}"


CAS = [cas_transferts, cas_tester, cas_prochain_match, cas_finances, cas_entrainement, cas_match_engine]

if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    cas = CAS + ([] if "--sans-base" in sys.argv else [cas_reel])
    echecs, n = 0, 0
    for c in cas:
        try:
            for nom, ok, preuve in c():
                n += 1
                echecs += not ok
                print(("OK " if ok else "ECHEC "), nom, "" if ok else f"— {preuve}")
        except ConnectionError as e:
            print("BASE", e)
            sys.exit(2)
        except Exception as x:  # noqa: BLE001 — une fonction absente est un échec
            n += 1
            echecs += 1
            print("ECHEC", c.__name__, type(x).__name__, x)
    print(f"{n - echecs}/{n}")
    sys.exit(1 if echecs else 0)

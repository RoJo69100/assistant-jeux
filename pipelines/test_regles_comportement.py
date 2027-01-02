"""Comportement de chaque règle de docs/regles-utilisateur.md : un cas par règle, qui échoue si le code ne l'applique plus.

test_regles_utilisateur.py ne contrôle que les clés citées ; ici le code est exécuté sur des données figées ou synthétiques, sans base.
- Une fonction par règle, nommée test_AAAA_MM_JJ_… ; @regle(date, extrait) la relie à sa ligne du fichier (deux lignes en double :
  même extrait ; partiel=… : ce que le code n'applique pas).
- NON_TESTEES : règles sans code (« sans code ») ou remplacées par une règle plus récente (« remplacée », avec le test de la nouvelle).
- Contrôle final : toute ligne datée du fichier a un test ou une entrée de NON_TESTEES. Une règle nouvelle s'écrit donc avec son test.
Ce fichier ne va jamais dans tests_rouges_connus.txt (contrôlé ici).

  python -I pipelines/test_regles_comportement.py   (code 1 si une règle est cassée)
"""
import contextlib
import copy
import datetime as dt
import importlib.util
import io
import json
import re
import subprocess
import sys
import tempfile
import types
from pathlib import Path

ICI = Path(__file__).resolve().parent
RACINE = ICI.parent
sys.path.insert(0, str(ICI))
import amical_auto  # noqa: E402

ACTIF_REEL = amical_auto.actif  # test_etat_jour le remplace à l'import
import aujourdhui as auj  # noqa: E402
import aujourdhui_hockeynation as hn  # noqa: E402
import aujourdhui_sources as sources  # noqa: E402
import chemin_rapide  # noqa: E402
import conseils  # noqa: E402
import contrat_core  # noqa: E402
import controle  # noqa: E402
import draft_score_hockeynation as dsh  # noqa: E402
import etat_jour as ej  # noqa: E402
import experiences_deduites as xd  # noqa: E402
import fiche_amical_basketvibe as fa  # noqa: E402
import fiche_ligue_basketvibe as fl  # noqa: E402
import fin_saison_hockeynation as fsh  # noqa: E402
import forme  # noqa: E402
import garde_push  # noqa: E402
import fraicheur as fr  # noqa: E402
import horizon_saisie  # noqa: E402
import intersaison_hockeynation as ih  # noqa: E402
import jeunes_d_abord as jd  # noqa: E402
import jeux_lite  # noqa: E402
import me_veille as mv  # noqa: E402
import passage_quotidien as pq  # noqa: E402
import plan_court as pc  # noqa: E402
import porte_tests  # noqa: E402
import preset_ligue_basketvibe as pl  # noqa: E402
import prospective as pr  # noqa: E402
import roles_hockeynation as rh  # noqa: E402
import sauvegarde_bronze  # noqa: E402
import suivi_fiches as sf  # noqa: E402
import vente_rotation as vr  # noqa: E402

ROWS_REEL = ej._rows
import test_achat_cinq as AC  # noqa: E402
import test_aujourdhui_hockeynation as TH  # noqa: E402
import test_coherence_achats as TA  # noqa: E402
import test_coherence_jeunes as TJ  # noqa: E402
import test_etat_jour as TE  # noqa: E402
import test_fiche_amical_basketvibe as TF  # noqa: E402
import test_fiche_ligue_basketvibe as TL  # noqa: E402
import test_fusion_workflow as TW  # noqa: E402
import test_preset_ligue_basketvibe as TP  # noqa: E402
import test_prospective as TPr  # noqa: E402
import test_vente_rotation as TV  # noqa: E402

ROWS_TE = ej._rows  # test_etat_jour : prix par poste recopiés des cases sans poste
ej._rows, amical_auto.actif = ROWS_REEL, ACTIF_REEL

REGLES_MD = RACINE / "docs" / "regles-utilisateur.md"
O = ej.charger_offres()
CFG = ej.charger_config()
TESTS = []  # [(date, extrait, fonction, partiel)]


def regle(date, extrait, partiel=None):
    def deco(f):
        TESTS.append((date, extrait, f, partiel))
        return f
    return deco


@contextlib.contextmanager
def remplace(module, **attributs):
    """Attributs d'un module remplacés le temps du cas."""
    avant = {k: getattr(module, k) for k in attributs}
    for k, v in attributs.items():
        setattr(module, k, v)
    try:
        yield
    finally:
        for k, v in avant.items():
            setattr(module, k, v)


def exports_state(maint, **ages):
    """gold.bv_exports_state : {écran: datetime | None} (défaut : tous frais)."""
    vus = {fr.ROSTER: maint, fr.MARCHE: maint, fr.FINANCES: maint, fr.ENTRAINEMENT: maint, **ages}
    return (["ecran", "dernier_paris"], [(e, v) for e, v in vus.items()])


EM = ["fixture_id", "competition_kind", "day", "opponent", "played", "my_result", "coup_envoi_paris", "apercu_paris", "page_paris",
      "apercu_fini_paris"]


def match_em(i, genre, quand, adv, joue=False, resultat=None, apercu=None, page=None, fini=None):
    return (i, genre, quand.date().isoformat(), adv, joue, resultat, quand.isoformat(), *(x.isoformat() if x else None for x in (apercu, page, fini)))


def plan_bv(d, jour, maint, res=None):
    return pc.construire(res or {"actions": []}, d, jour, maint, police="", fiches=[])


def offres_te(d, cap=300000, o=None, maint=None):
    with remplace(ej, _rows=ROWS_TE):
        return ej.offres_du_jour(d, o or O, cap, *([maint] if maint else []))


def lignes_te(d, cap=300000, tol=1.0, *a, **k):
    with remplace(ej, _rows=ROWS_TE):
        return ej.lignes_transferts(d, cap, tol, *a, **k)


# ---- 26/12 ----------------------------------------------------------------------------------------------------------------

@regle("2026-12-26", "« Remettre le focus »")
def test_2026_12_26_focus_leurre():
    def fiche(ic):
        d = TP.donnees()
        d["neutralisation"] = {"indice": {"equipe": "BC Gelrode", "n": 15, "moyenne": -7.8, "ic": ic, "exclus": 0, "details": []},
                               "temoin": {"n": 1048, "moyenne": -2.4, "ic": (-3.0, -1.8), "exclus": 0}}
        return fl.generer(d, TP.CFG)[1]
    r = TP.reglages(fiche((-12.4, -3.7)))
    assert r["Bonnet"][:2] == (3, 3) and r["Lefebvre"][:2] == (5, 5) and r["Legrand"][:2] == (5, 5), r
    t = fiche((-9.0, -1.0))  # freinage non prouvé : le preset reste, risque en tête
    assert TP.reglages(t)["Bonnet"] == TP.REG["Bonnet"] and "Focus adverse" in t.split("## À saisir")[0], t[:600]


@regle("2026-12-26", "tu peux pas te rapprocher [de] celui de basketvibe")
def test_2026_12_26_hn_plan_forme_basketvibe():
    d = TH.modifier(TH.charger_frais(), "jeux", lambda l: l.append(TH.match_a_venir("HUA", "2026-11-06T19:45:00", "Mud Sharks")))
    d = TH.modifier(d, "divers", lambda l: l.__setitem__(slice(None), [x for x in l if x["k"] != "cap"]))
    q = TH.plan(TH.ajoute_divers(d, "cap", {"captured_at": "2026-11-04T19:23:00", "cap_space": 1740000}), fait=[])["que_faire"]
    titres = ["Exports à faire", "## À saisir aujourd'hui", "### Scouts", "Matchs : ", "News : ", "Décisions : ", "Finances : ",
              "Prochain match : ", "À exporter pour demain : ", "Détail : "]
    rangs = [q.find(t) for t in titres]
    assert -1 not in rangs and rangs == sorted(rangs), list(zip(titres, rangs))


@regle("2026-12-26", "partir du preset, tu veux partir de quoi sinon")
def test_2026_12_26_fiche_part_du_preset():
    d = TP.sans_36(TP.donnees())  # 28/12 : 36 min au plus partout ailleurs, le preset seul se lit en coupe sans fatigue
    assert pl.composer(d, TP.CFG) == (d["preset"]["cinq"], [])
    c, _ = pl.composer(TP.sans_36(TP.donnees({"Bonnet": 26.0, "Lefebvre": 26.0})), TP.CFG)
    assert (TP.minutes(c, "Bonnet"), TP.minutes(c, "Lefebvre")) == (36, 12), c  # un quart de moins, jamais 0
    assert pl.composer(TP.sans_36(TP.donnees({"Bonnet": 22.0})), TP.CFG)[1] == []
    c, _ = pl.composer(TP.donnees(blesses=["Bonnet"]), TP.CFG)
    assert TP.minutes(c, "Bonnet") == 0 and TP.complet(c), c
    t = fl.generer(TP.donnees(), TP.CFG)[1]
    assert all(v == TP.REG.get(n, (3, 3, 3, 3)) for n, v in TP.reglages(t).items())
    assert all(v[3] == 3 for v in TP.reglages(fl.generer(TP.donnees(kind="coupe"), TP.CFG)[1]).values())


@regle("2026-12-26", "« Purge, j'accepte »")
def test_2026_12_26_purge_autres_jeux():
    sql = (RACINE / "sql/bronze/009_purge_autres_jeux.sql").read_text(encoding="utf-8")
    assert "game not in ('hockeynation', 'basketvibe')" in sql and "if n <> 6083 then raise exception" in sql
    assert ("2026-12-26", 6083) in sauvegarde_bronze.PURGES["raw_pages"]
    n = {"n": 100000 - sum(x for _, x in sauvegarde_bronze.PURGES["raw_pages"])}
    with remplace(sauvegarde_bronze, config_rpc=lambda: None, executer=lambda q: (["n"], [(n["n"],)])):
        etat = {"raw_pages": {"count": 100000, "last_id": 100000}}
        assert sauvegarde_bronze.verifier("raw_pages", "bronze.raw_pages", etat)[0]
        n["n"] -= 1  # une ligne de plus que la purge acceptée
        assert not sauvegarde_bronze.verifier("raw_pages", "bronze.raw_pages", etat)[0]


@regle("2026-12-30", "« oui prepare et fait »")
def test_2026_12_30_purge_mensuelle():
    sql = (RACINE / "sql/bronze/014_purge_mensuelle.sql").read_text(encoding="utf-8")
    assert "r.game = 'basketvibe'" in sql and "interval '30 days'" in sql and "(preview|match-tactics)" in sql
    assert "from silver.bv_fixture_api_t t where t.capture_id = r.id" in sql and "r.id <= p_id_max" in sql
    flux = (RACINE / ".github/workflows/sauvegarde.yml").read_text(encoding="utf-8")
    assert 0 < flux.find("git push") < flux.find("--purger")  # jamais avant la sauvegarde poussée


@regle("2026-12-26", "on a aucune piste d amélioration")
def test_2026_12_26_suivi_des_fiches():
    cols = ["fixture_id", "jour", "competition", "opponent", "my_result", "margin", "name", "min", "off", "role", "tir", "agress"]
    noms = ("nom", "minutes", "off", "role", "tir", "agress")
    fiche = {"fichier": "briefs/x.md", "joueurs": [dict(zip(noms, x)) for x in (("Bonnet", 36, 5, 4, 2, 3), ("Richard", 24, 3, 3, 3, 3))]}

    def match(i, adv, *joueurs):
        return [(str(i), "2026-12-06", "league", adv, "W", 5, *j) for j in joueurs]
    suivi, un, deux = ([("Thibault Bonnet", 36.0, 5, 4, 2, a), ("Oscar Richard", 24.0, 3, 3, 3, b)] for a, b in ((3, 3), (1, 3), (1, 1)))
    j = dt.date(2026, 12, 6)
    dic = lambda l: [dict(zip(cols[6:], x)) for x in l]  # noqa: E731
    assert [sf.classer(dic(x), fiche, j) for x in (suivi, un, deux)] == ["suivie", "suivie", "peu suivie"]  # 7 réglages sur 8, puis 6
    ligne = lambda ms: sf.ligne({"suivi_officiels": (cols, [l for m in ms for l in m])}, lambda g, adv, d, jr: None if adv == "Sans" else fiche)  # noqa: E731
    t = ligne([match(1, "Avec", *suivi), match(2, "Sans", ("Thibault Bonnet", 48.0, 5, 4, 2, 3))])
    assert "trop peu pour conclure" in t and "plus de 36 min 1" in t, t
    t = ligne([match(i, "Avec", *suivi) for i in range(10)] + [match(20 + i, "Sans", *suivi) for i in range(10)])
    assert "trop peu pour conclure" not in t, t


def _hn_sans_pro(d):
    return TH.modifier(d, "jeux", lambda l: l.__setitem__(slice(None), [x for x in l if x["equipe"] != "PRO" or x["my_result"]]))


def _hn_vieux(*ecrans, age=48):
    d = TH.charger_frais()
    for e in ecrans:
        d = TH.modifier(d, "divers", TH.vieillir(e, age))
    return d


@regle("2026-12-26", "« fais un que faire logique »")
def test_2026_12_26_hn_exports_utiles_le_jour_meme():
    faire = TH.plan(_hn_vieux("Classement", "Scouting staff", age=300), fait=[])["a_faire"]
    assert not {"Classement", "Scouting staff"} & set(faire), faire
    pro = {"Roster", "Lineups PRO"}
    assert not pro & set(TH.plan(_hn_sans_pro(_hn_vieux(*pro)), fait=[])["a_faire"])
    assert pro <= set(TH.plan(TH.avec_match_pro(_hn_vieux(*pro)), fait=[])["a_faire"])
    d = TH.modifier(TH.charger_frais(), "jeux", lambda l: l.append(TH.match_a_venir("HUA", "2026-11-06T19:45:00", "Mud Sharks")))
    assert "Huaraz Lamas : match à 19:45, saisie avant 18:45" in TH.plan(d, fait=[])["temps1"].split("## 1.")[0]


# ---- 25/12 ----------------------------------------------------------------------------------------------------------------

@regle("2026-12-25", "« il te manque pas quelque chose ?")
def test_2026_12_25_matchs_du_jour_et_des_24_h():
    jour, maint = dt.date(2026, 12, 25), dt.datetime(2026, 12, 25, 22, 0)
    coupe = match_em("c1", "coupe", dt.datetime(2026, 12, 25, 18), "Landis Club", True, "L")
    d = {"etat_match": (EM, [coupe, match_em("v1", "ligue", dt.datetime(2026, 12, 21, 20), "Vieux Club", True, "W")]),
         "scores_joues": (["fixture_id", "my_pts", "opp_pts"], [("c1", 70, 80)]),
         "reglages_joues": (["fixture_id", "name", "min", "off", "role", "tir", "agress"], [("c1", "Thibault Bonnet", 36, 5, 5, 2, 5)])}
    fiche = {"fichier": "briefs/x.md", "joueurs": [{"nom": "Bonnet", "minutes": 36, "off": 5, "role": 4, "tir": 2, "agress": 5}]}
    t = "\n".join(pc.bloc_matchs(d, jour, maint, fiche_de=lambda *_: fiche))
    assert "Landis Club : défaite 70-80" in t and "Bonnet rôle 5 (fiche 4)" in t and "Vieux Club" not in t, t
    L = plan_bv(d, jour, maint).splitlines()
    rang = lambda s: next(i for i, l in enumerate(L) if s in l)  # noqa: E731
    assert rang("Landis Club") < rang("Exports à faire"), L[:12]


@regle("2026-12-25", "« pk tous les jours finances ?")
def test_2026_12_25_finances_une_fois_par_semaine():
    """Mardi 22/12 : Finances de 3 jours (dimanche 20/12 après 04:00) pas demandée, dans la ligne « Exports à faire » du plan court ;
    capture d'avant le dimanche 04:00 : demandée."""
    maint = dt.datetime(2026, 12, 22, 23, 0)  # mardi

    def exports(vu):
        d = {"gold.bv_exports_state": exports_state(maint, **{fr.FINANCES: vu})}
        t = plan_bv(d, maint.date(), maint)
        return t.split("Exports à faire", 1)[1].split("\n\n")[0]
    assert "Finances" not in exports(dt.datetime(2026, 12, 20, 5, 0)), exports(dt.datetime(2026, 12, 20, 5, 0))  # 66 h, soit 3 jours
    assert "Finances" in exports(dt.datetime(2026, 12, 19, 23, 0)), exports(dt.datetime(2026, 12, 19, 23, 0))


def _cas_28_12_ok(cas):
    ko = [x[0] for x in cas if not x[1]]
    assert not ko, ko


@regle("2026-12-29", "corrige les points")
def test_2026_12_29_hardwood_points_depenses_jamais_redonnes():
    import test_aujourdhui_hardwood as t
    t.test_points_pas_redonnes_sur_une_capture_perimee()
    t.test_points_places_un_jour_d_avant_pas_redonnes_avant_nouvelle_capture()


@regle("2026-12-29", "lance l'étude")
def test_2026_12_29_hardwood_ce_que_l_etude_trouve_passe_dans_le_plan():
    import test_aujourdhui_hardwood as t
    t.test_ajustement_de_mi_temps_qui_ne_peut_jamais_partir()


@regle("2026-12-28", "pour hardwood, exactement pareil")
def test_2026_12_28_hardwood_une_commande_testee():
    import test_aujourdhui_hardwood as t
    for f in (t.test_tout_est_frais_aucun_export, t.test_base_vide_demande_le_minimum_et_ne_decide_rien,
              t.test_forme_commune_et_le_lien, t.test_quatre_lignes_departs_d_abord, t.test_la_commande_ecrit_le_plan_et_la_fiche):
        f()


@regle("2026-12-29", "« Coder et lancer veille »")
def test_2026_12_29_sixzeroleague_feuilles_de_match():
    import test_aujourdhui_sixzeroleague as t
    t.test_feuille_de_chaque_match_joue_demandee()
    t.test_marche_dit_en_encheres_de_48_h()


@regle("2026-12-29", "« Coder le calendrier »")
def test_2026_12_29_sixzeroleague_calendrier_dans_le_que_faire():
    import test_aujourdhui_sixzeroleague as t
    t.test_calendrier_des_controles_dans_le_que_faire()
    t.test_calendrier_hors_saison_sans_entrainement()


@regle("2026-12-28", "lu comme Six Zero League")
def test_2026_12_28_sixzeroleague_une_commande_testee():
    import test_aujourdhui_sixzeroleague as t
    for f in (t.test_tout_est_frais_aucun_export, t.test_base_vide_demande_le_minimum_et_ne_decide_rien,
              t.test_la_composition_du_prochain_match_est_la_premiere_ligne, t.test_forme_commune_et_le_lien,
              t.test_la_documentation_dit_la_meme_chose_que_le_code, t.test_la_commande_ecrit_le_plan_et_la_fiche):
        f()


@regle("2026-12-28", "« relance teamsoccer, dis-moi quoi exporter")
def test_2026_12_28_teamsoccer_une_commande_testee():
    import test_aujourdhui_teamsoccer as t
    for f in (t.test_tout_frais_aucun_export, t.test_base_videe_par_la_purge, t.test_commande_ecrit_le_plan_et_la_fiche,
              t.test_la_documentation_dit_la_meme_chose_que_le_code):
        f()


@regle("2026-12-28", "une fiche avec tous les changements, toutes les compos")
def test_2026_12_28_teamsoccer_fiche_complete():
    import test_aujourdhui_teamsoccer as t
    import test_fiche_html_teamsoccer as page
    for f in (t.test_fiche_porte_toutes_les_actions, t.test_toutes_les_compos_des_prochains_jours,
              t.test_composition_de_l_amical_avec_les_remplacants, t.test_consignes_differentes_en_rouge_une_par_une,
              page.test_rouge_sur_la_case_seule, page.test_lien_seulement_si_la_page_montre_la_fiche):
        f()


@regle("2026-12-29", "rajoute dans le calendrier, le match engine")
def test_2026_12_29_teamsoccer_moteur_au_calendrier():
    import test_aujourdhui_teamsoccer as t
    t.test_moteur_de_match_au_calendrier()


@regle("2026-12-30", "Crée la tâche planifiée « Team Soccer plan du jour »")
def test_2026_12_30_teamsoccer_tache_planifiee():
    import yaml
    t = yaml.safe_load((Path(__file__).resolve().parent.parent / "docs/attentes/taches.yaml").read_text(encoding="utf-8"))["teamsoccer"]
    assert t["heure"] == "00:41" and t["jours"] == "tous" and t["creee"] not in (False, None), t


@regle("2026-12-29", "demain je dois faire quoi")
def test_2026_12_29_teamsoccer_demain_et_routines():
    import test_aujourdhui_teamsoccer as t
    for f in (t.test_demain_annonce_les_matchs_et_les_routines, t.test_transferts_chaque_jour_et_gymnase_le_jeudi,
              t.test_achat_declare_pas_repropose_et_page_introuvable_pas_redemandee,
              t.test_centre_de_haute_performance_detaille_dans_la_fiche,
              t.test_declarations_de_stade_et_d_entraineur, t.test_un_appel_team_finances_ne_vaut_pas_releve):
        f()


@regle("2026-12-29", "les compos à 1 ou 2 jours maximum")
def test_2026_12_29_teamsoccer_deux_jours_consolation_formation_places():
    import test_aujourdhui_teamsoccer as t
    for f in (t.test_pas_de_composition_a_plus_de_deux_jours, t.test_une_section_de_couleur_par_competition,
              t.test_un_seul_renfort_de_formation_par_serie_de_defaites, t.test_argent_libre_va_au_stade_rentable):
        f()


@regle("2026-12-29", "donne-moi dans le même ordre que l'export")
def test_2026_12_29_teamsoccer_ordre_couleurs_argent():
    import test_aujourdhui_teamsoccer as t
    for f in (t.test_gymnase_dans_l_ordre_de_l_ecran, t.test_une_section_de_couleur_par_competition,
              t.test_argent_jeunes_et_recrutement_dans_la_fiche, t.test_entraineur_monte_avec_l_argent_libre,
              t.test_un_seul_renfort_de_formation_par_serie_de_defaites, t.test_pas_de_composition_a_plus_de_deux_jours,
              t.test_jeune_qui_depasse_nettement_le_remplacant_on_le_monte, t.test_argent_libre_va_au_stade_rentable,
              t.test_amical_a_venir_la_ligne_et_la_fiche_disent_le_meme_onze, t.test_un_joueur_en_vente_ne_s_entraine_plus,
              t.test_haute_performance_seulement_avec_des_tsc_et_avec_accord):
        f()


@regle("2026-12-28", "« Corrige moteur-versions.yaml")
def test_2026_12_28_v6_dans_tous_les_matchs():
    import test_moteur_versions as t
    _cas_28_12_ok(t.cas())


@regle("2026-12-28", "« Zone : écris")
def test_2026_12_28_zone_pas_assez_de_tirs():
    import test_fiche_ligue_basketvibe as t
    _cas_28_12_ok(t.cas_zone_pas_assez_de_tirs())


@regle("2026-12-28", "« J'espère que ça n'arrivera plus jamais")
def test_2026_12_28_jamais_plus_de_36_min_en_ligue():
    import test_preset_ligue_basketvibe as t
    cas = [n for n in t.cas() if "36 min" in n[0] or "coupe sans fatigue" in n[0]]
    assert len(cas) >= 9
    _cas_28_12_ok(cas)


@regle("2026-12-28", "« Tu regardes plusieurs matchs de cette équipe")
def test_2026_12_28_defense_adverse_sur_deux_saisons_et_export_demande():
    import test_etat_jour as te
    import test_neutralisation_basketvibe as t
    for f in (t.test_deux_saisons_moyennes_separees, t.test_lire_deux_saisons, t.test_match_sans_repere_compte_par_la_moyenne_de_la_ligue,
              t.test_temoin_et_verdict, t.test_anticipation_plan_b_applique_si_neutralise_plus):
        f()
    _cas_28_12_ok(te.cas_matchs_adversaire_28())


@regle("2026-12-28", "« Match de ligue : box : ne la demande")
def test_2026_12_28_box_de_ligue_seulement_si_match_joue():
    import test_aujourdhui as t
    _cas_28_12_ok(x for x in t.cas_etape5a() if x[0].startswith("box :"))


@regle("2026-12-28", "« Transferts dans le plan : un tableau")
def test_2026_12_28_tableau_transferts():
    import test_table_transferts as t
    _cas_28_12_ok(x for x in t.cas() if "police" not in x[0].lower() and "verdict" not in x[0].lower())


@regle("2026-12-28", "« Transferts : affiche le verdict de la police.")
def test_2026_12_28_verdict_police_sans_enchere():
    import test_table_transferts as t
    _cas_28_12_ok(x for x in t.cas() if "police" in x[0].lower() or "verdict" in x[0].lower())


@regle("2026-12-28", "« Tu dois connaître les meilleurs joueurs")
def test_2026_12_28_meilleurs_renforts_nommes():
    import test_reponse_finale as tr
    import test_table_transferts as t
    _cas_28_12_ok(t.cas_renforts())
    _cas_28_12_ok(x for x in tr.cas() if x[0].startswith("les renforts trop chers"))  # 30/12 : plus dans la réponse


@regle("2026-12-28", "« Réponse finale du plan : le tableau")
def test_2026_12_28_reponse_finale_un_tableau():
    import test_reponse_finale as t
    _cas_28_12_ok(t.cas())


@regle("2026-12-28", "« Déplace le passage quotidien BasketVibe")
def test_2026_12_28_passage_a_00h01_liste_seule():
    import test_exports_prochain_passage as te
    import test_passage_quotidien as tp
    _cas_28_12_ok(x for x in tp.cas_exports_dabord() if x[0].startswith(("00:01", "« fait »", "passage sans liste_seule")))
    _cas_28_12_ok(te.cas_liste_seule())


@regle("2026-12-28", "« Change toutes les copies de 10:40")
def test_2026_12_28_une_seule_heure_de_passage():
    import regles_extraire as rx
    import test_regles_copies as tc
    assert rx.r_passage_heure()[0] == ["00:01"] and rx.r_creneau()[0] == ["23:46-00:36"]
    tc.cas_valeurs_du_code()  # docs/regles.yaml = code (heure du passage et créneau) ; lève AssertionError sinon
    tc.cas_copies_actives()   # aucune copie de l'heure qui diverge dans le dépôt (motif « passage de HH:MM »)


@regle("2026-12-28", "« Les fichiers portent la date de Paris")
def test_2026_12_28_date_de_paris_pas_utc():
    import test_heure_paris as th
    ko = [nom for nom, obtenu, attendu in th.CAS if nom.startswith(("aujourdhui", "hiver 00:01", "été 00:01", "aucune lecture")) and obtenu != attendu]
    assert not ko, ko


@regle("2026-12-25", "« pk tu me redonnes tjrs les scouts »")
def test_2026_12_25_hn_scout_place_pas_redonne():
    d = TH.charger_frais()
    d["scouts"] = (["scout", "nb_total"], [["A", 2]])
    d["cibles"] = (["scout", "categorie", "rang", "joueur", "poste", "nation", "rapports"], [("A", "B poste", 1, "Un", "C", "Norway", 0)])
    d = TH.ajoute_divers(d, "mission", {"scout": "A", "day": "2026-11-05"})
    d = TH.ajoute_divers(d, "news", {"quand": "2026-11-06T09:00:00", "type": "scoute", "joueur": "Autre", "scout": "A"})
    assert TH.lignes_table(TH.plan(copy.deepcopy(d), fait=[])["que_faire"], "Scout |")  # libéré par les News : une cible
    p = TH.plan(d, fait=["- 11:00 — scouts faits (déclaré par l'utilisateur)."])
    assert [l[2] for l in TH.lignes_table(p["que_faire"], "Scout |")] == ["—"] and not TH.lignes_table(p["temps1"], "Scout |")  # plus rien à placer


# ---- 23/12 ----------------------------------------------------------------------------------------------------------------

@regle("2026-12-23", "« Le news, c'est le plus important")
def test_2026_12_23_hn_news_apres_la_parution_de_9_h():
    def demandees(releve):
        d = TH.modifier(TH.charger(), "divers", lambda l: l.__setitem__(slice(None), [x for x in l if "News du club" not in x["v"]]))
        d = TH.ajoute_divers(d, "export", {"age_h": 3, "ecran": "News du club", "ordre": 15, "statut": "🟩 à jour", "pour_quoi": "x",
                                           "dernier_paris": releve})
        d["maintenant"] = dt.datetime(2026, 11, 6, 11, 27)
        return any("News du club" in x[1] for x in hn.bloc_exports(d, [], TH.JOUR, hn.lignes(d, "jeux"))[0])
    assert demandees("2026-11-06T08:02:00") and not demandees("2026-11-06T09:05:00")


@regle("2026-12-23", "« Comment ça à corriger »")
def test_2026_12_23_hn_training_seulement_apres_un_changement():
    """La partie Scouting staff est remplacée par la règle du 26/12 (« fais un que faire logique »)."""
    d = _hn_vieux("Training (journal)", age=30)
    assert "Training (journal)" not in TH.plan(d, fait=[])["a_faire"]
    fait = TH.FAIT + ["- [23:00 utc] entraînement modifié : nouveaux choix saisis"]
    assert "Training" in hn.bloc_exports(TH.charger(), fait, TH.JOUR, hn.lignes(TH.charger(), "jeux"))[1]


@regle("2026-12-23", "« Ça ne devrait être qu'une »", partiel="l'arrêt de la tâche scouts est hors du dépôt")
def test_2026_12_23_hn_cible_et_suivante_draft_devant():
    d = TH.charger_frais()
    d["scouts"] = (["scout", "nb_total"], [["A", 2]])
    d["cibles"] = (["scout", "categorie", "rang", "joueur", "poste", "nation", "rapports"],
                   [["A", "A poste + nation", 1, "Un Proche", "C", "Norway", 0], ["A", "C nation", 40, "Draft Voulu", "LD", "Norway", 0]])
    s = hn.bloc_scouts(d, [])[0]
    assert s[1].endswith("Un Proche") and s[-1].endswith("Draft Voulu"), s
    d["priorite"] = ["draft voulu"]
    s = hn.bloc_scouts(d, [])[0]
    assert s[1].endswith("Draft Voulu") and s[-1].endswith("Un Proche"), s
    p = TH.plan(d, fait=[])  # un seul plan : scouts dans le que-faire, suivante dans le détail
    assert "Draft Voulu" in p["que_faire"] and "Un Proche" in p["temps2"]


@regle("2026-12-23", "Plus de mails « Run failed »", partiel="contrôler le run après un push reste une consigne de session")
def test_2026_12_23_fusion_sans_faux_echec():
    assert TW.jouer(True, True) == (True, True)  # main déjà à jour, branche supprimée : pas d'échec, donc pas de mail


# ---- 27/12 et 28/12 Hockey Nation -----------------------------------------------------------------------------------------

def _tous_ok(cas):
    ko = [n for n, ok in cas if not ok]
    assert not ko, ko


@regle("2026-12-27", "« c'est une nouvelle saison")
def test_2026_12_27_nouvelle_saison_redemande_les_effectifs():
    _tous_ok(TH.nouvelle_saison())


@regle("2026-12-28", "« Les réglages pour mon équipe")
def test_2026_12_28_amical_reglages_de_ligue():
    import yaml
    assert not yaml.safe_load(TF.YAML_REEL.read_text(encoding="utf-8")).get("tests_en_pause")  # jamais en pause sans son accord
    _tous_ok(TF.cas_reglages_reels())
    _tous_ok((c[0], c[1]) for c in TF.cas_test_tireurs())


@regle("2026-12-28", "« Comment tu as choisi off. focus")
def test_2026_12_28_reglages_calcules():
    import test_calcul_reglages_basketvibe as TC
    _tous_ok((c[0], c[1]) for c in [*TC.cas(), *TC.cas_fiche(), *TC.cas_releve()])


@regle("2026-12-28", "« Pourquoi la défense tout à 3")
def test_2026_12_28_deux_tests_en_amical():
    import test_calcul_reglages_basketvibe as TC
    _tous_ok((c[0], c[1]) for c in [*TC.cas_defense(), *TF.cas_test_defense()])


@regle("2026-12-28", "« oui ok jusqu'à 1 680 000 »")
def test_2026_12_28_renfort_majeur():
    _tous_ok(TE.cas_renfort_majeur())


@regle("2026-12-28", "« Tu dois apprendre des choses")
def test_2026_12_28_mesures_chaque_jour():
    import test_previsions_basketvibe as TP
    TP.test_mesures_appris()
    TP.test_mesures_du_lundi()


@regle("2026-12-28", "« Pourquoi on revient à 0 à chaque saison")
def test_2026_12_28_adversaire_saison_precedente():
    import volume_tirs_basketvibe as vt
    vus = []
    vt.lire_tirs("Adv", "2026-12-28", lambda q: vus.append(q) or [])
    vt.lire_volumes("Adv", "2026-12-28", lambda q: vus.append(q) or [])
    assert len(vus) == 2 and not any("season_id" in q for q in vus), vus  # plus aucun filtre de saison
    assert all(f"rang <= {vt.charger_fenetre()['matchs_max']}" in q for q in vus)


@regle("2026-12-28", "« Toutes les autres équipes se sont renforcées")
def test_2026_12_28_prix_par_note_voisine():
    _tous_ok(TE.cas_prix_cinq())


@regle("2026-12-28", "« Quid du scouting")
def test_2026_12_28_scouting_nouvelle_saison():
    _tous_ok(TH.scouting_nouvelle_saison())


@regle("2026-12-28", "« En début de saison tu dois me faire une fiche")
def test_2026_12_28_fiche_de_saison():
    _tous_ok(TH.fiche_de_saison())


@regle("2026-12-28", "« Laisser partir à 30 ans")
def test_2026_12_28_depart_a_30_ans():
    import projection_hockeynation as ph
    R = ph.reglages()
    j = lambda age, fin: {"nom": "X Y", "equipe": "PRO", "age": age, "poste": "C", "postes": ["C"], "note": 70, "pot_max": 70, "fin_de_contrat": fin}  # noqa: E731
    assert R["age_depart"] == 30
    assert ph.a_n(j(29, True), 1, R) is None and ph.a_n(j(29, False), 1, R) and ph.a_n(j(28, True), 1, R)


@regle("2026-12-28", "« Si on n'a pas des jeunes qui font l'affaire")
def test_2026_12_28_veteran_garde_faute_de_jeune():
    import projection_hockeynation as ph
    R = ph.reglages()
    j = lambda nom, eq, age, note, pot, fin=False: {"nom": f"X {nom}", "equipe": eq, "age": age, "poste": "G", "postes": ["G"], "note": note, "pot_max": pot, "fin_de_contrat": fin}  # noqa: E731
    for note_jeune, attendu in ((50, ["Vieux"]), (66, [])):
        js = [j("Vieux", "PRO", 31, 73, 73, True), j("Titulaire", "PRO", 25, 70, 70), j("Jeune", "FRM", 25, note_jeune, note_jeune)]
        garde = ph.a_garder([ph.annee(js, n, R) for n in range(2)], js, R)
        assert [ph.court(v) for v, _ in garde] == attendu
    assert ph.a_prolonger([j("Nul", "PRO", 21, 47, 58, True)], R) == ([], [])


@regle("2026-12-28", "« recalcule toutes les lignes avec l'effectif actuel")
def test_2026_12_28_compo_pro_recalculee():
    import test_fiche_tactique_hockeynation as TFH
    _tous_ok(TFH.recalcul_pro())


@regle("2026-12-28", "« Décisions n'est plus aucune par défaut »")
def test_2026_12_28_decisions_comparees():
    _tous_ok(TH.decisions_28_12())


@regle("2026-12-28", "« En début de saison tu dois me demander chaque jour les négociations")
def test_2026_12_28_negociations_chaque_jour():
    _tous_ok(TH.negociations_28_12())


@regle("2026-12-29", "« Qu'est-ce qu'il s'est passé")
def test_2026_12_29_que_faire_de_debut_de_saison():
    import test_debut_saison_hockeynation as tds  # noqa: F401  (le module s'arrête en échec si un cas est faux)


@regle("2026-12-29", "« Wimmer n'est pas éligible")
def test_2026_12_29_coachs_eligibles_frenzy_et_huaraz():
    import decisions_hockeynation as dh
    import test_debut_saison_hockeynation as tds  # noqa: F401  (Frenzy sans relève, tableau Huaraz)
    assert not dh.eligible({"rating": 65, "xp": 10}, "U21")


@regle("2026-12-29", "« Tu m'as rien dit pour les recrues")
def test_2026_12_29_recrues_age_des_coachs_et_choix():
    import test_debut_saison_hockeynation as tds  # noqa: F401  (le module s'arrête en échec si un cas est faux)


@regle("2026-12-29", "« Corriger ta grossière erreur")
def test_2026_12_29_offres_refusees_dites():
    import test_debut_saison_hockeynation as tds  # noqa: F401  (le module s'arrête en échec si un cas est faux)


@regle("2026-12-29", "« Redonne moi les exports propres")
def test_2026_12_29_exports_d_abord_en_tableau():
    import debut_saison_hockeynation as ds
    t = ds.tableau_exports(["Roster", "Free Agent Center"], {}, {"next_event": "frenzy", "next_event_paris": "2026-12-29T21:00:00"}, dt.datetime(2026, 12, 29, 0, 11))
    assert t[0] == "## Exports à faire" and t[4] == "| Free Agent Center | tes offres et les places libres | **29/12 20:00** | — |", t


@regle("2026-12-28", "« Tu dois coder tout ça")
def test_2026_12_28_routine_debut_de_saison():
    import test_debut_saison_hockeynation as tds  # noqa: F401  (le module s'arrête en échec si un cas est faux)


@regle("2026-12-28", "« Quand tu me donnes les recrues à voir")
def test_2026_12_28_numero_de_draft():
    import debut_saison_hockeynation as ds
    import aujourdhui_hockeynation as hn
    t = "\n".join(hn.tableau_scouts([{"scout": "S", "reste": None, "cibles": [{"rang": 12, "joueur": "X", "poste": "C"}]}]))
    assert "n° 12 X" in t and ds


@regle("2026-12-28", "« Affiche le que-faire tel quel")
def test_2026_12_28_que_faire_tel_quel():
    _tous_ok(TH.rendu_28_12())


# ---- 22/12 Hockey Nation --------------------------------------------------------------------------------------------------

L_DRAFT = lambda score, rang, pot="1-2", txt="SHO+PAS / -DEF", motif=None: (score, rang, f"r{rang}", "LW", 1.0, pot, txt, motif)  # noqa: E731


def _essai(nom):
    return json.loads((ICI / "jeu_essai" / nom).read_text(encoding="utf-8"))


def _joueur_hn(nom, eq, poste, age=25, note=60, postes=None, elc=False, **k):
    return {"nom": nom, "equipe": eq, "age": age, "poste": poste, "postes": postes or [poste], "note": note, "elc": elc,
            "forts": ["SHO", "PAS"], "faible": "DEF", **k}


DECISIONS_HN = {"partent": ["Vieux Blednov"], "monte_pro": [], "monte_plus_tard": ["Frm Koukal"], "a_verifier": ["Frm Jeune"],
                "vers_u21": ["Frm Jeune"], "farm": ["U Farm"], "liberes": ["Frm Libre"], "import": "Imp Ok"}
JOUEURS_HN = [_joueur_hn("Vieux Blednov", "PRO", "RW"), _joueur_hn("Pro C1", "PRO", "C"), _joueur_hn("Pro R1", "PRO", "RW"),
              _joueur_hn("Frm Koukal", "FRM", "LD"), _joueur_hn("Frm Jeune", "FRM", "RW", age=18, elc=True), _joueur_hn("Frm Libre", "FRM", "C"),
              _joueur_hn("U Farm", "U21", "LW", age=21), _joueur_hn("U Sort", "U21", "LW", age=21), _joueur_hn("Junior Sort", "U17", "C", age=17),
              _joueur_hn("Nde", "U17", "RD", age=17, nde=True), _joueur_hn("U Vieux", "U21", "RD", age=21)]


@regle("2026-12-22", "« il joue chez moi on s'enfout")
def test_2026_12_22_hn_draft_sans_club_d_origine():
    e = _essai("hn_draft_s27.json")["entrees"]
    texte = json.dumps(e, ensure_ascii=False).lower()
    assert not re.search(r"\"(club|equipe|team|origine)\"", texte)  # le score ne reçoit pas le club d'origine
    j = lambda nom, ppm, bas, haut: [5, nom, "RD", ppm, bas, haut, None]  # noqa: E731
    s = {l[2]: l[0] for l in dsh.lignes_de([j("Fort", 2.0, 80, 95), j("Faible", 0.2, 40, 50)], {"RD": 3})}
    assert s["Fort"] > s["Faible"], s  # statistiques et potentiel ordonnent


@regle("2026-12-22", "« il faut garder en tête que tu dois faire ça", partiel="aucun déclencheur de fin de saison : la commande se lance à la main")
def test_2026_12_22_hn_point_d_intersaison_complet():
    assert set(fsh.SQUELETTE) >= {"partent", "monte_pro", "vers_u21", "farm", "liberes", "import", "draft", "echeance_draft"}
    md = fsh.assembler(29, "## Actions\n\nx\n", "## Contrats\n\ny\n", "# C\n\n## PRO\n\n| Poste | 1 |\n|---|---|\n| C | 🟩 A |\n", {"8": ["A RD (1)"]}, "Lamb", "")
    assert all(x in md for x in ("Actions", "Contrats", "Équipe PRO", "n° 8", "Lamb")), md


@regle("2026-12-22", "« Je ne veux pas prolonger Blednov")
def test_2026_12_22_hn_trou_comble_par_un_joueur_forme():
    r = ih.composer(JOUEURS_HN, DECISIONS_HN)
    assert any("U Vieux" in e for e in ih.trous_evitables(r, JOUEURS_HN, DECISIONS_HN))  # RD formé au club disponible pour le trou FRM
    assert not any("Vieux Blednov" in [x["nom"] for v in r[e]["postes"].values() for x in v] for e in ih.EQUIPES)


@regle("2026-12-22", "regardes autour de mon pick les meilleurs choix")
def test_2026_12_22_hn_cibles_autour_du_rang():
    p = dsh.par_choix([L_DRAFT(90, 1), L_DRAFT(85, 13), L_DRAFT(80, 20), L_DRAFT(70, 32), L_DRAFT(60, 58), L_DRAFT(50, 76)], (8, 28, 48))
    assert [[l[1] for l in p[c]] for c in (8, 28, 48)] == [[1, 13, 20], [32, 58, 76], [58, 76]], p


@regle("2026-12-22", "« oublie les échanges, c'est moi qui te propose »")
def test_2026_12_22_hn_aucun_echange_propose():
    for d in (TH.charger(), TH.avec_match_pro(_hn_vieux("Roster", "Lineups PRO"))):
        p = TH.plan(d, fait=[])
        t = " ".join(p[k] for k in ("temps1", "temps2", "que_faire")).lower()
        assert not re.search(r"propose[rz]? (un |cet )?échange|\btrades?\b|\béchange(r)? .+ contre\b", t), re.findall(r".{40}échange.{40}", t)
    neuf = fsh.actions({**fsh.SQUELETTE, "partent": ["Blednov"], "farm": ["Roponen"]}, []).lower()
    assert "échange" not in neuf, neuf


@regle("2026-12-22", "L'endurance décide du rôle", partiel="seuils d'endurance des lignes 3 et 4 et profils : « à appliquer après validation »")
def test_2026_12_22_hn_talents_du_poste_et_endurance():
    assert dsh.ecarte("RD", ["SKA", "DSC"], "DEF") and not dsh.ecarte("RD", ["SKA", "CHK"], "PAS")
    grille = {r[0]: r[-1] for r in rh.ROLES} if hasattr(rh, "ROLES") else {}
    seuils = [v for v in grille.values() if v is not None]
    assert seuils and grille[next(iter(k for k in grille if k.startswith("Attaque 1")))] > grille[next(iter(k for k in grille if k.startswith("Attaque 2")))], grille


@regle("2026-12-22", "« FRM U21 et U17 on ait exactement le nombre de joueurs")
def test_2026_12_22_hn_vingt_places_par_equipe():
    assert ih.QUOTA == {"C": 4, "LW": 4, "RW": 4, "LD": 3, "RD": 3, "G": 2}
    plein = JOUEURS_HN + [_joueur_hn(f"U C{i}", "U21", "C", age=19, note=50 + i) for i in range(6)]
    r = ih.composer(plein, DECISIONS_HN)
    for e in ih.EQUIPES:
        assert sum(len(v) for v in r[e]["postes"].values()) + sum(r[e]["vides"].values()) == 20, e
        assert all(len(r[e]["postes"][p]) <= n for p, n in ih.QUOTA.items()), e
    assert len([n for n in r["U21"]["surplus"] if n.startswith("U C")]) == 2, r["U21"]  # surplus nommé


@regle("2026-12-22", "« Les joueurs en FRM peuvent être montés que la prochaine saison")
def test_2026_12_22_hn_frm_ni_monte_ni_libere_trop_tot():
    base = [j for j in JOUEURS_HN]
    assert ih.erreurs(base, DECISIONS_HN) == []
    assert ih.erreurs(base, {**DECISIONS_HN, "monte_pro": ["Frm Koukal"]})
    assert ih.erreurs(base + [_joueur_hn("Frm Petit", "FRM", "C", age=22)], {**DECISIONS_HN, "liberes": ["Frm Petit"]})


@regle("2026-12-22", "« Il ne faut pas limiter la place mais son potentiel »")
def test_2026_12_22_hn_gros_potentiel_au_rang_99():
    assert [l[1] for l in dsh.ordre([L_DRAFT(80, 5, "50-70"), L_DRAFT(40, 99, "60-95"), L_DRAFT(90, 2, "60-99", motif="faible SHO")])] == [99, 5]


@regle("2026-12-22", "« Mieux de ne pas garder vide »")
def test_2026_12_22_hn_lineup_complete_avant_le_potentiel():
    r = ih.composer(JOUEURS_HN, DECISIONS_HN)
    assert "Nde" in [x["nom"] for x in r["U21"]["postes"]["RD"]]  # U17 non draftable monté
    d = {**DECISIONS_HN, "farm": ["U Farm", "U Vieux"]}
    r = ih.composer(JOUEURS_HN, d)
    assert "U Vieux" in [x["nom"] for x in r["FRM"]["postes"]["RD"]] and not any("RD" in e for e in ih.trous_evitables(r, JOUEURS_HN, d))


@regle("2026-12-22", "La liste se donne par choix (3 cibles chacun)")
def test_2026_12_22_hn_trois_cibles_par_choix():
    draft = dsh.proposer(_essai("hn_draft_s27.json")["entrees"], True)
    assert draft and all(len(c) == 3 for c in draft.values()), draft
    assert "| n° 8 | A RD (1) | B LW (24) |" in fsh.assembler(29, "", "", "# C\n\n## PRO\n\n| C | A |\n", {"8": ["A RD (1)", "B LW (24)"]}, "", "")


@regle("2026-12-22", "Compositions en tableaux colorés avec légende")
def test_2026_12_22_hn_couleurs_des_compositions():
    assert [ih.couleur(18, 95), ih.couleur(26, 95), ih.couleur(21, 61)] == ["🟦", "🟩", "🟥"]
    md = fsh.assembler(29, "", "", "# C\n\n## PRO\n\n| Poste | 1 |\n|---|---|\n| C | 🟩 A |\n", {}, "", "")
    assert "🟦" in md and "🟥" in md, md  # légende


@regle("2026-12-22", "Afficher le rang de chaque cible")
def test_2026_12_22_hn_rang_affiche_et_cible_apres_notre_numero():
    draft = dsh.proposer(_essai("hn_draft_s27.json")["entrees"], True)
    for n, cibles in draft.items():
        rangs = [int(re.search(r"\((\d+)\)$", c).group(1)) for c in cibles]
        assert any(r > int(n) for r in rangs), (n, cibles)


@regle("2026-12-22", "« Deux en dessous et un juste au-dessus")
def test_2026_12_22_hn_une_seule_cible_avant():
    p = dsh.par_choix([L_DRAFT(100 - r, r) for r in range(1, 60)], (28,))[28]
    rangs = [l[1] for l in p]
    assert len([r for r in rangs if r < 32]) <= 1 and len([r for r in rangs if r >= 32]) >= 2, rangs


@regle("2026-12-22", "Ajouter « star en devenir »")
def test_2026_12_22_hn_star_en_devenir_violette():
    assert [ih.couleur(a, 95) for a in (22, 23, 25, 26)] == ["🟦", "🟪", "🟪", "🟩"]


@regle("2026-12-22", "Un joueur nettement meilleur classé plus loin")
def test_2026_12_22_hn_cible_jusqu_a_30_rangs_apres():
    base = [L_DRAFT(50, 5), L_DRAFT(40, 13), L_DRAFT(30, 14)]
    pris = lambda rang: rang in [l[1] for l in dsh.par_choix([L_DRAFT(99, rang)] + base, (8,))[8]]  # noqa: E731
    assert pris(38) and not pris(39)


@regle("2026-12-22", "« Avoir en cible 1 tous les joueurs qu'on veut")
def test_2026_12_22_hn_cible_1_differente_par_choix():
    draft = dsh.proposer(_essai("hn_draft_s27.json")["entrees"], True)
    une = [c[0] for c in draft.values()]
    assert len(set(une)) == len(une), une
    assert dsh.verifier({"8": ["A RD (1)", "B LW (24)"], "28": ["A RD (1)", "E LW (57)"]})  # même cible 1 : refusé


@regle("2026-12-22", "« Les changements de roster qu'au début de saison »")
def test_2026_12_22_hn_montees_au_debut_de_saison():
    t = fsh.actions({**fsh.SQUELETTE, "monte_pro": ["Arnold"], "farm": ["Roponen"]}, [])
    avant, apres = t.split("Au début")
    assert "Arnold" in apres and "Arnold" not in avant and "Roponen" in avant, t


@regle("2026-12-22", "« C'est dans des règles à coder pour la prochaine fois »")
def test_2026_12_22_hn_liste_controlee_par_le_code():
    assert dsh.verifier({"8": ["A RD (1)", "B LW (24)"], "28": ["C LD (46)", "E LW (57)"], "48": ["N G (95)", "C LD (46)"]}) == []
    assert len(dsh.verifier({"8": ["A RW (1)"], "28": ["A RW (1)", "C LW (46)"], "48": ["C LW (46)", "A RW (1)"]})) >= 3


@regle("2026-12-22", "« On garde les changements de lineup pour la prochaine saison")
def test_2026_12_22_hn_pas_de_lineup_pro_saison_finie():
    def annonce(d):  # lineup PRO en défaut : fiche annoncée tant qu'un match PRO reste à jouer, jamais ensuite
        p = TH.plan(TH.ajoute_divers(d, "case", {"controle": "vide"}), fait=[])
        return "Saisis la lineup PRO" in p["temps2"] or "Fiche PRO à venir" in p["temps2"]
    assert annonce(TH.charger_frais()) and not annonce(_hn_sans_pro(TH.charger_frais()))


@regle("2026-12-22", "« Faire la commande unique »")
def test_2026_12_22_hn_commande_unique():
    lances = []

    class Faux:
        LEGENDE = ""
        lire = lambda self: []  # noqa: E731
        executer = lambda self, q: ([], [])  # noqa: E731
        proposer = lambda self, *a, **k: {"partent": ["A"]} if len(a) == 2 and a[1] == [] else {"8": ["X RD (1)"]}  # noqa: E731
        proposer_import = lambda self, d: "Lamb"  # noqa: E731
        composer = lambda self, *a: {"U21": {"vides": {"G": 0}}}  # noqa: E731
        verifier = lambda self, d: []  # noqa: E731

    pages = []
    with tempfile.TemporaryDirectory() as t, contextlib.redirect_stdout(io.StringIO()):
        t = Path(t)
        (t / "intersaison-s29.json").write_text(json.dumps(fsh.SQUELETTE), encoding="utf-8")
        (t / f"{dt.date.today().isoformat()}-tactique-pro.md").write_text("x", encoding="utf-8")
        with remplace(fsh, HN=t, BRIEFS=t, RACINE=t, _module=lambda nom: Faux(), page=lambda *a: pages.append(a),
                      lancer=lambda *a: lances.append(a[0]) or subprocess.CompletedProcess(a, 0, "", "")), remplace(sys, argv=["x", "29"]):
            fsh.main()
    assert any(n.startswith("test_") for n in lances) and "intersaison_hockeynation.py" in lances and "roles_hockeynation.py" in lances, lances
    assert pages, "aucune page"


@regle("2026-12-22", "« Tu dois tout coder pour qu'on fasse le même import")
def test_2026_12_22_hn_memes_donnees_meme_resultat():
    e = _essai("hn_draft_s27.json")
    assert (dsh.proposer(e["entrees"], True), dsh.proposer_import(e["entrees"])) == (e["draft"], e["import"])
    x = _essai("hn_effectif_s27.json")
    o = ih.proposer(x["joueurs"], x["signes"])
    assert all(sorted(o[k]) == sorted(v) for k, v in x["attendu"].items()), o


@regle("2026-12-22", "« Code aussi les actions et les contrats »")
def test_2026_12_22_hn_actions_non_saisies_et_contrats():
    d = {**fsh.SQUELETTE, "partent": ["Blednov"], "farm": ["Roponen", "Daněk"], "saisi": {"farm": ["Daněk"], "partent": ["Blednov"]}}
    fins = [("Slava Blednov", 33, 74, 4370000, None, None), ("Ed Libre", 27, 60, 800000, None, None)]
    a = fsh.actions(d, fins)
    assert "Roponen" in a and "Daněk" not in a and "Blednov" not in a and "prolongation de Ed Libre" in a, a
    assert "marge 4,09 M" in fsh.contrats(fins, d, (57900000, 50884000, 22, 2925000, 4091000), 28)


# ---- 22/12 BasketVibe -----------------------------------------------------------------------------------------------------

@regle("2026-12-22", "« Réactiver les amicaux »")
def test_2026_12_22_amicaux_dans_le_plan():
    assert ACTIF_REEL() is True
    maint = dt.datetime(2026, 12, 22, 10, 40)
    d = {"etat_match": (EM, [match_em("a1", "amical", dt.datetime(2026, 12, 23, 8), "Adv B")])}
    l = [x for x in pc.matchs_24h(d, maint.date(), maint) if "Adv B" in x]
    assert l and "sur demande" not in l[0], l


@regle("2026-12-22", "« Pour la vente, il faut regarder la lineup")
def test_2026_12_22_vente_d_apres_la_rotation():
    f, js = TV.effectif()
    assert [j["nom"] for j in vr.decider(f, js, TV.V)["vendre"]] == ["Joueur 10"]  # onzième, hors des 2 par poste
    assert vr.decider(*TV.effectif(10), TV.V)["vendre"] == []
    f[("j10", "C")] = 58  # utile à un autre poste : gardé, un autre sort
    d = vr.decider(f, js, TV.V)
    assert "Joueur 10" not in [j["nom"] for j in d["vendre"]] and len(d["vendre"]) == 1, d


@regle("2026-12-22", "« Je ne génère rien, moi »",
       partiel="ligne Entraînement sans rapport et alerte 🟥 de la police : le plan écrit encore « python -I pipelines/… »")
def test_2026_12_22_fiche_a_venir_sans_commande():
    maint = dt.datetime(2026, 12, 22, 10, 40)
    d = {"gold.bv_exports_state": exports_state(maint),
         "etat_match": (EM, [match_em("a1", "amical", dt.datetime(2026, 12, 23, 8), "Adv B"),
                             match_em("l1", "ligue", dt.datetime(2026, 12, 23, 9), "Adv A", apercu=maint)])}
    L = pc.matchs_24h(d, maint.date(), maint)
    assert any(pc.FICHE_A_VENIR in l for l in L) and "python" not in "\n".join(L), L


@regle("2026-12-22", "« Les remplaçants sont des jeunes à fort potentiel")
def test_2026_12_22_achat_ne_sort_jamais_un_jeune():
    libre = ej.gain_cinq_reel(AC.FITS, AC.AGES, "PG", 60.4, 0)[1]
    sorti = ej.gain_cinq_reel(AC.FITS, AC.AGES, "PG", 60.4, 21)[1]
    assert sorti not in (None, "Bourdon") and AC.AGES[sorti] > 21 and libre is not None, (libre, sorti)


@regle("2026-12-22", "« Pourquoi tu changes encore une fiche")
def test_2026_12_22_fiche_gardee_si_seul_l_ordre_des_quarts_change():
    texte = fa.generer(TF.charger("benyo-30-11-1155"), TF.CFG)[1]
    l = texte.splitlines()
    i, j = (next(k for k, x in enumerate(l) if x.startswith(f"| {q} |")) for q in ("Q1", "Q2"))
    a = list(l)
    a[i], a[j] = l[j].replace("| Q2 |", "| Q1 |"), l[i].replace("| Q1 |", "| Q2 |")
    a = "\n".join(a).replace("généré le 20", "généré le 21", 1)
    g = fa.garder_ancienne(texte, a)
    assert a.splitlines()[i] != l[i] and g is not None and l[i] in g, g
    assert fa.garder_ancienne(texte, a.replace("| 36 |", "| 24 |", 1)) is None


@regle("2026-12-22", "« Pourquoi 25 % du plafond ?",
       partiel="« toujours la médiane des ventes au plus » : le plafond d'un jeune est le p75 (etat_jour.plafond_jeune)")
def test_2026_12_22_adulte_trois_points_et_capacite_entiere():
    assert O["achat_cinq"]["gain_min"] == 3
    f = lambda g: ej.motif_achat(O, gain_fit=g, age=27)  # noqa: E731
    adulte = lambda m: {"type": "amélioration", "nom": "X", "max": m, "gain": 1}  # noqa: E731
    assert len(jd.trier_offres([adulte(600000.0)], O, 600000.0)) == 1 and jd.trier_offres([adulte(600001.0)], O, 600000.0) == []
    assert f(5.0) == "amélioration" and f(-1.0) is None
    AC.test_futur()  # jeune : gardé seulement s'il entre dans notre cinq à 4 saisons
    assert ej.enchere_max({"median": 950000}, 5000000, 1000) == 950000.0


# ---- 21/12 ----------------------------------------------------------------------------------------------------------------

@regle("2026-12-21", "« Porte de tests avant fusion dans main. »")
def test_2026_12_21_porte_de_tests():
    assert chemin_rapide.hors_chemin(["outputs/basketvibe/x.md", "docs/avancement.md"]) == []
    assert chemin_rapide.hors_chemin(["outputs/x.md", "pipelines/x.py"]) == ["pipelines/x.py"]
    with tempfile.TemporaryDirectory() as t:
        (Path(t) / "pipelines").mkdir()
        (Path(t) / "pipelines" / "test_ko.py").write_text("raise SystemExit(1)\n", encoding="utf-8")
        for connus, code in (({}, 1), ({"test_ko": "raison"}, 0)):
            sortie = io.StringIO()
            with remplace(porte_tests, RACINE=Path(t), rouges_connus=lambda c=connus: c), contextlib.redirect_stdout(sortie), \
                    remplace(porte_tests.os, environ={k: v for k, v in porte_tests.os.environ.items() if k != "GITHUB_STEP_SUMMARY"}):
                assert porte_tests.main([]) == code, sortie.getvalue()
            assert "test_ko" in sortie.getvalue()
    yml = TW.YML.read_text(encoding="utf-8")
    assert "needs.tests.result == 'success'" in yml and "needs.porte.outputs.rapide == 'true'" in yml


@regle("2026-12-21", "« une semaine de charge semble correct »", partiel="la réserve est appliquée en base (gold.finance_health) : seul le rendu est testé")
@regle("2026-12-02", "« L'argent doit servir à acheter des jeunes »", partiel="la réserve est appliquée en base (gold.finance_health) : seul le rendu est testé")
def test_2026_12_21_et_2026_12_02_une_semaine_de_charges():
    A = []
    d = {"gold.finance_health": (["capacite_invest", "charges_periode", "reserve_periodes"], [(1000000, 300000, 1)])}
    auj.ligne_capacite(d, dt.date(2026, 12, 3), lambda *a: A.append(a))
    assert len(A) == 1 and "1 000 000" in A[0][2] and "1 semaine de charges gardée" in A[0][2] and "700 000 avec 2 semaines" in A[0][2], A


@regle("2026-12-21", "« Page du dernier match de ligue joué »")
def test_2026_12_21_page_du_dernier_match_de_ligue():
    maint, ce = dt.datetime(2026, 12, 21, 15, 0), dt.datetime(2026, 12, 20, 20, 0)

    def demandee(**k):
        d = {"gold.bv_exports_state": exports_state(maint), "etat_match": (EM, [
            match_em("j", "ligue", ce, "Adv Joué", True, "W", **k), match_em("v", "ligue", dt.datetime(2026, 12, 22, 20), "Adv Futur", apercu=maint)])}
        return any("Adv Joué" in m["quoi"] for m in fr.verifier(d, maint))
    assert demandee() and demandee(apercu=ce + dt.timedelta(minutes=119))
    assert not demandee(apercu=ce + dt.timedelta(hours=2)) and not demandee(page=ce + dt.timedelta(hours=1))
    assert not demandee(fini=ce - dt.timedelta(hours=1))


@regle("2026-12-21", "« J'veux avoir l'export à faire, c'est la première chose à faire")
def test_2026_12_21_exports_d_abord():
    t = pq.page_exports(dt.date(2026, 12, 21), dt.datetime(2026, 12, 21, 10, 40), ["le Marché (toutes les pages)"], [])
    lignes = [l for l in t.splitlines() if l.startswith("| ") and "| Page |" not in l]
    assert "**1 page à exporter**" in t and len(lignes) == 1 and "Marché" in lignes[0], t
    assert not re.search(r"Composition|Tactique|Transferts|Entraînement|Finances", t), t


@regle("2026-12-21", "« Tu dois vérifier à chaque fois que l'entraînement se passe",
       partiel="« la première ligne » n'est pas codée : la consigne est dans la ligne Entraînement et dans « Exports à faire »")
def test_2026_12_21_entrainement_lu_apres_le_traitement():
    maint = dt.datetime(2026, 12, 21, 10, 40)  # dernier traitement : dimanche 20/12 04:00
    for vu, ferme in ((dt.datetime(2026, 12, 20, 3, 0), True), (dt.datetime(2026, 12, 20, 5, 0), False)):
        d = {"gold.bv_exports_state": exports_state(maint, **{fr.ENTRAINEMENT: vu})}
        assert ("entrainement" in fr.portes_fermees(fr.verifier(d, maint))) is ferme, vu
        with tempfile.TemporaryDirectory() as t:
            assert ("exporte la page Entraînement" in pc.ligne_entrainement(d, maint.date(), maint, base=t)) is ferme, vu
        exports = plan_bv(d, maint.date(), maint).split("Exports à faire", 1)[1].split("\n\n")[0]
        assert ("Entraînement" in exports) is ferme, exports


@regle("2026-12-21", "« Ignorer avant d'avoir su leur potentiel : non",
       partiel="un prospect hors plage de taille est « ignorer » sans test, et un jeune du marché non testé aussi (etat_jour.decisions_achat)")
def test_2026_12_21_non_teste_jamais_ignore():
    with remplace(auj, tests_declares_depuis=lambda *a, **k: {}):
        TJ.sorties(TJ.sans_tests_academie(TA.charger()))
        verdicts = {x["nom"]: x["verdict"] for x in jd.ETAT["academie"]}
        assert verdicts and all(v in ("tester", "ne pas tester") for v in verdicts.values()), verdicts
        with remplace(ej, test_academie_rentable=lambda *a, **k: (False, "test")):
            TJ.sorties(TJ.sans_tests_academie(TA.charger()))
            assert {x["verdict"] for x in jd.ETAT["academie"]} == {"ne pas tester"}, jd.ETAT["academie"]
    assert auj.verdict_prospect({"position": "PG", "age": 17, "height_cm": 185, "test_potentiel": "decent"})[0] == "ignorer"


@regle("2026-12-21", "« Tu testes s'il vaut le coup »")
def test_2026_12_21_test_seulement_s_il_peut_changer_la_decision():
    p = dict(position="PG", age=17, ps_mid=45, **TPr.plat(25))
    ok, raison = ej.test_academie_rentable(p, TPr.donnees(titulaire=70))
    assert not ok and raison.startswith("même High, il ne vaut pas le coup"), raison
    assert not str(ej.test_academie_rentable(dict(p, **TPr.plat(45)), TPr.donnees(titulaire=50))[1]).startswith("même High")


@regle("2026-12-21", "« 17 âge maximum ; ok pour garde-fou")
def test_2026_12_21_age_maximum_et_prospective():
    assert ej.test_academie_rentable(dict(position="PG", age=18, ps_mid=45, **TPr.plat(45)), TPr.donnees()) == (False, "18 ans, maximum 17")
    juger = lambda x, pot, tit: pr.juger(TPr.plat(x), 16, pot, TPr.EGAL, ("T", 26, TPr.plat(tit)), TPr.CFG)  # noqa: E731
    r, m, n = juger(46, 8, 50), juger(50, 10, 90), juger(30, 8, 70)
    assert r["garder"] and r["quand"] in (1, 2, 3, 4), r  # remplace un titulaire dans les 4 ans
    assert m["garder"] and m["monstre"] and m["quand"] is None and TPr.CFG["monstre_ps"] == 70, m
    assert not n["garder"], n


@regle("2026-12-21", "« Il faudrait faire quelque chose d'équivalent sur le marché")
def test_2026_12_21_marche_evalue_selon_l_age():
    assert "prospective (potentiel inconnu, supposé)" in TPr.marche(age=25)["raison"] and "prospective" not in TPr.marche(age=26)["raison"]
    v = TPr.marche()  # 16 ans, sans avenir : ni test ni achat
    assert v["decision"] == "ignorer" and v["raison"].startswith("ne pas tester : même High"), v
    assert pr.perte_ps(30) == 0 and pr.perte_ps(31) == 1


# ---- 15/12 et 16/12 -------------------------------------------------------------------------------------------------------

@regle("2026-12-16", "Plan du jour Hockey Nation (tour 2)")
def test_2026_12_16_hn_une_source_des_seuils():
    utiles = {u["ecran"]: u for u in fr.config("hockeynation")["exports_utiles"]}
    assert all("max_h" in u for u in utiles.values()) and utiles["Matchs (programme)"]["max_h"] == 24
    assert [contrat_core.fraicheur_jours("hockeynation", e, 8) for e in ("fixture", "standing", "training_plan", "player_daily")] == [1, 2, 1, 1]
    p = TH.plan(TH.avec_match_pro(_hn_vieux("Roster", "Lineups PRO", age=30)), fait=[])
    t1, t2 = TH.exports_temps1(p["temps1"]), TH.exports_temps2(p["temps2"])
    assert set(t1) == set(t2) and {"Roster", "Lineups PRO"} <= set(t1), (t1, t2)


@regle("2026-12-15", "Transferts, entraînement, finances manquants au que-faire")
def test_2026_12_15_une_ligne_par_domaine():
    maint = dt.datetime(2026, 12, 15, 10, 40)
    L = plan_bv({"gold.bv_exports_state": exports_state(maint)}, maint.date(), maint).splitlines()
    for domaine in ("Transferts", "Finances", "Entraînement"):
        assert len([l for l in L if re.match(rf"(🟥 )?{domaine} : \S", l)]) == 1, (domaine, L)
    assert pc.ligne_transferts({"achats": {"decisions": {}}}).startswith("Transferts : rien")
    assert "non évalué" in pc.ligne_transferts({}) and "non évalué" in pc.ligne_finances({}, {})


@regle("2026-12-15", "Match de ligue du lendemain")
def test_2026_12_15_match_du_lendemain_a_saisir():
    a = horizon_saisie.a_saisir_aujourdhui
    maint = dt.datetime(2026, 12, 15, 15, 42)
    assert a(dt.datetime(2026, 12, 16, 19, 45), maint) and not a(dt.datetime(2026, 12, 17, 7, 45), maint) and not a(dt.datetime(2026, 12, 15, 7, 45), maint)
    assert "à saisir aujourd'hui" in horizon_saisie.mention(dt.datetime(2026, 12, 16, 19, 45), maint)


@regle("2026-12-15", "« Pages de match manquantes » jugée inutile")
def test_2026_12_15_pages_manquantes_en_clair():
    maint, d = dt.datetime(2026, 12, 15, 15, 42), dt.date(2026, 12, 14)
    t = pc.phrase_page({}, "ligue", d, "Adv A", pc.PAGE_ENTIERE, [])
    assert "jamais exportée" in t and "obligatoire" in t, t
    em = {"etat_match": (EM, [match_em("a", "ligue", dt.datetime(2026, 12, 14, 20), "Adv A", True, "W")]), "gold.bv_captures_manquantes": None}
    L = "\n".join(pc.lignes_pages_manquantes(em, maint, conseils=[]))
    assert not re.search(r"gold\.|period-box|play-by-play|statement timeout", L) and "Adv A : page jamais exportée" in L and "peut-être incomplète" in L, L


@regle("2026-12-15", "« Amicaux : seulement ce qui peut conclure »")
def test_2026_12_15_experience_non_concluable_jamais_proposee():
    assert xd.n_max_a_jouer({}) == 60
    e = {"id": "EX", "niveaux": {"A": "a", "B": "b"}, "ordre": ["A", "B"], "n_requis": {"n": 61}}
    s = {"par_niveau": {}, "manque": "A", "version": "v4"}
    assert xd.statut(e, s, 60)["statut"] == "non_concluable" and xd.statut(dict(e, n_requis={"n": 60}), s, 60)["statut"] == "a_jouer"
    assert xd.statut(dict(e, n_requis={"n": 60}), {**s, "par_niveau": {"A": 5, "B": 1}}, 60)["niveau"] == "B"
    with remplace(sources, FICHIER_EXPERIENCES=TF.VRAI_YAML):
        t = fa.test_du_match(TF.charger("hannover-01-12-2202"), TF.VRAI_YAML)
    assert (t[0]["id"], t[1]) == ("E3", "A"), t  # ni E1 (≈ 352) ni E5 (plus de 1 000)


# ---- 09/12 à 11/12 --------------------------------------------------------------------------------------------------------

@regle("2026-12-11", "Naviguer sur un jeu ne doit jamais faire ramer", partiel="la charge réelle ne se teste que sur la base : seules les gardes SQL sont lues")
def test_2026_12_11_rafraichissement_garde():
    corps = (RACINE / "sql/core/034_rafraichir_garde.sql").read_text(encoding="utf-8").split("create or replace function core.rafraichir_vues", 1)[1]
    rangs = [corps.find(x) for x in ("pg_try_advisory_xact_lock", "core.rafraichir_bloque(now())", "refresh materialized view")]
    assert -1 not in rangs and rangs == sorted(rangs), rangs  # un seul à la fois, garde, puis rafraîchissement
    declencheurs = [f.name for f in sorted((RACINE / "sql").rglob("*.sql"))
                    if re.search(r"create (or replace )?trigger[^;]+on bronze\.raw_pages[^;]+rafraichir_vues", f.read_text(encoding="utf-8"), re.I)]
    assert declencheurs == [], declencheurs  # une capture n'appelle jamais le rafraîchissement


@regle("2026-12-10", "« Pour l'instant pas de plan du jour ; chaque jour on augmente")
def test_2026_12_10_jeux_lite_calendrier_de_la_semaine():
    reg = {"jeux": [{"slug": "jeu", "rythme": [{"jour": "mardi", "heure": "20:00", "quoi": "match"}]}]}
    t = jeux_lite.calendrier(reg, [{"jeu": "jeu", "jour": "dimanche", "heure": "09:00", "quoi": "compo"}], dt.date(2026, 12, 7))
    assert all(j in t for j in jeux_lite.JOURS) and "20:00  jeu  match" in t and "09:00  jeu  compo" in t, t  # au-delà d'aujourd'hui
    s = " ".join(jeux_lite.SECTIONS_FICHE)
    assert all(x in s for x in ("Caractéristiques qui comptent", "Conseils des joueurs", "À faire", "À ne pas faire", "À améliorer", "Tactiques"))
    avec_plan = {j["slug"]: j["niveau"] for j in jeux_lite.charger()["jeux"] if (ICI / f"aujourdhui_{j['slug']}.py").exists()}
    assert avec_plan == {"derbymanager": "existant", "fmp": "existant", "hardwood": "existant", "hockeynation": "complet",
                         "sixzeroleague": "existant", "teamsoccer": "existant", "tenniswebmanager": "existant"}, avec_plan  # aucun jeu lite ;
    # 28/12 : Team Soccer, Hardwood et Six Zero League en commande ; 29/12 : Tennis Web Manager ; 31/12 : FMP et Derby Manager


@regle("2026-12-10", "Ne propose plus « tester » par défaut")
def test_2026_12_10_test_seulement_s_il_est_rentable():
    assert ej.test_rentable(O, 300000, 50000) == (True, None)
    ok, raison = ej.test_rentable(O, 14625, 2750)
    assert not ok and "11 875 < 125 000" in raison, raison
    with remplace(ej, test_rentable=lambda *a, **k: (False, "sentinelle")):  # même règle pour l'académie
        assert ej.test_academie_rentable(dict(position="PG", age=17, ps_mid=45), {}) == (False, "sentinelle")


@regle("2026-12-10", "la même décision par deux chemins")
def test_2026_12_10_une_seule_liste_des_jeunes():
    with remplace(auj, tests_declares_depuis=lambda *a, **k: {}), remplace(ej, test_academie_rentable=lambda *a, **k: (True, None)):
        court, detail, routine = TJ.sorties(TJ.sans_tests_academie(TA.charger()))
    c, d, r = (TJ.decisions(x) for x in (court, detail, routine))
    assert c == d == r and 0 < sum(v == "tester" for v in c.values()) <= 3, (c, d, r)
    assert "- aucune" not in TJ.section_decisions(court), TJ.section_decisions(court)


@regle("2026-12-10", "La règle « vendre_remplacable » est marquée")
def test_2026_12_10_aucune_vente_avant_validation():
    assert ej.ventes_a_valider(O) and not ej.ventes_a_valider(dict(O, vente_remplacable="validee"))
    d = TE.marche(rotation=[["p1", "Jean Moyen", "SF", 48, 30, 4], ["p2", "Paul Banc", "SF", 51, 2, 1]], **TE.effectif())
    assert not [l for l in lignes_te(d) if l["consigne"].startswith("vente :") or l["id"].startswith("vente-")]
    with remplace(ej, ventes_a_valider=lambda o=None: False):
        assert [l for l in lignes_te(d) if "Paul Banc" in l["consigne"]]  # la même donnée donne une vente une fois validée


@regle("2026-12-09", "« Jeune du marché testé Solid")
def test_2026_12_09_solid_se_mise_decent_s_ignore():
    def estrada(etoiles):
        d = TA._avec_test_estrada(TA.charger(), "decent", etoiles)
        return next(x for x in auj.plan(d, {}, TA.JOUR, TA.MAINTENANT, "", TA.S)["achats"]["decisions"].values() if x["nom"] == "Fernando Estrada")
    assert estrada("3")["decision"] == "acheter" and estrada("2")["decision"] == "ignorer"


@regle("2026-12-09", "« Un seul calcul du prix d'achat, lu partout. »")
def test_2026_12_09_meme_prix_partout():
    TA.test_meme_decision_et_meme_plafond_partout()
    court, detail, police = TA.sorties(TA.charger())
    achats = {n: TA.du_court(court, n) for n in TA.NOMS if TA.du_court(court, n)[0] == "acheter"}
    assert achats and all(TA.du_detail(detail, n) == v for n, v in achats.items()) and police, (achats, police)


@regle("2026-12-09", "Page d'un amical joué (quarts, play-by-play)")
def test_2026_12_09_page_d_amical_seulement_si_elle_sert():
    j = lambda i, n: match_em(i, "amical", dt.datetime(2026, 12, n, 8), f"Adv {n}", True, "W")  # noqa: E731
    d = {"etat_match": (EM, [j("a", 7), j("b", 8)])}
    r = lambda n: {"manque": "quarts", "day": dt.date(2026, 12, n), "libelle": f"Adv {n}"}  # noqa: E731
    assert auj.lecteurs_page_amical(d, r(8), [])[0] == "besoin"  # dernier amical : lu par la fiche du prochain
    assert auj.lecteurs_page_amical(d, r(7), []) == (None, None)
    c = [{"id": "C-9", "statut": "ouvert", "match": {"competition": "amical", "jour": "2026-12-07", "adversaire": "Adv 7"}}]
    assert auj.lecteurs_page_amical(d, r(7), c)[0] == "optionnel"


@regle("2026-12-09", "« L'utilisateur ne doit jamais recevoir une demande d'export sans preuve du besoin. »")
def test_2026_12_09_effectif_adverse_seulement_si_un_match_l_attend():
    maint = dt.datetime(2026, 12, 9, 15, 0)

    def attendus(quand, **k):
        d = {"gold.bv_exports_state": exports_state(maint), "etat_match": (EM, [match_em("l", "ligue", quand, "Adv A", **k)])}
        return [x["libelle"] for x, *_ in auj.effectifs_attendus(d, [{"libelle": "Adv A", "ref": "1"}, {"libelle": "Autre", "ref": "2"}], maint)]
    assert attendus(dt.datetime(2026, 12, 10, 20)) == ["Adv A"]  # aperçu absent : porte fermée
    assert attendus(dt.datetime(2026, 12, 10, 20), apercu=maint) == []  # porte ouverte
    assert attendus(dt.datetime(2026, 12, 12, 20)) == []  # au-delà de 48 h


@regle("2026-12-09", "« Un seul moteur pour les transferts »")
def test_2026_12_09_achats_d_un_seul_moteur():
    d = TA.charger()
    res = auj.plan(d, {}, TA.JOUR, TA.MAINTENANT, "", TA.S)

    def intrus(source):
        r = dict(res, actions=list(res["actions"]) + [(None, 2, "Acheter Intrus (PG, 25 ans)", "", source)])
        return "Acheter Intrus" in plan_bv(d, TA.JOUR, TA.MAINTENANT, r)
    assert intrus("autre") and not intrus("gold.bv_position_summary") and not intrus("gold.bv_market_bargains")


@regle("2026-12-09", "Vente « remplaçable » (aujourdhui.vendre_remplacable")
def test_2026_12_09_vente_remplacant_et_joue_ce_soir():
    REM = ["player_id", "name", "best_slot", "fit_best", "replacement_name", "replacement_fit", "gap", "weekly_salary", "on_transfer_list",
           "available", "available_players"]
    d = {"tolerance_vente": (["value"], [[1.0]]), "gold.bv_sell_replacement": (REM, [["b1", "Étienne Bourdon", "SG", 53.0, "Thibault Bonnet", 52.4,
                                                                                      0.6, 23174, False, True, 11]])}
    A = []
    auj.vendre_remplacable(d, lambda *a: A.append(a))
    assert len(A) == 1 and all(x in A[0][2] for x in ("Thibault Bonnet au poste SG", "23 174 par semaine", "écart 0,6")), A
    fiches = [(dt.datetime(2026, 12, 9, 20), "- [ ] Min : Bourdon 24 ; Baron 12")]
    assert pc.joue_dans_fiche("Étienne Bourdon", fiches, dt.date(2026, 12, 9)) == "joue ce soir (fiche)"
    assert not pc.joue_dans_fiche("Oscar Richard", fiches, dt.date(2026, 12, 9))


# ---- 01/12 à 05/12 --------------------------------------------------------------------------------------------------------

@regle("2026-12-04", "« Je préfère mettre l'argent sur des jeunes", partiel="les 25 % de la capacité pour une amélioration sont remplacés le 22/12")
def test_2026_12_04_jeunes_d_abord():
    x = lambda t, n: {"type": t, "nom": n, "max": 50000, "gain": 1}  # noqa: E731
    r = jd.trier_offres([x("amélioration", "A1"), x("revente", "R"), x("jeune", "J"), x("amélioration", "A2")], O, 600000.0)
    assert [y["type"] for y in r] == ["jeune", "revente", "amélioration"], r
    fin, h3 = dt.datetime(2026, 12, 4, 22, 27), dt.timedelta(hours=3)
    f = lambda prix, quand: jd.fenetre_jeune(O, fin, prix, 1596543.0, quand)[0]  # noqa: E731
    assert f(1117580, fin - h3) == "tester" and f(1117581, fin - h3) == "ignorer"  # 70 % du plafond
    assert f(1000, fin - h3 - dt.timedelta(minutes=1)) == "ignorer"
    assert jd.enchere_des(O, fin) == fin - dt.timedelta(minutes=10)
    c = [{"nom": str(i), "tsp_max": i, "besoin": 0, "prix": 1, "cout": 25000, "age": 17} for i in range(5)]
    assert len(jd.limiter_tests(c, O, 600000.0)) == 3 and O["tests_budget"] == 75000


@regle("2026-12-01", "« quand tu me dis de faire des changements tu me fais pas l'output ? »")
def test_2026_12_01_hn_changement_avec_fiche_complete():
    plan = "| Priorité | Catégorie | Action |\n|---|---|---|\n| 🟥 URGENT | Tactique | mets Kov en L1 C |\n"
    faute = lambda t: any("sans la fiche complète" in x for x in forme.fautes_jeu(t, forme.norm(t), "hockeynation"))  # noqa: E731
    assert faute(plan) and not faute(plan + "\nFiche : https://claude.ai/artifact/abc")


@regle("2026-12-01", "Le Marché (enchères) est périmé après 6 h")
def test_2026_12_01_marche_perime_apres_6_h():
    maint = dt.datetime(2026, 12, 1, 15, 0)
    ferme = lambda h: "transferts" in fr.portes_fermees(fr.verifier(  # noqa: E731
        {"gold.bv_exports_state": exports_state(maint, **{fr.MARCHE: maint - dt.timedelta(hours=h)})}, maint))
    assert ferme(7) and not ferme(5)


@regle("2026-12-02", "Marché de plus de 6 h : aucune ligne d'achat")
def test_2026_12_02_marche_vieux_aucun_transfert():
    TA.test_marche_de_6_h_aucune_decision_d_achat()
    t = fr.sans_transferts("- Acheter X\n- Vendre Y\n- Enchère maximale 3 sur Z\n**Qui acheter**\n**Qui vendre**\n- Composition : Q1\n")
    assert t.strip() == "- Composition : Q1", t
    maint = dt.datetime(2026, 12, 2, 15, 0)
    m = fr.verifier({"gold.bv_exports_state": exports_state(maint, **{fr.MARCHE: maint - dt.timedelta(hours=7)})}, maint)
    assert fr.etape0_transferts(m).startswith("## Étape 0 : exporte le Marché")


@regle("2026-12-02", "Plafond d'enchère jamais au-dessus de la médiane")
def test_2026_12_02_plafond_a_la_mediane():
    assert ej.enchere_max({"median": 950000}, 300000, 1000) == ej.enchere_max({"median": 950000}, 9000000, 1000) == 950000.0
    a = ["a1", "Tom Gain", "SF", 23, 52, 55000, "2026-11-18T09:00:00"]
    r = offres_te(TE.marche(annonces=[a]))["offres"]
    assert [x["max"] for x in r] == [60000], r


@regle("2026-12-02", "Un prospect du rapport déjà signé")
def test_2026_12_02_rapport_consomme():
    d = TA.charger()
    cols, rows = d["prospects"]
    nom = rows[0][cols.index("name")]

    def lignes(effectif):
        A = []
        x = dict(d, fatigue_roster=(["name", "fatigue", "day"], [(n, 1, "2026-12-09") for n in effectif]))
        rapport = auj.en_heure(rows[0][cols.index("rapport_paris")])
        with remplace(auj, tests_declares_depuis=lambda *a, **k: {nom.lower(): "high"}):
            auj.academie(x, {}, [], rapport + dt.timedelta(days=1), lambda *a: A.append(a[2]))
        return A
    assert len(lignes(["Autre Joueur"])) == len(rows)
    L = lignes([nom])
    assert len(L) == 1 and "rapport consommé" in L[0], L


@regle("2026-12-02", "L'étude du Match Engine ne dépend plus de l'utilisateur")
def test_2026_12_02_etude_match_engine_du_lundi():
    c = mv.config({})
    e = {"matchs_v4_ligue": 100, "lock_matchs": 0, "intense_matchs": 0, "e1_verifies": 0, "date": "2026-12-02"}
    f = lambda **k: mv.declencheurs({**e, **k}, e, c)  # noqa: E731
    assert c["jour"] == 0 and c["agent"] == "data-scientist"
    assert f(matchs_v4_ligue=119) == [] and f(matchs_v4_ligue=120) and f(e1_verifies=1)
    assert f(lock_matchs=7) == [] and f(lock_matchs=8) and f(intense_matchs=8)
    assert mv.ligne_rien({**e, "matchs_v4_ligue": 119}, e) == "étude du Match Engine : rien de neuf (19 matchs depuis le 02/12)"


@regle("2026-12-02", "« Faits avant le début ignorés »")
def test_2026_12_02_faits_avant_le_debut_ignores():
    j = lambda n: dt.date(2026, 12, n)  # noqa: E731
    fait = lambda i, niv, n: {"id": i, "niveau": niv, "jour": j(n), "cle": None}  # noqa: E731
    file = [{"id": "E1", "amicaux_vises": 1, "niveaux": {"A": ""}, "joue": {}}, {"id": "E5", "amicaux_vises": 3, "niveaux": {"A": ""}, "joue": {}}]
    joues = [{"match_day": j(n).isoformat(), "opponent": f"Adv {n}", "fixture_id": str(n)} for n in (3, 5, 7)]
    v = lambda n: auj.verifier({"debut": None, "file": file, "faits": [fait("E1", "A", 5), fait("E5", "A", n)]}, joues)["E5"]["verifies"]  # noqa: E731
    assert v(3) == 0 and v(7) == 1  # E5 écrit avant la fin d'E1 (05/12) ne compte pas


@regle("2026-12-02", "Fiche d'amical générée par le code")
def test_2026_12_02_fiche_d_amical_du_code():
    d = TF.charger("cordoba-30-11-1332")
    code, t = fa.generer(d, TF.CFG)
    e1, e2, _ = TF.ecrans(t)
    minutes = {l["Joueur"]: int(l["Min"]) for l in e2}
    assert code == 0 and max(minutes.values()) <= 36 and sum(minutes.values()) == 240, minutes
    assert all(len({l[s] for s in fa.POSTES}) == 5 for l in e1)
    assert all((l["Off. focus"], l["Rôle"], l["Tir"], l["Agress."]) == ("3", "3", "3", "3") for l in e2)  # niveau A : neutre
    jeunes = [j["nom"] for j in d["joueurs"] if j["age"] <= 21]
    assert sum(minutes[n] for n in jeunes) == 180, minutes  # jeunes d'abord


@regle("2026-12-02", "« Poste naturel + voisin »")
def test_2026_12_02_poste_naturel_ou_voisin():
    F, h = TF.CFG["fiche"], TF.CFG["tactique"]["height_eff_min"]["valeur"]
    e = lambda x: set(fa.eligibles({"nom": "J", "poste": "SG"}, {"J": dict.fromkeys(fa.POSTES, x)}, F, h))  # noqa: E731
    assert e(95) == {"PG", "SG", "SF"} and e(94.9) == {"SG"}


@regle("2026-12-02", "« Top 5 minutes, en dernier »")
def test_2026_12_02_titulaires_de_ligue_menages():
    m = {l["Joueur"]: int(l["Min"]) for l in TF.ecrans(fa.generer(TF.charger("benyo-30-11-1155"), TF.CFG)[1])[1]}
    assert (m["Richard"], m["Bonnet"], m["Gimenez"]) == (0, 0, 0), m
    assert "Aucun titulaire ménagé" in fa.generer(TF.charger("cordoba-30-11-1332"), TF.CFG)[1]  # ligue à plus de 24 h


@regle("2026-12-02", "Toute liste d'actions à saisir", partiel="la publication en page (artifact) reste un geste de session")
def test_2026_12_02_hn_seulement_ce_qui_change():
    def t2(ordre, regl):
        d = TH.charger_frais()
        d["plan"] = (["team_level", "ordre", "joueur", "competence", "coach"], [("PRO", 1, "Alpha", "SKA", "C"), ("PRO", 2, "Beta", "DEF", "C")])
        for k, v in (("saisi_ordre", {"noms": ordre}), ("saisi_reglage", {"reglage": regl})):
            d = TH.ajoute_divers(d, k, {"team_level": "PRO", "releve": "2026-11-05T14:42:00", **v})
        return TH.plan(d, fait=[])["temps2"]
    assert "Entraînement PRO : rien à changer" in t2(["Alpha", "Beta"], {"Alpha": "SKA", "Beta": "DEF"})
    x = t2(["Alpha", "Beta"], {"Alpha": "SKA", "Beta": "SHO"})
    assert "Change l'entraînement PRO : 1 case" in x and "| 🔁 2 | Beta | DEF | rang 2, SHO |" in x, x  # 30/12 : liste entière, la case à changer marquée


@regle("2026-12-03", "« Disponibilité de la cible de l'Intense »")
def test_2026_12_03_intense_sur_un_joueur_qui_joue():
    d = TL.charger("eindhoven-wizards-30-11-2026-11-30-1521")
    assert fl.indisponibles(d, TL.CFG).get("Huisman") == (1, 3)
    lignes = [l for l in fl.generer(d, TL.CFG)[1].splitlines() if "Intense (4)" in l]
    assert lignes and not any(re.search(r"Intense \(4\) : Huisman", l) for l in lignes), lignes


@regle("2026-12-03", "« Des conseils exécutables »")
def test_2026_12_03_conseil_juge_par_le_code():
    mesurer = lambda k, d: (d["mesures"].get(k["mesure"]), "")  # noqa: E731
    c = {"critere": [{"type": "resultat", "mesure": "marge", "comparaison": ">=", "seuil": 5}]}
    r = [conseils.juger(c, {"mesures": m}, mesurer)[0] for m in ({"marge": 6}, {"marge": 4}, {})]
    assert r == ["conforme", "non conforme", "non testé"], r
    with tempfile.TemporaryDirectory() as t:
        f, jl = Path(t) / "c.yaml", Path(t) / "j.md"
        conseils.ecrire([], f)
        jl.write_text("", encoding="utf-8")
        b = {"match": {"competition": "ligue", "jour": "2026-12-05", "adversaire": "Adv A"}, "reglage": "Bonnet Off. focus 5", "critere": c["critere"]}
        conseils.enregistrer([b], "2026-12-04", "fiche", f, jl)
        n = conseils.charger(f)[0]
        assert re.fullmatch(r"C-\d{3}", n["id"]) and n["statut"] == "ouvert" and n["match"]["adversaire"] == "Adv A", n


@regle("2026-12-03", "Fiche de ligue : Écran 2 neutre (3) sauf règle sourcée", partiel="Écran 2 : remplacé par le preset (26/12) ; zones réglées depuis le 05/12")
def test_2026_12_03_intense_sur_le_plus_gros_volume():
    d = TL.charger("bc-gelrode-09-12-2026-12-09-1113")
    f = {n: x[0] for n, x in fl.focus_adverses(d, TL.CFG).items()}
    parts = {n: p for n, p in fl.parts_tirs(d, TL.CFG).items() if p is not None}
    assert [n for n, x in f.items() if x == 4] == [max(parts, key=parts.get)] and set(f.values()) == {3, 4}, f


@regle("2026-12-03", "« Revente rétablie sous conditions »", partiel="l'ordre amélioration > jeune > revente est remplacé le 04/12 (jeune > revente > amélioration)")
def test_2026_12_03_revente_sous_conditions():
    maint = dt.datetime(2026, 12, 2, 22, 0)

    def rv(**k):
        r = offres_te(TE._marche_02_12(**k), TE.CAP_02_12, maint=maint)
        return [x for x in r["offres"] if x["type"] == "revente"], r["revente_bloquee"]
    a = rv()[0]
    assert len(a) == 1 and round(a[0]["revente_nette"]) == round(791000 * 0.95 - 2 * 25900), a
    assert a[0]["max"] <= min(a[0]["revente_nette"] / 1.25, 0.25 * TE.CAP_02_12) + 1 and a[0]["marge_au_max"] >= 100000
    assert a[0]["remise"] == dt.date(2026, 12, 10) and "REVENTE" in ej.texte_transfert(a[0], O)
    assert rv(n=9)[0] == []  # moins de 10 ventes
    assert rv(stock=[["s1", "A", "2026-12-01", 1], ["s2", "B", "2026-12-01", 1]])[0] == []  # 2 positions
    assert "arrêtée" in rv(reventes=[["2026-11-30", f"R{i}", -1000] for i in range(5)])[1]
    assert [ej.tranche_revente(x) for x in (17, 18, 21, 25, 29, 30)] == ["16-17", "18", "19-21", "22-25", "26-29", "30+"]


@regle("2026-12-03", "« Un conseil ne se juge qu'une fois")
def test_2026_12_03_conseil_juge_une_fois_en_fin_de_fenetre():
    jour = lambda m: m["jour"]  # noqa: E731

    def mod(ms):
        return types.SimpleNamespace(fenetre=lambda c, d: ms, jour=jour, mesurer=lambda k, d: (d["match"]["v"], "x"))
    m = lambda n, v: {"jour": dt.date(2026, 12, n), "v": v}  # noqa: E731
    c = {"id": "C-001", "statut": "ouvert", "echeance": {"matchs": 2}, "reglage": "x", "critere": [{"type": "reglage", "mesure": "pp1", "comparaison": "=", "seuil": "A"}]}
    j = lambda *ms: conseils.juger_fenetre(c, {"match": ms[-1]}, mod(list(ms)))[0]  # noqa: E731
    assert j(m(1, "A")) == "non testé" and j(m(1, "A"), m(2, "A")) == "conforme" and j(m(1, "B"), m(2, "B")) == "non conforme"
    assert j(m(1, "A"), m(2, "B")) == "réglage modifié" and j(m(1, "A"), m(2, None)) == "non testé"
    with tempfile.TemporaryDirectory() as t:
        f = Path(t) / "c.yaml"
        conseils.ecrire([c], f)
        assert conseils.juger_echeances(f, {"match": m(2, "A")}, mod([m(1, "A"), m(2, "A")]), "2026-12-03") == {"C-001": "conforme"}
        assert conseils.juger_echeances(f, {"match": m(2, "B")}, mod([m(1, "B"), m(2, "B")]), "2026-12-04") == {}  # jamais rejugé
        assert conseils.charger(f)[0]["statut"] == "conforme"


# ---- 24/11 au 30/11 -------------------------------------------------------------------------------------------------------

@regle("2026-11-30", "« on a pas besoin de travailler sur des branches »")
def test_2026_11_30_aucune_branche():
    v = lambda c: garde_push.verdict("PreToolUse", c, branche="claude/x")  # noqa: E731
    assert v("git push -u origin claude/x") and v("git push") and v("git push origin HEAD:main") is None
    cmds = []
    ok = lambda c, **k: cmds.append(c) or subprocess.CompletedProcess(c, int("--quiet" in c), "", "")  # noqa: E731
    assert pq.commit_push(["outputs"], dt.date(2026, 12, 28), executer=ok) == (True, "poussé sur main")
    assert cmds[-1] == ["git", "push", "origin", "HEAD:refs/heads/main"], cmds
    assert "permission explicite et permanente de pousser sur `main`" in (RACINE / "CLAUDE.md").read_text(encoding="utf-8")


@regle("2026-11-30", "« oublie Mes enchères »")
def test_2026_11_30_mes_encheres_jamais_demandee():
    m = fr.verifier({}, dt.datetime(2026, 11, 30, 12, 0))
    assert {x["ecran"] for x in m if x["porte"] == "transferts"} == {fr.MARCHE, fr.FINANCES}, m


@regle("2026-11-30", "« Il doit s'arrêter à la liste d'exports. »",
       partiel="police, achat et vente : « Mes enchères » n'est plus demandée (règle du même jour) et les seuils Marché et Finances ont changé")
def test_2026_11_30_porte_de_fraicheur():
    maint = dt.datetime(2026, 11, 30, 12, 0)  # lundi ; dernier traitement le 29/11 04:00
    ligue = match_em("l", "ligue", dt.datetime(2026, 12, 1, 20), "Adv A", apercu=maint)

    def m(roster, *matchs):
        return fr.verifier({"gold.bv_exports_state": exports_state(maint, **{fr.ROSTER: maint - dt.timedelta(hours=roster)}),
                            "etat_match": (EM, list(matchs))}, maint)
    assert "tactique_ligue" not in fr.portes_fermees(m(23, ligue)) and "tactique_ligue" in fr.portes_fermees(m(25, ligue))
    amical = match_em("a", "amical", dt.datetime(2026, 12, 1, 8), "Adv B")
    assert "tactique_amical" not in fr.portes_fermees(m(71, amical)) and "tactique_amical" in fr.portes_fermees(m(73, amical))
    assert fr.etape0(m(25, ligue)).startswith("## Étape 0 : exports à faire avant tout")
    l = TE.ligne_etat("academie", "teste", "ligue")
    l.update(type="match", prochain="fiche", genre="ligue", cle="adv-a-01-12")
    with tempfile.TemporaryDirectory() as t:
        r = ej.agents_a_lancer([l], CFG, t, maint.date(), manquants=m(25, ligue))
    assert not [x for x in r if x["statut"] == "a_lancer"], r


@regle("2026-11-30", "Fatigue : si le Roster est périmé")
def test_2026_11_30_fatigue_inconnue_et_tous_les_joueurs():
    ce = dt.datetime(2026, 11, 18, 20, 0)
    t = " ".join(str(x) for x in ej.infos_fatigue([TE.joueur("Alpha", 30)], {"X Alpha": (30.0, "2026-11-15")}, 20, ce, inconnue=True))
    assert "fatigue inconnue" in t and "≈" not in t and "estimée" not in t, t
    assert "Tous les joueurs de Cordoba Knicks" in fa.generer(TF.charger("cordoba-30-11-1332"), TF.CFG)[1]


@regle("2026-11-26", "« On signe un joueur de l'académie surtout pour son potentiel. »")
def test_2026_11_26_high_se_signe():
    v = lambda **k: auj.verdict_prospect({"position": "PG", "age": 17, "height_cm": 185, **k}, (60, 80))[0]  # noqa: E731
    assert v(test_potentiel="high", ps_test_bas=20, ps_test_haut=30) == "signer"  # même avec une note faible aujourd'hui
    assert v(test_potentiel="solid") == "à juger"


@regle("2026-11-25", "« Un achat n'est proposé que s'il est (a)")
def test_2026_11_25_trois_motifs_d_achat():
    case = {"n": 99, "p25": 772500, "median": 1010000, "p75": 1405162}
    f = lambda **k: ej.motif_achat(O, **{"age": 27, "case": case, "salaire": 28400, "capacite": 955391, **k})  # noqa: E731
    assert f(gain_fit=1.0) == "amélioration" and f(age=17, potentiel="high") == "jeune"
    assert f(gain_fit=-1.4, prix=900000) is None  # gain de banc seulement
    assert round(ej.plafond_revente(case, 955391, 28400, O)) == 744880  # (médiane × 0,95 − salaire) / 1,25


@regle("2026-11-25", "Fatigue de ligue : la pénalité est fixée")
def test_2026_11_25_fatigue_au_coup_d_envoi():
    assert round(ej.fatigue_au_coup_envoi(21.58, 1), 3) == 18.922
    ce, fj = dt.datetime(2026, 11, 18, 20, 0), [TE.joueur("Alpha", 30)]
    c = lambda x: ej.controle_fatigue(fj, {"X Alpha": (x, "2026-11-18")}, 20, ce)  # noqa: E731
    assert c(22.0) == [] and len(c(23.0)) == 1, c(23.0)
    t = str(c(23.0)[0]).lower()
    assert "remplace" in t and "réduis" not in t, t


@regle("2026-11-25", "Pas de relance de l'agent académie sans nouveau rapport")
def test_2026_11_25_academie_pas_relancee():
    l = {"action": True, "type": "academie", "prochain": "teste", "id": "ac", "evenement": "académie, rapport du 19/11", "cle": "academie-19-11",
         "arrivee": dt.datetime(2026, 11, 19, 9, 0), "consigne": "c"}
    with tempfile.TemporaryDirectory() as t:
        (Path(t) / "briefs").mkdir()
        assert ej.agents_a_lancer([l], CFG, base=t, jour=dt.date(2026, 11, 25))[0]["statut"] == "a_lancer"
        f = "briefs/2026-11-23-academie-academie-19-11.md"
        (Path(t) / f).write_text("verdict\n", encoding="utf-8")
        r = ej.agents_a_lancer([l], CFG, base=t, jour=dt.date(2026, 11, 25))[0]
    assert (r["statut"], r["sortie"]) == ("deja_fait", f), r


@regle("2026-11-25", "Police seulement pour les candidats qui passent les filtres d'offre")
def test_2026_11_25_police_des_seuls_candidats():
    assert len(pq.garde_fous("300 000 puis 400 000 puis 500 000", "")) == 1 and pq.garde_fous("300 000", "## achat — X") == []
    d = TA.charger()
    with remplace(auj, tests_declares_depuis=lambda *a, **k: {}):
        c = {x["nom"] for x in pq.candidats_achat(d, TA.S, TA.MAINTENANT)}
    assert "Alessandro Gentile" in c and "Mohit Saxena" not in c, c  # 1 499 999 mais écarté par les filtres


@regle("2026-11-24", "Pas de contrôle de fatigue en amical")
def test_2026_11_24_fatigue_seulement_en_match_officiel():
    fiche = {"ok": True, "adversaire": "Adv A", "joueurs": [TE.joueur("Alpha", 30)]}
    f = lambda genre: [x for x in ej.appliquer_controles(TE.match(genre=genre, fiche=fiche), {"blessures": {}, "fatigue": {"J Alpha": 40.0},  # noqa: E731
                                                                                             "seuil_fatigue": 20}, CFG)["fiche"]["defauts"]
                       if "fatigue" in x["texte"]]
    assert f("amical") == [] and f("ligue") and f("coupe")


@regle("2026-11-24", "Texte de la police dans le plan sans « ** »")
def test_2026_11_24_texte_de_la_police():
    assert ej._refus_achat("ne pas acheter jan de groot** à 300 000 : cher") == ["Jan de Groot"]


@regle("2026-11-24", "Ligue et coupe : la ligne « exporte la page du match sauvegardé")
def test_2026_11_24_page_sauvegardee_avant_le_verrou():
    for genre in ("ligue", "coupe"):
        l = ej.etat_evenement(TE.match(genre=genre, apercu_at=TE.T_APERCU, fiche=TE.FICHE), CFG, TE.MAINT)
        assert l["prochain"] == "ecran" and l["priorite"] == 1 and "exporte la page du match" in l["consigne"], l


# ---- 17/11 au 19/11 -------------------------------------------------------------------------------------------------------

COLS_ETAT = ["ordre", "ecran", "pour_quoi", "dernier_paris", "age_h", "statut"]


def _periodiques(marche=1, personnel=73, historique=2, **plus):
    quand = lambda h: (TE.MAINT - dt.timedelta(hours=h)).isoformat()  # noqa: E731
    etat = (COLS_ETAT, [(8, "Marché (enchères)", "x", quand(marche), marche, "s"), (1, "Équipe (aperçu, joueurs)", "x", quand(1), 1, "s"),
                        (13, "Personnel", "x", quand(personnel), personnel, "s")])
    d = TE.donnees(**{"gold.bv_exports_state": etat, "historique_global": (["derniere_paris"], [(quand(historique),)]), **TE.FRAIS_19, **plus})
    return [l["ecran"] for l in ej.exports_periodiques(d, CFG, TE.MAINT)]


@regle("2026-11-17", "Le plan demande toujours le Marché", partiel="le seuil de 24 h du Marché est remplacé par 6 h le 01/12")
def test_2026_11_17_marche_et_historique_chaque_jour():
    assert _periodiques() == [] and _periodiques(marche=25) == ["Marché (enchères)"]
    assert _periodiques(historique=25) == ["Historique global des transferts"]
    assert _periodiques(personnel=167) == [] and _periodiques(personnel=169) == ["Personnel"]


@regle("2026-11-17", "« je signe un prospect quand il a un très gros potentiel",
       partiel="« meilleures caractéristiques du poste » ne décide plus depuis le 26/11")
def test_2026_11_17_potentiel_et_bonne_taille():
    v = lambda taille, pot: auj.verdict_prospect({"position": "PG", "age": 17, "height_cm": taille, "test_potentiel": pot})[0]  # noqa: E731
    assert v(185, "high") == "signer" and v(170, "high") == "ignorer" and v(185, "low") == v(185, "decent") == "ignorer"


@regle("2026-11-17", "En ligue et en coupe, on fait le preset de l'adversaire")
def test_2026_11_17_preset_en_match_officiel_seulement():
    for genre in ("ligue", "coupe"):
        d = TP.donnees(kind=genre)
        d["preset"] = None  # preset de l'adversaire pas encore exporté
        code, t = fl.generer(d, TP.CFG)
        assert code == fl.PORTE and "League Tactic" in t, (genre, code, t)
    d = TF.charger("cordoba-30-11-1332")
    assert not d.get("preset") and fa.generer(d, TF.CFG)[0] == 0


@regle("2026-11-17", "Bonne offre = un joueur pas cher meilleur qu'un des nôtres")
def test_2026_11_17_bonne_offre():
    gain, cher = (["a1", "Tom Gain", "SF", 23, 52, 55000, "2026-11-18T09:00:00"], ["a3", "Max Cher", "SF", 24, 40, 70000, "2026-11-18T11:00:00"])
    assert [(x["nom"], x["type"]) for x in offres_te(TE.marche(annonces=[gain, cher]))["offres"]] == [("Tom Gain", "amélioration")]
    rot = [["p1", "Jean Moyen", "SF", 48, 30, 4], ["p2", "Paul Banc", "SF", 51, 2, 1]]
    d = TE.marche(rotation=rot, **TE.effectif())
    with remplace(ej, _rows=ROWS_TE):
        v = lambda fee: [x["nom"] for x in ej.ventes_du_jour(dict(d, prix_achat=(["player_id", "fee"], [["p2", fee]])), O, 1.0)]  # noqa: E731
        assert v(40000) == ["Paul Banc"] and v(50000) == []  # profit 50 %, puis 20 % < 25 %


@regle("2026-11-17", "Règle de personnel du yaml")
def test_2026_11_17_personnel_marketing_zero():
    p = ej.charger_personnel()
    t = ej.texte_personnel(p, [{"role": "marketing", "hired": 2, "slots": 2}])
    assert "licencie 2 marketing (2 → 0)" in t and ej.texte_personnel(p, [{"role": "marketing", "hired": 0, "slots": 2}]) == "", t


@regle("2026-11-19", "La police automatique de la routine couvre aussi")
def test_2026_11_19_police_automatique_trois_au_plus():
    c = pq.candidats_plan(TV.donnees(), {}, dt.datetime(2026, 12, 22, 14, 0))
    assert [(x["nom"], x["type"]) for x in c] == [("Joueur 10", "vente")], c  # vente à 400 000
    lances = []
    with tempfile.TemporaryDirectory() as t:
        def agent(e, jour, **k):
            lances.append(e["avant"])
            (Path(t) / e["sortie"]).write_text("joueur " * 3 + "x0 x1 x2 x3", encoding="utf-8")
            return True, None
        with remplace(pq, lancer_agent=agent):
            r = pq.lancer_polices([{"nom": f"x{i}", "type": "achat", "max": 300000} for i in range(4)], dt.date(2026, 11, 19), base=t,
                                  horloge=lambda: dt.datetime(2026, 11, 19, 10))
    assert [x["lance"] for x in r] == [True, True, True, False] and all("dossier.py" in a for a in lances), r


@regle("2026-11-19", "Le contrôle « fait » ne réagit qu'à une déclaration")
def test_2026_11_19_fait_declare():
    f = controle.fait_declare
    assert f("j'ai vendu Baron") and not f("j'ai exporte le marche") and f("c'est fait") and not f("si c'est fait, commit sur main") and not f("ecris le code et les tests")


@regle("2026-11-19", "Tout verdict « ne pas vendre »")
def test_2026_11_19_refus_de_la_police_14_jours():
    j = dt.date(2026, 11, 17)
    with tempfile.TemporaryDirectory() as t:
        (Path(t) / f"police-{j}.md").write_text("- Décision : ne pas acheter Alessandro Gentile\n", encoding="utf-8")
        lu = lambda n: sources.lire_refus_police(t, j + dt.timedelta(days=n))  # noqa: E731
        refus = lu(14)
        assert refus == "ne pas acheter alessandro gentile" and lu(15) == ""
        (Path(t) / "police-2026-11-18.md").write_text("- Décision : acheter Alessandro Gentile, 200 000\n", encoding="utf-8")
        assert lu(2) == ""  # verdict contraire plus récent
    d = auj.plan(TA.charger(), {}, TA.JOUR, TA.MAINTENANT, "", dict(TA.S, refus_police=refus))["achats"]["decisions"]
    assert next(x for x in d.values() if x["nom"] == "Alessandro Gentile")["decision"] == "ignorer"


@regle("2026-11-19", "Classement des trois ligues")
def test_2026_11_19_classements_et_matchs_de_la_ligue():
    em = (TE.COLS_EM, [("f1", "ligue", "2026-11-17", "Adv A", True, True, "W", "2026-11-17T09:45:00") + (None,) * 6])
    assert _periodiques(etat_match=em) == ["Classement Tier 3 - League 13"]  # 29/12 : plus les deux autres ligues
    cm = ["fixture_id", "match_day", "kickoff", "home_team", "away_team", "is_mine", "en_base"]
    rows = [(f"m{i:02d}", "2026-11-16", None, f"H{i}", f"A{i}", False, False) for i in range(10)] + [("ok", "2026-11-16", None, "B", "C", False, True)]
    with tempfile.TemporaryDirectory() as t:
        m = ej.matchs_ligue(TE.donnees(matchs_ligue=(cm, rows), matchs_en_base=(["n"], [(273,)])), CFG, TE.MAINT, t)
        liste = (Path(t) / "exports-a-faire" / "ligue-2026-11-17.md").read_text(encoding="utf-8")
    assert len(m) == 1 and "exporte les 8 matchs de la ligue" in m[0]["consigne"] and m[0]["priorite"] == 3, m
    assert liste.count("/match/m") == 8 and "/match/ok" not in liste


@regle("2026-11-19", "Amélioration et remplaçant d'une vente")
def test_2026_11_19_ajustement_au_poste_jamais_la_note():
    d = TE.marche(**TE._plan_19())
    with remplace(ej, _rows=ROWS_TE):
        v = ej.ventes_du_jour(d, O, 1.0)
        t = ej.texte_transfert(v[0], O)
    assert [(x["nom"], x["remplacant"]) for x in v] == [("Nolan Baron", "Naël Boyer")], v  # pas Durand, SF mieux noté
    assert "fourchette 290 000 à 910 000" in t, t


@regle("2026-11-18", "Le lundi seulement, « Mesure de la semaine")
def test_2026_11_18_mesure_du_lundi():
    d = {"mesure_semaine": (["lundi", "rank", "n", "force_moy", "capacite_invest", "solde", "rang_capture", "force_capture", "fin_capture"],
                            [["2026-11-16", 3, 7, 54.7, 500000, 900000, "x", "x", "x"], ["2026-11-09", 5, 7, 54.5, 400000, 800000, "x", "x", "x"]])}

    def l(jour):
        A = []
        auj.ligne_mesure(d, {}, jour, lambda *a: A.append(a[2]))
        return A
    lundi = l(dt.date(2026, 11, 16))
    assert len(lundi) == 1 and "rang 3 (▲ 2 places gagnées)" in lundi[0] and "force moyenne 54,7 (+0,2)" in lundi[0] and "trésorerie" in lundi[0], lundi
    assert l(dt.date(2026, 11, 17)) == []


@regle("2026-11-18", "« une équipe de titulaires qui peut être jeune")
def test_2026_11_18_jamais_un_remplacant_adulte():
    cols = TE.ANN + ["height_cm", "player_id"]
    rows = [["j2", "Alan Szewczyk", "SG", 28, 56, 50000, "2026-11-18T23:37:00", 10000, 196, "v2"],
            ["j3", "Jeune High", "C", 17, 40, 30000, "2026-11-19T10:00:00", 10000, 206, "v3"]]
    d = TE.marche(cases=[[40, "≤21", 4, 40000, 60000, 80000, "2026-11-10"], [55, "26-28", 4, 40000, 60000, 80000, "2026-11-10"]],
                  rotation=[["p9", "Thibault Bonnet", "SG", 60, 36, 4], ["p3", "Armand Fournier", "C", 52, 30, 4]],
                  tests_marche=(["player_id", "potentiel"], [["v3", "high"]]))
    d["annonces_actives"] = (cols, rows)
    r = offres_te(d)
    assert {x["nom"]: x["type"] for x in r["offres"]} == {"Jeune High": "jeune"}, r["offres"]


@regle("2026-11-18", "Prix « à 0 » = inconnu")
def test_2026_11_18_prix_zero_inconnu():
    f = lambda prix: ej.texte_transfert(offres_te(TE.marche(annonces=[["b", "Tom Gain", "SF", 23, 52, prix, "2026-11-18T09:00:00"]]))["offres"][0], O)  # noqa: E731
    assert "prix inconnu" in f(0) and "à 0 " not in f(0) and "à 751 (export du Marché de 2 h)" in f(751)

    def reventes(prix):  # Al-Zoubi du 02/12 : revente à 410 000, jamais sans prix connu
        d = TE._marche_02_12()
        cols, rows = d["annonces_actives"]
        d["annonces_actives"] = (cols, [[*l[:5], prix, *l[6:]] if l[0] == "a2" else l for l in rows])
        return [x["nom"] for x in offres_te(d, TE.CAP_02_12, maint=dt.datetime(2026, 12, 2, 22))["offres"] if x["type"] == "revente"]
    assert reventes(410000) == ["Rashid Al-Zoubi"] and reventes(0) == []


@regle("2026-11-18", "Quand les plafonds d'enchère additionnés dépassent la capacité")
def test_2026_11_18_priorite_des_encheres():
    d = TE.marche(tests_marche=(["player_id", "potentiel"], [["v3", "high"]]),  # un jeune et une amélioration, 60 000 chacun
                  cases=[[40, "≤21", 4, 40000, 60000, 80000, "2026-11-10"], [50, "22-25", 4, 40000, 60000, 80000, "2026-11-10"]])
    d["annonces_actives"] = (TE.ANN + ["height_cm", "player_id"], [
        ["c1", "Tom Gain", "SF", 23, 52, 55000, "2026-11-18T09:00:00", 10000, 200, "v1"],
        ["c3", "Jeune High", "C", 17, 40, 30000, "2026-11-19T10:00:00", 10000, 206, "v3"]])
    p = lambda cap: [x for x in lignes_te(d, cap, None) if x["id"] == "offres-priorite"]  # noqa: E731
    assert len(p(100000)) == 1 and p(100000)[0]["priorite"] == 1 and "120 000" in p(100000)[0]["consigne"] and p(300000) == [], p(100000)


@regle("2026-12-28", "aime bien ce format pour les changes")
def test_2026_12_28_page_cases_rouges():
    import fiche_html_basketvibe as fh
    import test_fiche_html_basketvibe as tfh
    s = tfh.saisie()
    s["joueurs"]["Deux"]["Tir"] = 5
    h, n = fh.page(tfh.FICHE, s)
    assert n == 1 and tfh.rouges(h) == ["3"] and h.count("<table>") == 3
    assert fh.page(tfh.FICHE, tfh.saisie())[1] == 0


@regle("2026-12-29", "« je veux une fiche avec chaque semaine")
def test_2026_12_29_tennis_chaque_semaine():
    import test_aujourdhui_tenniswebmanager as ttw
    ttw.test_chaque_semaine_jusqu_a_la_fin_de_la_saison_2()
    fiche = ttw.twm.construire(ttw.ETAT, ttw.paris("2026-12-29"))["fiche"]
    for nom in ttw.twm.JOUEURS:
        assert f"## {nom} : fin de la saison 1" in fiche and f"## {nom} : saison 2" in fiche
    assert "| Sem. | Date | Action | XP ou disposition | Style | Mise | Forme | Mental max | Énergie |" in fiche


# ---- Règles sans test : raison écrite ----------------------------------------------------------------------------------------

NON_TESTEES = {
    ("2026-12-29", "« Contract talks c'est pas tout de suite"): ("remplacée", "test_2026_12_30_hockey_contract_talks_puis_salary_cap"),
    ("2026-12-29", "« Les que-faire devaient être les mêmes"): ("sans code", "forme commune aux autres jeux : conception à approuver avant de coder"),
    # appliquées par aucun code du dépôt
    ("2026-12-28", "« Tu peux changer l'heure aussi pour Hockey Nation"): ("sans code", "la tâche planifiée vit dans claude.ai, hors du dépôt : l'utilisateur la règle"),
    ("2026-12-28", "« Une seule tâche active à la fin"): ("sans code", "la tâche planifiée vit dans claude.ai, hors du dépôt : l'utilisateur la règle"),
    ("2026-12-29", "« rajouter une tache planifie pour voir"): ("sans code", "la tâche planifiée vit dans claude.ai, hors du dépôt"),
    ("2026-12-21", "« on s'en fout du gros montant"): ("sans code", "le code garde le seuil fixe de 250 000 (police.SEUIL_GROS_MONTANT)"),
    ("2026-12-21", "« si ça existe pas tu fais la chose qui existe simplement »"): ("sans code", "consigne de session"),
    ("2026-12-21", "« il n'y a certainement pas besoin d'export"): ("sans code", "la porte tactique_amical exige un Roster de moins de 72 h et la page du dernier amical est « obligatoire »"),
    ("2026-11-30", "« si on achète Ulziisaikhan"): ("sans code", "agent transferts ; le texte d'une offre nomme le sortant, pas la vente qui suit"),
    ("2026-11-17", "Un traitement global qui agit à chaque fois"): ("sans code", "principe de conception"),
    ("2026-11-19", "« Équipe » (effectif, salaires, contrats)"): ("sans code", "le code demande Équipe après 24 h et ne demande jamais « Mes enchères »"),
    ("2026-12-02", "« Droit au but »"): ("sans code", "consigne de réponse"),
    ("2026-12-02", "Hockey Nation (et tout plan du jour) : réponse courte"): ("sans code", "« à brancher dans forme.py »"),
    ("2026-12-22", "Plan quotidien pour BasketVibe et Hockey Nation seulement"): ("sans code", "aucun interrupteur par jeu ; dépôt public : réglage GitHub"),
    ("2026-12-22", "Tâche planifiée quotidienne"): ("sans code", "tâche planifiée hors du dépôt"),
    ("2026-12-22", "« Programmer le plan HN »"): ("sans code", "tâche planifiée hors du dépôt"),
    ("2026-12-22", "Exception acceptée"): ("sans code", "exception pour un seul achat"),
    ("2026-12-23", "« On devrait pas utiliser ces infos »"): ("sans code", "le script capte encore les styles et mises des autres joueurs"),
    ("2026-12-29", "« programmer un que faire le lundi matin"): ("sans code", "tâche planifiée hors du dépôt ; mise en forme : consigne de réponse"),
    ("2026-12-29", "« Oublie pas tout doit être programmé"): ("sans code", "tâche planifiée hors du dépôt"),
    ("2026-12-29", "« continue à apprendre avec un ME »"): ("sans code", "tâche planifiée hors du dépôt"),
    # remplacées : la règle nouvelle porte le test nommé
    ("2026-12-21", "Jeunes en ligue"): ("remplacée", "test_2026_12_26_fiche_part_du_preset"),
    ("2026-12-03", "Fiche de ligue et de coupe générée par le code"): ("remplacée", "test_2026_12_26_fiche_part_du_preset"),
    ("2026-12-03", "« Jeunes en ligue »"): ("remplacée", "test_2026_12_26_fiche_part_du_preset"),
    ("2026-12-05", "Fiche de ligue : écran 2 et zones"): ("remplacée", "test_2026_12_26_fiche_part_du_preset"),
    ("2026-12-22", "Ligue et coupe : la compo tient compte de la défense"): ("remplacée", "test_2026_12_26_focus_leurre"),
    ("2026-12-02", "« Pas d'achat inutile »"): ("remplacée", "test_2026_12_22_adulte_trois_points_et_capacite_entiere"),
    ("2026-12-02", "« Pas de revente »"): ("remplacée", "test_2026_12_03_revente_sous_conditions"),
    ("2026-11-18", "Seuil DÉCIDÉ par Claude le 18/11"): ("remplacée", "test_2026_11_26_high_se_signe"),
}


# ---- Couverture : chaque ligne du fichier ----------------------------------------------------------------------------------

def lignes_md(texte):
    return [(m.group(1), l) for l in texte.splitlines() if (m := re.match(r"^\| (\d{4}-\d{2}-\d{2}) \|", l))]


def trous(texte):
    """Écarts entre le fichier des règles, les tests et NON_TESTEES ; liste vide = chaque règle a son test ou sa raison."""
    lignes = lignes_md(texte)
    couvre = lambda c, d, l: c[0] == d and c[1] in l  # noqa: E731
    cles = [(d, e) for d, e, _, _ in TESTS] + list(NON_TESTEES)
    res = [f"règle sans test : {l[:140]}" for d, l in lignes if not any(couvre(c, d, l) for c in cles)]
    res += [f"extrait introuvable dans le fichier : {c}" for c in cles if not any(couvre(c, d, l) for d, l in lignes)]
    for c in cles:  # un extrait ne couvre qu'une règle (ou ses doublons : même début de texte)
        debuts = {l.split("|")[3].strip()[:60] for d, l in lignes if couvre(c, d, l)}
        if len(debuts) > 1:
            res.append(f"extrait ambigu : {c}")
    res += [f"nom sans la date {d} : {f.__name__}" for d, _, f, _ in TESTS if d.replace("-", "_") not in f.__name__]
    noms = {f.__name__ for _, _, f, _ in TESTS}
    res += [f"{c} : remplacée par un test inconnu" for c, (k, r) in NON_TESTEES.items() if k == "remplacée" and r not in noms]
    return res


@regle("2026-12-29", "les matchs récents de l'adversaire officiel absents de la base")
def test_2026_12_29_historique_adversaire_demande_et_apercu_une_fois():
    import test_exports_adversaire as t
    _cas_28_12_ok(t.cas())


@regle("2026-12-29", "la page d'un match joué est demandée, amical compris")
def test_2026_12_29_page_du_match_joue_demandee():
    import test_exports_adversaire as t
    _cas_28_12_ok(t.cas_match_joue())


@regle("2026-12-29", "Plus de classement des autres ligues")
def test_2026_12_29_classement_de_ma_ligue_seulement():
    ecrans = [p["ecran"] for p in CFG["exports_periodiques"] if p.get("source") == "classement"]
    assert ecrans == ["Classement Tier 3 - League 13"], ecrans


@regle("2026-12-28", "l'analyse (facteur clé, point faible, joueurs, conseils vérifiés)")
def test_2026_12_28_analyse_dite_sans_la_demander():
    import test_analyse_match as t
    _cas_28_12_ok(t.cas())
    _cas_28_12_ok(t.cas_amical())


@regle("2026-12-28", "Pourquoi tu ne m'as pas parlé des recrutements")
def test_2026_12_28_hardwood_points_de_recrutement_toujours_dits():
    import test_aujourdhui_hardwood as t
    t.test_aucune_bourse_prochaine_les_points_vont_aux_juniors()


@regle("2026-12-28", "US Central sont plus facil")
def test_2026_12_28_hardwood_les_recrues_proches_d_abord():
    import test_aujourdhui_hardwood as t
    t.test_aucune_bourse_prochaine_les_points_vont_aux_juniors()


@regle("2026-12-28", "Pk autant eparpiller les recrues")
def test_2026_12_28_hardwood_trois_cibles_pas_six():
    import test_aujourdhui_hardwood as t
    t.test_aucune_bourse_prochaine_les_points_vont_aux_juniors()


@regle("2026-12-28", "le nombre de recrutement est lié au nombres de joueurs qui part")
def test_2026_12_28_hardwood_cibles_selon_les_departs():
    import test_aujourdhui_hardwood as t
    t.test_aucune_bourse_prochaine_les_points_vont_aux_juniors()


@regle("2026-12-28", "la règle des jeunes du 03/12 revient en ligue")
def test_2026_12_28_jeunes_sur_le_preset_sans_defaire_les_autres_regles():
    import test_preset_ligue_basketvibe as t
    _cas_28_12_ok(t.cas())


@regle("2026-12-28", "tout ce qu'on va faire doit etre coder")
def test_2026_12_28_les_verifications_faites_a_la_main_sont_codees():
    import test_aujourdhui_sixzeroleague as t
    t.test_achat_compare_la_meme_mesure()
    t.test_blesse_de_retour_avant_le_match_compte()
    t.test_meneur_de_l_enchere_dit()
    t.test_tactique_finances_analyse_toujours_dites()


@regle("2026-12-29", "pk tu n'as pas parler des infrastructures")
def test_2026_12_29_sixzero_infrastructure_et_fiche():
    import test_aujourdhui_sixzeroleague as t
    import test_fiche_html_sixzeroleague as p
    t.test_infrastructure_toujours_dite_avec_quoi_monter()
    t.test_infrastructure_avant_un_petit_achat_quand_l_argent_manque()
    t.test_fiche_complete()
    p.test_la_commande_genere_la_page()


@regle("2026-12-29", "et pk tu montes pas l'academie")
def test_2026_12_29_sixzero_refus_d_installation_explique():
    import test_aujourdhui_sixzeroleague as t
    t.test_installation_chere_dit_le_gain_et_le_prix()


@regle("2026-12-29", "tu fais plus les testes de la defense")
def test_2026_12_29_le_test_de_defense_des_amicaux_ne_disparait_pas():
    import test_exports_adversaire as t
    import test_fiche_amical_basketvibe as fiche
    _cas_28_12_ok(t.cas_amical_du_matin())
    _cas_28_12_ok(fiche.cas_test_defense())


@regle("2026-12-29", "tu m'as pas donne l'amical de demain")
def test_2026_12_29_les_matchs_de_demain_sont_dans_le_plan():
    import test_pages_manquantes as t
    t.test_matchs_de_demain_soir_dans_le_plan()


@regle("2026-12-29", "Coder la règle du solde")
def test_2026_12_29_solde_projete_negatif_aucune_enchere():
    import test_etat_jour as t
    with remplace(ej, _rows=ROWS_TE):
        _cas_28_12_ok(t.cas_solde_projete())


@regle("2026-12-29", "en sorte que ça soit reproductible")
def test_2026_12_29_calendrier_produit_par_le_code():
    import test_calendrier_basketvibe as t
    _cas_28_12_ok(t.cas())


@regle("2026-12-29", "Coder ce contrôle")
def test_2026_12_29_que_faire_plan_entier():
    import test_controle as t
    avant = t.controle.plan_du_jour
    t.controle.plan_du_jour = lambda: t.PLAN_CODE
    try:
        for nom, texte, ents, attendu in t.CAS_PLAN_ENTIER:
            fautes = [x for x in t.controle.fautes_de(texte, ents) if x.startswith(("m :", "q :"))]
            assert (not fautes) == (attendu or nom.startswith("m autre")), (nom, fautes)
    finally:
        t.controle.plan_du_jour = avant


@regle("2026-12-29", "« Wilton est un peu nul")
def test_2026_12_29_coachs_jeunes_avec_competences_de_match():
    import test_aujourdhui_hockeynation as t
    _cas_28_12_ok([(n, ok) for n, ok in t.decisions_28_12() if n.startswith("29/12")])


@regle("2026-12-30", "« Y a déjà deux coachs")
def test_2026_12_30_coachs_faibles_remplaces():
    import test_aujourdhui_hockeynation as t
    _cas_28_12_ok([(n, ok) for n, ok in t.decisions_28_12() if n.startswith("30/12")])


@regle("2026-12-30", "« Je veux tous les effectifs")
def test_2026_12_30_hockey_tous_les_effectifs():
    import test_fiche_hockeynation as t
    rates = [nom for nom, ok, _ in t.cas_places() if not ok]
    assert not rates, rates


@regle("2026-12-30", "« il faut regarder le potentiel aussi")
@regle("2026-12-30", "« si quelqu un lui propose PRO")
@regle("2026-12-30", "« pour les entraînements on attend")
def test_2026_12_30_hockey_potentiel_repli_gel():
    import test_aujourdhui_hockeynation as t
    mots = ("potentiel", "repli", "en route")
    rates = [nom for nom, ok in t.decisions_28_12() if nom.startswith("30/12") and any(m in nom for m in mots) and not ok]
    assert not rates, rates


@regle("2026-12-30", "« Hirano ne peut pas monter")
def test_2026_12_30_hockey_montee_sous_contrat():
    import test_fiche_hockeynation as t
    rates = [nom for nom, ok, _ in t.cas_places() if not ok]
    assert not rates, rates


@regle("2026-12-29", "« Quels joueurs dans chaque équipe")
def test_2026_12_29_etat_des_equipes():
    import test_etat_equipes_hockeynation as t
    _cas_28_12_ok(t.CAS)


@regle("2026-12-29", "« mets ce texte directement dans le repo pour tous les jeux »")
def test_2026_12_29_decisions_gardees_tous_les_jeux():
    import police
    import test_controle as t
    import test_police as p
    for nom, texte, ents, attendu in t.CAS_DECISIONS:
        assert (not [f for f in controle.fautes_de(texte, ents) if f.startswith("n :")]) == attendu, nom
    assert all(ok for _, ok in p.cas_tableau_decisions()), [n for n, ok in p.cas_tableau_decisions() if not ok]
    skill = (RACINE / ".claude" / "skills" / "retro-session" / "SKILL.md").read_text(encoding="utf-8")
    assert police.COLONNES_DECISIONS in skill
    for etape in ("règle générale", "contredit ou gêne une règle déjà gardée", "contrôle qui échoue si l'erreur revient", "vrai plan du jour"):
        assert etape in skill, etape
    assert "skill retro-session" in (RACINE / "CLAUDE.md").read_text(encoding="utf-8")


@regle("2026-12-29", "on devrait tous les juger non ?")
def test_2026_12_29_conseils_en_retard_juges_a_chaque_passage():
    import test_juger_conseils_basketvibe as t
    t.test_issue_separe_saisie_et_effet()
    t.test_les_amicaux_en_retard_sont_juges_les_plus_vieux_d_abord()
    t.test_un_vieux_match_absent_ne_bloque_pas_la_file()
    t.test_un_match_illisible_ne_bloque_pas_la_file()
    t.test_le_passage_le_dit_et_ne_tombe_jamais()


@regle("2026-12-29", "« Arrête de me dire tu as déplacé")
def test_2026_12_29_ne_pas_redemander_si_fait():
    import test_controle as t
    for nom, texte, ents, attendu in t.CAS_REDEMANDE:
        fautes = [x for x in t.controle.fautes_de(texte, ents) if x.startswith("o :")]
        assert (not fautes) == attendu, (nom, fautes)


@regle("2026-12-29", "« dans mes sessions je lui dis toujours code mais il fait rien »")
def test_2026_12_29_code_veut_dire_code():
    import test_controle as t
    for nom, texte, ents, attendu in t.CAS_ORDRE:
        assert (not [x for x in controle.fautes_de(texte, ents) if x.startswith("p :")]) == attendu, nom
    assert {p: controle.ordre_code(p) for p in t.ORDRES} == t.ORDRES
    for f in ("CLAUDE.md", ".claude/skills/brainstorming/SKILL.md"):
        assert "« code », « corrige », « go », « fais-le » = " in (RACINE / f).read_text(encoding="utf-8"), f


@regle("2026-12-29", "« Garde cette liste au cours de la saison")
def test_2026_12_29_suivi_des_equipes():
    import test_etat_equipes_hockeynation as t
    _cas_28_12_ok([(n, ok) for n, ok in t.CAS if n.startswith(("suivi", "effectif ancien"))])


@regle("2026-12-29", "« Dominé aux tirs, c est très petit")
def test_2026_12_29_analyse_par_trio():
    import test_lignes_hockeynation as t
    _cas_28_12_ok(t.CAS)
    page = (RACINE / "pipelines" / "etat_equipes_hockeynation.py").read_text(encoding="utf-8")
    assert "lignes_hockeynation" in page and "n'est pas dans le jeu" not in page


@regle("2026-12-29", "« Échange L3 et L4 »")
def test_2026_12_29_lineup_decidee_gardee():
    import test_fiche_tactique_hockeynation as t
    _cas_28_12_ok(list(t.decision_utilisateur()))


@regle("2026-12-29", "corrige moi cette très vilaine erreur de BasketVibe")
def test_2026_12_29_solde_projete_avec_la_billetterie():
    q = auj.REQUETES["gold.bv_finance_projection"]
    assert "moyenne.billet" in q and "vu.quand" in q  # le vrai SQL est joué par test_solde_projete_sql.py
    vue = (RACINE / "sql/gold/102_bv_billetterie_projection.sql").read_text(encoding="utf-8")
    assert "compte.n" in vue and "ticket_home" in vue


@regle("2026-12-29", "les 9 nouveautés doivent être intégrées et testées")
def test_2026_12_29_neuf_nouveautes_dans_les_fiches():
    import test_veille_basketvibe as t
    assert t.ecarts() == [] and {c[0] for c in t.CAS} >= set(range(1, 10)), t.ecarts()


@regle("2026-12-29", "TOUS les que faire doivent être sous la même forme")
def test_2026_12_29_meme_forme_pour_tous_les_jeux():
    import test_forme_commune as t
    import test_forme_hockeynation as h
    _cas_28_12_ok(t.cas())
    _cas_28_12_ok(h.cas())
    for f in ("plan_commun.py", "reponse_finale.py", "aujourdhui.py", "aujourdhui_hockeynation.py", "passage_quotidien.py"):
        t_ = (RACINE / "pipelines" / f).read_text(encoding="utf-8")
        assert "forme_commune" in t_ or "forme_hockeynation" in t_, f"{f} n'affiche pas la forme commune"


@regle("2026-12-29", "toutes les sessions doivent check leur jeu")
def test_2026_12_29_chaque_jeu_est_verifie():
    import test_verifier_jeux as t
    _cas_28_12_ok(t.cas())


@regle("2026-12-29", "dis-le-moi dans le que faire de demain … très important")
def test_2026_12_29_sixzero_pages_de_match():
    import test_aujourdhui_sixzeroleague as t
    for f in (t.test_pages_de_match_demain_dans_le_que_faire, t.test_pages_de_match_apres_ce_qui_a_une_heure_limite,
              t.test_page_ouverte_pendant_le_match_redemandee, t.test_lecture_en_panne_aucune_page_demandee, t.test_vente_sans_marche_frais_dit_ce_qui_manque):
        f()


@regle("2026-12-29", "code cette étude quand il y aura les matchs")
def test_2026_12_29_sixzero_etude_qui_demarre_seule():
    import test_aujourdhui_sixzeroleague as t
    import test_etude_me_sixzeroleague as e
    for f in (t.test_etude_dans_le_plan, t.test_etude_en_panne_le_plan_sort_en_entier, e.test_aucune_feuille_une_seule_phrase,
              e.test_les_deux_moteurs_ne_sont_jamais_melanges, e.test_rien_n_est_sur_sous_le_minimum, e.test_prochain_test_un_seul_reglage_contre_qui_et_combien):
        f()


@regle("2026-12-29", "il faut que tu codes les études du moteur pour Team Soccer")
def test_2026_12_29_teamsoccer_etude_du_moteur():
    import test_aujourdhui_teamsoccer as t
    import test_etude_me_teamsoccer as e
    for f in (t.test_etude_illisible_le_plan_sort_en_entier, t.test_consigne_et_formation_mesurees_entrent_dans_la_fiche,
              t.test_le_test_du_moteur_est_dans_la_fiche_de_l_amical, e.test_consigne_mesuree_remplace_la_regle_fixe,
              e.test_ecart_faible_ou_trop_peu_d_actions_garde_la_regle_fixe, e.test_formation_mesuree_a_adversaire_egal, e.test_prochain_test_une_seule_consigne):
        f()


@regle("2026-12-29", "toutes les autres différences pour Team Soccer tu les mets dans le plan de demain")
def test_2026_12_29_teamsoccer_questions_et_saisies():
    import test_aujourdhui_teamsoccer as t
    for f in (t.test_question_ouverte_reste_jusqu_a_sa_reponse, t.test_les_questions_du_30_12_sont_au_calendrier,
              t.test_composition_declaree_saisie_dit_ce_que_la_fiche_demande_encore, t.test_heure_de_la_declaration_lue_dans_le_registre,
              t.test_composition_declaree_la_veille_compte_encore, t.test_une_page_par_match_joue_cinq_par_jour,
              t.test_page_recue_deux_jours_sans_deroule_n_est_plus_demandee):
        f()


def _couples_ok(*fonctions):
    ko = [nom for f in fonctions for nom, ok in f() if not ok]
    assert not ko, ko


@regle("2026-12-29", "l'échange L3/L4 doit apparaître dans le que faire de demain")
def test_2026_12_29_hockey_echange_de_trios_rappele_puis_juge():
    import test_essai_lignes_hockeynation as t
    _couples_ok(t.regles, t.reconstitution, t.apres_le_verdict, t.plan_simule)


@regle("2026-12-29", "dominé au tir, c'est très très très petit")
def test_2026_12_29_hockey_lecture_des_matchs():
    import test_debut_saison_hockeynation as t
    assert all(c[1] for c in t.CAS), [c[0] for c in t.CAS if not c[1]]


@regle("2026-12-29", "le choix des recruteurs doit être automatique tous les jours")
def test_2026_12_29_hockey_recruteurs_chaque_jour():
    import test_recruteurs_hockeynation as t
    _couples_ok(t.regles, t.exactitude, t.lecture)


@regle("2026-12-29", "il faut faire des simulations et coder tout ça pour Þórsson")
def test_2026_12_29_hockey_echange_simule():
    import test_complements_hockeynation as c
    import test_echange_hockeynation as t
    _couples_ok(t.simulation, t.fiches, t.rendu, c.lectures_en_echec, c.tout_va_bien)


@regle("2026-12-30", "une vérification chaque nuit à 00:55")
def test_2026_12_30_verification_de_nuit():
    import datetime as dt
    import tempfile
    import verifier_jeux as v
    with tempfile.TemporaryDirectory() as d:
        etat = v.verifier("teamsoccer", v.taches()["teamsoccer"], dt.datetime(2026, 12, 30, 0, 55), d)
    assert etat[0] == "probleme", etat


@regle("2026-12-30", "fais quelque chose de très lisible, épuré et simple à lire")
def test_2026_12_30_presentation_epuree():
    import test_forme_commune as t
    import test_reponse_finale as fin
    assert [nom for nom, ok, _ in t.cas() if not ok] == []
    assert [c[0] for c in fin.cas() if not c[1]] == []


@regle("2026-12-30", "envoie le résultat de l'amical du matin qui arrive")
def test_2026_12_30_basketvibe_exports_de_la_nuit():
    import test_exports_adversaire as t
    import test_exports_basketvibe as mots
    _cas_28_12_ok(t.cas_amical_du_matin())
    _cas_28_12_ok(mots.cas())


@regle("2026-12-30", "un match a été joué, tu devrais savoir quel match a été joué")
def test_2026_12_30_teamsoccer_dernier_match_nomme():
    import test_aujourdhui_teamsoccer as t
    t.test_match_joue_que_la_base_ne_sait_pas_encore_fini()


@regle("2026-12-30", "League OK une fois, après tu as plus besoin de me demander")
def test_2026_12_30_sixzeroleague_calendrier_une_fois():
    import test_aujourdhui_sixzeroleague as t
    for f in (t.test_calendrier_demande_une_seule_fois_par_saison, t.test_saison_finie_le_nouveau_calendrier_est_demande,
              t.test_dernier_match_nomme_meme_sans_score):
        f()


@regle("2026-12-30", "problème sur Firefox pour sixzeroleague")
def test_2026_12_30_firefox_le_site_reste_intact():
    """Le scénario tourne dans test_userscripts (node) ; ici, sans node : rien n'est posé sur la page sans passer par share()."""
    noyau = (RACINE / "userscripts/core.js").read_text(encoding="utf-8")
    poses = re.findall(r"(?:page\.fetch|XHR\.open|XHR\.send|page\.history\[m\]) = (\w+)\(", noyau)
    assert poses == ["share"] * 4 and ".apply(this, arguments)" not in noyau, poses
    assert "mondeIsole" in (RACINE / "userscripts/test/scenarios.js").read_text(encoding="utf-8")


@regle("2026-12-30", "schedule oki pour cette fois mais apres plus besoin")
def test_2026_12_30_hardwood_calendrier_au_debut_de_saison():
    import test_aujourdhui_hardwood as t
    t.test_calendrier_demande_en_debut_de_saison_seulement()
    t.test_score_lu_sur_la_page_du_match()


@regle("2026-12-30", "un match tu devrais savoir l'equipe")
def test_2026_12_30_hardwood_match_nomme():
    import test_aujourdhui_hardwood as t
    t.test_chaque_match_recent_sans_page_est_nomme()
    t.test_exports_courts_et_sans_jargon()


@regle("2026-12-30", "il faut que tu me demandes les alerts")
def test_2026_12_30_hardwood_blesses_d_alerts():
    import test_aujourdhui_hardwood as t
    for f in (t.test_match_joue_alerts_et_page_du_match_jamais_schedule, t.test_blesse_d_alerts_sort_du_depth_chart_sans_roster,
              t.test_alerts_incomprise_jamais_aucun_blesse, t.test_roster_seulement_quand_il_sert):
        f()


@regle("2026-12-30", "on a jamais parler du player development")
def test_2026_12_30_hardwood_entrainement_et_evolution():
    import test_aujourdhui_hardwood as t
    for f in (t.test_development_apres_chaque_mise_a_jour_du_coaching, t.test_un_seul_entrainement_pour_l_equipe,
              t.test_reglage_inconnu_dit_et_cible_donnee, t.test_progression_dit_a_quoi_elle_sert):
        f()


@regle("2026-12-30", "prends le meilleur joueur")
def test_2026_12_30_hardwood_le_meilleur_a_chaque_poste():
    import test_aujourdhui_hardwood as t
    t.test_le_meilleur_joueur_a_chaque_poste()


@regle("2026-12-30", "expected défaite ou win")
def test_2026_12_30_hardwood_pronostic():
    import test_aujourdhui_hardwood as t
    t.test_pronostic_victoire_ou_defaite_et_bilan()


@regle("2026-12-30", "combien de prospect high")
def test_2026_12_30_hardwood_high_hors_region():
    import test_aujourdhui_hardwood as t
    t.test_recrue_hors_region_avec_un_high_ecartee()


@regle("2026-12-30", "problème de traduction")
def test_2026_12_30_hardwood_entrainement_traduit():
    import test_aujourdhui_hardwood as t
    t.test_entrainement_dit_en_francais()


@regle("2026-12-30", "à la place des fiches")
def test_2026_12_30_basketvibe_grande_page_a_la_place():
    import test_fiche_du_jour_basketvibe as t
    cas = {n: (ok, d) for n, ok, *d in t.reponse_une_seule_page()}
    assert all(ok for ok, _ in cas.values()), cas


@regle("2026-12-30", "l'académie, les transferts dans cette grosse page")
def test_2026_12_30_basketvibe_grande_page_complete():
    import test_fiche_du_jour_basketvibe as t
    cas = list(t.parties())
    assert all(ok for _, ok, *_ in cas), [n for n, ok, *_ in cas if not ok]


@regle("2026-12-30", "des choses répétitives")
def test_2026_12_30_teamsoccer_fiche_sans_rien():
    import test_aujourdhui_teamsoccer as t
    t.test_fiche_porte_toutes_les_actions()


@regle("2026-12-30", "il me le faut pour tous")
def test_2026_12_30_tennis_calendrier_des_exports():
    import test_calendrier_exports as t
    cas = list(t.cas_tennis())
    assert all(ok for _, ok, *_ in cas), [n for n, ok, *_ in cas if not ok]


def _cas_hockey_30_12(*mots):
    """Cas du 30/12 dont le nom contient un de ces mots : fonctions de debut_saison, puis plan entier sur les relevés de la nuit."""
    import test_debut_saison_hockeynation as tds
    cas = [(n, ok) for n, ok in [*tds.CAS, *TH.exports_30_12()] if any(m in n for m in mots)]
    assert len(cas) >= 2, mots
    _tous_ok(cas)


@regle("2026-12-30", "avant 20 h ? on est à minuit")
def test_2026_12_30_hockey_echeance_jamais_passee():
    _cas_hockey_30_12("échéance", "Frenzy", "31/12 : Free Agent Center")


@regle("2026-12-30", "roster, est-ce que c'est nécessaire chaque jour")
def test_2026_12_30_hockey_exports_tant_qu_ils_servent():
    _cas_hockey_30_12("les cinq lignes", "tranché", "coachs", "jour 40", "31/12")


@regle("2026-12-30", "ça doit être avec la ligne suivante contract talks")
def test_2026_12_30_hockey_contract_talks_puis_salary_cap():
    _cas_hockey_30_12("ligne à ligne", "Contract talks", "prolongations", "une offre d'agent libre attend", "pas urgent")


@regle("2026-12-30", "roster Islande, attendre que je te dise")
def test_2026_12_30_hockey_nations_en_attente():
    import test_etat_equipes_hockeynation as t
    import yaml
    _cas_hockey_30_12("nations")
    _tous_ok([(n, ok) for n, ok in t.CAS if "nations" in n])
    nations = yaml.safe_load((RACINE / "docs/attentes/jeux/hockeynation.yaml").read_text(encoding="utf-8"))["fraicheur"]["nations"]
    assert set(nations["equipes"]) == {"ISL", "ISL21"} and "nations.ouvert" in (RACINE / ".claude/skills/hockeynation-aujourdhui/SKILL.md").read_text(encoding="utf-8")


@regle("2026-12-30", "roster Huaraz, je te l'ai fait il n'y a pas longtemps")
def test_2026_12_30_hockey_effectif_de_huaraz():
    import test_etat_equipes_hockeynation as t
    _cas_hockey_30_12("Huaraz")
    _tous_ok([(n, ok) for n, ok in t.CAS if n.startswith("effectif ancien")])
    assert "À exporter : " not in (RACINE / "pipelines" / "etat_equipes_hockeynation.py").read_text(encoding="utf-8")


@regle("2026-12-30", "il veut échanger LW/RW U21")
def test_2026_12_30_hockey_un_de_nos_joueurs_demande():
    import test_echange_hockeynation as t
    _couples_ok(t.joueur_demande)


@regle("2026-12-30", "j'hésite vraiment pour le 1 de Þórsson")
def test_2026_12_30_hockey_ce_qui_ferait_donner_le_premier_tour():
    import test_echange_hockeynation as t
    _tous_ok([(n, ok) for n, ok in t.rendu() if "30/12" in n or "clos" in n or "décidé" in n])
    ouverts = {c["nom"] for c in t.ec.lire_cibles()}
    fichier = {c["nom"]: c for c in json.loads(t.ec.CIBLES.read_text(encoding="utf-8"))}
    assert ouverts == {n for n, c in fichier.items() if c.get("statut") != "clos"} and {"Þórsson", "Sveinbjörnsson"} <= set(fichier)


@regle("2026-12-30", "on a aussi deux equipes pour ce jeu", partiel="FMP n'a pas encore de plan du jour")
def test_2026_12_30_fmp_calendrier_des_deux_equipes():
    import jeux_lite as jl
    reg = jl.charger()
    treve = jl.calendrier(reg, [], dt.date(2026, 12, 28), "fmp")
    assert "championnat" not in treve and "soins" in treve  # avant la saison 18 : aucun match de championnat
    s = jl.calendrier(reg, [], dt.date(2027, 1, 4), "fmp")
    assert "19:40  fmp  Chomelix Cows : championnat" in s and "21:05  fmp  Ben Ahmed Donkey : championnat" in s


@regle("2026-12-30", "fais des fiches dans l'autre qui change en rouge")
def test_2026_12_30_fmp_fiche_a_cases_rouges():
    import test_fiche_fmp as t
    t.test_rouge_sur_la_seule_case_qui_change()


@regle("2026-12-30", "fiche périmée ??? je l'ai faite hier")
def test_2026_12_30_fiche_de_la_veille_valable():
    import test_reponse_finale as tr
    _cas_28_12_ok(x for x in tr.cas() if x[0].startswith("fiche pas refaite"))
    import subprocess
    r = subprocess.run([sys.executable, "-I", str(ICI / "test_fraicheur.py")], capture_output=True, text=True, encoding="utf-8")
    assert r.returncode == 0 and "aperçu pris la veille (26 h) -> ligue ouverte" in r.stdout, r.stdout[-1500:]


@regle("2026-12-30", "ne pas demander d'export pour les amicaux")
def test_2026_12_30_jamais_un_export_avant_un_amical():
    import ast
    import test_calendrier_basketvibe as tc
    _cas_28_12_ok(x for x in tc.cas() if x[0].startswith("jamais un export avant un amical"))
    # aucune phrase du code BasketVibe ne demande une page avant un amical, sauf l'ancien mode « blocage » éteint
    for f in sorted(ICI.glob("*.py")):
        if f.name.startswith("test_") or "hockeynation" in f.name or "teamsoccer" in f.name:
            continue
        for n in ast.walk(ast.parse(f.read_text(encoding="utf-8"))):
            if isinstance(n, ast.Constant) and isinstance(n.value, str) and "onglet tactique" in n.value.lower():
                assert "amical" not in n.value.lower(), (f.name, n.lineno, n.value[:200])


@regle("2026-12-30", "Damiani à acheter mais pas contrôlé")
def test_2026_12_30_transferts_definitifs():
    import test_passage_quotidien as tp
    import test_reponse_finale as tr
    _cas_28_12_ok(x for x in tr.cas() if x[0].startswith("transferts : le contrôlé"))
    _cas_28_12_ok(tp.cas_police_suivant())


@regle("2026-12-30", "crée une même fiche que pour Hockey Nation")
def test_2026_12_30_une_fiche_basketvibe():
    import test_fiche_du_jour_basketvibe as t
    _cas_28_12_ok(t.cas())


@regle("2026-12-30", "quand je relis les réponses je les vois deux fois")
def test_2026_12_30_reponse_affichee_une_fois():
    """Les trois contrôles de fin de réponse : la sortie d'une commande de jeu passe sans rien, un vrai manque demande un complément, jamais
    toute la réponse ; aucun skill de jeu ne la fait afficher avant la fin."""
    import json
    import tempfile
    import forme
    import forme_commune
    plan = forme_commune.rendre({"jeu": "Six Zero League", "maintenant": dt.datetime(2026, 12, 30, 11, 0), "faire": [("🟥", "Tactique", "Lance le test avant 21:00")]})
    cmd = {"type": "assistant", "message": {"model": "claude-sonnet", "content": [{"type": "tool_use", "name": "Bash", "input": {
        "command": "python -I pipelines/aujourdhui_sixzeroleague.py"}}]}}

    def lancer(hook, texte, demande, *ops):
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / "t.jsonl"
            f.write_text("\n".join(json.dumps(x) for x in ({"type": "user", "message": {"content": demande}}, *ops)), encoding="utf-8")
            r = subprocess.run([sys.executable, str(ICI / hook)], input=json.dumps({"last_assistant_message": texte, "transcript_path": str(f), "session_id": ""}),
                               capture_output=True, text=True, encoding="utf-8")
        assert r.returncode == 0, r.stderr[-800:]
        return json.loads(r.stdout)["reason"] if r.stdout.strip() else ""
    for d in ("que faire", "fait", "j'ai fait les exports", "les exports sont faits"):
        assert [lancer(h, plan, d, cmd) for h in ("forme.py", "controle.py", "police.py")] == ["", "", ""], d
    for h, texte, d in (("controle.py", plan, "j'ai vendu Baron"), ("forme.py", "| Priorité | Catégorie | Action |\n|---|---|---|\n| haute | Divers | rien à faire |", "que faire"),
                        ("police.py", "Je n'ai pas tout lu.", "que faire")):
        raison = lancer(h, texte, d, cmd)
        assert forme.DEJA_AFFICHEE.strip() in raison and "Réécris" not in raison, (h, raison)
    for f in sorted((ICI.parent / ".claude" / "skills").glob("*-aujourdhui/SKILL.md")):
        assert "Affiche sa sortie telle quelle" not in f.read_text(encoding="utf-8"), f


@regle("2026-12-30", "ta question, c'est pas le moment")
def test_2026_12_30_rien_d_interne_dans_la_reponse():
    import nouveautes_basketvibe
    import test_reponse_finale as tr
    assert nouveautes_basketvibe.QUESTION_POSEE is False
    _cas_28_12_ok(x for x in tr.cas() if x[0].startswith("appris"))


@regle("2026-12-30", "20 minutes c'est très long")
def test_2026_12_30_trois_lectures_et_une_seconde_chance():
    import test_que_faire_blocs as tq
    _cas_28_12_ok(x for x in tq.cas_a6() if x[0] in ("test_trois_lectures_de_front", "test_lecture_expiree_relue_une_fois", "test_base_muette_pas_de_seconde_chance"))


@regle("2026-12-30", "lancer le test, c'est bien, ca veut dire qu'on essaye de comprendre le ME")
def test_2026_12_30_sixzeroleague_test_accepte():
    import test_aujourdhui_sixzeroleague as t
    import test_etude_me_sixzeroleague as e
    for f in (t.test_test_accepte_en_rouge_jusqu_a_l_export, e.test_test_accepte_plus_jamais_propose_et_compte,
              e.test_verdict_rendu_seul_au_dernier_match, e.test_verdict_ecrit_dans_le_registre_des_tests, e.test_le_test_accepte_du_depot_se_lit):
        f()


@regle("2026-12-30", "que si endurance pourrie on les vire")
def test_2026_12_30_teamsoccer_endurance_basse():
    import test_aujourdhui_teamsoccer as t
    t.test_endurance_trop_basse_ni_entrainement_ni_revelation()


@regle("2026-12-30", "corrige ce tsc tu commences a m'enerver")
def test_2026_12_30_page_lue_le_plan_tranche():
    import test_aujourdhui_teamsoccer as t
    t.test_page_hpc_lue_le_plan_tranche()


@regle("2026-12-30", "je vends shimizu, action lie a cette vente")
def test_2026_12_30_teamsoccer_suite_d_une_vente():
    import test_aujourdhui_teamsoccer as t
    t.test_vente_declaree_paie_les_places()


@regle("2026-12-30", "je peux acheter que 1 place basique")
def test_2026_12_30_teamsoccer_places_deja_achetees():
    import test_aujourdhui_teamsoccer as t
    t.test_places_declarees_malgre_un_export_sans_detail()
    t.test_le_solde_exporte_apres_le_releve_fait_foi()
    t.test_un_achat_declare_apres_la_caisse_du_jour_est_paye()


@regle("2026-12-30", "analyse lance les tous seuls")
def test_2026_12_30_teamsoccer_analyses_toutes_seules():
    import test_aujourdhui_teamsoccer as t
    t.test_les_analyses_se_lancent_toutes_seules()


@regle("2026-12-30", "tu dois me dire ca lndi")
def test_2026_12_30_teamsoccer_versement_le_lundi():
    import test_aujourdhui_teamsoccer as t
    t.test_haute_performance_page_pas_lue_puis_bareme()


@regle("2026-12-30", "prends exemple sur hockeynation avec les onglets en hauts")
def test_2026_12_30_teamsoccer_fiche_a_onglets():
    import test_fiche_html_teamsoccer as t
    t.test_onglets_en_haut_comme_hockey_nation()


@regle("2026-12-30", "on devrait finir tous les releves les promouvoir ou virer")
def test_2026_12_30_teamsoccer_finir_un_jeune():
    import test_aujourdhui_teamsoccer as t
    for f in (t.test_academie_une_revelation_par_club_et_jeune_complet, t.test_chaque_jeune_complet_a_son_verdict):
        f()


@regle("2026-12-30", "le stade faut le monter pas de reflexion")
def test_2026_12_30_teamsoccer_stade_puis_entraineur():
    import test_aujourdhui_teamsoccer as t
    for f in (t.test_argent_libre_va_au_stade_rentable, t.test_argent_de_la_cible_n_est_pas_depense_deux_fois, t.test_types_de_places_dans_l_ordre,
              t.test_entraineur_monte_avec_l_argent_libre, t.test_vente_seulement_en_surnombre_et_avec_accord, t.test_joueur_declare_vendu_ou_garde):
        f()


@regle("2026-12-30", "l'entraineur est deja monte au niveau 3 dans chomelix cows")
def test_2026_12_30_teamsoccer_section_club():
    import test_aujourdhui_teamsoccer as t
    for f in (t.test_argent_jeunes_et_recrutement_dans_la_fiche, t.test_declarations_de_stade_et_d_entraineur, t.test_le_registre_reel_du_30_12_change_le_plan):
        f()


@regle("2026-12-30", "fais ta proposition pour tester")
def test_2026_12_30_teamsoccer_section_test_du_moteur():
    import test_aujourdhui_teamsoccer as t
    for f in (t.test_le_test_du_moteur_est_dans_la_fiche_de_l_amical, t.test_les_questions_du_30_12_sont_au_calendrier):
        f()


@regle("2026-12-30", "ca donne un tres bon joueur, donc on doit vraiment le faire")
def test_2026_12_30_teamsoccer_haute_performance():
    import test_aujourdhui_teamsoccer as t
    for f in (t.test_haute_performance_page_pas_lue_puis_bareme, t.test_page_manual_hpc_se_lit_en_une_commande,
              t.test_haute_performance_seulement_avec_des_tsc_et_avec_accord):
        f()


@regle("2026-12-30", "tres tres long aussi non ??")
def test_2026_12_30_teamsoccer_une_seule_commande():
    import test_aujourdhui_teamsoccer as t
    for f in (t.test_commande_ecrit_le_plan_et_la_fiche, t.test_la_documentation_dit_la_meme_chose_que_le_code):
        f()


@regle("2026-12-30", "la fiche est mauvaise, il faut la retravailler")
def test_2026_12_30_hardwood_fiche_comme_sixzero():
    import test_aujourdhui_hardwood as h
    import test_fiche_html_hardwood as p
    h.test_fiche_complete_dans_l_ordre()
    p.test_seules_les_cases_a_changer_sont_rouges()
    p.test_donnee_inconnue_en_blanc()
    p.test_lien_seulement_si_la_page_montre_la_fiche()


@regle("2026-12-30", "reproduire les games start half time adjustement")
def test_2026_12_30_hardwood_game_start_et_mi_temps_recopies():
    import test_aujourdhui_hardwood as h
    h.test_mi_temps_recopiee_dans_la_fiche()
    h.test_fiche_tactique_dans_l_ordre_de_l_ecran()
    h.test_conditions_de_mi_temps_en_francais()


@regle("2026-12-30", "qu'on lisse les recrutements et pas 0 ou 9")
def test_2026_12_30_hardwood_recrutement_lisse():
    import test_aujourdhui_hardwood as h
    h.test_plan_de_recrutement_etale_sur_les_saisons()


@regle("2026-12-30", "il me reste 26 points, ne doit on pas les mettre")
def test_2026_12_30_hardwood_tous_les_points_places():
    import test_aujourdhui_hardwood as h
    h.test_points_sur_toutes_les_recrues_utiles()
    h.test_reserve_seulement_en_fin_de_saison()


@regle("2026-12-30", "il n'y a qu'un additional training")
def test_2026_12_30_hardwood_un_seul_entrainement():
    import test_aujourdhui_hardwood as h
    h.test_un_seul_entrainement_pour_l_equipe()
    h.test_entrainement_choisi_pour_ceux_qui_jouent()
    h.test_reglage_actuel_lu_puis_declare()


@regle("2026-12-30", "pas compris ton joueur a quoi ca sert")
def test_2026_12_30_hardwood_progression_dans_la_fiche():
    import test_aujourdhui_hardwood as h
    h.test_progression_dit_a_quoi_elle_sert()


@regle("2026-12-30", "il n'y a pas de transferts dans ce jeu")
def test_2026_12_30_hardwood_jamais_transferts():
    import test_aujourdhui_hardwood as h
    h.test_jamais_transferts_ni_finances()


@regle("2026-12-30", "entraineur et entraineur adjoint quand est ce que tu decides")
def test_2026_12_30_hardwood_calendrier_des_controles():
    import test_aujourdhui_hardwood as h
    h.test_quand_chaque_decision_est_prise()


@regle("2026-12-30", "une ligne par action, le lien de la fiche, et ce qu'on apprend")
def test_2026_12_30_hardwood_que_faire_court():
    import test_aujourdhui_hardwood as h
    import test_etude_me_hardwood as e
    h.test_que_faire_court_et_clair()
    h.test_etude_en_clair_deux_phrases_et_le_lien()
    e.test_rapport_commence_par_le_clair()


def _fiche_hockey(*debuts):
    """Les cas de la grande fiche Hockey Nation qui commencent ainsi : chacun existe et passe (un seul rendu pour toutes les règles)."""
    import test_fiche_hockeynation as t
    if not hasattr(_fiche_hockey, "cas"):
        _fiche_hockey.cas = t.rendu()
    for debut in debuts:
        _tous_ok([(n, ok) for n, ok in _fiche_hockey.cas if n.startswith(debut)] or [(f"cas disparu : {debut}", False)])


@regle("2026-12-30", "pourquoi il m'a pas donné une fiche comme les autres jeux")
def test_2026_12_30_hockey_la_grande_fiche():
    _fiche_hockey("toutes les parties", "des tableaux", "du français simple", "le que-faire donne", "il ne recopie plus", "les mêmes nombres", "« À faire »",
                  "chaque joueur du club", "une seule page", "la légende", "aucun carré", "page publiée", "avant « fait »", "au passage suivant", "si la fiche échoue")
    code = (RACINE / "pipelines" / "aujourdhui_hockeynation.py").read_text(encoding="utf-8")
    assert "fiche_hockeynation.passer(" in code and "fiche_hockeynation.rendre(" in code and "fiche_hockeynation.fichier(" in code  # appelée par la commande du jour


@regle("2026-12-30", "fais dans l'ordre que je t'exporte")
def test_2026_12_30_hockey_composition_dans_l_ordre_des_onglets():
    _fiche_hockey("PRO contre", "Huaraz Lamas contre", "en rouge les cases", "rien ne change", "le jour où l'adversaire", "composition du jeu jamais", "plan de jeu des unités")


@regle("2026-12-30", "même si Jasiński change pas il faut le mettre")
def test_2026_12_30_hockey_entrainement_complet_des_quatre_equipes():
    _fiche_hockey("PRO commence", "PRO : un tableau", "FRM : un tableau", "U21 : un tableau", "U17 : un tableau", "Arhosuo est", "Arnold est", "Jóhannesson est", "van Hoorn est", "Krenn est",
                  "l'ordre U17", "contrôle : le joueur absent", "ordre jamais relevé", "avant tes exports")


@regle("2026-12-30", "dans la grosse fiche tu verrais du blanc")
def test_2026_12_30_hockey_ce_qui_manque_se_voit_en_blanc():
    _fiche_hockey("un nouveau sans compétence", "contrôle : le joueur absent", "composition du jeu jamais")


@regle("2026-12-30", "remettre chaque jour jusqu'au premier match la fiche des équipes")
def test_2026_12_30_hockey_equipes_sur_quatre_saisons_chaque_jour():
    _fiche_hockey("effectifs n à n+3", "un joueur aligné", "Jóhannesson : l'équipe", "le lendemain", "deuxième passage", "après le premier match PRO", "effectifs pas lus", "le joueur qui doit changer")


@regle("2026-12-30", "un calendrier qui me dit")
def test_2026_12_30_calendrier_des_exports_dans_chaque_fiche():
    import calendrier_exports
    import test_calendrier_exports as t
    ko = [(x[0], *x[2:]) for x in t.cas() if not x[1]]
    assert not ko, ko[:2]
    for f, jeu in (("aujourdhui_sixzeroleague.py", "sixzeroleague"), ("aujourdhui_hardwood.py", "hardwood"), ("aujourdhui_teamsoccer.py", "teamsoccer"),
                   ("fiche_hockeynation.py", "hockeynation"),
                   ("aujourdhui_derbymanager.py", "derbymanager")):
        assert f'calendrier_exports.de("{jeu}"' in (ICI / f).read_text(encoding="utf-8"), f
    assert calendrier_exports.de("sixzeroleague", None, None) == ""  # en panne : la section manque, jamais le plan


@regle("2026-12-31", "Queen of the South (547) seulement")
def test_2026_12_31_derby_manager_un_seul_club():
    import forme
    import test_aujourdhui_derbymanager as d
    d.test_un_seul_club()
    assert "marmandes" not in forme.JEUX["derbymanager"]
    sql = (ICI.parent / "sql/silver/065_dm_queen_seul.sql").read_text(encoding="utf-8")
    assert "307" not in re.sub(r"--[^\n]*", "", sql) and "delete" not in sql.lower()


@regle("2026-12-30", "très très long aussi non")
def test_2026_12_30_page_citee_sans_relancer_la_commande():
    import test_fiche_html_teamsoccer as t
    t.test_lien_seulement_si_la_page_montre_la_fiche()
    for jeu in ("teamsoccer", "sixzeroleague", "hardwood", "tenniswebmanager", "basketvibe", "hockeynation", "derbymanager"):
        s = (ICI.parent / f".claude/skills/{jeu}-aujourdhui/SKILL.md").read_text(encoding="utf-8")
        assert "ne relance pas" in s or "ne relance rien" in s or "ne pas relancer" in s, jeu


@regle("2026-12-30", "code ca comme processus pour un nouveau jeu")
def test_2026_12_30_processus_nouveau_jeu():
    import test_nouveau_jeu as t
    t.test_les_conditions_du_jeu_d_abord()
    t.test_etapes_lues_sur_les_fichiers()


@regle("2026-12-30", "tous les joueurs, tous les jeunes, tous les scouts", partiel="les pages non reçues sont listées")
def test_2026_12_30_fmp_fiche_du_club_entier():
    import test_fiche_fmp_club as t
    t.test_tous_les_joueurs_par_equipe()
    t.test_scouts_tous_avec_leurs_six_notes()
    t.test_un_releve_ancien_est_dit_ancien()


@regle("2026-12-30", "si je te dis saisie tu me crois")
def test_2026_12_30_declare_vaut_fait():
    import test_aujourdhui_teamsoccer as t
    t.test_composition_declaree_saisie_dit_ce_que_la_fiche_demande_encore()


@regle("2026-12-30", "tu n'as toujours pas lu le tsc")
def test_2026_12_30_teamsoccer_page_tsc_donnee_a_lire():
    import aujourdhui_teamsoccer as ts
    assert ts.page_hpc(lambda sql: (["q"], [("30/12 10:00", "dom", "u", "Manual HPC", "150 TSC = 90")])) == ("30/12 10:00", "150 TSC = 90")
    assert ts.page_hpc(lambda sql: (["q"], [])) == () and ts.page_hpc(lambda sql: 1 / 0) == ()
    assert "page_hpc(executer" in (ICI / "aujourdhui_teamsoccer.py").read_text(encoding="utf-8")


@regle("2026-12-30", "me mettre en avant les meilleurs joueurs avec leur potentiel")
def test_2026_12_30_fmp_potentiel_et_talents():
    import test_fiche_fmp_joueur as t
    t.test_une_fiche_lue_potentiel_et_talents()
    t.test_les_meilleurs_potentiels_en_tete_et_les_inconnus_a_la_fin()


@regle("2026-12-30", "avec les onglets en hauts pour les equipes")
def test_2026_12_30_hardwood_onglets():
    import test_fiche_html_hardwood as t
    t.test_onglets_en_haut_comme_hockeynation()


@regle("2026-12-30", "j'ai mis le recrutement, aussi change dans la fiche")
def test_2026_12_30_hardwood_recrutement_declare():
    import test_aujourdhui_hardwood as t
    t.test_points_declares_places_reportes_dans_la_fiche()


@regle("2026-12-30", "il faut parler de ben ahmed")
def test_2026_12_30_fmp_les_deux_clubs_et_qui_scouter():
    import test_fiche_fmp_joueur as t
    t.test_les_deux_clubs_sont_toujours_dits_et_jamais_d_u18()
    t.test_qui_scouter_avec_quoi()


@regle("2026-12-30", "onglets en hauts pour les equipes infra entrainement")
def test_2026_12_30_fmp_onglets_et_ordre_des_clubs():
    import test_fiche_fmp as t
    t.test_tout_chomelix_puis_tout_ben_ahmed_avec_des_onglets()


@regle("2026-12-30", "tu me dis pas scout les 5")
def test_2026_12_30_fmp_jeunes_de_l_academie():
    import test_fiche_fmp_club as t
    t.test_les_jeunes_de_l_academie_sont_lus_et_tries()


@regle("2026-12-30", "corrige le fait que tu n'es pas vu l'academie")
def test_2026_12_30_fmp_jamais_zero_jeune_sans_la_page():
    import test_fiche_fmp_jeunes as t
    t.test_l_academie_est_lue_sur_la_page_et_pas_sur_une_reponse_vide()
    t.test_des_jeunes_non_lus_ne_deviennent_jamais_zero()


@regle("2026-12-30", "les scouts peuvent scouter une fois tous les jours")
def test_2026_12_30_fmp_un_scout_un_joueur_par_jour():
    import test_fiche_fmp_jeunes as t
    t.test_un_scout_libre_une_seule_fois_par_jour()
    t.test_assez_de_rapports_on_ne_scoute_plus()


@regle("2026-12-30", "quels entrainements leur mettre")
def test_2026_12_30_fmp_jeunes_a_suivre_avec_controle():
    import test_fiche_fmp_jeunes as t
    t.test_entrainement_compo_et_controle()


@regle("2026-12-30", "ils doivent pas rentrer")
def test_2026_12_30_fmp_actions_lisibles():
    import test_fiche_fmp_jeunes as t
    t.test_les_actions_se_lisent_dans_l_onglet_a_faire()


@regle("2026-12-30", "quels sont les postes qui nous manquent")
def test_2026_12_30_joueurs_reperes_au_plan():
    import test_echange_hockeynation as t
    cas = [(n, ok) for n, ok in t.rendu() if "repéré" in n]
    assert len(cas) == 3 and all(ok for _, ok in cas), cas


@regle("2027-01-02", "Encore une fois game tactics")
def test_2027_01_02_hardwood_exports_pas_repetes():
    import test_aujourdhui_hardwood as t
    t.test_game_tactics_pas_redemande_chaque_jour()
    t.test_match_joue_demande_meme_si_les_feuilles_ne_se_lisent_pas()
    t.test_news_demandee_une_fois_par_semaine()


def test_couverture_de_toutes_les_regles():
    texte = REGLES_MD.read_text(encoding="utf-8")
    assert trous(texte) == [], "\n".join(trous(texte))
    assert "une règle nouvelle n'est écrite qu'avec son test dans test_regles_comportement.py" in texte
    nouvelle = "| 2027-01-01 | Plan | « une règle sans test » | — |"
    assert trous(texte + "\n" + nouvelle) == [f"règle sans test : {nouvelle}"]  # le contrôle voit bien une règle ajoutée sans test


@regle("2027-01-01", "les décisions pour transfert on en parle dimanche ou lundi")
def test_2027_01_01_fmp_transferts_dimanche():
    import test_aujourdhui_fmp as t
    t.test_pas_de_transferts_avant_dimanche_ni_de_ligne_a_zero()


@regle("2027-01-01", "bijelic est bien ail")
def test_2027_01_01_fmp_lecture_du_jeu():
    import test_fiche_fmp_vue as t
    t.test_les_numeros_des_types_sont_ceux_affiches_par_le_jeu()
    t.test_un_scout_parti_n_est_pas_propose_aujourd_hui()


@regle("2027-01-01", "quel entraînement lui mettre")
def test_2027_01_01_fmp_recrue_entrainement_et_scout():
    import test_fiche_fmp_vue as t
    t.test_une_recrue_a_son_entrainement_et_son_scout()


@regle("2027-01-01", "Je les ai embzucher")
def test_2027_01_01_fmp_jeune_engage_plus_a_engager():
    import test_aujourdhui_fmp as t
    t.test_un_jeune_engage_n_est_plus_a_engager()


@regle("2027-01-01", "tu dois demander News aussi")
def test_2027_01_01_hardwood_news_demandee():
    import test_aujourdhui_hardwood as t
    t.test_news_demandee_une_fois_par_semaine()


@regle("2026-12-31", "on prend un coach on peut pas le remplacer")
def test_2026_12_31_coach_pris_dans_la_saison_et_echange_valide():
    import inspect
    import decisions_hockeynation as dh
    import projection_hockeynation as ph
    code = inspect.getsource(dh.lignes_coachs)
    assert "verrouilles" in code and "GAIN_FRANC" in code and "at_club_since_season" in dh.Q_PRIS_SAISON
    dits = [{"nom": "A", "equipe": None, "depuis": "x"}, {"nom": "B", "equipe": "FRM", "depuis": "x", "joueur": {"note": 59}}]
    js = ph.arrivees(ph.recrues([{"nom": "A", "equipe": "U21"}], dits), ph.declares(dits, {}))
    assert [(j["nom"], j["equipe"]) for j in js] == [("B", "FRM")], js
    import datetime as dt
    import aujourdhui_hockeynation as hn
    lu = hn.entrainement_declare(["- 11:49 — entraînement PRO ressaisi (déclaré)."], dt.date(2026, 12, 31))
    assert lu == {"PRO": dt.datetime(2026, 12, 31, 11, 49)}, lu


@regle("2026-12-31", "pas des picks a l'infi")
def test_2026_12_31_premier_tour_garde_et_entrainement_declare():
    import inspect
    import datetime as dt
    import aujourdhui_hockeynation as hn
    import echange_hockeynation as ec
    assert ec.TOUR_GARDE == 1 and 'x["tour"] > TOUR_GARDE' in inspect.getsource(ec.repere)
    assert hn.entrainement_declare(["- 11:49 — entraînement PRO ressaisi."], dt.date(2026, 12, 31))["PRO"].hour == 11


@regle("2026-12-31", "rien a changer ne sert a rien")
def test_2026_12_31_hockeynation_sans_bruit():
    import datetime as dt
    import forme_hockeynation as fh
    t = fh.rendre("# Que faire — Hockey Nation\n\n## À saisir aujourd'hui\n\n### PRO contre Ours, 19:00 — avant 18:00\n\nSaisis la lineup PRO. 0 case(s) à changer.\n\n"
                  "Entraînement U17 : rien à changer (relevé du jeu le 29/12 10:00)\n\nEn mission, rien à placer : A\n\n---\n", dt.datetime(2026, 12, 31, 11, 0))
    assert not any(x in t for x in ("0 case", "inchangé", "Rien à signaler", "Jeunes")), t


@regle("2026-12-30", "onglets en hauts")
def test_2026_12_30_fiche_a_onglets_pour_tout_nouveau_jeu():
    import tempfile
    import fiche_html_sixzeroleague as szp
    import nouveau_jeu
    h, _ = szp.page("# F\n\n## À faire\n\nx\n\n## Les sept et les remplaçants\n\ny\n")
    assert "<nav>" in h and ">Équipe</a>" in h, h
    with tempfile.TemporaryDirectory() as tmp:
        etapes = nouveau_jeu.etapes({"slug": "x"}, [], Path(tmp))
        assert any("onglets" in e[0] and "fiche_onglets" in e[2] for e in etapes), etapes


@regle("2026-12-30", "juste valide le")
def test_2026_12_30_tactique_declaree_saisie_validee():
    import datetime as dt
    import aujourdhui_sixzeroleague as sz
    jour = dt.date(2026, 12, 30)
    d = {"captures": [{"endpoint": "/teams/mine/tactics/default", "captured_at": "2026-12-30 09:48:00+00:00"}]}
    registres = [(jour, "- [13:00 utc] [clé=composition] right-center mis à la place de left-center (« fait le changement right center »)")]
    assert sz.saisie_tenue(d, registres, "right-center") and not sz.saisie_tenue(d, registres, "left-center")


def test_jamais_dans_les_rouges_connus():
    assert "test_regles_comportement" not in porte_tests.rouges_connus()


@regle("2026-12-30", "pense toujours a mettre des couleurs", partiel="appliqué à la fiche FMP ; les autres jeux à leur prochaine session")
def test_2026_12_30_couleurs_pour_voir_vite():
    import test_fiche_fmp_vue as t
    t.test_couleurs_en_cases()


@regle("2026-12-30", "le meme ordre que dans la ligne entrainement", partiel="appliqué à la fiche FMP ; les autres jeux à leur prochaine session")
def test_2026_12_30_ordre_de_la_page_entrainement():
    import test_fiche_fmp_vue as t
    t.test_ordre_de_la_page_entrainement()


@regle("2026-12-30", "tu dois mettre les 3 trucs")
def test_2026_12_30_fmp_trois_reglages_d_entrainement():
    import test_fiche_fmp_vue as t
    t.test_les_trois_reglages_d_entrainement()


@regle("2026-12-30", "composition avec tous les aspects tactiques")
def test_2026_12_30_fmp_compos_sans_doublons():
    import test_fiche_fmp_vue as t
    t.test_compos_avec_la_tactique_sans_tableaux_inutiles()
    t.test_un_joueur_change_d_equipe_est_dans_la_bonne_compo()


@regle("2026-12-31", "les tests etaient tres long")
def test_2026_12_31_tests_rapides():
    import test_vitesse as t
    t.test_meilleur_cinq_meme_resultat_sans_doublons()
    t.test_saison_tennis_simulee_une_fois_par_releve()
    t.test_fin_d_etape_en_parallele()


@regle("2026-12-31", "Tu peux aussi faire pour ben ahmed")
def test_2026_12_31_fmp_les_deux_clubs():
    import test_fiche_fmp_vue as t
    t.test_deux_clubs_sans_la_composition_des_jeunes()
    t.test_un_rang_d_onglets_par_club()
    t.test_l_entrainement_est_celui_du_club()


@regle("2026-12-31", "FMP a un que faire comme les autres jeux")
def test_2026_12_31_fmp_que_faire():
    import test_aujourdhui_fmp as t
    t.test_forme_commune_et_chomelix_avant_ben_ahmed()
    t.test_une_action_declaree_faite_ne_revient_pas()


@regle("2027-01-01", "nouvelle tâche planifiée comme les autres qui fait une nouvelle session")
def test_2027_01_01_fmp_tache_planifiee():
    import verifier_jeux
    assert verifier_jeux.taches()["fmp"] == {"nom": "FMP", "heure": "00:51", "jours": "tous"}
    import test_aujourdhui_fmp as t
    t.test_une_page_d_hier_avec_des_actions_est_redemandee()
    t.test_la_liste_des_exports_est_ecrite_pour_la_verification()


@regle("2027-01-01", "les tâches quotidiennes et il doit s'effectuer tous les jours dans une nouvelle session")
def test_2027_01_01_derby_manager_tache_planifiee():
    import verifier_jeux
    t = verifier_jeux.taches()["derbymanager"]
    assert (t["nom"], t["heure"], t["jours"]) == ("Derby Manager", "01:01", "tous"), t


def main() -> int:
    fonctions = list(dict.fromkeys(f for _, _, f, _ in TESTS)) + [test_couverture_de_toutes_les_regles, test_jamais_dans_les_rouges_connus]
    ko = 0
    for f in fonctions:
        try:
            f()
            print("OK   ", f.__name__)
        except Exception as x:  # noqa: BLE001
            ko += 1
            print("ECHEC", f.__name__, ":", type(x).__name__, str(x)[:1500])
    lignes = lignes_md(REGLES_MD.read_text(encoding="utf-8"))
    compte = lambda cles: sum(any(c[0] == d and c[1] in l for c in cles) for d, l in lignes)  # noqa: E731
    par = lambda k: [c for c, v in NON_TESTEES.items() if v[0] == k]  # noqa: E731
    print(f"{len(lignes)} lignes de règles : {compte([(d, e) for d, e, _, _ in TESTS])} testées (dont {sum(bool(p) for *_, p in TESTS)} en partie), "
          f"{compte(par('sans code'))} sans code, {compte(par('remplacée'))} remplacées")
    print(f"{len(fonctions) - ko}/{len(fonctions)}")
    return 1 if ko else 0



@regle("2026-12-30", "« je t'ai dit c'est fait pourquoi tu recommences")
def test_2026_12_30_saisie_declaree_jamais_redemandee():
    import test_fiche_du_jour_basketvibe as t
    _cas_28_12_ok(t.saisie_declaree())


@regle("2026-12-31", "« Session neuve Tennis")
def test_2026_12_31_tennis_session_neuve():
    skill = RACINE / ".claude" / "skills" / "tenniswebmanager-aujourdhui" / "SKILL.md"
    assert "session neuve à chaque passage" in skill.read_text(encoding="utf-8")


@regle("2026-12-31", "« il n'y a pas de déplacement")
def test_2026_12_31_tennis_coaching_sans_deplacement():
    import test_aujourdhui_tenniswebmanager as t
    t.test_coaching_un_point_ou_un_deplacement_jamais_les_deux()


@regle("2026-12-31", "« pour les exports sois plus clair")
def test_2026_12_31_tennis_exports_clairs():
    import test_aujourdhui_tenniswebmanager as t
    t.test_que_faire_question_actions_et_export()


@regle("2026-12-31", "« premiers tour est deja a 4")
def test_2026_12_31_tennis_point_deja_pose():
    import test_aujourdhui_tenniswebmanager as t
    t.test_point_deja_pose_jamais_redemande()


@regle("2026-12-31", "toutes les actions chomelix cow")
def test_2026_12_31_teamsoccer_un_club_puis_l_autre():
    import test_aujourdhui_teamsoccer as t
    t.test_chomelix_puis_ben_ahmed()


@regle("2026-12-31", "« je t’ai refait les exports")
def test_2026_12_31_tennis_lecture_sur_demande():
    skill = RACINE / ".claude" / "skills" / "tenniswebmanager-aujourdhui" / "SKILL.md"
    assert "seulement quand il le demande" in skill.read_text(encoding="utf-8")


@regle("2026-12-31", "« j'ai pas compris ce que tu veux")
def test_2026_12_31_changement_jamais_sur_un_export_perime():
    import test_aujourdhui_hardwood as t
    t.test_changement_jamais_donne_sur_un_export_d_avant_aujourd_hui()


@regle("2026-12-31", "« recrutement pk tu fais rien")
def test_2026_12_31_attente_dite():
    import test_aujourdhui_hardwood as t
    t.test_recrutement_dit_toujours_ce_qu_on_attend()


@regle("2026-12-31", "« as tu bien coder la page")
def test_2026_12_31_tennis_veille_page_des_styles():
    import test_aujourdhui_tenniswebmanager as t
    t.test_veille_page_des_styles_signale_un_changement()
    t.test_simulateur_perd_la_forme_comme_la_page()


@regle("2026-12-31", "mets dabord tout chomelix cows")
def test_2026_12_31_teamsoccer_fiche_par_club():
    import test_fiche_html_teamsoccer as t
    t.test_onglets_en_haut_comme_hockey_nation()


@regle("2026-12-31", "on a largement le temps")
def test_2026_12_31_teamsoccer_rappel_la_veille():
    import test_aujourdhui_teamsoccer as t
    t.test_rappel_du_match_suivant_la_veille_seulement()


@regle("2026-12-31", "« tu reviens pas en arriere")
def test_2026_12_31_signe_inverse_jamais_un_echange():
    import test_aujourdhui_hardwood as t
    t.test_seuil_au_signe_inverse_jamais_un_echange()


@regle("2027-01-01", "pas besoin de faire 2 fois les choses")
def test_2027_01_01_basketvibe_pas_de_redemande():
    import test_etat_jour as t
    assert all(ok for _, ok in t.cas_matchs_adversaire_28())
    import fraicheur
    assert fraicheur._LIGUE["apercu"].get("une_fois")


@regle("2027-01-01", "acheter les places")
def test_2027_01_01_teamsoccer_places_declarees():
    import test_aujourdhui_teamsoccer as t
    t.test_achat_declare_a_l_heure_seule_est_retire_de_l_argent()


@regle("2027-01-01", "tout est point mort")
def test_2027_01_01_hockeynation_transferts_en_pause():
    import aujourdhui_hockeynation as h
    assert h.transferts_en_pause()


@regle("2027-01-01", "tu gardes les scouts")
def test_2027_01_01_hockeynation_scouts_declares_la_veille():
    import datetime as dt
    import aujourdhui_hockeynation as h
    d = h.scouts_declares_avant(dt.date(2027, 1, 1), lambda j: "- 11:22 — scouts placés\n" if j == dt.date(2026, 12, 31) else "")
    assert d == dt.datetime(2026, 12, 31, 11, 22)
    import test_forme_hockeynation as t
    assert all(c[1] for c in t.cas())


@regle("2027-01-01", "un prospect de l'académie testé Solid (3 étoiles) ne se signe pas")
def test_2027_01_01_basketvibe_solid_seulement_exceptionnel():
    import test_aujourdhui as t
    cas = [c for c in t.cas_academie_verdict() if c[0].startswith(("01/01", "31/12 decent"))]
    assert cas and all(ok for _, ok in cas), [n for n, ok in cas if not ok]

@regle("2027-01-01", "un export refait au contenu identique est daté")
def test_2027_01_01_export_identique_date():
    import pathlib
    dossier = pathlib.Path(__file__).resolve().parent.parent / "sql" / "bronze"
    cles = [f.read_text(encoding="utf-8") for f in sorted(dossier.glob("*.sql"))]
    derniere = [c for c in cles if "create unique index raw_pages_dedup" in c][-1]
    assert "date_bin('12 hours', captured_at" in derniere

@regle("2027-01-01", "mets tous les joueurs même s'ils jouent pas")
def test_2027_01_01_basketvibe_fiche_tous_les_joueurs():
    import test_fiche_du_jour_basketvibe as t
    cas = [c for c in t.cas() if c[0].startswith("01/01")]
    assert cas and all(c[1] for c in cas), [c[0] for c in cas if not c[1]]

@regle("2027-01-01", "changer la tâche quotidienne")
def test_2027_01_01_teamsoccer_session_neuve():
    import yaml
    t = yaml.safe_load((Path(__file__).resolve().parent.parent / "docs/attentes/taches.yaml").read_text(encoding="utf-8"))["teamsoccer"]
    assert t["session_voulue"] == "neuve", t


@regle("2027-01-02", "il faut que tu suives les transferts")
def test_2027_01_02_sixzero_exports_et_ventes():
    import test_aujourdhui_sixzeroleague as t
    d = t.donnees()
    d["captures"] = [c for c in d["captures"] if c["endpoint"] not in ("/teams/mine/training", "/news")]
    demandes = {x[2]: x[0] for x in t.sz.exports(d, t.MAINTENANT)}
    assert demandes["Équipe → Training"] == t.sz.IMPORTANT and demandes["News du jeu"] == t.sz.IMPORTANT, demandes
    a, b = d["joueurs"][0], d["joueurs"][1]
    a["for_sale"], b["for_sale"] = True, False
    d["ventes"] = [{"player_id": j["player_id"], "name": j["name"], "starting_price": 1000, "current_bid": None,
                    "seen_at": t.essai.utc(t.MAINTENANT)} for j in (a, b)]
    dit = " ".join(x[2] for x in t.sz.suivi_ventes(d))
    assert f"En vente : {a['name']}" in dit and "aucune enchère" in dit and f"sans acheteur : {b['name']}" in dit, dit


@regle("2027-01-02", "y a pas de quand tu as le temps")
def test_2027_01_02_exports_sans_quand_tu_as_le_temps():
    import datetime as dt
    import forme_commune as fc
    p = {"jeu": "FMP", "maintenant": dt.datetime(2027, 1, 2, 11, 9),
         "exports": fc.trier([("🟧", "Export", "Composition : à relire"), ("🟩", "Export", "Page des Scouts : recruter")])["exports"]}
    t = fc.rendre_exports(p)
    assert "Quand tu as le temps" not in t and "**2 pages à exporter**" in t and "| **Page des Scouts** |" in t, t

@regle("2027-01-02", "un export que le plan ne lit pas n'est pas demandé")
def test_2027_01_02_derbymanager_sans_classement():
    import aujourdhui_derbymanager as d, datetime as dt
    vide = {"exports": [], "rapports": [], "matchs": []}
    pages = [x[2] for x in d.exports(vide, dt.datetime(2027, 1, 2, 11, tzinfo=dt.timezone.utc))]
    assert pages and not any("Classement" in p for p in pages), pages


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())

"""Que faire Six Zero League : un cas par règle, sans base (données de jeu_essai/sixzeroleague.py).

  python -I pipelines/test_aujourdhui_sixzeroleague.py   (code 1 si un cas se trompe)

Chaque fonction cite la règle qu'elle garde (R-, A- = docs/attentes/attentes.md ; « u JJ/MM » = docs/regles-utilisateur.md,
docs/fiches/sixzeroleague/ ou consigne Six Zero League). Une remarque de l'utilisateur sur ce jeu = un cas ajouté ici.
"""
import contextlib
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
import aujourdhui_sixzeroleague as sz  # noqa: E402
import forme  # noqa: E402
import sixzeroleague as essai  # noqa: E402

PARIS = ZoneInfo("Europe/Paris")
MAINTENANT = dt.datetime(2026, 12, 28, 12, 0, tzinfo=PARIS)  # lundi : J7 à 13:00, J6 (perdue) hier à 21:00


def donnees(maintenant=MAINTENANT):
    return essai.vues(maintenant)


def plan(d=None, maintenant=MAINTENANT, fait="", erreurs=None):
    p = sz.construire(d if d is not None else donnees(), maintenant, fait, erreurs)
    p["rendu"] = sz.rendre(p, maintenant, "lien" if p["fiche"] else None)
    return p


def actions(p, categorie=None):
    return [a for _, c, a in p["lignes"] if categorie is None or c == categorie]


def texte(p, categorie=None):
    return " | ".join(actions(p, categorie))


def notes(p):
    return " ".join(p["notes"])


def rangees(p, titre):
    bloc = next((b for b in re.split(r"(?m)^## ", p["fiche"] or "")[1:] if b.startswith(titre)), "")
    return [[c.strip() for c in l.strip("|").split("|")] for l in bloc.splitlines() if l.startswith("| ")][1:]


def joueur(d, nom):
    return next(j for j in d["joueurs"] if j["name"] == nom)


def vieillir(d, endpoint, **delta):
    for c in d["captures"]:
        if c["endpoint"] == endpoint:
            c["captured_at"] = essai.utc(MAINTENANT - dt.timedelta(**delta))


def calendrier_vu(d, quand):
    for s in d["calendrier"]:
        s["captured_at"] = essai.utc(quand)


def sans_blesse(d):
    joueur(d, "Art Canon")["injured"] = False
    return d


def regler(d, genre, poste, nom):
    next(t for t in d["tactique"] if t["kind"] == genre and t["slot"] == poste)["player_id"] = joueur(d, nom)["player_id"]


# ---- Exports --------------------------------------------------------------------------------------------------------

def test_tout_est_frais_aucun_export():                      # A-2 : un export n'est demandé que s'il sert
    assert not actions(plan(), "Export"), texte(plan(), "Export")


def test_base_vide_demande_le_minimum_et_ne_decide_rien():
    p = plan({k: [] for k in sz.REQUETES})
    ex = texte(p, "Export")
    assert all(x in ex for x in ("Exporte League", "Exporte Équipe → Players", "Exporte Équipe → Tactique")), ex
    assert not actions(p, "Composition") and not actions(p, "Transferts") and p["fiche"] is None, p["lignes"]


def test_calendrier_demande_une_seule_fois_par_saison():       # u 30/12 : « League OK une fois, après tu n'as plus besoin de me demander »
    d = donnees()
    calendrier_vu(d, MAINTENANT - dt.timedelta(days=12))
    assert "Exporte League" not in texte(plan(d), "Export") and actions(plan(d), "Composition"), plan(d)["lignes"]
    apres = MAINTENANT.replace(hour=15)                       # J7 (13:00) est jouée : le score viendra de sa page
    assert "Exporte League" not in texte(plan(d, apres), "Export")


def test_saison_finie_le_nouveau_calendrier_est_demande():
    d = donnees()
    d["calendrier"] = [s for s in d["calendrier"] if sz.instant(s["scheduled_at"]) < MAINTENANT]
    calendrier_vu(d, MAINTENANT - dt.timedelta(days=4))
    p = plan(d)
    assert p["lignes"][0][1] == "Export" and "League" in p["lignes"][0][2], p["lignes"]
    assert not actions(p, "Composition") and "avant le calendrier" in texte(p, "Question")
    assert not re.search(r"J\d contre|Défaite", texte(p, "Analyse")) and "## Les sept" not in (p["fiche"] or ""), p["rendu"]
    calendrier_vu(d, MAINTENANT - dt.timedelta(days=1))       # exporté hier, le jeu n'a pas encore publié la suite : pas chaque jour
    assert "Exporte League" not in texte(plan(d), "Export")


def test_dernier_match_nomme_meme_sans_score():               # u 30/12 : la page League n'est plus reprise après chaque match
    apres = MAINTENANT.replace(hour=15)
    d = donnees()
    a = pages(plan(d, apres))[0][1]
    assert a.startswith("Exporte les pages de match : J7 contre Bravo HC (28/12) d'abord"), a


def test_effectif_d_avant_le_dernier_match_la_compo_attend():  # A-10 : pas de compo sur un effectif d'avant le match
    d = donnees()
    vieillir(d, "/teams/mine/players", hours=40)
    p = plan(d)
    assert ("🟥 URGENT", "Export") == p["lignes"][0][:2] and "Players" in p["lignes"][0][2], p["lignes"]
    assert not actions(p, "Composition") and not actions(p, "Transferts")


def test_marche_vieux_demande_et_aucun_achat_dessus():
    d = donnees()
    vieillir(d, "/transfers", hours=13)
    p = plan(d)
    assert "Exporte Transferts" in texte(p, "Export") and "enchérir" not in texte(p), texte(p)
    assert "plus de 12 h" in notes(p)


def test_export_declare_au_registre_pas_redemande():          # R-7
    d = donnees()
    vieillir(d, "/transfers", hours=13)
    assert "Exporte Transferts" not in texte(plan(d, fait="- [11:30] Export Transferts fait"))


def pages(p):
    """Les lignes « pages de match » : [(priorité, action)]."""
    return [(prio, a) for prio, _, a in p["lignes"] if "pages de match" in a]


def test_feuille_de_chaque_match_joue_demandee():              # u 29/12 : étudier la tactique, victoires comprises
    d = donnees()
    d["feuilles"], d["matchs"] = [], []
    assert pages(plan(d)) == [("🟧 IMPORTANT", "Exporte les pages de match : J6 contre Alpha HB (27/12) d'abord ; J1 à J6, il en manque 6 "
                              "sur 6. League, icône à droite du match : pour l'étude de la tactique")], pages(plan(d))
    d["feuilles"] = [{"match_id": s["match_id"]} for s in d["calendrier"] if s.get("match_id")]
    assert not pages(plan(d))


def test_pages_de_match_demain_dans_le_que_faire():            # u 29/12 « dis-le-moi dans le que faire de demain, très important »
    demain = dt.datetime(2026, 12, 30, 0, 31, tzinfo=PARIS)    # l'heure du passage de nuit ; J13 le soir même
    d = essai.saison_vues(demain, 12, [])
    vieillir(d, "/transfers", hours=0)
    p = plan(d, demain)
    assert len(pages(p)) == 1 and pages(p)[0][0] == "🟧 IMPORTANT", p["lignes"]
    a = pages(p)[0][1]
    assert "J1 à J12, il en manque 12 sur 12" in a and "J7 à J12 avant les autres (moteur actuel)" in a, a
    d["feuilles"] = [{"match_id": essai.id_saison(j)} for j in (1, 2, 3, 4, 5, 6, 7, 9)]
    a = pages(plan(d, demain))[0][1]
    assert "J8, J10 à J12, il en manque 4 sur 12" in a and "avant les autres" not in a, a   # match par match


def test_pages_de_match_apres_ce_qui_a_une_heure_limite():     # u 29/12 : elles n'expirent pas
    d = donnees()
    d["feuilles"], d["matchs"] = [], []
    vieillir(d, "/transfers", hours=13)
    p = plan(d)
    rang = next(i for i, l in enumerate(p["lignes"]) if "pages de match" in l[2])
    assert all(prio == "🟩 SUIVI" for prio, _, _ in p["lignes"][rang + 1:]), p["lignes"]
    avant = " ".join(a for _, _, a in p["lignes"][:rang])
    assert "J7 contre" in avant and "Exporte Transferts" in avant and "Focus à changer" in avant, p["lignes"]
    seuls = [x[2] for x in sz.exports(d, MAINTENANT)]
    assert seuls.index("Transferts") < seuls.index("les pages de match"), seuls     # même ordre avec --exports


def test_pages_de_match_demandees_aussi_en_intersaison():
    d = donnees()
    d["feuilles"], d["matchs"] = [], []
    d["calendrier"] = [s for s in d["calendrier"] if sz.instant(s["scheduled_at"]) < MAINTENANT]
    assert "J1 à J6" in pages(plan(d))[0][1]


def test_page_ouverte_pendant_le_match_redemandee():           # chiffres partiels : le score n'est pas celui du calendrier
    d = donnees()
    d["matchs"][0].update(goals=10, opp_goals=12, captured_at=essai.utc(MAINTENANT.replace(day=27, hour=21, minute=30)))
    a = pages(plan(d))[0][1]
    assert "J6, il en manque 1 sur 6" in a, a
    d["matchs"][0]["captured_at"] = essai.utc(MAINTENANT)      # reprise après la fin : gardée, jamais demandée en boucle
    assert not pages(plan(d))


def test_lecture_en_panne_aucune_page_demandee():              # jamais un export demandé sans preuve qu'il manque
    d = donnees()
    d.update(feuilles=None, entrainement=None, finances=None)
    p = plan(d, erreurs={x: "délai dépassé" for x in ("feuilles", "entrainement", "finances")})
    assert not actions(p, "Export"), actions(p, "Export")


def test_un_autre_export_au_registre_ne_vaut_pas_les_pages_de_match():
    d = donnees()
    d["feuilles"], d["matchs"] = [], []
    assert pages(plan(d, fait="- [21:45 UTC] Exports faits après le match (League, Players)"))
    assert not pages(plan(d, fait="- [21:45 UTC] Export des pages de match fait"))


def test_marche_dit_en_encheres_de_48_h():                    # u 29/12 (endsAt des annonces)
    d = donnees()
    vieillir(d, "/transfers", hours=13)
    a = texte(plan(d), "Export")
    assert "48 h" in a and "2 journées" not in a, a


def test_forfait_aucune_page_de_match():                      # u 02/11 : victoire ou défaite sur tapis vert
    d = donnees()
    d["feuilles"] = []
    r = d["rencontres"][5]
    r["home_score"], r["away_score"] = 15, 0
    a = texte(plan(d), "Export")
    assert "J1 à J5, il en manque 5 sur 5" in a, a


# ---- Composition ----------------------------------------------------------------------------------------------------

def test_la_composition_du_prochain_match_est_la_premiere_ligne():  # u 31/10
    p = plan()
    prio, categorie, action = p["lignes"][0]
    assert (prio, categorie) == ("🟥 URGENT", "Composition"), p["lignes"]
    assert action.startswith("J7 contre Bravo HC (domicile, humain, aujourd'hui 13:00). À saisir : "), action


def test_seulement_les_changements():                         # u 28/12
    action = plan()["lignes"][0][2]
    assert action.endswith("À saisir : Leo Releve en LB (Art Canon blessé) ; remplaçant LB : aucun"), action
    assert "Gil Portier" not in action and "Sim Meneur" not in action


def test_rien_a_changer_la_composition_est_rappelee():        # u 31/10 : rappelée et contrôlée chaque jour de match
    p = plan(sans_blesse(donnees()))
    prio, categorie, action = p["lignes"][0]
    assert (prio, categorie) == ("🟩 SUIVI", "Composition") and "garde ta composition enregistrée" in action, p["lignes"]
    assert action.startswith("J7 contre") and "blessé ni suspendu" in action


def test_match_lointain_sans_changement_pas_de_ligne():
    d = sans_blesse(donnees())
    for s in d["calendrier"][6:]:
        s["scheduled_at"] = essai.utc(dt.datetime.fromisoformat(s["scheduled_at"]) + dt.timedelta(days=3))
    p = plan(d)
    assert not actions(p, "Composition") and "Prochain match : J7" in notes(p), p["lignes"]


def test_export_au_registre_avec_heure_et_cle_ne_compte_pas():  # format imposé par deja-fait
    ligne = "- [21:45 UTC] [clé=Exports] Exports faits (Tactique, Training) — source : déclaré"
    assert not sz.deja(ligne, "tactique", "training"), ligne


def test_composition_saisie_au_registre_pas_redite():         # R-7
    p = plan(fait="- [11:40] Composition saisie pour J7")
    assert not actions(p, "Composition") and "saisie aujourd'hui" in notes(p)


def test_meilleur_joueur_au_banc_passe_titulaire():
    d = sans_blesse(donnees())
    regler(d, "titulaire", "GK", "Noa Relais")
    regler(d, "remplaçant", "GK", "Gil Portier")
    action = plan(d)["lignes"][0][2]
    assert "Gil Portier en GK (12 contre 9 pour Noa Relais)" in action and "remplaçant GK : Noa Relais" in action, action


def test_hors_poste_seulement_faute_de_joueur_au_poste():     # docs/fiches/sixzeroleague/tactique.md 2
    d = sans_blesse(donnees())
    joueur(d, "Sim Meneur")["injured"] = True
    assert "Dan Appui en CB (Sim Meneur blessé)" in plan(d)["lignes"][0][2]
    joueur(d, "Dan Appui")["suspended"] = True
    action = plan(d)["lignes"][0][2]
    assert re.search(r" en CB[^;]*hors poste faute d'autre joueur valide", action), action
    cb = next(l for l in rangees(plan(d), "Les sept") if l[0] == "CB")
    assert "Portier" not in cb[1] and "Relais" not in cb[1], cb           # jamais un gardien dans le champ


def test_role_appris_sans_penalite():
    d = sans_blesse(donnees())
    joueur(d, "Art Canon")["secondary_roles"] = ["CB"]
    joueur(d, "Art Canon")["role_overalls"]["CB"] = 14
    assert "garde ta composition" in plan(d)["lignes"][0][2]     # à somme égale, on ne bouge personne
    joueur(d, "Art Canon")["role_overalls"]["CB"] = 16
    action = plan(d)["lignes"][0][2]
    assert "Art Canon en CB (16 contre 11 pour Sim Meneur)" in action and "Leo Releve en LB" in action, action
    assert "hors poste" not in action


def test_moins_de_sept_joueurs_dit_forfait():
    d = donnees()
    for j in d["joueurs"][:10]:
        j["injured"] = True
    p = plan(d)
    assert any(prio == "🟥 URGENT" and "forfait" in a for prio, _, a in p["lignes"]), p["lignes"]


def test_fiche_sept_roles_et_reglages_de_l_ecran():           # hook forme.py : ordre de l'écran
    p = plan()
    assert [l[0] for l in rangees(p, "Les sept")] == list(sz.SLOTS)
    assert [l[0] for l in rangees(p, "Tactique")] == [r for _, r, _ in essai.REGLAGES]
    assert "right-center" in p["fiche"] and "Leo Releve (11) 🔁" in p["fiche"]
    assert not forme.fautes_jeu(p["fiche"], forme.norm(p["fiche"]), "sixzeroleague")


def test_reglages_gardes_jamais_changes():                    # u 31/10 : lus à l'écran, jamais recopiés d'un vieux brief
    d = donnees()
    d["reglages"][3]["valeur"] = "mixed"
    p = plan(d)
    assert "mixed" in p["fiche"] and "Direction" not in texte(p) and "Agressivité" not in texte(p)


def test_intersaison_pas_de_compo():
    d = donnees()
    for s in d["calendrier"]:
        s["status"] = "complete"
        s["scheduled_at"] = essai.utc(MAINTENANT - dt.timedelta(days=3))
    d["matchs"] = []
    p = plan(d)
    assert not actions(p, "Composition") and not actions(p, "Entraînement") and "intersaison" in notes(p), p["lignes"]


# ---- Entraînement ---------------------------------------------------------------------------------------------------

def test_focus_change_seulement_s_il_ne_sert_pas():           # docs/fiches/sixzeroleague/entrainement.md 3
    p = plan()
    assert actions(p, "Entraînement") == ["Focus à changer : Noa Relais → Réflexes"]
    r = rangees(p, "Entraînement")                             # u 30/12 : tous les joueurs, rouge sur le seul changement
    assert len(r) == len(donnees()["joueurs"]) and [l for l in r if "🔁" in l[3]] == [["Noa Relais", "GK", "Attaque / Contrôle du ballon", "Gardien / Réflexes 🔁"]], r
    assert not forme.fautes_tableaux(p["fiche"], "sixzeroleague")


def test_focus_utiles_et_saisie_au_registre():
    d = donnees()
    next(f for f in d["entrainement"] if f["focus_skill"] == "Ball Control").update(focus_group="Goalkeeping", focus_skill=None)
    p = plan(d)
    assert not actions(p, "Entraînement") and "focus servent" in notes(p)
    assert not actions(plan(fait="- Entraînement saisi"), "Entraînement")


def test_regle_du_focus():
    utile = sz.focus_utile
    assert utile("LB", "Defense", "Marking") and utile("LB", "Physical", "Stamina") and utile("LB", "Attack", "Passing")
    assert not utile("LW", "Attack", "Passing") and not utile("P", "Attack", "Passing") and utile("CB", "Attack", "Technique")
    assert not utile("LB", "Goalkeeping", None) and not utile("RW", None, None)
    assert utile("GK", "Physical", "Agility") and not utile("GK", "Attack", "Shooting") and not utile("GK", "Defense", None)
    assert utile("LW", "Physique", "Vitesse") and not utile("GK", "Attaque", "Contrôle du ballon")
    assert utile("LB", "Attack", "Compétence inconnue")       # un libellé non reconnu est gardé, jamais corrigé au hasard


# ---- Marché, finances, académie, analyse ----------------------------------------------------------------------------

def test_un_achat_nomme_avec_son_prix_jamais_sans_accord():   # A-4 et règle générale
    p = plan()
    achats = [a for a in actions(p, "Transferts") if "enchérir" in a]
    assert len(achats) == 1 and "Max Recrue (LB, 22 ans, note générale 16 contre 11 pour Leo Releve)" in achats[0], achats
    assert "3 000 €" in achats[0] and "avec ton accord" in achats[0]
    assert [l[0] for l in rangees(p, "Marché")] == ["Max Recrue"]           # trop vieux, trop cher, gain d'un point : écartés


def test_budget_garde_les_depenses_d_un_cycle():
    d = donnees()
    d["finances"][0]["balance"] = 5000
    p = plan(d)
    assert "enchérir" not in texte(p) and "2 000 €" in notes(p), notes(p)


def test_achat_deja_traite_pas_redit():                       # R-7 ; le registre est lu en minuscules (auj.lire_fait)
    assert "enchérir" not in texte(plan(fait="- max recrue : je passe"))
    assert "enchérir" not in texte(plan(fait="- Max Recrue : je passe"))


def test_achat_compare_la_meme_mesure():                      # u 28/12 « tout doit être codé »
    d = donnees()
    joueur(d, "Leo Releve")["overall"] = 10                    # la note au rôle reste 11
    achat = next(a for a in actions(plan(d), "Transferts") if "enchérir" in a)
    assert "note générale 16 contre 10 pour Leo Releve" in achat, achat


def test_blesse_de_retour_avant_le_match_compte():            # u 28/12
    d = donnees()
    joueur(d, "Art Canon").update(overall=20, injured_until=essai.utc(MAINTENANT + dt.timedelta(minutes=30)))
    p = plan(d)
    assert "enchérir" not in texte(p, "Transferts"), texte(p, "Transferts")
    assert "Art Canon blessé, de retour avant J7" in notes(p), notes(p)


def test_meneur_de_l_enchere_dit():                           # u 28/12
    d = donnees()
    for a in d["marche"]:
        a.update(current_bid=2500, next_bid=3000, highest_bidder="Echo HB")
    assert "meneur Echo HB à 2 500 €" in texte(plan(d), "Transferts"), texte(plan(d), "Transferts")


def test_tactique_finances_analyse_toujours_dites():          # u 28/12 : plus de ligne ajoutée à la main
    d = donnees()
    d["matchs"], d["feuilles"] = [], []
    n = notes(plan(d))
    assert "Tactique : rien à changer." in n, n
    assert "Finances : solde 12 000 €, rien à faire." in n, n
    assert "Analyse : J6 perdu 24-31, aucune feuille en base." in n, n


def test_vente_du_surplus_avec_prix():
    ventes = [a for a in actions(plan(), "Transferts") if "vendre" in a]
    assert len(ventes) == 1 and "Lem Trois (3e RW" in ventes[0] and "1 000 €" in ventes[0] and "accord" in ventes[0], ventes


def test_vente_sans_marche_frais_dit_ce_qui_manque():         # u 29/12 : pas une proposition prête sans contrôle
    d = donnees()
    vieillir(d, "/transfers", hours=13)
    p = plan(d)
    a = next(a for a in actions(p, "Transferts") if "Lem Trois" in a)
    assert a == ("Vente de Lem Trois (3e RW, salaire 90 €) : pas encore décidable, les annonces ont plus de 12 h — exporte "
                 "Transferts, je compare aux RW en vente et je te donne le prix"), a
    assert "1 000 €" not in a and "Vente" not in p["fiche"].replace("Vente de Lem Trois", ""), p["fiche"]


def test_vente_marche_illisible_ne_conclut_rien():
    d = donnees()
    d["marche"] = None
    p = plan(d, erreurs={"marche": "délai dépassé"})
    a = next(a for a in actions(p, "Transferts") if "Lem Trois" in a)
    assert "pas encore décidable, les annonces sont illisibles aujourd'hui" in a and "mise à prix" not in a, a
    assert "aucune annonce nettement meilleure" not in notes(p), notes(p)


def test_vente_dit_le_controle_fait_sur_le_marche():
    a = next(a for a in actions(plan(), "Transferts") if "vendre" in a)
    assert "aucun RW de note 6 à 10 en vente en ce moment" in a, a
    d = donnees()
    modele = d["marche"][0]
    d["marche"] += [dict(modele, player_id=essai.uid(200 + i), name=f"Rival {i}", role="RW", overall=8 + i, starting_price=1000 + 500 * i,
                         current_bid=b, next_bid=1500) for i, b in enumerate((None, 2500, None, 9000))]    # le 4e est trop fort
    a = next(a for a in actions(plan(d), "Transferts") if "vendre" in a)
    assert "3 RW de note 6 à 10 en vente, de 1 000 € à 2 500 €, dont 1 avec une enchère" in a, a


def test_pas_de_vente_d_une_doublure_d_un_role_mince():       # u 23/10
    d = donnees()
    joueur(d, "Bar Second")["injured"] = True                  # plus de doublure RB
    joueur(d, "Lem Trois")["role_overalls"]["RB"] = 12
    assert "vendre Lem Trois" not in texte(plan(d))


def test_pas_de_vente_deja_en_vente():
    d = donnees()
    joueur(d, "Lem Trois")["for_sale"] = True
    assert "vendre" not in texte(plan(d))


def test_sponsor_a_signer():
    d = donnees()
    d["finances"][0].update(sponsor=None, sponsor_offers=[
        {"name": "Fixe", "weekly": 1200, "leagueWinBonus": 0}, {"name": "Primes", "weekly": 600, "leagueWinBonus": 500}])
    lignes = [(prio, a) for prio, c, a in plan(d)["lignes"] if c == "Finances"]
    assert lignes and lignes[0][0] == "🟥 URGENT" and "Signe le sponsor Primes" in lignes[0][1], lignes


def test_solde_qui_passe_sous_zero_dit():
    d = donnees()
    d["finances"][0].update(balance=5000, fc_net=-3000)
    assert "sous zéro" in texte(plan(d), "Finances")


def test_agrandissement_seulement_s_il_se_rembourse_a_temps():
    assert "agrandir" not in texte(plan())
    d = donnees()
    d["infrastructure"][0]["payback_cycles_worst"] = 6.0
    assert "agrandir Arena au niveau 8 (6 000 €), remboursé en 6 cycles" in texte(plan(d), "Finances")
    d["infrastructure"][0]["cost"] = 20000
    assert "agrandir" not in texte(plan(d))


def test_u18_export_seulement_apres_la_date_du_prochain_choix():  # V-20261229-11
    d = donnees()
    vieillir(d, "/teams/mine/u18", hours=100)
    d["u18"][0]["next_pick_at"] = essai.utc(MAINTENANT + dt.timedelta(days=5))
    assert "U18" not in texte(plan(d), "Export"), texte(plan(d), "Export")
    d["u18"][0]["next_pick_at"] = essai.utc(MAINTENANT - dt.timedelta(hours=1))
    assert "U18" in texte(plan(d), "Export"), texte(plan(d), "Export")


def test_choix_u18_ouvert():
    assert not actions(plan(), "Académie/Draft")
    d = donnees()
    d["u18"][0].update(available=True, prospects=[{"name": "Jeune Un"}, {"name": "Jeune Deux"}])
    assert "Jeune Un ou Jeune Deux" in texte(plan(d), "Académie/Draft")
    d["u18"][0]["squad_full"] = True
    assert "plein" in texte(plan(d), "Académie/Draft")


def test_defaite_chiffree():
    a = actions(plan(), "Analyse")
    assert a and a[0].startswith("Défaite 24-31 contre Alpha HB : ") and "pertes de balle 18 (eux 11)" in a[0], a
    assert "tirs réussis 53,3 % (eux 64,6 %)" in a[0]


def test_victoire_ou_vieux_match_pas_d_analyse():
    d = donnees()
    d["matchs"][0]["result"] = "W"
    assert not actions(plan(d), "Analyse")
    assert not actions(plan(donnees(), MAINTENANT + dt.timedelta(days=4)), "Analyse")


def test_serie_de_defaites_dite():                           # A-1
    assert "Série" not in texte(plan())
    d = donnees()
    for r in d["rencontres"][3:6]:                             # J4, J5, J6 perdues
        dom = r["home_team_id"] == essai.TEAM_ID
        r["home_score"], r["away_score"] = (20, 30) if dom else (30, 20)
    a = texte(plan(d), "Analyse")
    assert "Série de 3 défaites (J4 à J6)" in a and "analyse les défaites" in a, a


def test_encheres_menees_et_ventes_en_cours_dites():          # A-4
    d = donnees()
    d["marche"][0].update(highest_bidder=essai.CLUB, current_bid=3000)
    joueur(d, "Lem Trois")["for_sale"] = True
    p = plan(d)
    assert "enchérir" not in texte(p) and "Enchères que tu mènes : Max Recrue (3 000 €)." in notes(p), notes(p)
    assert "En vente : Lem Trois." in notes(p)


# ---- Étude du moteur ------------------------------------------------------------------------------------------------

def test_etude_dans_le_plan():                                # u 29/12 « code cette étude quand il y aura les matchs »
    p = sz.construire(donnees(), MAINTENANT, etude=["Prochain test, seulement avec ton accord : …"])
    assert p["etude"] == ["Prochain test, seulement avec ton accord : …"]
    assert "Tactique : rien à changer, sauf si tu suis l'étude." in p["notes"], p["notes"]     # jamais deux avis contraires
    assert sz.construire(donnees(), MAINTENANT)["etude"] == ["Étude : lecture impossible aujourd'hui"]
    for d, erreurs in ((donnees(), {"joueurs": "x"}), ({k: [] for k in sz.REQUETES}, None)):
        assert sz.construire(d, MAINTENANT, erreurs=erreurs, etude=["E"])["etude"] == ["E"]


def test_test_accepte_en_rouge_jusqu_a_l_export():              # u 30/12 « lancer le test, c'est bien »
    d = donnees()
    ecran = next(r for r in d["reglages"] if r["reglage"] == "Direction d'attaque")
    ecran["valeur"] = "left-center"
    essai_ = {"accepte_le": "2026-12-28", "cle": "attackDirection", "reglage": "Direction d'attaque", "avant": "left-center",
              "valeur": "right-center", "des": "J7", "matchs": 10}

    def p_(fait="", **x):
        return sz.construire(d, MAINTENANT, fait, etude=["Test accepté"], tests=[{**essai_, **x}])
    p = p_()
    assert ["Direction d'attaque", "right-center (à la place de left-center) 🔁"] in rangees(p, "Tactique"), p["fiche"]
    ligne = next(l for l in p["lignes"] if l[1] == "Tactique")
    assert ligne[0] == sz.URGENT and ligne[2].startswith("Direction d'attaque : right-center à la place de left-center, dès J7"), ligne
    assert not any(n.startswith("Tactique : rien") for n in p["notes"]), p["notes"]                 # une seule vérité
    vieillir(d, "/teams/mine/tactics/default", hours=3)                                             # export d'avant la saisie
    p = p_("- [10:00 utc] right-center mis à la place de left-center (« fait le changement right center ») — source : déclaré")
    assert not actions(p, "Tactique"), p["lignes"]                                                   # u 30/12 « juste valide le »
    assert ["Direction d'attaque", "right-center (déclaré saisi)"] in rangees(p, "Tactique"), p["fiche"]
    veille = sz.construire(d, MAINTENANT, etude=["T"], tests=[essai_], registres=[(MAINTENANT.date() - dt.timedelta(days=1),
                                                                                  "- [13:00 utc] right center validé")])
    vieillir(d, "/teams/mine/tactics/default", hours=30)
    avant = sz.construire(d, MAINTENANT, etude=["T"], tests=[essai_], registres=[(MAINTENANT.date() - dt.timedelta(days=1),
                                                                                 "- [13:00 utc] right center validé")])
    assert not actions(avant, "Tactique"), avant["lignes"]                                            # dit hier : reste validé
    assert actions(veille, "Tactique"), veille["lignes"]                   # un export plus récent montre encore left-center : rouge
    for faux in ("- [10:00 utc] left-center mis à la place de right-center", "- [10:00 utc] [clé=test] test accepté : right-center validé"):
        assert actions(p_(faux), "Tactique"), faux
    ecran["valeur"] = "right-center"                                                                 # l'export montre la case changée
    p = p_()
    assert not actions(p, "Tactique") and ["Direction d'attaque", "right-center"] in rangees(p, "Tactique"), p["fiche"]
    assert "Tactique : test en cours (Direction d'attaque right-center), ne change aucun réglage." in p["notes"], p["notes"]
    p = p_(verdict="revenir", garde="left-center", motif="…")                                        # test perdu : revenir, en rouge
    assert "left-center (à la place de right-center) 🔁" in p["fiche"] and actions(p, "Tactique"), p["lignes"]
    p = p_(verdict="garder", garde="right-center", motif="…")
    assert not actions(p, "Tactique") and "Tactique : rien à changer." in p["notes"], p["notes"]


def commande(d, etude, tmp):
    """(code, texte affiché) de la vraie commande ; `etude(nom)` répond aux lectures de l'étude."""
    def executer(sql):
        for nom, q in sz.REQUETES.items():
            if q == sql:
                return ["v"], [(x,) for x in d[nom]]
        return etude(next(n for n, q in sz.etude_me.REQUETES.items() if q == sql))

    sortie = io.StringIO()
    sortie.reconfigure = lambda **k: None
    with contextlib.redirect_stdout(sortie), contextlib.redirect_stderr(io.StringIO()):
        code = sz.main(["--jour", "2026-12-28", "--heure", "12:00"], executer=executer, base=Path(tmp))
    return code, sortie.getvalue()


def test_etude_en_panne_le_plan_sort_en_entier():             # première nuit sur la vraie base, sans personne devant
    def coupee(nom):
        sys.exit("erreur SQL (https 500) : canceling statement due to statement timeout")

    def bizarre(nom):
        return ["v"], [({"match_id": None, "captured_at": None, "goals": "?"},)]

    plans, vus = [], []
    vrai = sz.construire
    sz.construire = lambda *a, **k: vus.append(vrai(*a, **k)) or vus[-1]
    try:
        for etude in (coupee, bizarre, lambda nom: (["v"], [])):
            with tempfile.TemporaryDirectory() as tmp:
                code, texte_ = commande(donnees(), etude, tmp)
                assert code == 0 and (Path(tmp) / "fiche-2026-12-28.md").exists(), texte_
                plans.append(vus[-1])
    finally:
        sz.construire = vrai
    assert plans[0]["lignes"] == plans[1]["lignes"] == plans[2]["lignes"] and len(plans[0]["lignes"]) > 3, plans
    assert plans[0]["etude"] == plans[1]["etude"] == ["Étude : lecture impossible aujourd'hui"], [p["etude"] for p in plans]
    assert plans[2]["etude"][0].startswith("Étude : 6 pages de match reçues mais illisibles"), plans[2]["etude"]


def test_etude_ne_compte_pas_sur_un_calendrier_illisible():   # sinon elle dirait « 0 feuille » et effacerait le rapport de la veille
    with tempfile.TemporaryDirectory() as tmp:
        for nom in ("calendrier", "rencontres", "feuilles", "matchs"):
            assert sz.etude_du_jour(None, donnees(), MAINTENANT, tmp, {nom: "délai dépassé"}) == [sz.etude_me.ILLISIBLE], nom
        assert not list(Path(tmp).iterdir())


# ---- Rendu et commande ----------------------------------------------------------------------------------------------

def test_forme_commune_et_le_lien():                          # u 29/12 : la même forme que les autres jeux
    import forme_commune
    r = plan()["rendu"]
    assert r.startswith("## 🤾 Six Zero League · lundi 28 décembre\n"), r[:120]
    assert forme_commune.fautes(r) == [] and "cases à changer en rouge : [ouvrir la fiche](lien)" in r, forme_commune.fautes(r)
    assert "- **lundi 28/12** : " in r and r.count("- **lundi 28/12") == 1, r     # « Ensuite » : une ligne par jour


def test_controle_de_forme_sur_tous_les_scenarios():          # hook forme.py
    vide = {k: [] for k in sz.REQUETES}
    vieux = donnees()
    calendrier_vu(vieux, MAINTENANT - dt.timedelta(days=2))
    for d, fait in ((donnees(), ""), (vide, ""), (vieux, ""), (sans_blesse(donnees()), ""), (donnees(), "- Composition saisie")):
        p = plan(d, fait=fait)
        fautes = forme.fautes_de(p["rendu"], "sixzeroleague") + forme.fautes_tableaux(p["fiche"] or "", "sixzeroleague")
        assert not fautes, fautes                             # fautes_de : aussi les interdits de docs/attentes/tests/


def test_lecture_en_echec_rien_n_est_decide():                # R-9
    p = plan(erreurs={"joueurs": "délai dépassé"})
    assert actions(p, "Question") and len(p["lignes"]) == 1 and p["fiche"] is None


def test_lecture_facultative_en_echec_le_plan_sort():
    d = donnees()
    d["marche"], d["matchs"] = None, None
    p = plan(d, erreurs={"marche": "délai dépassé", "matchs": "délai dépassé"})
    assert p["lignes"][0][1] == "Composition" and "pas d'analyse" in notes(p), p["lignes"]


def arena_rentable(d, cout=6000, cycles=18.9):
    d["infrastructure"] = [{"facility": "Arena", "target_level": 8, "cost": cout, "payback_cycles_worst": cycles}]
    return d


def test_infrastructure_toujours_dite_avec_quoi_monter():     # u 29/12 « pk tu n'as pas parlé des infrastructures »
    p = plan(arena_rentable(donnees()))
    assert "Propose d'agrandir Arena au niveau 8 (6 000 €)" in texte(p, "Finances"), texte(p, "Finances")
    assert "Infrastructure : rien à monter" in notes(plan()), notes(plan())
    r = rangees(p, "Infrastructure")
    assert [l[0] for l in r] == ["Arena", "Training Facilities"], r
    assert "Monter 🔁" in r[0][-1] and "ne rapporte pas d'argent" in r[1][-1], r


def test_infrastructure_avant_un_petit_achat_quand_l_argent_manque():   # u 29/12 « qu'est ce qu'on doit monter »
    d = arena_rentable(donnees())
    d["finances"][0].update(balance=12000, fc_expenses=3000)
    d["marche"] = [a for a in d["marche"] if a["name"] == "Max Recrue"]
    d["marche"][0].update(overall=14, starting_price=4000, next_bid=4000)   # +3 : petit gain
    p = plan(d)
    assert "enchérir" not in texte(p) and "agrandir Arena" in texte(p), texte(p)
    assert "Max Recrue" in notes(p) and "Arena" in notes(p), notes(p)
    d["marche"][0]["overall"] = 18                               # +7 : gros gain, le joueur passe devant
    p = plan(d)
    assert "enchérir sur Max Recrue" in texte(p) and "agrandir" not in texte(p), texte(p)


def test_installation_chere_dit_le_gain_et_le_prix():         # u 29/12 « et pk tu montes pas l'academie ? »
    d = donnees()
    d["niveaux"].append({"facility": "YouthAcademy", "current_level": 11, "level": 12, "cost": 15500,
                         "weekly_maintenance": 884, "effect_label": "skills 6 to 32", "actuel": "skills 6 to 31"})
    r = next(l for l in rangees(plan(d), "Infrastructure") if l[0] == "Youth Academy")
    assert "skills 6 to 31" in r and "skills 6 to 32" in r, r
    assert r[-1] == "non : trop cher aujourd'hui (9 000 € disponibles) et ne rapporte pas d'argent", r


def test_fiche_complete():                                    # u 29/12 « une fiche comme Team Soccer »
    p = plan(arena_rentable(donnees()))
    f = p["fiche"]
    assert all(f"## {t}" in f for t in ("À faire", "Prochains matchs", "Les sept", "Tactique", "Entraînement",
                                        "Infrastructure", "Marché", "Vente")), f
    assert [l[2] for l in rangees(p, "À faire")] == [a for _, _, a in p["lignes"]], rangees(p, "À faire")
    assert "**" not in f


def test_fiche_un_onglet_par_sujet():                          # u 30/12 : « les onglets en haut […] équipes, infra, entraînement »
    p = plan(arena_rentable(donnees()))
    noms = [l[0] for l in rangees(p, "Effectif")]
    assert sorted(noms) == sorted(j["name"] for j in donnees()["joueurs"]), noms
    h, _ = sz.fiche_html_sixzeroleague.page(p["fiche"])
    menu = re.findall(r'<a href="#p\d+">([^<]+)</a>', h.split("<section")[0])
    assert menu == ["À faire", "Matchs", "Tactique", "Équipe", "Entraînement", "Transferts", "Infra", "Finances", "Étude",
                    "Calendrier", "Exports"], menu


def test_la_documentation_dit_la_meme_chose_que_le_code():
    skill = (RACINE / ".claude/skills/sixzeroleague-aujourdhui/SKILL.md").read_text(encoding="utf-8")
    assert "pipelines/aujourdhui_sixzeroleague.py" in skill
    assert "une seule fois par saison" in skill and f"tous les {sz.CALENDRIER_FINI_H // 24} jours" in skill and f"+{sz.GAIN_ACHAT} " in skill
    assert f"{sz.AGE_MAX_ACHAT} ans au plus" in skill
    etude = sz.etude_me
    assert f"{etude.MATCHS_MIN} matchs dont {etude.COTE_MIN} de chaque côté, {etude.TIRS_MIN} tirs" in skill
    assert f"effet cherché de {etude.EFFET_UTILE} points" in skill and "outputs/sixzeroleague/etude-me.md" in skill
    assert f"{sz.HORIZON_CYCLES} cycles" in skill and f"+{sz.GAIN_FORT} " in skill


def test_la_commande_ecrit_le_plan_et_la_fiche():
    d = donnees()

    def executer(sql):
        nom = next(n for n, q in sz.REQUETES.items() if q == sql)
        return ["v"], [(x,) for x in d[nom]]

    with tempfile.TemporaryDirectory() as tmp:
        sortie = io.StringIO()
        sortie.reconfigure = lambda **k: None
        with contextlib.redirect_stdout(sortie):
            code = sz.main(["--jour", "2026-12-28", "--heure", "12:00"], executer=executer, base=Path(tmp))
        r = sortie.getvalue()
        assert code == 0 and r.startswith("## 🤾 Six Zero League · lundi 28 décembre\n"), r[:200]
        assert (Path(tmp) / "que-faire-2026-12-28.md").read_text(encoding="utf-8").startswith(r.rstrip())
        assert "## Les sept" in (Path(tmp) / "fiche-2026-12-28.md").read_text(encoding="utf-8")
        assert "outputs/sixzeroleague/fiche-2026-12-28.md" in r
        sortie.seek(0), sortie.truncate()
        with contextlib.redirect_stdout(sortie):
            sz.main(["--exports", "--jour", "2026-12-28", "--heure", "12:00"], executer=executer, base=Path(tmp))
        assert "« fait »" in sortie.getvalue() and "Composition" not in sortie.getvalue()


def test_vente_declaree_la_veille_pas_reproposee():            # u 29/12 : ne jamais redemander (R-7)
    d = donnees()

    def executer(sql):
        nom = next(n for n, q in sz.REQUETES.items() if q == sql)
        return ["v"], [(x,) for x in d[nom]]

    with tempfile.TemporaryDirectory() as tmp:
        (Path(tmp) / "fait-2026-12-27.md").write_text(
            "- [11:02 UTC] [clé=Transferts] Vente de Lem Trois, mise à prix 1 000 € — source : déclaré par l'utilisateur\n",
            encoding="utf-8")
        sortie = io.StringIO()
        sortie.reconfigure = lambda **k: None
        with contextlib.redirect_stdout(sortie):
            sz.main(["--jour", "2026-12-28", "--heure", "12:00"], executer=executer, base=Path(tmp))
        assert "vendre Lem Trois" not in sortie.getvalue(), sortie.getvalue()


def test_blesse_rentre_depuis_le_dernier_export_demande_players():  # u 29/12
    d = donnees()
    vieillir(d, "/teams/mine/players", hours=3)
    joueur(d, "Art Canon").update(injured=True, injured_until=essai.utc(MAINTENANT - dt.timedelta(hours=1)))
    p = plan(d)
    assert "Players" in texte(p, "Export") and "Art Canon" in texte(p, "Export"), texte(p)
    assert "blessé, de retour" not in notes(p), notes(p)


def test_calendrier_des_controles_dans_le_que_faire():        # u 29/12 « Coder le calendrier »
    p = plan()                                                # lundi 28/12 12:00
    n = next((x for x in p["notes"] if x.startswith("Calendrier :")), "")
    for attendu in ("lundi 28/12 agents SZL", "J7 contre Bravo HC", "jeudi 31/12 11:00 entraînement",
                    "dimanche 03/01 11:00 entraînement", "dimanche 03/01 21:00 rapport financier",
                    "samedi 02/01 12:00 choix U18"):
        assert attendu in n, (attendu, n)
    assert n.index("31/12 11:00") < n.index("03/01 21:00"), n
    assert ["jeudi 31/12 11:00", "entraînement (focus à régler avant)"] in rangees(p, "Calendrier"), p["fiche"]


def test_calendrier_hors_saison_sans_entrainement():          # u 29/12 : rien qui ne tourne pas
    d = donnees()
    d["calendrier"] = [s for s in d["calendrier"] if sz.instant(s["scheduled_at"]) < MAINTENANT]
    n = " ".join(x for x in plan(d)["notes"] if x.startswith("Calendrier :"))
    assert "entraînement" not in n and "rapport financier" not in n and "SZL" not in n, n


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

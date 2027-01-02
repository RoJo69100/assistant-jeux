#!/usr/bin/env python
"""« Que faire » Six Zero League : une commande, sans agent. Lit la base, écrit outputs/sixzeroleague/que-faire-AAAA-MM-JJ.md
et la fiche à saisir, affiche le tableau d'actions.

Usage : python -I pipelines/aujourdhui_sixzeroleague.py [--exports] [--jour AAAA-MM-JJ] [--heure HH:MM]

Règles appliquées (docs/regles-utilisateur.md, docs/fiches/sixzeroleague/) :
- un tableau d'actions et le lien de la fiche ; la tactique (dans l'ordre de l'écran), les focus et le marché sont en
  tableaux dans la fiche ;
- la composition du prochain match est la première ligne ; calendrier de plus de 12 h ou d'avant le dernier match : on
  le demande et aucun match ni compo n'est décidé avant (règle du 02/11) ;
- chacun à un rôle principal ou appris ; hors poste seulement si personne d'autre ne peut jouer là ;
- formations, places de défense, direction et agressivité enregistrées sont gardées, sauf la case du test accepté par
  l'utilisateur (outputs/sixzeroleague/tests-acceptes.json), rouge jusqu'à ce que l'écran exporté la montre ;
- un focus d'entraînement n'est changé que s'il ne sert pas le rôle joué ;
- achats et ventes proposés nommément, rien sans ton accord ;
- un export n'est demandé que s'il sert ; rien n'est redemandé après « fait » (registre du jour) ;
- l'étude du moteur de match (etude_me_sixzeroleague.py) est refaite à chaque passage et ne bloque jamais le plan.
"""
import datetime as dt
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))  # python -I n'ajoute pas le dossier du script
import aujourdhui as auj  # noqa: E402
import etude_me_sixzeroleague as etude_me  # noqa: E402
import heure_paris  # noqa: E402
import calendrier_exports  # noqa: E402
import fiche_html_sixzeroleague  # noqa: E402
import plan_commun  # noqa: E402
from plan_commun import IMPORTANT, RANG, SUIVI, URGENT, age_h, instant, lignes_exports, local  # noqa: E402,F401

RACINE = Path(__file__).resolve().parent.parent
BASE = RACINE / "outputs/sixzeroleague"
CLUB = "Chomelix Cow"

SLOTS = ("GK", "CB", "LB", "RB", "LW", "RW", "P")
# Compétences clés de chaque rôle [W:Attributes], les mêmes que gold.sz_role_report.
CLES = {"GK": ("reflexes", "oneonone", "positioning", "handling", "distribution"),
        "CB": ("passing", "technique", "offtheball", "shooting"),
        "LB": ("shooting", "jumping", "technique", "passing"),
        "RB": ("shooting", "jumping", "technique", "passing"),
        "LW": ("speed", "agility", "shooting", "ballcontrol"),
        "RW": ("speed", "agility", "shooting", "ballcontrol"),
        "P": ("strength", "ballcontrol", "offtheball", "shooting")}
# Compétence proposée quand un focus est à changer (choisie par Claude d'après les effets du wiki).
CIBLE = {"GK": "reflexes", "CB": "passing", "LB": "shooting", "RB": "shooting", "LW": "shooting", "RW": "shooting",
         "P": "strength"}
GROUPES = {"physical": ("agility", "speed", "strength", "jumping", "stamina"),
           "attack": ("passing", "shooting", "ballcontrol", "offtheball", "technique"),
           "defense": ("marking", "blocking", "anticipation", "duels", "recovery"),
           "goalkeeping": ("reflexes", "oneonone", "handling", "distribution", "positioning")}
GROUPE_DE = {c: g for g, liste in GROUPES.items() for c in liste}
NOMS = {"reflexes": "Réflexes", "oneonone": "Un contre un", "positioning": "Placement", "handling": "Prise de balle",
        "distribution": "Relance", "passing": "Passe", "shooting": "Tir", "ballcontrol": "Contrôle du ballon",
        "offtheball": "Jeu sans ballon", "technique": "Technique", "agility": "Agilité", "speed": "Vitesse",
        "strength": "Force", "jumping": "Détente", "stamina": "Endurance", "marking": "Marquage", "blocking": "Contre",
        "anticipation": "Anticipation", "duels": "Duels", "recovery": "Récupération"}
NOMS_GROUPES = {"physical": "Physique", "attack": "Attaque", "defense": "Défense", "goalkeeping": "Gardien"}

CALENDRIER_FINI_H = 72                      # saison finie : League redemandée tous les 3 jours, jusqu'au nouveau calendrier
SCORE_INCONNU_H = 24 * 14                   # match passé sans score en base : sa page est demandée pendant 14 jours
FRAIS_H = {"effectif": 72, "tactique": 72, "transferts": 12, "finances": 24, "entrainement": 48, "u18": 72,
           "infrastructure": 24 * 7, "news": 72}        # 12/24/48/72 h : gold.sz_exports_state ; le reste choisi par Claude
ANALYSE_H = 48
SERIE_DEFAITES = 3                          # même seuil que le journal des enseignements
CYCLES_SAISON, MATCHS_SAISON = 9, 18
GAIN_ACHAT, AGE_MAX_ACHAT = 2, 28           # choisis par Claude : +2 au poste, avant la baisse de 28 ans
FRAIS_VENTE, MISE_A_PRIX_MIN = 500, 1000    # [W:Transfers]
NOTE_PROCHE = 2                             # choisi par Claude : annonces comparables à un joueur à vendre
HORIZON_CYCLES, GAIN_FORT = 27, 5           # choisis par Claude : remboursé en 3 saisons ; à +5 le joueur passe avant
INSTALLATIONS = {"Arena": "Arena", "FanShop": "Fan Shop", "TrainingFacilities": "Training Facilities",
                 "YouthAcademy": "Youth Academy", "MedicalCenter": "Medical Center", "Office": "Office"}
OPTIONNELLES = ("ventes", "rencontres", "classement", "feuilles", "matchs", "finances", "entrainement", "u18", "marche",
                "infrastructure", "niveaux")  # leur échec n'empêche pas de préparer le match
MOTS_EXPORT = {"League": ("league", "calendrier"), "Équipe → Players": ("players", "joueurs", "effectif"),
               "Équipe → Tactique": ("tactique", "tactics"), "Transferts": ("transferts", "transfers", "marché"),
               "Équipe → Training": ("training", "entraînement", "entrainement"), "Équipe → U18": ("u18",),
               "News du jeu": ("news",), "Finances": ("finances",), "Infrastructure": ("infrastructure",),
               "les pages de match": ("page du match", "pages du match", "page de match", "pages de match", "pages des matchs",
                                      "feuille")}
PAGES = "les pages de match"
PERIMEES = "ont plus de 12 h"               # annonces trop vieilles pour décider un achat ou une vente
LECTURE = {PAGES: "feuilles", "Équipe → Training": "entrainement", "Finances": "finances"}  # lecture en panne : page pas demandée

_sql = plan_commun.sql_json
REQUETES = {
    "equipe": _sql("select team_id, name from silver.sz_my_team"),
    # Le dernier relevé seulement : silver.sz_players garde aussi les joueurs partis.
    "joueurs": _sql("select player_id, name, role, secondary_roles, age, overall, wage, injured, suspended, retiring, "
                    "for_sale, role_overalls, injured_until, as_of from silver.sz_players "
                    "where as_of = (select max(as_of) from silver.sz_players)"),
    "tactique": _sql("select kind, slot, player_id from silver.sz_tactics"),
    "reglages": _sql("select ordre, reglage, valeur from gold.sz_saisie_reglages order by ordre"),
    "calendrier": _sql("select step_index, competition, round, scheduled_at, status, opponent, venue, opponent_is_bot, "
                       "i_play, match_id, captured_at from silver.sz_schedule"),
    "rencontres": _sql("select round, match_id, home_team_id, away_team_id, home_score, away_score from silver.sz_fixtures "
                       "where is_mine"),
    "classement": _sql("select played, wins from silver.sz_standings where is_mine"),
    "feuilles": _sql("select match_id from silver.sz_match_stats_raw"),
    "matchs": _sql("select match_id, opponent, result, goals, opp_goals, turnovers, opp_turnovers, shot_pct, opp_shot_pct, "
                   "save_pct, opp_save_pct, exclusions, opp_exclusions, captured_at from silver.sz_matches"),
    # Solde de la réponse la plus récente (toute page) : la page Finances chargée avant un achat garde l'ancien.
    "finances": _sql("select coalesce((select (a.body->>'balance')::int from silver.sz_api a where a.body->>'balance' is not null "
                     "order by a.captured_at desc limit 1), f.balance) as balance, f.sponsor, f.sponsor_can_choose, "
                     "f.sponsor_offers, f.fc_net, f.fc_expenses, f.forecast from silver.sz_finances f order by f.day desc limit 1"),
    # Nos annonces des 7 derniers jours, la dernière vue de chaque joueur : une vente se suit jusqu'à son issue.
    "ventes": _sql("select distinct on (l.player_id) l.player_id, l.name, l.starting_price, l.current_bid, l.seen_at "
                   "from silver.sz_transfer_listings l where l.seller in (select name from silver.sz_my_team) "
                   "and l.seen_at > now() - interval '7 days' order by l.player_id, l.seen_at desc"),
    "entrainement": _sql("select intensity, player_id, focus_group, focus_skill from silver.sz_training_plan"),
    "u18": _sql("select available, squad_full, next_pick_at, prospects from silver.sz_u18"),
    "marche": _sql("select player_id, name, role, age, overall, wage, retiring, starting_price, current_bid, next_bid, "
                   "highest_bidder, seller from silver.sz_transfer_listings where seen_at >= "
                   "(select max(captured_at) from silver.sz_api where endpoint = '/transfers') - interval '1 hour'"),
    "infrastructure": _sql("select facility, target_level, cost, payback_cycles_worst from gold.sz_infrastructure_payback"),
    "niveaux": _sql("select n.facility, n.current_level, n.level, n.upgrade_cost_from_current as cost, "
                    "n.weekly_maintenance, n.effect_label, c.effect_label as actuel from silver.sz_infrastructure_levels n "
                    "join silver.sz_infrastructure_levels c on c.facility = n.facility and c.day = n.day "
                    "and c.level = n.current_level where n.level = n.current_level + 1 "
                    "and n.day = (select max(day) from silver.sz_infrastructure_levels) order by n.facility"),
    "captures": _sql("select endpoint, max(captured_at) as captured_at from silver.sz_api group by endpoint"),
}


def lire(executer):
    return plan_commun.lire(executer, REQUETES)


def euros(v) -> str:
    return "?" if v is None else f"{int(v):,}".replace(",", " ") + " €"


def nombre(x) -> str:
    """56.0 -> « 56 », 52.5 -> « 52,5 »."""
    return f"{float(x):.1f}".rstrip("0").rstrip(".").replace(".", ",")


def deja(fait: str, *mots) -> bool:
    """Le registre du jour dit la chose saisie (les lignes « Export … » ne comptent pas)."""
    return plan_commun.fait_pour(fait, mots)


# ---------------------------------------------------------------------------
# Calendrier
# ---------------------------------------------------------------------------
def mes_matchs(d) -> list:
    return sorted((s for s in d["calendrier"] if s.get("i_play")), key=lambda s: instant(s["scheduled_at"]))


def prochain(d, maintenant):
    return next((s for s in mes_matchs(d) if s.get("status") != "complete" and instant(s["scheduled_at"]) > maintenant), None)


def joues(d, maintenant) -> list:
    return [s for s in mes_matchs(d) if instant(s["scheduled_at"]) + dt.timedelta(hours=1) <= maintenant]


def fin_du_dernier_match(d, maintenant):
    j = joues(d, maintenant)
    return instant(j[-1]["scheduled_at"]) + dt.timedelta(hours=1) if j else None


def calendrier_perime(d, maintenant) -> bool:
    """30/12, utilisateur : « League OK une fois, après tu n'as plus besoin de me demander » (remplace les 12 h du 02/11).
    Les dates de la saison ne bougent pas : la page n'est redemandée que sans calendrier, ou quand la saison est finie."""
    vus = [instant(s["captured_at"]) for s in d["calendrier"] if s.get("captured_at")]
    if not vus:
        return True
    reste = any(s["competition"] == "league" and instant(s["scheduled_at"]) > maintenant for s in mes_matchs(d))
    return not reste and age_h(max(vus), maintenant) > CALENDRIER_FINI_H


def etiquette(s) -> str:
    return f"J{s['round']}" if s["competition"] == "league" else f"Coupe tour {s['round']}"


def quand(s, maintenant) -> str:
    p, jour = local(s["scheduled_at"]), local(maintenant).date()
    if p.date() == jour:
        return f"aujourd'hui {p:%H:%M}"
    if p.date() == jour + dt.timedelta(days=1):
        return f"demain {p:%H:%M}"
    return f"le {p:%d/%m %H:%M}"


def annonce(s, maintenant) -> str:
    qui = {True: ", bot", False: ", humain"}.get(s.get("opponent_is_bot"), "")
    return f"{etiquette(s)} contre {s.get('opponent') or '?'} ({s.get('venue') or '?'}{qui}, {quand(s, maintenant)})"


# ---------------------------------------------------------------------------
# Exports
# ---------------------------------------------------------------------------
def vu_le(d, motif: str):
    dates = [instant(c["captured_at"]) for c in d["captures"] if re.search(motif, c["endpoint"])]
    return max(dates) if dates else None


def score_de(d, s):
    """(nos buts, leurs buts) d'un match de ligue : page compétition, sinon page du match ; None si aucune ne le dit."""
    moi = (d["equipe"] or [{}])[0].get("team_id")
    for r in d["rencontres"]:
        if r.get("round") == s["round"] and r.get("home_score") is not None and r.get("away_score") is not None:
            dom = r.get("home_team_id") == moi
            return (r["home_score"], r["away_score"]) if dom else (r["away_score"], r["home_score"])
    m = next((m for m in d["matchs"] if s.get("match_id") and m.get("match_id") == s["match_id"] and m.get("goals") is not None), None)
    return (m["goals"], m["opp_goals"]) if m else None


def pages_de_match(d, maintenant):
    """(matchs de ligue joués avec leur score, forfaits exclus ; ceux dont la page manque ou a été prise pendant le match).
    Un match passé dont la base ignore encore le score manque aussi (30/12) : l'heure du calendrier suffit pour le savoir."""
    lues = {f["match_id"] for f in d["feuilles"]}
    chiffres = {m["match_id"]: m for m in d["matchs"]}
    finis = [{**s, "score": score} for s in joues(d, maintenant)
             if s["competition"] == "league" and (score := score_de(d, s)) and 0 not in score]
    sans_score = [s for s in joues(d, maintenant) if s["competition"] == "league" and not score_de(d, s)
                  and age_h(s["scheduled_at"], maintenant) <= SCORE_INCONNU_H]
    return finis, [s for s in finis if s.get("match_id") not in lues
                   or s["match_id"] in chiffres and etude_me.prise_pendant_le_match(s, chiffres[s["match_id"]])] + sans_score


def plages(etapes) -> str:
    """« J8, J10 à J12 »."""
    suites = []
    for j in sorted(s["round"] for s in etapes):
        if suites and j == suites[-1][-1] + 1:
            suites[-1].append(j)
        else:
            suites.append([j])
    return ", ".join(f"J{x[0]} à J{x[-1]}" if len(x) > 2 else ", ".join(f"J{j}" for j in x) for x in suites)


def exports(d, maintenant, fait=""):
    """[(priorité, None, page, pourquoi, bloquant)] : chaque ligne a un usage dans le plan du jour."""
    res = []

    def ajoute(prio, page, pourquoi, bloquant=False):
        if not plan_commun.fait_pour(fait, MOTS_EXPORT[page], ("export",)):
            res.append((prio, None, page, pourquoi, bloquant))

    def vieux(motif, cle):
        return age_h(vu_le(d, motif), maintenant) > FRAIS_H[cle]

    fin = fin_du_dernier_match(d, maintenant)
    en_saison = any(s["competition"] == "league" and instant(s["scheduled_at"]) > maintenant for s in mes_matchs(d))

    if calendrier_perime(d, maintenant):
        ajoute(URGENT, "League", "le calendrier de la saison, une seule fois", True)

    effectif = vu_le(d, r"^/teams/mine/players$")
    if not d["equipe"] or not d["joueurs"] or effectif is None:
        ajoute(URGENT, "Équipe → Players", "le club et l'effectif", True)
    elif fin and effectif < fin:
        ajoute(URGENT, "Équipe → Players", "blessés et suspendus depuis le dernier match", True)
    elif vieux(r"^/teams/mine/players$", "effectif"):
        ajoute(IMPORTANT, "Équipe → Players", "blessés, suspendus et notes à jour", True)
    else:
        rentres = [j["name"] for j in d["joueurs"] if j.get("injured") and not j.get("suspended") and j.get("injured_until")
                   and effectif < instant(j["injured_until"]) <= maintenant]
        if rentres:
            ajoute(IMPORTANT, "Équipe → Players", f"{', '.join(rentres)} revenu de blessure : pour pouvoir l'aligner")
    if not d["tactique"]:
        ajoute(URGENT, "Équipe → Tactique", "les sept et les remplaçants enregistrés", True)
    elif vieux(r"^/teams/mine/tactics/default$", "tactique"):
        ajoute(IMPORTANT, "Équipe → Tactique", "pour ne te donner que les changements")

    if en_saison:
        if not d["entrainement"] or vieux(r"^/teams/mine/training$", "entrainement"):
            ajoute(IMPORTANT, "Équipe → Training", "focus et intensité à contrôler avant le prochain entraînement")

    if vieux(r"^/transfers$", "transferts"):
        ajoute(IMPORTANT, "Transferts", "pour suivre tes ventes et proposer un achat (enchères de 48 h)")
    if vieux(r"^/news$", "news"):
        ajoute(IMPORTANT, "News du jeu", "changements de règles et du moteur")
    if not d["finances"] or vieux(r"^/finances/mine$", "finances"):
        ajoute(SUIVI, "Finances", "le solde pour les achats, le sponsor")

    u18, u18_vu = (d["u18"] or [None])[0], vu_le(d, r"^/teams/mine/u18$")
    if u18_vu is None:
        ajoute(SUIVI, "Équipe → U18", "les prospects de l'académie")
    elif u18 and not u18.get("available") and u18.get("next_pick_at"):
        if u18_vu < instant(u18["next_pick_at"]) <= maintenant:
            ajoute(SUIVI, "Équipe → U18", "un nouveau choix de prospect est ouvert")
    if vu_le(d, r"^/infrastructure/mine$") is None or vieux(r"^/infrastructure/mine$", "infrastructure"):
        ajoute(SUIVI, "Infrastructure", "les niveaux et les coûts")

    finis, manquantes = pages_de_match(d, maintenant)
    if manquantes:                              # une seule ligne, qui se vide match par match : le dernier joué d'abord
        joue = max(manquantes, key=lambda s: instant(s["scheduled_at"]))
        dernier = fin and instant(joue["scheduled_at"]) + dt.timedelta(hours=1) >= fin
        actuelles = [s for s in manquantes if etude_me.moteur(s["scheduled_at"]) == "actuel"]
        tete = (f"{etiquette(joue)} contre {joue.get('opponent') or '?'} ({local(joue['scheduled_at']):%d/%m}) d'abord ; " if dernier else "")
        debut = f", {plages(actuelles)} avant les autres (moteur actuel)" if 0 < len(actuelles) < len(manquantes) else ""
        connus = {s["round"] for s in finis} | {s["round"] for s in manquantes}
        ajoute(IMPORTANT, PAGES, f"{tete}{plages(manquantes)}, il en manque {len(manquantes)} sur {len(connus)}{debut}. League, icône à "
                                 "droite du match : pour l'étude de la tactique")
    return sorted(res, key=lambda x: (RANG[x[0]], x[2] == PAGES))   # rien n'expire là : après les autres lignes IMPORTANT


# ---------------------------------------------------------------------------
# Composition
# ---------------------------------------------------------------------------
def disponible(j) -> bool:
    return not (j.get("injured") or j.get("suspended"))


def naturel(j, poste) -> bool:
    return j["role"] == poste or poste in (j.get("secondary_roles") or [])


def note(j, poste) -> int:
    return int((j.get("role_overalls") or {}).get(poste) or 0)


def affecter(joueurs, valeur) -> dict:
    """{poste: joueur} : le plus de postes remplis, puis la plus grande somme de `valeur(joueur, poste)` (None = interdit)."""
    meilleurs = {0: (0.0, {})}
    for j in joueurs:
        suivants = dict(meilleurs)
        for masque, (total, choix) in meilleurs.items():
            for i, poste in enumerate(SLOTS):
                v = None if masque & (1 << i) else valeur(j, poste)
                if v is None:
                    continue
                m = masque | (1 << i)
                if m not in suivants or total + v > suivants[m][0]:
                    suivants[m] = (total + v, {**choix, poste: j})
        meilleurs = suivants
    return max(meilleurs.items(), key=lambda x: (bin(x[0]).count("1"), x[1][0]))[1][1]


def proposer(d):
    """(titulaires, remplaçants) : {poste: joueur}. Rôle principal ou appris d'abord, puis la note, puis le choix gardé."""
    garde = {(t["kind"], t["slot"]): t["player_id"] for t in d["tactique"]}
    valides = sorted((j for j in d["joueurs"] if disponible(j)), key=lambda j: (j["name"], j["player_id"]))

    def titulaire(j, poste):
        bonus = 0.01 if garde.get(("titulaire", poste)) == j["player_id"] else 0
        return note(j, poste) + (1000 if naturel(j, poste) else 0) + bonus   # hors poste seulement faute de mieux

    sept = affecter(valides, titulaire)
    pris = {j["player_id"] for j in sept.values()}

    def remplacant(j, poste):
        if not naturel(j, poste):
            return None
        return note(j, poste) + (0.01 if garde.get(("remplaçant", poste)) == j["player_id"] else 0)

    return sept, affecter([j for j in valides if j["player_id"] not in pris], remplacant)


def changements(d, sept, bancs):
    """Un texte par case à changer, les titulaires d'abord."""
    garde = {(t["kind"], t["slot"]): t["player_id"] for t in d["tactique"]}
    fiche = {j["player_id"]: j for j in d["joueurs"]}
    textes = []
    for genre, choix in (("titulaire", sept), ("remplaçant", bancs)):
        for poste in SLOTS:
            nouveau, ancien = choix.get(poste), garde.get((genre, poste))
            if (nouveau["player_id"] if nouveau else None) == ancien:
                continue
            avant = fiche.get(ancien)
            if ancien is None or nouveau is None:
                raison = ""
            elif avant is None:
                raison = " (l'ancien n'est plus au club)"
            elif not disponible(avant):
                raison = f" ({avant['name']} {'blessé' if avant.get('injured') else 'suspendu'})"
            elif not naturel(avant, poste):
                raison = f" ({avant['name']} hors poste)"
            elif nouveau and note(nouveau, poste) > note(avant, poste):
                raison = f" ({note(nouveau, poste)} contre {note(avant, poste)} pour {avant['name']})"
            else:
                raison = f" (à la place de {avant['name']})"
            if nouveau and not naturel(nouveau, poste):
                raison += " — hors poste faute d'autre joueur valide"
            if genre == "titulaire":
                textes.append(f"{nouveau['name'] if nouveau else 'personne'} en {poste}{raison}")
            else:
                textes.append(f"remplaçant {poste} : {nouveau['name'] if nouveau else 'aucun'}{raison}")
    return textes


def case_du_test(d, tests):
    """(réglage, valeur à l'écran, valeur à mettre, test) pour le test accepté, ou None : écran inconnu, ou déjà à la bonne valeur.
    Test en cours : la valeur testée ; test perdu : celle d'avant, tant que l'écran montre encore la valeur testée."""
    test = tests[-1] if tests else None
    ecran = test and next((str(r["valeur"]).lower() for r in d["reglages"] if r["reglage"] == test["reglage"] and r["valeur"]), None)
    if not ecran:
        return None
    voulue = test["valeur"] if not test.get("verdict") else test["garde"] if ecran == test["valeur"] else ecran
    return None if voulue == ecran else (test["reglage"], ecran, voulue, test)


VERBES_SAISIE = ("saisi", "mis ", "changé", "réglé", "validé")


def declare_le(registres, valeur):
    """Heure de la dernière déclaration « valeur saisie » au registre ; registres = [(jour, texte du jour)]."""
    cherche, dite = valeur.lower().replace("-", " "), None
    for jour, texte in registres:
        for ligne in texte.lower().splitlines():
            avant = re.split(r"à la place d|au lieu d", ligne)[0].replace("-", " ")   # la valeur mise, pas celle qu'on retire
            if (not ligne.startswith("-") or "[clé=test]" in ligne or "pas encore" in ligne or "à faire" in ligne
                    or cherche not in avant or not any(v in ligne for v in VERBES_SAISIE)):
                continue
            m = re.match(r"- \[(\d\d):(\d\d) utc\]", ligne)
            heure = dt.time(int(m[1]), int(m[2])) if m else dt.time(23, 59)
            quand = dt.datetime.combine(jour, heure, tzinfo=dt.timezone.utc)
            dite = max(dite or quand, quand)
    return dite


def saisie_tenue(d, registres, valeur) -> bool:
    """u 30/12 « juste valide le » : déclaré saisi vaut fait, tant qu'aucun export de la tactique plus récent ne dit le contraire."""
    quand, vu = declare_le(registres, valeur), vu_le(d, r"^/teams/mine/tactics")
    return quand is not None and (vu is None or vu <= quand)


def tactique(d, maintenant, tests, etude, registres):
    """(lignes, note) : rien à changer, sauf la case du test accepté (30/12)."""
    case, s = case_du_test(d, tests), prochain(d, maintenant)
    if case and s:
        reglage, ecran, voulue, test = case
        if saisie_tenue(d, registres, voulue):
            return [], f"Tactique : {reglage} {voulue}, saisie déclarée (registre)."
        pourquoi = ("test fini" if test.get("verdict") else f"test accepté le {dt.date.fromisoformat(test['accepte_le']):%d/%m}, "
                    f"{test['matchs']} matchs, ne change aucun autre réglage")
        aujourd_hui = local(s["scheduled_at"]).date() == local(maintenant).date()
        return [(URGENT if aujourd_hui else IMPORTANT, "Tactique",
                 f"{reglage} : {voulue} à la place de {ecran}, dès {etiquette(s)} ({pourquoi})")], None
    if tests and not tests[-1].get("verdict"):
        return [], f"Tactique : test en cours ({tests[-1]['reglage']} {tests[-1]['valeur']}), ne change aucun réglage."
    touche = any(p.startswith((etude_me.TEST, etude_me.RETOUR)) for p in etude)   # jamais deux avis contraires
    return [], "Tactique : rien à changer" + (", sauf si tu suis l'étude." if touche else ".")


def composition(d, maintenant, fait, tests=(), registres=()):
    """(ligne de tête ou None, lignes d'alerte, tableaux de la fiche, note)."""
    sept, bancs = proposer(d)
    textes = changements(d, sept, bancs)
    vides = [poste for poste in SLOTS if poste not in sept]
    alertes = ([(URGENT, "Composition", f"Aucun joueur valide pour {', '.join(vides)} : à moins de 7 joueurs, forfait 15-0 — "
                                        "signe ou achète avant le match")] if vides else [])
    ancien = {(t["kind"], t["slot"]): t["player_id"] for t in d["tactique"]}
    reglages = ["## Tactique (Équipe → Tactique), dans l'ordre de l'écran", "", "| Réglage | Valeur |", "|---|---|"]
    case = case_du_test(d, tests)
    mise = case and (f"{case[2]} (déclaré saisi)" if saisie_tenue(d, registres, case[2]) else f"{case[2]} (à la place de {case[1]}) 🔁")
    reglages += [f"| {r['reglage']} | {mise} |" if case and case[0] == r["reglage"]
                 else f"| {r['reglage']} | {r['valeur'] or '—'} |" for r in d["reglages"]]
    if tests and not tests[-1].get("verdict"):
        x = tests[-1]
        reglages += ["", f"Test du moteur : on joue {x['matchs']} matchs avec {x['valeur']}, puis je compare {etude_me.REGLAGES[x['cle']][2]} à celle "
                         f"des matchs en {x['avant']}. Ne change aucun autre réglage."]
    tableau = ["## Les sept et les remplaçants", "", "| Rôle | Titulaire | Remplaçant |", "|---|---|---|"]
    for poste in SLOTS:
        cellules = []
        for genre, choix in (("titulaire", sept), ("remplaçant", bancs)):
            j = choix.get(poste)
            texte = f"{j['name']} ({note(j, poste)})" if j else "— (vide)"
            cellules.append(f"{texte} 🔁" if (j["player_id"] if j else None) != ancien.get((genre, poste)) else texte)
        tableau.append(f"| {poste} | {cellules[0]} | {cellules[1]} |")
    tableau += ["", "Entre parenthèses : la note au rôle. 🔁 : à changer dans le jeu."]
    saisie = textes and deja(fait, "Composition", "composition", "Compo", "compo", "Tactique", "tactique")
    if saisie:
        tableau.append("Tu l'as déclaré saisi aujourd'hui : le rouge part au prochain export d'Équipe → Tactique.")
    fiches = ["\n".join(reglages), "\n".join(tableau)]

    s = prochain(d, maintenant)
    if s is None:
        return None, [], fiches, "Aucun match programmé (intersaison) : rien à préparer côté match."
    if saisie:
        return None, alertes, fiches, f"{annonce(s, maintenant)} : composition saisie aujourd'hui (registre)."
    aujourd_hui = local(s["scheduled_at"]).date() == local(maintenant).date()
    proche = local(s["scheduled_at"]).date() <= local(maintenant).date() + dt.timedelta(days=1)
    if textes:
        prio = URGENT if aujourd_hui else IMPORTANT
        return (prio, "Composition", f"{annonce(s, maintenant)}. À saisir : " + " ; ".join(textes)), alertes, fiches, None
    if proche or not joues(d, maintenant):
        return ((SUIVI, "Composition", f"{annonce(s, maintenant)} : garde ta composition enregistrée (contrôlée : ni "
                                       "blessé ni suspendu)"), alertes, fiches, None)
    return None, alertes, fiches, f"Prochain match : {annonce(s, maintenant)} ; composition enregistrée valable."


# ---------------------------------------------------------------------------
# Entraînement
# ---------------------------------------------------------------------------
def competence_de(texte):
    n = re.sub(r"[^a-zàâäéèêëîïôöùûü]", "", str(texte or "").lower())
    francais = {re.sub(r"[^a-zàâäéèêëîïôöùûü]", "", v.lower()): k for k, v in NOMS.items()}
    return n if n in GROUPE_DE else francais.get(n)


def groupe_de(texte):
    n = str(texte or "").strip().lower()
    francais = {v.lower(): k for k, v in NOMS_GROUPES.items()}
    return n if n in GROUPES else francais.get(n, {"defence": "defense", "goalkeeper": "goalkeeping"}.get(n))


def focus_utile(poste, groupe, competence) -> bool:
    """Physique et défense servent à tout joueur de champ ; une compétence d'attaque seulement si elle est clé du rôle ;
    un gardien travaille le gardien ou le physique. Un libellé inconnu est gardé (on n'invente rien)."""
    if not groupe and not competence:
        return False
    c = competence_de(competence)
    g = GROUPE_DE.get(c) if c else groupe_de(groupe)
    if g is None:
        return True
    if poste == "GK":
        return g in ("goalkeeping", "physical")
    if g == "goalkeeping":
        return False
    return not (c and g == "attack") or c in CLES[poste]


def entrainement(d, maintenant, sept, fait):
    """(lignes, tableau de la fiche, note)."""
    plan = {p["player_id"]: p for p in d["entrainement"]}
    if not plan or not any(s["competition"] == "league" and instant(s["scheduled_at"]) > maintenant for s in mes_matchs(d)):
        return [], None, None
    poste_joue = {j["player_id"]: poste for poste, j in sept.items()}
    a_changer, tous = [], []
    for j in sorted(d["joueurs"], key=lambda j: (SLOTS.index(j["role"]) if j["role"] in SLOTS else 9, j["name"])):
        poste = poste_joue.get(j["player_id"], j["role"])
        p = plan.get(j["player_id"], {})
        c, g = competence_de(p.get("focus_skill")), groupe_de(p.get("focus_group"))
        actuel = " / ".join(x for x in (NOMS_GROUPES.get(g or GROUPE_DE.get(c)), NOMS.get(c) or p.get("focus_skill")) if x) or "aucun"
        cible = None
        if poste in CLES and not focus_utile(poste, p.get("focus_group"), p.get("focus_skill")):
            competence = CIBLE[poste]
            cible = f"{NOMS_GROUPES[GROUPE_DE[competence]]} / {NOMS[competence]}"
            a_changer.append((j["name"], NOMS[competence]))
        tous.append((j["name"], poste, actuel, cible))

    saisi = a_changer and deja(fait, "Entraînement", "entraînement", "entrainement", "Training", "training", "focus")
    tableau = ["## Entraînement (Équipe → Training)", "", "| Joueur | Rôle | Actuel | À mettre |", "|---|---|---|---|"]
    tableau += [f"| {nom} | {poste} | {avant} | " + (("déclaré saisi" if saisi else f"{apres} 🔁") if apres else "garder") + " |"
                for nom, poste, avant, apres in tous]
    intensite = next((p["intensity"] for p in d["entrainement"] if p.get("intensity")), None)
    tableau += ["", (f"Intensité : {intensite}. " if intensite else "") + "« garder » : le focus sert le rôle joué."]
    if a_changer and not saisi:
        tableau += ["", "Si la compétence proposée est marquée « Max » à l'écran, garde l'actuelle et dis-le-moi."]
    tableau = "\n".join(tableau)
    if not a_changer:
        return [], tableau, "Entraînement : tes focus servent les rôles joués, garde-les."
    if saisi:
        return [], tableau, "Entraînement : saisi aujourd'hui (registre)."
    detail = (" ; ".join(f"{nom} → {court}" for nom, court in a_changer) if len(a_changer) <= 4
              else f"{len(a_changer)} joueurs (liste dans la fiche)")
    return [(IMPORTANT, "Entraînement", f"Focus à changer : {detail}")], tableau, None


# ---------------------------------------------------------------------------
# Marché, finances, académie, analyse
# ---------------------------------------------------------------------------
def budget(d):
    f = (d["finances"] or [None])[0]
    if not f or f.get("balance") is None:
        return None
    return f["balance"] - max(f.get("fc_expenses") or 0, 0)   # réserve : les dépenses d'un cycle


def chantier(d, reste):
    """L'installation qui rapporte à monter : le remboursement le plus court, dans l'argent disponible."""
    rentables = [i for i in d["infrastructure"] if i.get("payback_cycles_worst") is not None and reste is not None
                 and 0 < float(i["payback_cycles_worst"]) <= HORIZON_CYCLES and i["cost"] <= reste]
    return min(rentables, key=lambda i: float(i["payback_cycles_worst"]), default=None)


def installations(d, choisi, reste):
    """Tableau de la fiche : le niveau suivant de chaque installation, à monter ou pourquoi pas."""
    if not d["niveaux"]:
        return None
    tableau = ["## Infrastructure : quoi monter", "",
               "| Installation | Niveau | Coût | Entretien par cycle | Aujourd'hui | Au niveau suivant | Décision |",
               "|---|---|---|---|---|---|---|"]
    for n in sorted(d["niveaux"], key=lambda n: (choisi or {}).get("facility") != n["facility"]):
        gain = next((i for i in d["infrastructure"] if i["facility"] == n["facility"] and i["target_level"] == n["level"]), None)
        if choisi and choisi["facility"] == n["facility"]:
            decision = "Monter 🔁"
        elif not gain:
            cher = (f"trop cher aujourd'hui ({euros(max(reste, 0))} disponibles) et "
                    if reste is not None and n["cost"] > reste else "")
            decision = f"non : {cher}ne rapporte pas d'argent"
        elif gain.get("payback_cycles_worst") is None or not 0 < float(gain["payback_cycles_worst"]) <= HORIZON_CYCLES:
            decision = f"non : pas remboursé en {HORIZON_CYCLES} cycles au pire classement"
        elif reste is None or n["cost"] > reste:
            decision = "non : trop cher aujourd'hui"
        else:
            decision = "non : après le premier choix"
        tableau.append(f"| {INSTALLATIONS.get(n['facility'], n['facility'])} | {n['current_level']} → {n['level']} | "
                       f"{euros(n['cost'])} | {euros(n.get('weekly_maintenance'))} | {n.get('actuel') or '—'} | "
                       f"{n.get('effect_label') or '—'} | {decision} |")
    return "\n".join(tableau)


def controle_vente(d, j) -> str:
    """Les annonces au même rôle, à NOTE_PROCHE points de sa note : combien, à quel prix, avec ou sans enchère."""
    moi, note_ = (d["equipe"] or [{}])[0].get("name"), j.get("overall") or 0
    role, bornes = j["role"], f"de note {max(note_ - NOTE_PROCHE, 1)} à {note_ + NOTE_PROCHE}"
    proches = [a for a in d["marche"] if a.get("role") == role and a.get("seller") != moi and a.get("overall") is not None
               and abs(a["overall"] - note_) <= NOTE_PROCHE]
    prix = [x for a in proches if (x := a.get("current_bid") or a.get("starting_price")) is not None]
    if not prix:
        return f"aucun {role} {bornes} en vente en ce moment"
    encheres = sum(1 for a in proches if a.get("current_bid"))
    return (f"{len(proches)} {role} {bornes} en vente, " + (f"de {euros(min(prix))} à {euros(max(prix))}" if min(prix) < max(prix)
            else f"à {euros(prix[0])}") + f", dont {encheres or 'aucun'} avec une enchère")


def transferts(d, maintenant, sept, bancs, fait, manque="", projet=None, anciens=""):
    """(lignes, tableaux de la fiche, notes, installation gardée). `manque` : pourquoi les annonces ne servent pas à décider."""
    lignes, notes, tableau, vente = [], [], None, None
    moi = (d["equipe"] or [{}])[0].get("name")
    a_nous = {j["player_id"] for j in d["joueurs"]}
    reste = budget(d)
    s = prochain(d, maintenant)
    retours = [j for j in d["joueurs"] if j.get("injured") and not j.get("suspended") and j.get("injured_until") and s
               and instant(j["injured_until"]) < instant(s["scheduled_at"])]
    for j in retours:
        if instant(j["injured_until"]) > maintenant:
            notes.append(f"{j['name']} blessé, de retour avant {etiquette(s)} ({local(j['injured_until']):%d/%m %H:%M}).")
    if manque:
        notes.append(f"Marché : aucune proposition, les annonces {manque}.")
    elif reste is None:
        notes.append("Marché : solde inconnu, aucune proposition avant la page Finances.")
    else:
        choix = []
        for a in d["marche"]:
            poste = a.get("role")
            titulaire = sept.get(poste)
            au_poste = [j for j in (titulaire, *retours) if j and naturel(j, poste)]
            reference = max(au_poste, key=lambda j: j.get("overall") or 0, default=None)
            prix = a.get("next_bid") if a.get("current_bid") else a.get("starting_price")
            if (poste not in SLOTS or prix is None or a.get("overall") is None or a.get("retiring")
                    or (a.get("age") or 99) > AGE_MAX_ACHAT or a.get("player_id") in a_nous or a.get("seller") == moi):
                continue
            gain = a["overall"] - ((reference.get("overall") or 0) if reference else 0)
            if gain >= GAIN_ACHAT and prix <= reste:
                choix.append((gain, -prix, a["name"], a, reference, prix))
        choix.sort(key=lambda x: x[:3], reverse=True)
        if projet and choix and choix[0][0] >= GAIN_FORT:          # gros gain : le joueur d'abord
            projet = chantier(d, reste - choix[0][5])
        elif projet:
            ecartes = [x for x in choix if x[5] > reste - projet["cost"]]
            if ecartes:
                notes.append(f"Marché : {ecartes[0][2]} écarté, l'argent va d'abord à "
                             f"{INSTALLATIONS.get(projet['facility'], projet['facility'])}.")
            reste -= projet["cost"]
            choix = [x for x in choix if x[5] <= reste]
        if not choix:
            notes.append(f"Marché : aucune annonce nettement meilleure que tes titulaires pour {euros(max(reste, 0))}.")
        else:
            tableau = ["## Marché : mieux que tes titulaires et dans ton budget", "",
                       "| Joueur | Rôle | Âge | Note | Prochaine mise | Salaire |", "|---|---|---|---|---|---|"]
            tableau += [f"| {a['name']} | {a['role']} | {a.get('age')} | {a['overall']} | {euros(prix)} | {euros(a.get('wage'))} |"
                        for _, _, _, a, _, prix in choix[:3]]
            tableau = "\n".join(tableau)
            _, _, _, a, reference, prix = choix[0]
            contre = f"contre {reference.get('overall')} pour {reference['name']}" if reference else "poste sans titulaire"
            meneur = (f", meneur {a['highest_bidder']} à {euros(a['current_bid'])}"
                      if a.get("current_bid") and a.get("highest_bidder") else "")
            if a.get("highest_bidder") != moi and not deja(fait, a["name"]):
                lignes.append((IMPORTANT, "Transferts",
                               f"Propose d'enchérir sur {a['name']} ({a['role']}, {a.get('age')} ans, note générale {a['overall']} {contre}) : "
                               f"{euros(prix)}, salaire {euros(a.get('wage'))}{meneur} — seulement avec ton accord"))

    alignes = {j["player_id"] for j in (*sept.values(), *bancs.values())}
    couvre = set()
    for poste in SLOTS:     # poste sans doublure : le meilleur des autres, hors poste, n'est pas un surplus
        if sum(1 for j in d["joueurs"] if naturel(j, poste) and disponible(j)) < 2:
            autres = [j for j in d["joueurs"] if disponible(j) and j["player_id"] not in {x["player_id"] for x in sept.values()}]
            if autres:
                couvre.add(max(autres, key=lambda j: note(j, poste))["player_id"])
    surplus = []
    for poste in SLOTS:
        au_poste = sorted((j for j in d["joueurs"] if j["role"] == poste), key=lambda j: -note(j, poste))
        surplus += [(j.get("wage") or 0, j["name"], rang, j) for rang, j in enumerate(au_poste, 1)
                    if rang >= 3 and j["player_id"] not in alignes | couvre and not j.get("retiring") and not j.get("for_sale")]
    if surplus:
        salaire, nom, rang, j = max(surplus, key=lambda x: x[:2])
        vendu = plan_commun.fait_pour(anciens, (nom,), ("vente", "vendu", "vends", "vendre"))
        if manque and not deja(fait, nom) and not vendu:   # rien n'est proposé sans contrôle sur des annonces fraîches
            suite = ("exporte Transferts, je compare aux " + j["role"] + " en vente et je te donne le prix" if manque == PERIMEES
                     else "relance « que faire sixzeroleague »")
            lignes.append((SUIVI, "Transferts", f"Vente de {nom} ({rang}e {j['role']}, salaire {euros(salaire)}) : pas encore "
                                                f"décidable, les annonces {manque} — {suite}"))
        elif not deja(fait, nom) and not vendu:
            vente = "\n".join(["## Vente proposée", "", "| Joueur | Rôle | Salaire | Mise à prix |", "|---|---|---|---|",
                               f"| {nom} | {j['role']} | {euros(salaire)} | {euros(MISE_A_PRIX_MIN)} ou plus |"])
            lignes.append((SUIVI, "Transferts",
                           f"Propose de vendre {nom} ({rang}e {j['role']}, salaire {euros(salaire)}) : mise à prix "
                           f"{euros(MISE_A_PRIX_MIN)} ou plus, frais {euros(FRAIS_VENTE)} non rendus ; marché contrôlé : "
                           f"{controle_vente(d, j)} — seulement avec ton accord"))
    return lignes, [tableau, vente], notes, projet


def victoires_attendues(d, cycles: int) -> int:
    c = (d["classement"] or [None])[0]
    taux = c["wins"] / c["played"] if c and c.get("played") else 0.5
    return round(taux * MATCHS_SAISON / CYCLES_SAISON * cycles)


def valeur_offre(o, victoires: int) -> float:
    signature = sum(v for k, v in o.items() if "sign" in k.lower() and isinstance(v, (int, float)))
    return (o.get("weekly") or 0) * CYCLES_SAISON + (o.get("leagueWinBonus") or 0) * victoires + signature


def finances(d, fait, choisi=None):
    lignes = []
    f = (d["finances"] or [None])[0]
    if not f:
        return lignes
    offres = f.get("sponsor_offers") or []
    if offres and (not f.get("sponsor") or f.get("sponsor_can_choose")) and not deja(fait, "Sponsor", "sponsor"):
        victoires = victoires_attendues(d, CYCLES_SAISON)
        o = max(offres, key=lambda o: valeur_offre(o, victoires))
        lignes.append((URGENT if not f.get("sponsor") else IMPORTANT, "Finances",
                       f"Signe le sponsor {o.get('name') or '?'} : {euros(o.get('weekly'))} par cycle + "
                       f"{euros(o.get('leagueWinBonus'))} par victoire (meilleure des {len(offres)} offres sur la saison)"))
    restants = CYCLES_SAISON - int((f.get("forecast") or {}).get("weekNumber") or 1) + 1
    net, solde = f.get("fc_net"), f.get("balance")
    if net is not None and solde is not None and net < 0 and solde + net * restants < 0:
        lignes.append((IMPORTANT, "Finances", f"Solde {euros(solde)} et {euros(net)} par cycle : sous zéro avant la fin de "
                                              "saison, pas d'achat ni d'agrandissement sans revoir les salaires"))
    if choisi:
        nom = INSTALLATIONS.get(choisi["facility"], choisi["facility"])
        lignes.append((IMPORTANT, "Finances", f"Propose d'agrandir {nom} au niveau {choisi['target_level']} "
                                              f"({euros(choisi['cost'])}), remboursé en {nombre(choisi['payback_cycles_worst'])} "
                                              "cycles au plus — seulement avec ton accord"))
    return lignes


def academie(d, fait):
    u = (d["u18"] or [None])[0]
    if not u or not u.get("available") or deja(fait, "U18", "u18", "prospect"):
        return []
    if u.get("squad_full"):
        return [(IMPORTANT, "Académie/Draft", "Un choix U18 attend mais l'effectif est plein : libère ou vends d'abord")]
    noms = [p["name"] for p in (u.get("prospects") or []) if isinstance(p, dict) and p.get("name")]
    qui = f" : {' ou '.join(noms)}" if noms else ""
    return [(IMPORTANT, "Académie/Draft", f"Un choix U18 attend (Équipe → U18){qui} — signe-en un, le suivant ne vient "
                                          "qu'après")]


def resume_analyse(d, maintenant):
    """Le dernier match joué en une phrase, quand aucune ligne d'analyse ne sort."""
    derniers = joues(d, maintenant)[-1:]
    score = derniers and score_de(d, derniers[0])
    if not score:
        return "Analyse : aucun match joué à analyser."
    s, (nous, eux) = derniers[0], score
    issue = "gagné" if nous > eux else "perdu" if nous < eux else "nul"
    feuille = any(m.get("match_id") == s.get("match_id") for m in d["matchs"])
    suite = ", aucune feuille en base" if nous < eux and not feuille else ""
    return f"Analyse : {etiquette(s)} {issue} {nous}-{eux}{suite}."


def serie(d, maintenant):
    """A-1 : une série de défaites appelle un changement fort ; la commande ne l'invente pas, elle le dit."""
    finis = [(s, score_de(d, s)) for s in joues(d, maintenant) if s["competition"] == "league"]
    finis = [(s, sc) for s, sc in finis if sc]
    suite = []
    for s, (nous, eux) in reversed(finis):
        if nous >= eux:
            break
        suite.insert(0, s)
    if len(suite) < SERIE_DEFAITES:
        return []
    return [(IMPORTANT, "Analyse", f"Série de {len(suite)} défaites ({etiquette(suite[0])} à {etiquette(suite[-1])}) : un "
                                   "changement fort est dû — dis « analyse les défaites », la commande ne choisit pas une "
                                   "nouvelle tactique toute seule")]


def encours(d) -> list:
    """A-4 : mes enchères en tête et mes joueurs en vente, à chaque passage."""
    moi = (d["equipe"] or [{}])[0].get("name")
    notes = []
    menees = [f"{a['name']} ({euros(a.get('current_bid'))})" for a in d["marche"] if moi and a.get("highest_bidder") == moi]
    en_vente = [j["name"] for j in d["joueurs"] if j.get("for_sale")]
    if menees:
        notes.append(f"Enchères que tu mènes : {', '.join(menees)}.")
    if en_vente:
        notes.append(f"En vente : {', '.join(en_vente)}.")
    return notes


def analyse(d, maintenant):
    """Le dernier match joué, s'il est perdu, récent et exporté : ce qui a été moins bon que l'adversaire."""
    derniers = joues(d, maintenant)[-1:]
    if not derniers or age_h(derniers[0]["scheduled_at"], maintenant) > ANALYSE_H:
        return []
    m = next((m for m in d["matchs"] if m.get("match_id") == derniers[0].get("match_id")), None)
    if m is None or m.get("result") != "L":
        return []
    faits = []
    for libelle, a, b, unite in (("tirs réussis", "shot_pct", "opp_shot_pct", " %"), ("arrêts", "save_pct", "opp_save_pct", " %"),
                                 ("pertes de balle", "turnovers", "opp_turnovers", ""),
                                 ("exclusions", "exclusions", "opp_exclusions", "")):
        if m.get(a) is None or m.get(b) is None:
            continue
        pire = float(m[a]) < float(m[b]) if unite else float(m[a]) > float(m[b])
        if pire:
            faits.append(f"{libelle} {nombre(m[a])}{unite} (eux {nombre(m[b])}{unite})")
    if not faits:
        return []
    contre = m.get("opponent") or derniers[0].get("opponent") or "?"
    return [(SUIVI, "Analyse", f"Défaite {m['goals']}-{m['opp_goals']} contre {contre} : " + ", ".join(faits))]


# ---------------------------------------------------------------------------
# Plan
# ---------------------------------------------------------------------------
# Semaine réelle de la saison 5 : sixzeroleague-match/references/04-le-rythme-du-jeu.md ; agents : club/03.
ENTRAINEMENT = "entraînement (focus à régler avant)"
RYTHMES = ((3, 11, ENTRAINEMENT), (6, 11, ENTRAINEMENT), (6, 21, "rapport financier"))


def calendrier_controles(d, maintenant) -> list:
    """[(quand, quoi)] des 7 prochains jours (matchs, séances, rapport, agents du lundi), puis le prochain choix U18."""
    ici = local(maintenant)
    fin = ici + dt.timedelta(days=7)
    res = []
    if not calendrier_perime(d, maintenant):
        res += [(local(s["scheduled_at"]), f"{etiquette(s)} contre {s.get('opponent') or '?'}") for s in mes_matchs(d)
                if ici < local(s["scheduled_at"]) <= fin]
    if any(s["competition"] == "league" and instant(s["scheduled_at"]) > maintenant for s in mes_matchs(d)):
        for i in range(8):
            jour = ici.date() + dt.timedelta(days=i)
            for semaine, heure, quoi in RYTHMES:
                t = dt.datetime.combine(jour, dt.time(heure), ici.tzinfo)
                if jour.weekday() == semaine and ici < t <= fin:
                    res.append((t, quoi))
            if jour.weekday() == 0 and i < 7:  # l'heure de mise en vente n'est pas publiée : le jour seul
                res.append((dt.datetime.combine(jour, dt.time(0), ici.tzinfo), "agents SZL en vente (4 jours)"))
    choix = (d["u18"] or [{}])[0].get("next_pick_at")
    if choix and instant(choix) > maintenant:
        res.append((local(choix), "choix U18"))
    return [(f"{heure_paris.JOURS[t.weekday()]} {t:%d/%m}" + (f" {t:%H:%M}" if t.hour or t.minute else ""), quoi)
            for t, quoi in sorted(res)]


def contexte_etude(d, maintenant) -> dict:
    """Ce que le plan sait déjà et que l'étude ne relit pas : matchs joués et à venir, dates des journées, pages reçues."""
    d = {k: (d.get(k) or []) for k in REQUETES}
    finis, manquantes = pages_de_match(d, maintenant)
    absents = {s.get("match_id") for s in manquantes}
    a_venir = [] if calendrier_perime(d, maintenant) else [    # aucun match d'après le calendrier d'une saison finie
        f"{s.get('opponent') or '?'} ({etiquette(s)})" for s in mes_matchs(d)
        if s["competition"] == "league" and instant(s["scheduled_at"]) > maintenant]
    return {"attendus": finis, "a_venir": a_venir, "recues": [s["match_id"] for s in finis if s.get("match_id") not in absents],
            "dates": {s["round"]: s["scheduled_at"] for s in d["calendrier"] if s["competition"] == "league"}}


def etude_du_jour(executer, d, maintenant, base, erreurs=()) -> list:
    """Les phrases de l'étude du moteur ; toute panne en donne une seule, le plan sort en entier."""
    if {"calendrier", "rencontres", "feuilles", "matchs"} & set(erreurs):   # sans eux elle compterait faux
        return [etude_me.ILLISIBLE]
    try:
        return etude_me.passer(executer, contexte_etude(d, maintenant), maintenant, base)
    except (Exception, SystemExit) as e:  # noqa: BLE001 - une étude en échec n'arrête jamais le plan
        print(f"étude du moteur : {type(e).__name__} : {e}", file=sys.stderr)
        return [etude_me.ILLISIBLE]


# ---------------------------------------------------------------------------
# Parties de la fiche, une par onglet
# ---------------------------------------------------------------------------
def effectif(d):
    """Tous les joueurs, par rôle puis par note (u 30/12 : un onglet « équipe »)."""
    tableau = ["## Effectif", "", "| Joueur | Rôle | Aussi | Âge | Note | Salaire | État |", "|---|---|---|---|---|---|---|"]
    for j in sorted(d["joueurs"], key=lambda j: (SLOTS.index(j["role"]) if j["role"] in SLOTS else 9, -(j.get("overall") or 0), j["name"])):
        etats = (("blessé", "injured"), ("suspendu", "suspended"), ("en vente", "for_sale"), ("retraite annoncée", "retiring"))
        etat = ", ".join(x for x, cle in etats if j.get(cle))
        tableau.append(f"| {j['name']} | {j['role']} | {', '.join(j.get('secondary_roles') or []) or '—'} | {j.get('age')} | "
                       f"{j.get('overall')} | {euros(j.get('wage'))} | {etat or '—'} |")
    return "\n".join(tableau)


def suivi_ventes(d) -> list:
    """u 02/01 « il faut que tu suives les transferts, on a essayé de vendre » : chaque joueur mis en vente est dit à
    chaque passage, en vente (enchère ou non) ou retiré sans acheteur, tant qu'il est à nous (7 jours)."""
    nous = {j["player_id"]: j for j in d.get("joueurs") or []}
    en_cours, invendus = [], []
    for v in sorted(d.get("ventes") or [], key=lambda v: v["name"]):
        j = nous.get(v["player_id"])
        if not j:
            continue
        if j.get("for_sale"):
            offre = f"enchère à {euros(v['current_bid'])}" if v.get("current_bid") else "aucune enchère"
            en_cours.append(f"{v['name']} à {euros(v.get('starting_price'))}, {offre} (vu le {local(v['seen_at']):%d/%m %H:%M})")
        else:
            invendus.append(f"{v['name']} ({euros(v.get('starting_price'))})")
    res = []
    if en_cours:
        res.append((SUIVI, "Transferts", "En vente : " + " ; ".join(en_cours)))
    if invendus:
        res.append((SUIVI, "Transferts", "Retirés de la vente sans acheteur : " + ", ".join(invendus)))
    return res


def partie_transferts(d, notes_marche):
    bloc = ["## Transferts", ""]
    for n in [*notes_marche, *(x for x in encours(d) if not x.startswith("En vente"))]:   # les ventes sont au tableau
        bloc += [n, ""]
    a_vendre = [j for j in d["joueurs"] if j.get("for_sale")]
    if not a_vendre:
        return "\n".join(bloc + ["Aucun joueur à nous en vente au dernier export."])
    return "\n".join(bloc + ["| En vente | Rôle | Salaire |", "|---|---|---|"]
                      + [f"| {j['name']} | {j['role']} | {euros(j.get('wage'))} |" for j in a_vendre])


def partie_finances(d):
    f = (d["finances"] or [None])[0]
    if not f or f.get("balance") is None:
        return None
    rangs = [("Solde", f["balance"]), ("Dépenses d'un cycle", f.get("fc_expenses")), ("Disponible après un cycle de réserve", budget(d))]
    return "\n".join(["## Finances", "", "| Poste | Montant |", "|---|---|"] + [f"| {nom} | {euros(v)} |" for nom, v in rangs if v is not None])


def construire(d, maintenant, fait="", erreurs=None, anciens="", etude=None, tests=(), registres=None):
    """{'lignes': [(priorité, catégorie, action)], 'notes': [str], 'fiche': str | None, 'etude': [str]}."""
    etude = [etude_me.ILLISIBLE] if etude is None else etude
    registres = [(local(maintenant).date(), fait)] if registres is None else registres
    plan = plan_du_jour(d, maintenant, fait, erreurs or {}, anciens, etude, tests, registres)
    d = {k: (d.get(k) or []) for k in REQUETES}
    suite = [] if not d["equipe"] or calendrier_perime(d, maintenant) else calendrier_controles(d, maintenant)  # partie « Demain et après »
    return {**plan, "etude": etude, "demain": suite}


def plan_du_jour(d, maintenant, fait, erreurs, anciens, etude, tests=(), registres=()):
    bloquantes = {k: v for k, v in erreurs.items() if k not in OPTIONNELLES}
    if bloquantes:
        return plan_commun.lecture_incomplete(bloquantes, "sixzeroleague")
    d = {k: (d.get(k) or []) for k in REQUETES}
    a_exporter = [x for x in exports(d, maintenant, fait) if LECTURE.get(x[2]) not in erreurs]
    lignes, notes, sections, tete = lignes_exports(a_exporter), [], [], None
    bloque = {page for _, _, page, _, b in a_exporter if b}
    perime = calendrier_perime(d, maintenant)
    capture = plan_commun.derniere_capture([c["captured_at"] for c in d["captures"]], maintenant)
    if not d["equipe"] or not d["joueurs"]:
        lignes.append((URGENT, "Question", "J'attends les exports ci-dessus avant de décider ; dis « fait » ensuite"))
        return {"lignes": lignes, "notes": [n for n in [capture] if n], "fiche": None}

    sept, bancs = proposer(d)
    reste = budget(d)
    projet = None if deja(fait, "Infrastructure", "infrastructure", "Arena", "Fan Shop") else chantier(d, reste)
    marche, projet_marche, notes_marche = [], projet, []
    if perime:
        lignes.append((URGENT, "Question", "Aucun match ni composition avant le calendrier (League) : la base n'a pas celui "
                                           "de la saison"))
    elif bloque & {"Équipe → Players", "Équipe → Tactique"}:
        lignes.append((URGENT, "Question", "Composition : j'attends Équipe → Players et Tactique"))
    else:
        tete, alertes, fiches, note_compo = composition(d, maintenant, fait, tests, registres)
        lignes += alertes
        l, n = tactique(d, maintenant, tests, etude, registres)
        lignes += l
        notes.append(n)
        sections += fiches
        sections.append(effectif(d))
        notes.append(note_compo)
        l, tableau, n = entrainement(d, maintenant, sept, fait)
        lignes += l
        sections.append(tableau)
        notes.append(n)
    if "Équipe → Players" not in bloque:
        manque = ("sont illisibles aujourd'hui" if "marche" in erreurs
                  else PERIMEES if age_h(vu_le(d, r"^/transfers$"), maintenant) > FRAIS_H["transferts"] else "")
        l, marche, n, projet_marche = transferts(d, maintenant, sept, bancs, fait, manque, projet, anciens)
        lignes += l
        notes += n
        notes_marche = n
        lignes += suivi_ventes(d)
    argent = finances(d, fait, projet_marche)
    if not projet_marche:
        notes.append(f"Infrastructure : rien à monter (rien ne se rembourse en {HORIZON_CYCLES} cycles avec l'argent disponible).")
    lignes += argent
    if not argent and d["finances"] and d["finances"][0].get("balance") is not None:
        notes.append(f"Finances : solde {euros(d['finances'][0]['balance'])}, rien à faire.")
    lignes += academie(d, fait)
    if not perime:                              # aucun match dit d'après le calendrier d'une saison finie
        bilan = serie(d, maintenant) + analyse(d, maintenant)
        lignes += bilan
        if not bilan:
            notes.append(resume_analyse(d, maintenant))
    notes += encours(d)
    if "matchs" in erreurs:
        notes.append("Feuilles de match illisibles : pas d'analyse.")
    controles = calendrier_controles(d, maintenant)
    if controles:
        notes.append("Calendrier : " + " ; ".join(f"{q} {quoi}" for q, quoi in controles) + ".")
    notes.append(capture)
    sections += [partie_transferts(d, notes_marche), *marche, installations(d, projet_marche, reste), partie_finances(d),
                 "\n\n".join(["## Étude du moteur", *etude]) if etude else None]
    lignes.sort(key=lambda x: (RANG[x[0]], x[2].startswith(f"Exporte {PAGES}")))
    if tete:                                    # règle du 31/10 : la composition du prochain match est la première ligne
        lignes.insert(0, tete)
    sections = [s for s in sections if s]
    fiche = None
    if sections:
        p = local(maintenant)
        nom = d["equipe"][0].get("name") or CLUB
        a_faire = ["## À faire", "", "| Priorité | Catégorie | Action |", "|---|---|---|"]
        a_faire += [f"| {prio} | {categorie} | {action} |" for prio, categorie, action in lignes]
        a_venir = [s for s in mes_matchs(d) if s.get("status") != "complete" and instant(s["scheduled_at"]) > maintenant]
        matchs = None
        if a_venir and not perime:
            matchs = "\n".join(["## Prochains matchs (même composition enregistrée)", "", "| Match | Adversaire | Lieu | Quand |",
                                "|---|---|---|---|"]
                               + [f"| {etiquette(s)} | {s.get('opponent') or '?'} | {s.get('venue') or '?'} | "
                                  f"{quand(s, maintenant)} |" for s in a_venir[:6]])
        agenda = "\n".join(["## Calendrier des contrôles", "", "| Quand | Quoi |", "|---|---|"]
                           + [f"| {q} | {quoi} |" for q, quoi in controles]) if controles else None
        blocs = ["\n".join(a_faire), *([matchs] if matchs else []), *sections, *([agenda] if agenda else []),
                 *[s for s in [calendrier_exports.de("sixzeroleague", d, maintenant)] if s]]
        fiche = "\n\n".join([f"# Six Zero League — fiche du {p:%d/%m %H:%M} ({nom})", *blocs]) + "\n"
    return {"lignes": lignes, "notes": [n for n in notes if n], "fiche": fiche}


def rendre(plan, maintenant, lien_fiche=None, exports_seuls=False) -> str:
    notes = [n for n in plan.get("notes") or [] if not (plan.get("demain") and n.startswith("Calendrier : "))]  # dit une seule fois
    return plan_commun.rendre({**plan, "notes": notes}, maintenant, "Six Zero League", f"({CLUB})", lien_fiche, exports_seuls)


def main(argv=None, executer=None, base=BASE) -> int:
    lecteur = []

    def lire_jeu(ex):
        lecteur[:] = [ex]
        return lire(ex)

    def complet(d, maintenant, fait="", erreurs=None):  # une vente déclarée ces 7 jours n'est pas reproposée
        jour = local(maintenant).date()
        anciens = "\n".join(auj.lire_fait(jour - dt.timedelta(days=i), base) for i in range(1, 8))
        etude = etude_du_jour(lecteur[0], d, maintenant, base, erreurs or ())
        registres = [(jour - dt.timedelta(days=i), auj.lire_fait(jour - dt.timedelta(days=i), base)) for i in range(8)]
        return construire(d, maintenant, fait, erreurs, anciens, etude, etude_me.lire_tests(base), registres)  # après l'étude, qui écrit le verdict

    return plan_commun.main(argv, jeu="sixzeroleague", doc=__doc__, lire_jeu=lire_jeu, construire=complet, exports=exports,
                            rendre_jeu=rendre, base=base, executer=executer,
                            page=fiche_html_sixzeroleague.ecrire)


if __name__ == "__main__":
    sys.exit(main())

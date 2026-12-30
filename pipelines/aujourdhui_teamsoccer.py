"""Que faire Team Soccer, sans modèle ni agent (28/12 : « relance teamsoccer… base-toi sur le socle global, des tests »).

Même socle que les autres jeux : lecture unique aujourdhui.lire_tout, registre aujourdhui.lire_fait, heure de Paris
(heure_paris), format contrôlé par forme.py. Règles globales appliquées : docs/attentes/attentes.md (R-1 à R-13, A-1 à A-13)
et docs/regles-utilisateur.md ; chaque règle a son test dans test_aujourdhui_teamsoccer.py.

Usage :
  python -I pipelines/aujourdhui_teamsoccer.py            le que-faire des deux clubs + la fiche (compositions, gymnase)
  python -I pipelines/aujourdhui_teamsoccer.py --exports  la liste des exports seule
  --jour AAAA-MM-JJ --heure HH:MM                          heure de Paris imposée (tests)
Écrit outputs/teamsoccer/que-faire-AAAA-MM-JJ.md et, s'il y a une composition ou un réglage, fiche-AAAA-MM-JJ.md ; refait aussi
etude-me.md, l'étude du moteur de match (pipelines/etude_me_teamsoccer.py).

Les seuils marqués « choisi » ne viennent ni du jeu ni de l'utilisateur.
"""
import datetime as dt
import json
import math
import re
import sys
import unicodedata
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))  # python -I n'ajoute pas le dossier du script
import etude_me_teamsoccer as etude  # noqa: E402
import fiche_html_teamsoccer  # noqa: E402
import heure_paris  # noqa: E402
import plan_commun  # noqa: E402
from plan_commun import (IMPORTANT, RANG, SUIVI, URGENT, age_h, dernier, instant, jour_heure, lignes_exports,  # noqa: E402,F401
                         local)

RACINE = Path(__file__).resolve().parent.parent
BASE = RACINE / "outputs/teamsoccer"
INTROUVABLES = BASE / "pages-introuvables.txt"  # « jj/mm Adversaire » : page de match absente du jeu (u 29/12)
REGISTRES = BASE  # fait-AAAA-MM-JJ.md des jours passés (celui du jour est donné à construire)

# 18 = équipe première (marché masculin), 15858 = équipe féminine (marché féminin) — docs/fiches/teamsoccer/resume.md
CLUBS = ((18, "Chomelix Cows", "Cows", "masculin"), (15858, "Ben Ahmed Donkey", "Donkey", "feminin"))
NOMS_CLUB = {18: ("chomelix", "cows"), 15858: ("ben ahmed", "donkey")}

VERROU_H = 2                 # match calculé 2 h avant le coup d'envoi [skill teamsoccer-match]
PARALLELE = 3               # vues lourdes sur la petite base : à 8 de front, les lectures dépassent 20 s (29/12)
RESERVE_SEMAINES = 1         # règle de l'utilisateur du 21/12 : « une semaine de charge semble correct »
MARCHE_MAX_H = 24            # règle de l'utilisateur du 17/11 : le marché chaque jour
MATCHS_MAX_H = 24            # choisi
PAGES_MATCH_PAR_JOUR = 5     # choisi (29/12, étude du moteur) : pages de match demandées par jour, les deux clubs ensemble
ACADEMIE_MAX_H = 24          # une révélation par jour [U:2026-11-04]
FORUM_MAX_J = 7              # choisi : veille hebdomadaire
EFFECTIF_MAX_J = 7           # choisi
EFFECTIF_PLEIN = 24          # [G:Limites de transferts]
EFFECTIF_MINIMUM = 16        # [G]
FENETRE_COMPOS_J = 2         # choisi : la fiche porte la composition de chaque match des 7 prochains jours (u 28/12)
# consignes telles que le jeu les enregistre (silver.ts_match_lineups.tactical_orders, lu le 28/12)
ZONES_JEU = ("ultradef", "def", "media", "ofensiva", "finalizacion")
ACTIONS_JEU = {"despejar": "Dégager", "pasar": "Passer", "regatear": "Dribbler", "centrar": "Centrer", "disparar": "Tirer"}
CIBLES_JEU = {"defensas": "défenseurs", "mediocentros": "milieux", "delanteros": "attaquants"}
VENTE_A_PARTIR_DE = 19       # choisi : on ne propose une vente qu'au-dessus de 18 joueurs (marge de 2 sur le minimum)
AGE_VENTE = 24               # choisi : un jeune prend de la valeur, on le garde (fiche transferts, mesure du 23/10)
MARGE_ENCHERE = 1.28         # prévoir 3 offres de ≈ 8,2 % (fiche transferts, mesure du 23/10)
STADE_MAX_MATCHS = 21        # choisi (29/12, « dis-moi les places à acheter ») : 3 saisons de 7 matchs à domicile
PRIX_PLACE = {"debout": 80, "basique": 150, "couverte": 300, "VIP": 1500}

COMPETENCES = {"goalkeeper": "Gardien", "defense": "Défense", "ball_control": "Contrôle", "passing": "Passe", "crosses": "Centres",
               "dribbling": "Conduite", "heading": "Tête", "finishing": "Finition", "stamina": "Endurance", "pace": "Vitesse"}
CLE_ZONE = {"GB": "goalkeeper", "DEF": "defense", "MIL": "dribbling", "ATT": "finishing"}
STYLES = {"very_defensive": "Très défensif", "defensive": "Défensif", "neutral": "Neutre", "normal": "Neutre",
          "offensive": "Offensif", "very_offensive": "Très offensif"}
# Emplacements dans l'ordre de l'écran (format validé le 31/10 puis le 04/11)
DEFENSE = {3: ["DC", "DC", "DC"], 4: ["DL", "DC", "DC", "DR"], 5: ["DL", "DC", "DC", "DC", "DR"]}
MILIEU = {2: ["MC", "MC"], 3: ["ML", "MC", "MR"], 4: ["ML", "MC", "MC", "MR"], 5: ["ML", "MC", "MC", "MC", "MR"]}
ATTAQUE = {1: ["AC"], 2: ["AC", "AC"], 3: ["AL", "AC", "AR"]}
LARGES = ("DL", "DR", "ML", "MR", "AL", "AR")
FORMATIONS = ("1-4-4-2", "1-3-5-2", "1-3-4-3", "1-4-3-3", "1-4-5-1", "1-5-4-1")
UN_MILIEU_DE_PLUS = {"1-4-4-2": "1-3-5-2", "1-4-3-3": "1-4-4-2", "1-3-4-3": "1-3-5-2", "1-3-5-2": "1-4-5-1",
                     "1-4-5-1": "1-5-4-1", "1-5-4-1": "1-4-5-1"}


_sql = plan_commun.sql_json


REQUETES = {
    "clubs": _sql("select team_id, name from silver.ts_my_teams"),
    "captures": _sql("select endpoint, q_team_id, case when query ~ 'region_id=eq\\.200' then 'feminin' when query ~ 'region_id' "
                     "then 'masculin' end as marche, max(captured_at) as quand from silver.ts_api group by 1, 2, 3"),
    "joueurs": _sql("select * from silver.ts_players"),
    "bilan": _sql("select team_id, player_id, statut, on_sale from gold.ts_effectif_bilan"),
    "matchs": _sql("select match_id, my_team_id, match_date, status, competition, venue, home_team, away_team, home_score, away_score, cup_id "
                   "from silver.ts_matches where my_team_id is not null and match_date > now() - interval '40 days'"),
    "adversaires": _sql("select team_id, match_id, opponent, opponent_is_bot, opponent_rating, my_rating from gold.ts_upcoming"),
    "compos": _sql("select team_id, match_id, formation, play_style, player_positions, bench, tactical_orders, updated_at, day "
                   "from silver.ts_match_lineups"),
    "finances": _sql("select distinct on (team_id) team_id, day, balance, new_signings, stadium_maintenance, total_wages, captured_at "
                     "from silver.ts_finances order by team_id, day desc, captured_at desc"),
    "controle": _sql("select team_id, wage_bill, maintenance_gap, attendance_rate from gold.ts_finance_status"),
    "depenses": _sql("select team_id, decided_on, label, amount from silver.ts_depenses_decidees where not settled"),
    "hpc": _sql("select team_id, total_tsc, account_tsc, tsc_needed, as_of from gold.ts_hpc_status"),
    "hpc_paiements": _sql("select distinct (s.value->>'team_id')::int as team_id, (p.value->>'week')::int as semaine, "
                          "(p.value->>'amount')::int as tsc, p.value->>'skills' as competences from silver.ts_api a "
                          "cross join lateral jsonb_array_elements(a.body) p join silver.ts_api b on b.endpoint='high_performance_scouts' "
                          "cross join lateral jsonb_array_elements(b.body) s where a.endpoint='high_performance_payments' "
                          "and s.value->>'id' = substring(a.query from 'scout_id=eq[.]([0-9]+)')"),
    "stade": _sql("select team_id, seat_type, seats, room_left, price, home_matches_to_repay, rank() over (partition by team_id "
                  "order by home_matches_to_repay nulls last) as rank_payback from gold.ts_stadium_payback where room_left > 0"),
    "cibles": _sql("select team_id, zone, listing_id, name, age, key_skill, forme, weakest_starter, weakest_starter_key, gain_key, "
                   "asking_price, bids, deadline_paris, seen_at from gold.ts_marche_cibles"),
    "encheres": _sql("select b.team_id, b.listing_id, l.name, l.asking_price, l.deadline from silver.ts_my_bids b "
                     "join silver.ts_transfer_listings l on l.listing_id = b.listing_id where l.deadline > now()"),
    "academie": _sql("select team_id, youth_id, name, age, position, talent, revealed_count, key_col, key_skill, weakest_starter, "
                     "weakest_starter_key, squad_size, verdict, team_reveals_left_today from gold.ts_academie_verdict"),
    "gymnase": _sql("select player_id, training_type, intensity from silver.ts_training"),
    "entraineur": _sql("select distinct on (split_part(payload->>'text', E'\\n', 1)) split_part(payload->>'text', E'\\n', 1) as titre, "
                       "substring(payload->>'text' from 'Entraîneur: [^[]*[[]Niveau ([1-5])') as niveau from bronze.raw_pages "
                       "where game='teamsoccer' and page_type='dashboard_training' and source='dom' "
                       "and captured_at > now() - interval '45 days' order by 1, captured_at desc"),
    "consolations": _sql("select distinct (x.value->>'id')::int as cup_id from silver.ts_api a, "
                         "jsonb_array_elements(a.body) x where a.endpoint='cup_tournaments' and x.value->>'cup_type'='consolation'"),
    "marche": _sql("select distinct on (listing_id) listing_id, market, name, age, position, forme, asking_price, "
                   "deadline at time zone 'Europe/Paris' as fin, case position when 'GK' then goalkeeper when 'DEF' then defense "
                   "when 'MID' then dribbling else finishing end as cle from silver.ts_transfer_listings where deadline > now() "
                   "order by listing_id, seen_at desc"),
    "rapports": _sql("select match_id, my_team_id, result, my_shots, opp_shots, my_lost, my_attacks from gold.ts_match_report"),
    "detailles": _sql("select match_id, max(captured_at) as quand from silver.ts_match_events group by match_id"),
    "pages": _sql("select (substring(page_url from '/match-viewer/([0-9]+)'))::bigint as match_id, max(captured_at) as quand "
                  "from bronze.raw_pages where game = 'teamsoccer' and page_url ~ '/match-viewer/[0-9]' group by 1, captured_at::date"),
}


def lire(executer):
    donnees, erreurs = plan_commun.lire(executer, REQUETES, PARALLELE)
    lu = donnees["etude"] = {} if erreurs else etude.lire(executer)  # à part : son échec ne touche ni erreurs ni le plan
    vus = {x["match_id"] for x in donnees["detailles"] or []}  # l'étude lit des déroulés que la vue perd (test_teamsoccer_sql)
    donnees["detailles"] = (donnees["detailles"] or []) + [x for x in lu.get("actions") or [] if x["match_id"] not in vus]
    return donnees, erreurs


# ---------------------------------------------------------------------------
# Registre « fait » : ne jamais redemander (R-7)
# ---------------------------------------------------------------------------
def fait_pour(fait: str, team_id: int, mots: tuple, verbes: tuple = ()) -> bool:
    """Une ligne du registre du jour dit la chose faite pour ce club (ligne sans club nommé = les deux)."""
    return plan_commun.fait_pour(fait, mots, verbes, NOMS_CLUB, team_id)


# ---------------------------------------------------------------------------
# Exports
# ---------------------------------------------------------------------------
def releve_finances(d, team_id):
    """Date du dernier relevé de finances en base (l'export Finances), pas du dernier appel à team_finances."""
    f = next((x for x in d["finances"] or [] if x["team_id"] == team_id), None)
    dates = [x for x in (capture(d, "team_finances", team_id), instant(f["captured_at"]) if f and f.get("captured_at") else None) if x]
    return min(dates) if dates else None


def capture(d, endpoint, team_id=None, marche=None):
    """Dernière capture d'une page (None = jamais)."""
    vus = [instant(c["quand"]) for c in d["captures"] or []
           if c["endpoint"] == endpoint and (team_id is None or c["q_team_id"] == team_id) and (marche is None or c["marche"] == marche)]
    return max(vus, default=None)


def joue(m) -> bool:
    return m["status"] in ("finished", "played") and m["home_score"] is not None


def fini(m, maintenant) -> bool:
    """Match joué, même si la page Matchs en base date d'avant (30/12, utilisateur : « un match a été joué, tu devrais savoir lequel ») :
    l'heure suffit. Au-delà de 7 jours sans score, le match n'a pas eu lieu ou n'est plus lisible."""
    return joue(m) or m["status"] not in ("cancelled", "postponed", "forfeit") and 2 <= age_h(m["match_date"], maintenant) <= 24 * 7


def effectif_perime(d, team_id, maintenant) -> str | None:
    """Raison d'un nouvel export de l'effectif, ou None : seulement si quelque chose a pu changer depuis (R : jamais sans besoin)."""
    vu = capture(d, "players", team_id)
    if vu is None:
        return "jamais reçu"
    joues = [m for m in d["matchs"] or [] if m["my_team_id"] == team_id and instant(m["match_date"]) + dt.timedelta(hours=2) <= instant(maintenant)]
    dernier_joue = max(joues, key=lambda m: instant(m["match_date"]), default=None)
    if dernier_joue and vu < instant(dernier_joue["match_date"]) + dt.timedelta(hours=2):
        return f"{adversaire_de(dernier_joue)} joué le {local(dernier_joue['match_date']):%d/%m} : blessés et forme"
    if vu < dernier(maintenant, 4, 3):  # entraînement du vendredi (≈ 00:00-01:00 UTC) : Forme et compétences changent
        return "l'entraînement du vendredi est passé depuis"
    if age_h(vu, maintenant) > 24 * EFFECTIF_MAX_J:
        return f"plus de {EFFECTIF_MAX_J} jours"
    return None


def score(m) -> tuple:
    """(pour, contre) de mon côté."""
    return (m["home_score"], m["away_score"]) if m["venue"] == "domicile" else (m["away_score"], m["home_score"])


def sans_deroule(d, m) -> bool:
    """Page exportée deux jours différents après le match sans que le déroulé arrive : un troisième export ne le donnera pas."""
    fin = instant(m["match_date"]) + dt.timedelta(hours=2)
    return sum(x["match_id"] == m["match_id"] and instant(x["quand"]) > fin for x in d.get("pages") or []) >= 2


def matchs_sans_page(d, team_id, maintenant) -> list:
    """Matchs joués sans déroulé en base, du plus récent au plus ancien, sauf ceux dont la page n'existe pas ou ne donne rien."""
    vus = {x["match_id"] for x in d["detailles"] or []}
    return sorted((m for m in d["matchs"] or [] if m["my_team_id"] == team_id and fini(m, maintenant) and m["match_id"] not in vus
                   and not introuvable(m) and not sans_deroule(d, m)), key=lambda m: instant(m["match_date"]), reverse=True)


def introuvable(m) -> bool:
    perdues = INTROUVABLES.read_text(encoding="utf-8") if INTROUVABLES.exists() else ""
    return f"{local(m['match_date']):%d/%m} {adversaire_de(m)}" in perdues


def pages_du_jour(d, maintenant) -> list:
    """[(club, [matchs à demander aujourd'hui], nombre qui reste ensuite)] : PAGES_MATCH_PAR_JOUR en tout, moins celles reçues
    aujourd'hui ; un match de moins de 2 jours passe toujours (il s'analyse tout de suite)."""
    recues = sum(1 for x in d["detailles"] or [] if x.get("quand") and local(x["quand"]).date() == local(maintenant).date())
    par_club = {t: matchs_sans_page(d, t, maintenant) for t, *_ in CLUBS}
    tous = sorted((m for v in par_club.values() for m in v), key=lambda m: instant(m["match_date"]), reverse=True)
    frais = sum(age_h(m["match_date"], maintenant) <= 48 for m in tous)
    choisis = {m["match_id"] for m in tous[:max(frais, PAGES_MATCH_PAR_JOUR - recues)]}
    return [(t, [m for m in v if m["match_id"] in choisis], sum(m["match_id"] not in choisis for m in v)) for t, v in par_club.items()]


def compte_pages(d, maintenant) -> dict:
    """Pourquoi des matchs n'ont pas de déroulé, pour le rapport de l'étude (matchs lus : les 40 derniers jours)."""
    joues = [m for m in d["matchs"] or [] if joue(m) and m["my_team_id"] in NOMS_CLUB]
    detailles = {x["match_id"] for x in d["detailles"] or []}
    return {"joues": len(joues), "sans_page": sum(len(matchs_sans_page(d, t, maintenant)) for t in NOMS_CLUB),
            "illisibles": sum(m["match_id"] not in detailles and sans_deroule(d, m) for m in joues),
            "introuvables": sum(introuvable(m) for m in joues)}


def adversaire_de(m) -> str:
    return (m["away_team"] if m["venue"] == "domicile" else m["home_team"]) or "adversaire inconnu"


def exports(d, maintenant, fait=""):
    """[(priorité, club ou None, page du menu, pourquoi, bloquant)] : chaque ligne a un usage dans le plan du jour."""
    res = []
    lundi = dernier(maintenant, 0, 1, 5)  # clôture financière : lundi 00:05 heure du site
    vendredi = dernier(maintenant, 4, 3)

    def ajoute(prio, team_id, page, pourquoi, bloquant=False):
        nom = next((c for t, c, _, _ in CLUBS if t == team_id), None)
        mots = (page.lower().split(" (")[0],)
        if fait_pour(fait, team_id if team_id else CLUBS[0][0], mots, ("export",)) and (
                team_id or fait_pour(fait, CLUBS[1][0], mots, ("export",))):
            return
        res.append((prio, nom, page, pourquoi, bloquant))

    if age_h(capture(d, "matches"), maintenant) > MATCHS_MAX_H:
        ajoute(URGENT, None, "Matchs", "dates, adversaires, résultats", True)
    pages = {t: (matchs, reste) for t, matchs, reste in pages_du_jour(d, maintenant)}
    for team_id, _, _, marche in CLUBS:
        raison = effectif_perime(d, team_id, maintenant)
        if raison:
            ajoute(URGENT, team_id, "Effectif", raison, True)
        a_lire, reste = pages[team_id]
        if a_lire:
            liste = ", ".join(f"{adversaire_de(m)} ({local(m['match_date']):%d/%m})" for m in a_lire)
            ajoute(IMPORTANT, team_id, "Page du match" if len(a_lire) == 1 else "Pages de match",
                   liste + (f" ; encore {reste} les jours suivants" if reste else ""))
        if not any(c["team_id"] == team_id for c in d["compos"] or []):
            ajoute(IMPORTANT, team_id, "Composition", "pour ne te donner que les changements")
        finances = releve_finances(d, team_id)
        if finances is None or finances < lundi:
            ajoute(IMPORTANT, team_id, "Finances", "une fois par semaine, après lundi")
        if capture(d, "stadiums", team_id) is None:
            ajoute(IMPORTANT, team_id, "Stade", "jamais reçu : places et entretien")
        if age_h(capture(d, "youth_academies", team_id), maintenant) > ACADEMIE_MAX_H \
                and not fait_pour(fait, team_id, ("révél",)):
            ajoute(IMPORTANT, team_id, "Scout jeunes", "la révélation du jour")
        vu = capture(d, "transfer_listings", marche=marche)
        if vu is None or local(vu).date() < local(maintenant).date():
            ajoute(IMPORTANT, team_id, "Transferts", "le marché se regarde chaque jour")
    gym = capture(d, "player_training_assignments")
    jeudi = local(maintenant).weekday() == 3
    if gym is None or gym < vendredi or (jeudi and local(gym).date() < local(maintenant).date()):
        ajoute(IMPORTANT, None, "Gymnase (entraînement)",
               "dernier jour avant l'entraînement de vendredi" if jeudi else "réglages actuels, les deux clubs")
    classement = capture(d, "series")
    ligue = [instant(m["match_date"]) for m in d["matchs"] or [] if m["competition"] == "ligue" and joue(m)]
    if classement is None or (ligue and classement < max(ligue)):
        ajoute(SUIVI, None, "Ligue", "le classement")
    if age_h(capture(d, "forum_posts"), maintenant) > 24 * FORUM_MAX_J:
        ajoute(SUIVI, None, "Forum", "règles changées (une fois par semaine)")
    return res


# ---------------------------------------------------------------------------
# Composition
# ---------------------------------------------------------------------------
def cle(j, zone) -> float:
    return float(j.get(CLE_ZONE[zone]) or 0)


def au_match(j, zone) -> float:
    """Compétence au match = compétence × (0,70 + 0,30 × Forme / 100) [F:2026-06-27 Admin-Dev]."""
    forme = j.get("forme")
    return cle(j, zone) * (0.70 + 0.30 * (100 if forme is None else float(forme)) / 100)


def indisponible(j) -> str | None:
    if (j.get("injury_days") or 0) > 0:
        return f"blessé {j['injury_days']} j"
    if j.get("suspended"):
        return "suspendu"
    if j.get("on_sale"):
        return "en vente"
    return None


def lire_formation(f) -> list | None:
    """'1-4-4-2' -> [4, 4, 2] si c'est une formation du jeu."""
    return [int(x) for x in f.split("-")[1:]] if f in FORMATIONS else None


def positions_precedentes(compo) -> dict:
    """{player_id: (numéro d'emplacement, étiquette)} de la composition enregistrée."""
    if not compo or not compo.get("player_positions"):
        return {}
    brut = compo["player_positions"]
    paires = brut.items() if isinstance(brut, dict) else enumerate(brut)
    formation = lire_formation(compo.get("formation"))
    if not formation:
        return {}
    etiquettes = ["GB"] + DEFENSE[formation[0]] + MILIEU[formation[1]] + ATTAQUE[formation[2]]
    res = {}
    for i, v in paires:
        if isinstance(v, dict):
            v = v.get("playerId") or v.get("player_id")
        if v is not None and str(i).isdigit() and int(i) < len(etiquettes):
            res[int(v)] = (int(i), etiquettes[int(i)])
    return res


def placer(choisis, etiquettes, avant, premier=0):
    """Liste de joueurs dans l'ordre des emplacements : chacun garde sa case, sinon une case du même nom, puis les côtés
    au meilleur centreur. `premier` = numéro d'emplacement de la première case de la ligne."""
    places, restants = [None] * len(etiquettes), list(choisis)
    for meme_case in (True, False):
        for i, e in enumerate(etiquettes):
            if places[i] is not None:
                continue
            for j in restants:
                case, nom = avant.get(j["player_id"], (None, None))
                if nom == e and (case == premier + i or not meme_case):
                    places[i] = j
                    restants.remove(j)
                    break
    restants.sort(key=lambda j: (-float(j.get("crosses") or 0), j["name"]))
    libres = sorted((i for i, p in enumerate(places) if p is None), key=lambda i: (etiquettes[i] not in LARGES, i))
    for i, j in zip(libres, restants):
        places[i] = j
    return places


def onze(joueurs, formation: str, avant: dict, contre_bot: bool = False, titulaires=frozenset()):
    """([(emplacement, étiquette, joueur, hors_poste)], [(joueur, rôle couvert)], [indisponibles])."""
    besoins = dict(zip(("GB", "DEF", "MIL", "ATT"), [1] + lire_formation(formation)))
    libres = [j for j in joueurs if not indisponible(j)]
    absents = [(j, indisponible(j)) for j in joueurs if indisponible(j)]

    def rang(zone):
        # contre un bot on repose les joueurs à 2 jaunes ; un titulaire sous 60 de Forme passe après [fiche tactique]
        # amical (`titulaires` donné) : ceux qui ne sont pas titulaires d'abord, les plus jeunes en premier
        return lambda j: (j["player_id"] in titulaires, (j.get("age") or 99) if titulaires else 0,
                          contre_bot and (j.get("yellow_cards") or 0) >= 2, (j.get("forme") or 100) < 60,
                          -au_match(j, zone), -float(j.get("ball_control") or 0), j["name"])

    pris, choisis = set(), {}
    for zone, n in besoins.items():
        cand = sorted((j for j in libres if j["zone"] == zone), key=rang(zone))[:n]
        choisis[zone] = cand
        pris.update(j["player_id"] for j in cand)
    hors = set()
    for zone, n in besoins.items():  # un poste trop court : le meilleur restant sur la compétence du poste
        for j in sorted((j for j in libres if j["player_id"] not in pris), key=rang(zone))[:n - len(choisis[zone])]:
            choisis[zone].append(j)
            pris.add(j["player_id"])
            hors.add(j["player_id"])
    xi, i = [], 0
    etiquettes = {"GB": ["GB"], "DEF": DEFENSE[besoins["DEF"]], "MIL": MILIEU[besoins["MIL"]], "ATT": ATTAQUE[besoins["ATT"]]}
    for zone in ("GB", "DEF", "MIL", "ATT"):
        for e, j in zip(etiquettes[zone], placer(choisis[zone], etiquettes[zone], avant, i)):
            if j is not None:
                xi.append((i, e, j, j["player_id"] in hors))
            i += 1
    banc = []
    for zone, etiquette, n in (("GB", "GB", 1), ("DEF", "DC", 2), ("MIL", "MC", 2), ("ATT", "AC", 1)):
        for j in sorted((j for j in libres if j["player_id"] not in pris and j["zone"] == zone), key=rang(zone))[:n]:
            banc.append((j, etiquette))
            pris.add(j["player_id"])
    for j in sorted((j for j in libres if j["player_id"] not in pris and j["zone"] != "GB"),
                    key=lambda j: -au_match(j, j["zone"]))[:max(0, 6 - len(banc))]:
        banc.append((j, {"DEF": "DC", "MIL": "MC", "ATT": "AC"}[j["zone"]]))
    return xi, banc, absents


def consignes(etiquette: str, j, et=None) -> list:
    """[Ultra déf., Défensive, Médiane, Offensive, Finition] — format validé le 31/10 : toutes les cases remplies, GB dégager
    partout, Ultra déf. dégager, Défensive passer → milieux, Finition tirer ; Médiane et Offensive = la compétence la plus
    haute parmi celles qui servent l'action (égalité = passer). Chaque « Passer » porte sa cible (R-12).
    `et` = l'étude du jour : une consigne mesurée meilleure, et sûre, remplace la règle fixe."""
    if etiquette == "GB":
        return ["Dégager"] * 5
    passe, centre, conduite = (float(j.get(k) or 0) for k in ("passing", "crosses", "dribbling"))
    mediane = offensive = "Passer → milieux"
    if etiquette in ("DL", "DR"):
        offensive = "Centrer → attaquants" if centre > passe else "Passer → milieux"
    elif etiquette in ("ML", "MC", "MR"):
        mediane = "Dribbler" if conduite > passe else "Passer → milieux"
        offensive = "Centrer → attaquants" if etiquette != "MC" and centre > passe else "Passer → attaquants"
    elif etiquette in ("AL", "AC", "AR"):
        mediane = "Dribbler" if conduite > passe else "Passer → milieux"
        if etiquette != "AC" and centre > max(conduite, passe):
            offensive = "Centrer → attaquants"
        else:
            offensive = "Dribbler" if conduite >= passe else "Passer → attaquants"
    fixes = ["Dégager", "Passer → milieux", mediane, offensive, "Tirer"]
    return [etude.remplacer(et, etiquette, zone, c, j) for zone, c in enumerate(fixes)]


def series_de_defaites(d, team_id) -> int:
    joues = sorted((m for m in d["matchs"] or [] if m["my_team_id"] == team_id and joue(m) and m["competition"] != "amical"),
                   key=lambda m: instant(m["match_date"]), reverse=True)
    n = 0
    for m in joues:
        pour, contre = score(m)
        if pour >= contre:
            break
        n += 1
    return n


def formation_de_la_serie(d, team_id, compos) -> str | None:
    """La formation jouée à la première défaite de la série en cours : le renfort se compte à partir d'elle, pas de l'enregistrée."""
    n = series_de_defaites(d, team_id)
    joues = sorted((m for m in d["matchs"] or [] if m["my_team_id"] == team_id and joue(m) and m["competition"] != "amical"),
                   key=lambda m: instant(m["match_date"]), reverse=True)[:n]
    for m in reversed(joues):
        f = next((c.get("formation") for c in compos if c["match_id"] == m["match_id"] and c.get("formation") in FORMATIONS), None)
        if f:
            return f
    return None


def prochain_match(d, team_id, maintenant):
    """(prochain match encore modifiable, prochain match déjà verrouillé)."""
    futurs = sorted((m for m in d["matchs"] or [] if m["my_team_id"] == team_id and m["status"] == "scheduled"
                     and instant(m["match_date"]) > instant(maintenant)), key=lambda m: instant(m["match_date"]))
    ouvert = next((m for m in futurs if instant(m["match_date"]) - dt.timedelta(hours=VERROU_H) > instant(maintenant)), None)
    verrou = next((m for m in futurs if instant(m["match_date"]) - dt.timedelta(hours=VERROU_H) <= instant(maintenant)), None)
    return ouvert, verrou


def reference_de(compos, m, champ):
    """La composition enregistrée à laquelle comparer : celle du match, sinon la dernière qui porte ce champ."""
    du_match = next((c for c in compos if c["match_id"] == m.get("match_id") and c.get(champ)), None)
    return du_match or max((c for c in compos if c.get(champ)),
                           key=lambda c: (str(c.get("updated_at") or ""), str(c.get("day") or "")), default=None)


def consignes_enregistrees(compo) -> dict | None:
    """{player_id: [5 consignes en clair]} ; None sans consigne exportée (alors rien n'est marqué)."""
    if not compo:
        return None
    res = {}
    for e in compo.get("tactical_orders") or []:
        if not isinstance(e, dict) or e.get("playerId") is None:
            continue
        cibles = e.get("targets") or {}
        cases = []
        for z in ZONES_JEU:
            mots = []
            for a in (e.get("zones") or {}).get(z) or []:
                cible = cibles.get(f"{z}_{a}") if a in ("pasar", "centrar") else None
                mots.append(ACTIONS_JEU.get(a, a) + (f" → {CIBLES_JEU.get(cible, cible)}" if cible else ""))
            cases.append(", ".join(mots))
        res[int(e["playerId"])] = cases
    return res or None


def marque_si(valeur, change: bool) -> str:
    """🔁 = case à changer (en rouge sur la page publiée)."""
    return f"{valeur} 🔁" if change else str(valeur)


def feuille(compos, joueurs, m, formation, bot, titulaires=frozenset(), et=None, style_essai=None):
    """Les tableaux d'un match et ce qui diffère de l'enregistré ; None s'il n'y a pas onze joueurs.

    `et` = l'étude du jour ; `style_essai` (amical contre un BOT) = le style joué : une seule consigne y est changée pour le test."""
    saisie = next((c for c in compos if c["match_id"] == m.get("match_id")), None)
    avant = positions_precedentes(saisie or reference_de(compos, m, "player_positions"))
    xi, banc, absents = onze(joueurs, formation, avant, bot, titulaires)
    if len(xi) < 11:
        return {"manque": len(xi)}
    anciennes = consignes_enregistrees(reference_de(compos, m, "tactical_orders"))
    ancien_banc = reference_de(compos, m, "bench")
    ancien_banc = (ancien_banc["bench"] or {}).get("subs") if ancien_banc and isinstance(ancien_banc["bench"], dict) else None

    lignes = ["| Empl. | Poste | Joueur | Compétence clé | Forme | Ultra déf. | Défensive | Médiane | Offensive | Finition |",
              "|---|---|---|---|---|---|---|---|---|---|"]
    n_consignes = n_banc = 0
    a_mettre = {j["player_id"]: consignes(e, j, et) for _, e, j, _ in xi}
    essai = etude.prochain_test(et, [(e, j, tuple(a_mettre[j["player_id"]])) for _, e, j, _ in xi], formation, style_essai) \
        if style_essai else None
    if essai:
        a_mettre[essai["player_id"]][essai["zone"]] = essai["valeur"]
    for i, e, j, hors in xi:
        zone = "GB" if e == "GB" else "DEF" if e.startswith("D") else "MIL" if e.startswith("M") else "ATT"
        marque = (" (hors poste)" if hors else "") + (" (2 jaunes)" if (j.get("yellow_cards") or 0) >= 2 else "")
        forme = "?" if j.get("forme") is None else int(j["forme"])
        nom = marque_si(j["name"] + marque, bool(avant) and avant.get(j["player_id"], (None, None))[1] != e)
        vieilles = None if anciennes is None else anciennes.get(j["player_id"], [""] * 5)
        cases = []
        for k, c in enumerate(a_mettre[j["player_id"]]):
            change = vieilles is not None and vieilles[k] != c
            n_consignes += change
            cases.append(marque_si(c, change))
        lignes.append(f"| {i} | {e} | {nom} | {COMPETENCES[CLE_ZONE[zone]]} {int(cle(j, zone))} | {forme} | " + " | ".join(cases) + " |")
    lignes += ["", "| Banc | Joueur | Rôle couvert |", "|---|---|---|"]
    for n, (j, role) in enumerate(banc, 1):
        change = ancien_banc is not None and (n > len(ancien_banc) or ancien_banc[n - 1] != j["player_id"])
        n_banc += change
        lignes.append(f"| {n} | {marque_si(j['name'], change)} | {role} |")
    lignes += ["", "**Remplacements programmés** : aucun (les titulaires sont choisis en forme ; un entrant couvre une blessure depuis le banc)."]
    if absents:
        lignes.append("Absents : " + " ; ".join(f"{j['name']} ({r})" for j, r in absents) + ".")
    return {"xi": xi, "avant": avant, "saisie": saisie, "tableaux": lignes, "n_consignes": n_consignes, "n_banc": n_banc, "essai": essai}


def est_bot(d, team_id, m) -> tuple:
    adv = next((a for a in d["adversaires"] or [] if a["team_id"] == team_id and a["match_id"] == m["match_id"]), {})
    return bool(adv.get("opponent_is_bot")) or adversaire_de(m) == "BOT"


def saisie_declaree(d, team_id, maintenant, fait):
    """Instant (au plus tôt) de la dernière déclaration « composition saisie » qui vaut pour le prochain match : aujourd'hui, sinon la
    veille ; un match du club joué depuis l'efface. L'heure est la dernière écrite dans le registre jusqu'à cette ligne, sinon minuit."""
    jour, fuseau = local(maintenant).date(), local(maintenant).tzinfo
    veille = jour - dt.timedelta(days=1)
    for date, texte in ((jour, fait), (veille, plan_commun.auj.lire_fait(veille, REGISTRES))):
        minuit = dt.datetime.combine(date, dt.time(), fuseau)
        heure, trouvee = minuit, None
        for ligne in texte.lower().splitlines():
            for h, mn, utc in HEURE_DU_REGISTRE.findall(ligne):
                quand = dt.datetime.combine(date, dt.time(int(h), int(mn)), dt.timezone.utc if utc else fuseau)
                heure = max(heure, quand) if quand <= instant(maintenant) else heure
            if fait_pour(ligne, team_id, ("compo",), ("enregistr", "saisi", "fait")):
                trouvee = heure
        if trouvee and (trouvee == minuit and date == jour or not any(
                m["my_team_id"] == team_id and trouvee < instant(m["match_date"]) <= instant(maintenant) for m in d["matchs"] or [])):
            return local(trouvee)
    return None


# « [28/12 14:49] », « [21:24 utc] » ou « (11:55) » : l'heure où la ligne a été écrite, jamais une heure limite citée dans le texte
HEURE_DU_REGISTRE = re.compile(r"(?:^\s*-\s*\[[^\]]*?|\()\b([01]?\d|2[0-3]):([0-5]\d)(?:\s*(utc))?[\])]")


def releve_compo(d, team_id, saisie):
    """Quand cette composition a été lue dans le jeu : la base n'en garde que le jour, l'heure est celle du dernier export."""
    vu = capture(d, "match_lineups", team_id)
    if vu is None or not saisie.get("day"):
        return None
    return min(local(vu), dt.datetime.combine(dt.date.fromisoformat(str(saisie["day"])[:10]), dt.time(23, 59), local(vu).tzinfo))


def composition(d, team_id, court, maintenant, fait, joueurs, et=None):
    """(lignes de plan, sections de fiche ou None, tests du moteur [{quand, test, fiche}]) : une section par composition différente,
    plus l'amical de la semaine."""
    lignes, essais = [], []
    m, verrou = prochain_match(d, team_id, maintenant)
    if verrou:
        lignes.append((SUIVI, "Composition", f"{court} : {adversaire_de(verrou)} à {jour_heure(verrou['match_date'], maintenant)} "
                                             "est verrouillé, plus rien à saisir pour ce match"))
    if not m:
        if not verrou:
            lignes.append((SUIVI, "Composition", f"{court} : rien — aucun match à venir dans l'export Matchs"))
        return lignes, None, essais
    compos = [c for c in d["compos"] or [] if c["team_id"] == team_id]
    saisie = next((c for c in compos if c["match_id"] == m["match_id"]), None)
    reference = saisie or reference_de(compos, m, "formation")
    formation = reference["formation"] if reference and reference.get("formation") in FORMATIONS else "1-4-4-2"
    style_brut = str((reference or {}).get("play_style") or "neutral")
    style = STYLES.get(style_brut.lower(), style_brut)
    motifs = []
    defaites = series_de_defaites(d, team_id)
    if defaites >= 2:  # A-1 : série de défaites = changement fort, jamais « ne rien changer »
        formation = UN_MILIEU_DE_PLUS[formation_de_la_serie(d, team_id, compos) or formation]
        motifs.append(f"{defaites} défaites de suite : un milieu de plus pour le ballon")
    formation, mesure = etude.formation_mesuree(et, formation)
    motifs = [f"mesuré : {mesure}"] if mesure else motifs
    bot = est_bot(d, team_id, m)
    f = feuille(compos, joueurs, m, formation, bot, et=et)
    if "manque" in f:
        lignes.append((URGENT, "Export", f"Exporte Effectif — {court} : {f['manque']} joueurs disponibles lus, il en faut 11"))
        return lignes, None, essais

    titulaires = frozenset(j["player_id"] for _, _, j, _ in f["xi"])
    if m["competition"] == "amical":
        fa = feuille(compos, joueurs, m, formation, False, titulaires, et, style_brut if bot else None)
        f = f if "manque" in fa else fa
    xi, avant = f["xi"], f["avant"]
    noms = {j["player_id"]: j["name"] for j in joueurs}
    ids = [j["player_id"] for _, _, j, _ in xi]
    entrent = [noms[i] for i in ids if avant and i not in avant]
    sortent = [noms.get(i, f"joueur parti ({e})") for i, (_, e) in avant.items() if i not in ids]
    deplaces = [f"{j['name']} en {e}" for _, e, j, _ in xi if j["player_id"] in avant and avant[j["player_id"]][1] != e]
    changes = (saisie or {}).get("bench") or {}
    remplacements = bool(changes.get("changes")) if isinstance(changes, dict) else False
    conforme = (bool(saisie) and bool(avant) and not entrent and not sortent and not deplaces
                and saisie.get("formation") == formation and not remplacements and not f["n_consignes"] and not f["n_banc"])

    coup = local(m["match_date"])
    limite = coup - dt.timedelta(hours=VERROU_H)
    aujourdhui = local(maintenant).date()
    quand = "aujourd'hui" if limite.date() == aujourdhui else f"le {limite:%d/%m}"
    declare = saisie_declaree(d, team_id, maintenant, fait)
    detail = []
    if entrent or sortent:
        detail.append(f"entrent : {', '.join(entrent) or 'personne'} ; sortent : {', '.join(sortent) or 'personne'}")
    if deplaces:
        detail.append(f"changent de place : {', '.join(deplaces)}")
    if reference and reference.get("formation") != formation:
        detail.append(f"formation {reference.get('formation')} → {formation}")
    detail += motifs
    if avant and not saisie and not detail:
        detail.append("même onze et mêmes places que la dernière fois")
    if f["n_consignes"]:
        detail.append(f"{f['n_consignes']} consignes à changer (en rouge dans la fiche)")
    if f["n_banc"]:
        detail.append(f"{f['n_banc']} places du banc à changer")
    ecarts = bool(entrent or sortent or deplaces or f["n_consignes"] or f["n_banc"] or remplacements
                  or reference and reference.get("formation") != formation)
    vider = ["vide l'onglet Remplacements (aucun changement programmé)"] if remplacements else []
    prio = URGENT if limite.date() <= aujourdhui else IMPORTANT
    genre = " (amical)" if m["competition"] == "amical" else ""
    if limite.date() > aujourdhui + dt.timedelta(days=1):
        lignes.append((SUIVI, "Composition", f"{court} : rien — prochain match le {coup:%d/%m} ({adversaire_de(m)}) ; "
                                             "composition prête dans la fiche"))
    elif conforme or declare and not ecarts:
        preuve = ("identique à la mienne" if conforme else "registre du jour" if declare.date() == aujourdhui else f"registre du {declare:%d/%m}")
        lignes.append((SUIVI, "Composition", f"{court} : rien — composition contre {adversaire_de(m)} déjà saisie ({preuve})"))
    elif declare:  # 29/12 : « rien » alors que la fiche demandait deux entrées et dix consignes
        releve = releve_compo(d, team_id, saisie) if saisie else None
        demande = " ; ".join(detail + vider)
        if releve is None or releve < declare:
            raison = f"relevé du {releve:%d/%m %H:%M}, d'avant ta saisie" if releve else "pas encore en base"
            nom = next(n for t, n, _, _ in CLUBS if t == team_id)
            lignes.append((prio, "Export", f"Exporte Composition — {nom} : déclarée saisie, {raison}"))
            lignes.append((prio, "Composition", f"{court} : composition contre {adversaire_de(m)}{genre} déclarée saisie, à vérifier par l'export "
                                                f"({raison}) avant {limite:%H:%M} {quand} ; la fiche demande : {demande}"))
        else:
            lignes.append((prio, "Composition", f"{court} : composition contre {adversaire_de(m)}{genre} déclarée saisie, mais le relevé du "
                                                f"{releve:%d/%m %H:%M} montre encore à changer avant {limite:%H:%M} {quand} "
                                                f"({formation}, {style}) : {demande}"))
    else:
        quoi = "saisis les changements" if saisie else "saisis la composition"
        detail += vider
        lignes.append((prio, "Composition", f"{court} : {quoi} contre {adversaire_de(m)}{genre} avant {limite:%H:%M} {quand} "
                                            f"({formation}, {style}){' — ' + ' ; '.join(detail) if detail else ''}"))

    # toutes les compos (u 28/12) : chaque match des prochains jours ; les mêmes cases ne sont écrites qu'une fois
    dernier_jour = local(maintenant).date() + dt.timedelta(days=FENETRE_COMPOS_J)  # u 29/12 : « 1 ou 2 jours maximum »
    suivants = sorted((x for x in d["matchs"] or [] if x["my_team_id"] == team_id and x["status"] == "scheduled"
                       and x["match_id"] != m["match_id"] and local(x["match_date"]).date() <= dernier_jour
                       and instant(x["match_date"]) - dt.timedelta(hours=VERROU_H) > instant(maintenant)),
                      key=lambda x: instant(x["match_date"]))
    groupes = []
    for x in [*([m] if local(m["match_date"]).date() <= dernier_jour else []), *suivants]:
        amical_ = x["competition"] == "amical"
        bot_x = est_bot(d, team_id, x)
        fx = f if x is m else feuille(compos, joueurs, x, formation, bot_x, titulaires if amical_ else frozenset(), et,
                                      style_brut if amical_ and bot_x else None)
        if "manque" in fx:
            continue
        g = next((g for g in groupes if g["tableaux"] == fx["tableaux"] and g["match"]["competition"] == x["competition"]), None)
        if g:
            g["autres"].append(x)
        else:
            groupes.append({"match": x, "tableaux": fx["tableaux"], "autres": [], "essai": fx["essai"]})
    couleurs = {"ligue": "vert", "coupe": "bleu", "consolation": "violet", "amical": "jaune"}
    for x in suivants:  # les matchs d'après, pas encore saisis dans le jeu : une ligne chacun
        if not any(c["match_id"] == x["match_id"] for c in compos):
            couleur = couleurs.get(x["competition"])
            lignes.append((IMPORTANT, "Composition",
                           f"{court} : remplis aussi {adversaire_de(x)} ({x['competition']}) avant le "
                           f"{local(x['match_date']) - dt.timedelta(hours=VERROU_H):%d/%m %H:%M}"
                           + (f" (en {couleur} dans la fiche)" if couleur else "")))
    sections = []
    for g in groupes:
        x = g["match"]
        c = local(x["match_date"]) - dt.timedelta(hours=VERROU_H)
        s = [f"## {court} – {adversaire_de(x)} ({x['competition']}, {x['venue']}, {'bot' if est_bot(d, team_id, x) else 'humain ou inconnu'})",
             "", f"Coup d'envoi {jour_heure(x['match_date'], maintenant)}, limite le {c:%d/%m %H:%M}. "
                 f"**{formation}, style {style}, mode Avancé.**"]
        if x is m and detail:
            s.append("Par rapport à la composition enregistrée : " + " ; ".join(detail) + ".")
        if g["autres"]:
            s.append("Mêmes cases pour : " + " ; ".join(
                f"{adversaire_de(y)} le {local(y['match_date']):%d/%m %H:%M} ({y['competition']})" for y in g["autres"]) + ".")
        if g["essai"]:
            s.append(f"**Test du moteur** : {g['essai']['texte']}.")
            essais.append({"quand": f"{court}, amical contre {adversaire_de(x)} du {local(x['match_date']):%d/%m %H:%M}",
                           "test": g["essai"], "fiche": True})
        sections.append("\n".join(s + [""] + g["tableaux"]))
    if amical(d, team_id, court, maintenant):
        fa = feuille(compos, joueurs, {"match_id": None}, formation, False, titulaires, et, style_brut)
        if "manque" not in fa:
            if fa["essai"]:
                essais.append({"quand": f"{court}, amical de la semaine à lancer contre un BOT", "test": fa["essai"], "fiche": True})
            sections.append("\n".join([f"## {court} – Amical de la semaine (à lancer depuis la page d'un club)", "",
                                       f"Les non-titulaires d'abord, les plus jeunes en premier. **{formation}, style {style}, mode Avancé.**",
                                       *([f"**Test du moteur** (contre un BOT) : {fa['essai']['texte']}."] if fa["essai"] else []),
                                       ""] + fa["tableaux"]))
    if not essais:
        t = etude.prochain_test(et, [(e, j, tuple(consignes(e, j, et))) for _, e, j, _ in xi], formation, style_brut)
        essais += [{"quand": f"{court}, au prochain amical contre un BOT", "test": t, "fiche": False}] if t else []
    return lignes, "\n\n".join(sections) or None, essais


# ---------------------------------------------------------------------------
# Gymnase
# ---------------------------------------------------------------------------
def reglage(j) -> tuple:
    """(compétence, intensité) à mettre.

    Forme au vendredi selon l'intensité : 100 % −10, 90 % −6, 80 % −4, 70 % −2, 60 % 0, ≤ 40 % +10 [F:2026-06-27 Admin-Dev].
    Endurance ≤ 30 : seule l'Endurance s'entraîne [P:Entraînement]. 28 ans et plus : plus de gain technique.
    Seuils de Forme 65 et 78 : conseil C-019 (60 % sous 78), le reste choisi."""
    forme = 100 if j.get("forme") is None else float(j["forme"])
    intensite = 40 if forme <= 65 else 60 if forme <= 78 else 70
    zone = j["zone"]
    cible = CLE_ZONE[zone]
    if float(j.get(cible) or 0) >= 100:
        cible = "ball_control" if float(j.get("ball_control") or 0) < 100 else "stamina"
    if float(j.get("stamina") or 100) <= 30:
        cible = "stamina"
    if (j.get("age") or 0) >= 28:
        intensite = 40
    return cible, intensite


def ordre_ecran(j) -> tuple:
    """Ordre de l'écran Entraînement du jeu : poste (DEF, FWD, GK, MID), puis nom de famille."""
    nom = unicodedata.normalize("NFKD", str(j.get("last_name") or j.get("name") or ""))
    return str(j.get("position") or ""), "".join(c for c in nom if not unicodedata.combining(c)).casefold()


def gymnase(d, team_id, court, joueurs, maintenant, fait):
    actuels = {g["player_id"]: g for g in d["gymnase"] or []}
    vu = capture(d, "player_training_assignments")
    if vu is None or vu < dernier(maintenant, 4, 3):
        return [(SUIVI, "Entraînement", f"{court} : en attente de l'export Gymnase")], None
    changements = []
    for j in sorted((j for j in joueurs if indisponible(j) != "en vente"), key=ordre_ecran):
        cible, intensite = reglage(j)
        a = actuels.get(j["player_id"])
        if not a or a.get("training_type") != cible or a.get("intensity") != intensite:
            avant = f"{COMPETENCES.get(a['training_type'], a['training_type'])} {a['intensity']} %" if a else "aucun"
            changements.append((j["name"], avant, f"{COMPETENCES[cible]} {intensite} %"))
    if not changements:
        return [(SUIVI, "Entraînement", f"{court} : rien — {len(joueurs)} réglages vérifiés, tous bons")], None
    if fait_pour(fait, team_id, ("gymnase", "entraînement"), ("saisi", "réglé", "fait", "changé")):
        return [(SUIVI, "Entraînement", f"{court} : rien — réglages saisis aujourd'hui (registre)")], None
    prio = URGENT if local(maintenant).weekday() == 3 else IMPORTANT
    ligne = (prio, "Entraînement", f"{court} : change {len(changements)} réglages au Gymnase (tableau dans la fiche), "
                                   "avant la mise à jour du vendredi")
    fiche = [f"## Gymnase {court}", "", "Même ordre que l'écran Entraînement du jeu.", "",
             "| Joueur | Actuel | À mettre |", "|---|---|---|"]
    fiche += [f"| {n} | {a} | {b} 🔁 |" for n, a, b in changements]
    return [ligne], "\n".join(fiche)


# ---------------------------------------------------------------------------
# Finances, transferts, académie, analyse
# ---------------------------------------------------------------------------
def argent(v) -> str:
    return f"{int(round(v)):,}".replace(",", " ") + " $"


def capacite(d, team_id):
    """(solde, capacité d'investissement, salaires + entretien, date du relevé) ou None sans relevé.

    Capacité = solde − 1 semaine de charges − dépenses décidées pas encore visibles. Une dépense décidée au moins 7 jours avant
    le relevé y est déjà (la semaine financière est passée) : elle n'est plus retirée."""
    f = next((x for x in d["finances"] or [] if x["team_id"] == team_id), None)
    if f is None or f.get("balance") is None:
        return None
    c = next((x for x in d["controle"] or [] if x["team_id"] == team_id), {})
    charges = float(c.get("wage_bill") or f.get("total_wages") or 0) + float(f.get("stadium_maintenance") or 0)
    releve = dt.date.fromisoformat(str(f["day"])[:10])
    attente = sum(float(x["amount"]) for x in d["depenses"] or []
                  if x["team_id"] == team_id and (releve - dt.date.fromisoformat(str(x["decided_on"])[:10])).days < 7)
    return float(f["balance"]), float(f["balance"]) - RESERVE_SEMAINES * charges - attente, charges, releve


def transferts(d, team_id, court, marche, maintenant, fait, joueurs):
    """(lignes, capacité encore libre après la cible proposée)."""
    lignes = []
    cap = capacite(d, team_id)
    libre = cap[1] if cap else None
    for e in (x for x in d["encheres"] or [] if x["team_id"] == team_id):
        fin = instant(e["deadline"])
        proche = fin - instant(maintenant) <= dt.timedelta(hours=2)
        lignes.append((URGENT if proche else IMPORTANT, "Transferts",
                       f"{court} : ton enchère sur {e['name']} finit à {jour_heure(fin, maintenant)}, vérifie-la"))
    if lignes:
        return lignes, libre
    vu = capture(d, "transfer_listings", marche=marche)
    if age_h(vu, maintenant) > MARCHE_MAX_H:
        return [(SUIVI, "Transferts", f"{court} : en attente de l'export Transferts (marché de moins de 24 h)")], libre
    if cap is None:
        return [(SUIVI, "Transferts", f"{court} : en attente de l'export Finances (aucun solde lu)")], libre
    solde, libre, _, _ = cap
    if solde < 0 or libre <= 0:
        return [(SUIVI, "Transferts", f"{court} : rien — aucun achat possible (solde {argent(solde)}, disponible {argent(libre)})")], libre
    f = next(x for x in d["finances"] if x["team_id"] == team_id)
    if (f.get("new_signings") or 0) > 0 and local(f.get("captured_at") or maintenant) >= dernier(maintenant, 0, 1, 5) \
            or fait_pour("\n".join(l for l in fait.splitlines() if "place" not in l), team_id, ("acheté", "enchéri")):
        return [(SUIVI, "Transferts", f"{court} : rien — l'achat de la semaine est fait (1 par semaine)")], libre
    if len(joueurs) >= EFFECTIF_PLEIN:
        return [(SUIVI, "Transferts", f"{court} : rien — effectif plein ({len(joueurs)}), vendre avant d'acheter")], libre
    cibles = [c for c in d["cibles"] or [] if c["team_id"] == team_id and c["asking_price"] is not None
              and float(c["gain_key"]) > 0 and float(c["asking_price"]) <= libre]
    cibles.sort(key=lambda c: (-float(c["gain_key"]), c["age"] or 99, c["asking_price"]))
    if not cibles:
        trop_cheres = sum(1 for c in d["cibles"] or [] if c["team_id"] == team_id)
        raison = {0: "personne de meilleur que nos titulaires", 1: "un seul joueur meilleur que nos titulaires, trop cher"}.get(
            trop_cheres, f"{trop_cheres} joueurs meilleurs que nos titulaires, tous trop chers")
        return [(SUIVI, "Transferts", f"{court} : rien — marché du {local(vu):%d/%m %H:%M} regardé, {raison} "
                                      f"(disponible {argent(libre)})")], libre
    c = cibles[0]
    plafond = math.floor(min(float(c["asking_price"]) * MARGE_ENCHERE, libre) / 1000) * 1000
    plafond = max(plafond, float(c["asking_price"]))
    # deadline_paris est une heure locale sans fuseau (vue gold.ts_marche_cibles)
    fin = dt.datetime.fromisoformat(str(c["deadline_paris"]))
    poste = {"GB": "gardien", "DEF": "défense", "MIL": "milieu", "ATT": "attaque"}[c["zone"]]
    lignes.append((IMPORTANT, "Transferts",
                   f"{court} : enchéris sur {c['name']} ({poste}, {c['age']} ans, {int(c['key_skill'])} contre "
                   f"{int(c['weakest_starter_key'])} pour {c['weakest_starter']}), prix {argent(c['asking_price'])}, "
                   f"maximum {argent(plafond)}, fin {fin:%d/%m %H:%M} — c'est toi qui mises ; revente bloquée 7 semaines"))
    return lignes, libre - plafond


def vente(d, team_id, court, joueurs):
    statuts = {b["player_id"]: b["statut"] for b in d["bilan"] or [] if b["team_id"] == team_id}
    if len(joueurs) < VENTE_A_PARTIR_DE:
        return []
    posees = " ".join(t for _, mots, t in agenda() if mots).lower()  # une question posée sur un joueur remplace cette ligne
    surplus = [j for j in joueurs if statuts.get(j["player_id"]) == "surplus" and (j.get("age") or 0) >= AGE_VENTE
               and j["name"].lower() not in posees]
    if not surplus:
        return []
    j = min(surplus, key=lambda x: (au_match(x, x["zone"]), -(x.get("age") or 0)))
    return [(SUIVI, "Transferts", f"{court} : vente possible de {j['name']} à la banque ({j['age']} ans, en surnombre), valeur "
                                  f"{argent(j.get('value') or 0)} — seulement avec ton accord")]


def finances(d, team_id, court, maintenant, libre, fait=""):
    cap = capacite(d, team_id)
    vu = releve_finances(d, team_id)
    if cap is None or vu is None or vu < dernier(maintenant, 0, 1, 5):
        return [(SUIVI, "Finances", f"{court} : en attente de l'export Finances")], 0
    if fait_pour(fait, team_id, ("place", "entraîneur"), ("achet", "mont")) and local(vu).date() < local(maintenant).date():
        return [(IMPORTANT, "Export", f"Exporte Finances — {court} : achat déclaré, le solde en base est d'avant")], 0
    solde, disponible, charges, releve = cap
    etat = f"solde {argent(solde)}, disponible {argent(disponible)} après une semaine de charges, relevé du {releve:%d/%m}"
    lignes = []
    c = next((x for x in d["controle"] or [] if x["team_id"] == team_id), {})
    if (c.get("maintenance_gap") or 0) > 0:
        lignes.append((URGENT, "Finances", f"{court} : entretien du stade facturé {argent(c['maintenance_gap'])} de trop, "
                                           "écris au forum pour le remboursement"))
    if solde < 0:
        return lignes + [(URGENT, "Finances", f"{court} : aucun achat tant que le solde est négatif ({etat})")], 0
    place = sorted((s for s in d["stade"] or [] if s["team_id"] == team_id and s.get("home_matches_to_repay") is not None),
                   key=lambda s: s["rank_payback"])
    place = place[0] if place else None
    reste = max(0.0, disponible if libre is None else libre)
    if place and float(place["home_matches_to_repay"]) <= STADE_MAX_MATCHS:
        n = int(min(place["room_left"], reste // float(place["price"])))
        if n >= 100:
            return lignes + [(IMPORTANT, "Finances", f"{court} : achète {n} places {place['seat_type']} "
                                                     f"({argent(n * float(place['price']))}, remboursées en "
                                                     f"{float(place['home_matches_to_repay']):.0f} matchs à domicile) — c'est toi qui achètes ; {etat}")], reste - n * float(place["price"])
    motif = f"aucune place remboursée en {STADE_MAX_MATCHS} matchs ou moins" if place and reste >= 15000 else "pas d'achat de places"
    if not place:
        motif = "stade plein, aucune place à ajouter"
    return lignes + [(SUIVI, "Finances", f"{court} : rien — {motif} ; {etat}")], reste


PRIX_ENTRAINEUR = {2: 1_000_000, 3: 4_000_000, 4: 10_000_000, 5: 25_000_000}  # prix total du niveau (18/09) ; on paie l'écart
BONUS_ENTRAINEUR = {1: 8, 2: 15, 3: 22, 4: 33, 5: 40}  # % de progression en plus, barème du 29/04


def entraineur(d, team_id, court, maintenant, libre, fait=""):
    """Argent libre : monter l'entraîneur autant que possible (descendre rembourse la différence)."""
    nom = "Chomelix Cows" if court == "Cows" else "Ben Ahmed Donkey"
    n = next((int(x["niveau"]) for x in d["entraineur"] or [] if x.get("niveau") and nom in str(x["titre"])), None)
    cap = capacite(d, team_id)
    if n is None or cap is None or cap[0] < 0 or fait_pour(fait, team_id, ("entraîneur",), ("mont",)):
        return []
    reste = max(0.0, cap[1] if libre is None else libre)
    vise = n
    while vise < 5 and PRIX_ENTRAINEUR[vise + 1] - PRIX_ENTRAINEUR.get(n, 0) <= reste:
        vise += 1
    if vise == n:
        return []
    cout = PRIX_ENTRAINEUR[vise] - PRIX_ENTRAINEUR.get(n, 0)
    return [(IMPORTANT, "Finances",
             f"{court} : monte l'entraîneur du niveau {n} au niveau {vise} ({argent(cout)}), progression à l'entraînement "
             f"+{BONUS_ENTRAINEUR[n]} % → +{BONUS_ENTRAINEUR[vise]} %, remboursé si tu redescends — c'est toi qui achètes")]


def haute_performance(d, team_id, court, maintenant):
    """Centre de Haute Performance : 50 TSC par saison, sinon remboursés ; une ligne seulement quand le compte a des TSC."""
    h = next((x for x in d["hpc"] or [] if x["team_id"] == team_id), None)
    if not h or (local(maintenant).date() - dt.date.fromisoformat(str(h["as_of"])[:10])).days > 7:
        return []
    if h.get("tsc_needed") == 0:
        return [(SUIVI, "Finances", f"{court} : Centre de Haute Performance, rien d'obligatoire — {h['total_tsc']} TSC versés "
                                    f"(seuil de 50 atteint) ; détail dans la fiche (compte : {h.get('account_tsc') or 0} TSC pour les deux clubs)")]
    if not h.get("account_tsc"):
        return []
    verser = min(int(h["account_tsc"]), int(h["tsc_needed"]))
    return [(SUIVI, "Finances", f"{court} : Centre de Haute Performance, il manque {h['tsc_needed']} TSC pour 50 ; tu peux en verser "
                                f"{verser} (compte : {h['account_tsc']}), seulement avec ton accord")]


def section_hpc(d, team_id, court, joueurs):
    h = next((x for x in d["hpc"] or [] if x["team_id"] == team_id), None)
    if not h:
        return None
    paiements = sorted((p for p in d["hpc_paiements"] or [] if p["team_id"] == team_id), key=lambda p: p["semaine"])
    f = [f"## Centre de Haute Performance – {court}", "",
         "Un jeune spécial par saison et par club, payé en TSC (monnaie Premium du compte, pas des $). Sous 50 TSC dans la saison, "
         "ils sont rendus et il n'y a pas de joueur ; plus on verse, plus ses 3 compétences choisies sont hautes (70 à 100) "
         "et plus il a de chances d'avoir un talent. Un paiement de 10, 25 ou 50 par semaine (lundi).", "",
         f"Versé : {h['total_tsc']} TSC ; compte : {h.get('account_tsc') or 0} TSC (les deux clubs).", "",
         "| Semaine | TSC | Compétences |", "|---|---|---|"]
    for p in paiements:
        noms = p["competences"] if isinstance(p["competences"], list) else json.loads(p["competences"] or "[]")
        f.append(f"| {p['semaine']} | {p['tsc']} | {', '.join(COMPETENCES.get(n, n) for n in noms)} |")
    milieux = [int(cle(j, "MIL")) for j in joueurs if j.get("zone") == "MIL"]
    if milieux:
        milieux.sort(reverse=True)
        f += ["", f"Nos milieux : {', '.join(map(str, milieux[:5]))} en Conduite. Un joueur à 80 n'est titulaire que s'il dépasse "
                  "le moins bon des titulaires ; les TSC exacts pour atteindre 90 ou 100 ne sont pas connus (manuel HPC pas exporté)."]
    return "\n".join(f)


MARGE_REMPLACANT = 10  # choisi (29/12) : un jeune à +10 sur le meilleur remplaçant de sa zone sert tout de suite


def verdicts_jeunes(d) -> list:
    res = []
    for y in d["academie"] or []:
        zone = ZONE_POSTE.get(y.get("position"))
        if y.get("verdict") == "VENDRE" and (y.get("revealed_count") or 0) >= 10 and y.get("key_skill") is not None:
            statuts = {b["player_id"]: b for b in d["bilan"] or [] if b["team_id"] == y["team_id"]}
            bancs = [(float(cle(j, zone)), j["name"]) for j in d["joueurs"] or []
                     if j["team_id"] == y["team_id"] and j.get("zone") == zone
                     and (b := statuts.get(j["player_id"])) and b.get("statut") != "titulaire" and not b.get("on_sale")]
            if bancs and float(y["key_skill"]) >= max(bancs)[0] + MARGE_REMPLACANT:
                y = dict(y, verdict="MONTER", weakest_starter_key=max(bancs)[0], weakest_starter=f"{max(bancs)[1]}, remplaçant")
        res.append(y)
    return res


def academie(d, team_id, court, maintenant, fait):
    jeunes = [y for y in d["academie"] or [] if y["team_id"] == team_id]
    vu = capture(d, "youth_academies", team_id)
    if not jeunes or vu is None or age_h(vu, maintenant) > 24 * 7:
        return [(SUIVI, "Académie/Draft", f"{court} : en attente de l'export Scout jeunes")]
    lignes = []
    complets = [y for y in jeunes if y["revealed_count"] >= 10]
    monter = [y for y in complets if y["verdict"] == "MONTER"]
    for y in sorted(monter, key=lambda y: -float(y["key_skill"]))[:1]:
        if (y.get("squad_size") or 0) >= EFFECTIF_PLEIN:
            lignes.append((IMPORTANT, "Académie/Draft", f"{court} : {y['name']} mérite de monter mais l'effectif est plein : "
                                                        "vends d'abord un joueur en surnombre"))
        else:
            lignes.append((IMPORTANT, "Académie/Draft",
                           f"{court} : monte {y['name']} ({COMPETENCES[y['key_col']]} {int(y['key_skill'])} contre "
                           f"{int(y['weakest_starter_key'])} pour {y['weakest_starter']})"))
    vendre = [y["name"] for y in complets if y["verdict"] == "VENDRE"]
    if vendre:
        lignes.append((SUIVI, "Académie/Draft", f"{court} : vente possible des jeunes complets sous nos titulaires "
                                                f"({', '.join(sorted(vendre)[:3])}) — seulement avec ton accord"))
    if fait_pour(fait, team_id, ("révél",)) or not any((y.get("team_reveals_left_today") or 0) > 0 for y in jeunes):
        lignes.append((SUIVI, "Académie/Draft", f"{court} : rien — révélation du jour déjà faite"))
        return lignes
    a_reveler = [y for y in jeunes if y["revealed_count"] < 10 and str(y["verdict"]).startswith("RÉVÉLER")]
    # d'abord un jeune dont la compétence clé est déjà prometteuse, puis une compétence clé encore cachée, le plus jeune
    a_reveler.sort(key=lambda y: (y["key_skill"] is None, -float(y["key_skill"] or 0), y["age"] or 99, y["name"]))
    if a_reveler:
        y = a_reveler[0]
        competence = y["verdict"].split(" ", 1)[1]
        lignes.append((IMPORTANT, "Académie/Draft", f"{court} : révèle la compétence {COMPETENCES.get(competence, competence)} chez {y['name']} "
                                                    f"({y['age']} ans, {y['revealed_count']}/10 révélées)"))
    else:
        lignes.append((SUIVI, "Académie/Draft", f"{court} : rien — aucun jeune à révéler"))
    return lignes


def analyse(d, team_id, court, maintenant):
    joues = sorted((m for m in d["matchs"] or [] if m["my_team_id"] == team_id and joue(m) and m["competition"] != "amical"),
                   key=lambda m: instant(m["match_date"]))
    if not joues or instant(maintenant) - instant(joues[-1]["match_date"]) > dt.timedelta(days=8):
        return []
    m = joues[-1]
    pour, contre = score(m)
    issue = "victoire" if pour > contre else "défaite" if pour < contre else "nul"
    texte = f"{court} : {issue} {pour}-{contre} contre {adversaire_de(m)} le {local(m['match_date']):%d/%m}"
    rapports = {r["match_id"]: r for r in d["rapports"] or [] if r["my_team_id"] == team_id}
    r = rapports.get(m["match_id"])
    if r and r.get("my_shots") is not None:
        texte += f", tirs {r['my_shots']} contre {r['opp_shots']}"
        if r.get("my_attacks"):
            pertes = 100 * r["my_lost"] / r["my_attacks"]
            autres = [100 * x["my_lost"] / x["my_attacks"] for i, x in rapports.items() if i != m["match_id"] and x.get("my_attacks")]
            texte += f", ballons perdus {pertes:.0f} %" + (f" (moyenne {sum(autres) / len(autres):.0f} %)" if autres else "")
    elif issue == "défaite":
        texte += " (détail en attente de la page du match)"
    return [(IMPORTANT if issue == "défaite" else SUIVI, "Analyse", texte)]


def amical(d, team_id, court, maintenant):
    semaine = local(maintenant).isocalendar()[:2]
    matchs = [m for m in d["matchs"] or [] if m["my_team_id"] == team_id]
    if local(maintenant).weekday() == 2:  # jamais le mercredi [skill teamsoccer-saison]
        return []
    if not matchs or any(m["competition"] == "coupe" and m["status"] == "scheduled" for m in matchs):
        return []  # un amical est impossible tant que le club est en coupe [skill teamsoccer-saison]
    if any(m["competition"] == "amical" and local(m["match_date"]).isocalendar()[:2] == semaine for m in matchs):
        return []
    return [(SUIVI, "Composition", f"{court} : lance l'amical de la semaine pour tester les jeunes et les nouveaux postes "
                                    "(composition dans la fiche)")]


# ---------------------------------------------------------------------------
# Sections « argent, jeunes, recrutement » (u 29/12)
# ---------------------------------------------------------------------------
POSTES = {"GK": "Gardien", "DEF": "Défenseur", "MID": "Milieu", "FWD": "Attaquant"}
ZONE_POSTE = {"GK": "GB", "DEF": "DEF", "MID": "MIL", "FWD": "ATT"}


def plus_faibles(d, team_id, joueurs) -> dict:
    """{zone: compétence clé du titulaire le plus faible}."""
    titulaires = {b["player_id"] for b in d["bilan"] or [] if b["team_id"] == team_id and b.get("statut") == "titulaire"}
    res = {}
    for j in joueurs:
        if j["player_id"] in titulaires:
            res[j["zone"]] = min(res.get(j["zone"], 999), int(cle(j, j["zone"])))
    return res


def section_argent(d, team_id, court, maintenant):
    cap = capacite(d, team_id)
    if cap is None:
        return None
    solde, disponible, _, releve = cap
    f = [f"## Argent – {court}", "", f"Solde {argent(solde)}, disponible {argent(disponible)} après une semaine de charges "
                                     f"(relevé du {releve:%d/%m})."]
    places = sorted((s for s in d["stade"] or [] if s["team_id"] == team_id and s.get("home_matches_to_repay") is not None),
                    key=lambda s: s["rank_payback"])
    if not places:
        return "\n".join(f + ["Stade : plus aucune place à ajouter."])
    f += ["", "| Places | Restantes | Prix la place | Remboursée en | Achetables |", "|---|---|---|---|---|"]
    for s in places:
        n = int(min(s["room_left"], max(0, disponible) // float(s["price"])))
        f.append(f"| {s['seat_type']} | {s['room_left']} | {argent(s['price'])} | {float(s['home_matches_to_repay']):.0f} matchs à domicile | {n} |")
    return "\n".join(f)


def jeunes_a_suivre(d, team_id) -> list:
    """Jeunes dont la compétence clé est connue, du plus proche du titulaire au plus loin."""
    res = [y for y in d["academie"] or [] if y["team_id"] == team_id and y.get("key_skill") is not None
           and y.get("weakest_starter_key") is not None]
    return sorted(res, key=lambda y: (float(y["weakest_starter_key"]) - float(y["key_skill"]), y["age"] or 99, y["name"]))


def section_jeunes(d, team_id, court):
    jeunes = jeunes_a_suivre(d, team_id)
    if not jeunes:
        return None
    f = [f"## Jeunes les plus prometteurs – {court}", "",
         "Monter seulement un jeune aux 10 compétences révélées qui atteint le titulaire le plus faible.", "",
         "| Jeune | Âge | Poste | Compétence clé | Titulaire le plus faible | Révélées | À faire |", "|---|---|---|---|---|---|---|"]
    for y in jeunes[:6]:
        cle_, faible = int(y["key_skill"]), int(y["weakest_starter_key"])
        reste = 10 - int(y["revealed_count"] or 0)
        ecart = f"{faible - cle_} point{'s' if faible - cle_ > 1 else ''} sous le titulaire" if cle_ < faible else "au niveau du titulaire"
        quoi = "monter" if y["verdict"] == "MONTER" else f"vendre ({ecart})" if reste <= 0 else f"finir les révélations ({reste}), {ecart}"
        f.append(f"| {y['name']} | {y['age']} | {POSTES.get(y['position'], y['position'])} | {cle_} | {faible} | "
                 f"{y['revealed_count']}/10 | {quoi} |")
    return "\n".join(f)


def section_recrutement(d, team_id, court, marche, joueurs):
    faibles = plus_faibles(d, team_id, joueurs)
    offres = [o for o in d["marche"] or [] if o["market"] == marche and o.get("cle") is not None and o["position"] in ZONE_POSTE]
    if not offres or not faibles:
        return None
    retenues = []
    for poste in ("GK", "DEF", "MID", "FWD"):
        retenues += sorted((o for o in offres if o["position"] == poste), key=lambda o: (-float(o["cle"]), o["age"] or 99))[:2]
    meilleurs = [o for o in retenues if float(o["cle"]) > faibles.get(ZONE_POSTE[o["position"]], 999)]
    f = [f"## Recrutement (marché) – {court}", "",
         "Meilleurs que nos titulaires : " + (", ".join(o["name"] for o in meilleurs) if meilleurs else "aucun, rien à acheter") + ".", "",
         "| Joueur | Âge | Poste | Compétence clé | Notre titulaire le plus faible | Forme | Prix demandé | Fin |",
         "|---|---|---|---|---|---|---|---|"]
    for o in retenues:
        fin = dt.datetime.fromisoformat(str(o["fin"]))
        forme = "?" if o.get("forme") is None else int(float(o["forme"]))
        f.append(f"| {o['name']} | {o['age']} | {POSTES[o['position']]} | {int(float(o['cle']))} | "
                 f"{faibles.get(ZONE_POSTE[o['position']], '?')} | {forme} | {argent(o['asking_price'])} | {fin:%d/%m %H:%M} |")
    return "\n".join(f)


def section_consignes(et=None) -> str:
    return "\n".join([
        "## Comment les consignes sont choisies", "",
        "Règle fixe, remplacée seulement par une mesure sûre sur nos matchs. Gardien : dégager partout. Les autres : Ultra déf. dégager, "
        "Défensive passer aux milieux, Finition tirer.",
        "Médiane et Offensive : la compétence la plus haute du joueur entre Passe, Conduite et Centres (à égalité, la passe en "
        "Médiane, la conduite pour un attaquant en Offensive).", "",
        f"Consignes : {etude.etat_consignes(et)}.", "", f"Formation : {etude.etat_formations(et)}.", "",
        "« Pas encore mesuré » : il n'y a pas encore assez de nos matchs pour savoir laquelle marche le mieux."])


def compos_lues(d) -> list:
    """Compositions enregistrées, telles que l'étude les compare : le poste et les cinq consignes de chaque joueur."""
    res = []
    for c in d["compos"]:
        places, ordres = positions_precedentes(c), consignes_enregistrees(c) or {}
        if c["team_id"] in NOMS_CLUB:
            res.append({"match_id": c["match_id"], "team_id": c["team_id"], "formation": c.get("formation"),
                        "style": str(c.get("play_style") or "neutral"),
                        "joueurs": {pid: (poste, tuple(ordres[pid])) for pid, (_, poste) in places.items() if pid in ordres}})
    return res


# ---------------------------------------------------------------------------
# Plan
# ---------------------------------------------------------------------------
def joueurs_de(d, team_id):
    vente_ = {b["player_id"] for b in d["bilan"] or [] if b["team_id"] == team_id and b.get("on_sale")}
    return [dict(j, on_sale=j["player_id"] in vente_) for j in d["joueurs"] or [] if j["team_id"] == team_id]


def construire(d, maintenant, fait="", erreurs=None):
    """{'lignes': [(priorité, catégorie, action)], 'notes': [str], 'fiche': str | None}."""
    if erreurs:
        return plan_commun.lecture_incomplete(erreurs, "teamsoccer")
    lu = d.get("etude") or {}
    d = {k: (d.get(k) or []) for k in REQUETES}
    consolations = {c["cup_id"] for c in d["consolations"]}
    d["matchs"] = [dict(m, competition="consolation") if m.get("cup_id") in consolations else m for m in d["matchs"]]
    d["academie"] = verdicts_jeunes(d)
    et, essais = etude.mesurer(lu, lambda: compos_lues(d), d["joueurs"]), []
    if etude.valable(et):  # mêmes chiffres que l'étude : une action est à l'équipe qui la commence
        lus = {r["match_id"] for r in et["rapports"]}
        d["rapports"] = [r for r in d["rapports"] if r["match_id"] not in lus] + et["rapports"]
    a_exporter = exports(d, maintenant, fait)
    lignes, fiches, notes = lignes_exports(a_exporter), [], []
    bloque_matchs = any(page == "Matchs" and bloquant for _, _, page, _, bloquant in a_exporter)
    lignes += [(IMPORTANT, "Question", t) for t in questions_ouvertes(local(maintenant).date(), fait)]
    lignes += [(SUIVI, "Analyse", t) for t in rendez_vous(local(maintenant).date(), questions=False)]
    for team_id, nom, court, marche in CLUBS:
        joueurs = joueurs_de(d, team_id)
        perime = effectif_perime(d, team_id, maintenant)
        if bloque_matchs or perime or not joueurs:
            lignes.append((URGENT, "Question", f"{nom} : j'attends les exports ci-dessus avant de décider ; dis « fait » ensuite"))
            continue
        l, fiche, e = composition(d, team_id, court, maintenant, fait, joueurs, et)
        lignes += l
        essais += e
        fiches.append(fiche)
        lignes += analyse(d, team_id, court, maintenant)
        t, libre = transferts(d, team_id, court, marche, maintenant, fait, joueurs)
        lignes += t + vente(d, team_id, court, joueurs)
        l, fiche = gymnase(d, team_id, court, joueurs, maintenant, fait)
        lignes += l
        fiches.append(fiche)
        lignes += academie(d, team_id, court, maintenant, fait)
        suivis = jeunes_a_suivre(d, team_id)
        if suivis and not any(y["verdict"] == "MONTER" for y in suivis):
            lignes.append((SUIVI, "Académie/Draft", f"{court} : aucun jeune à monter ; les plus proches : " + ", ".join(
                f"{y['name']} ({int(y['key_skill'])} contre {int(y['weakest_starter_key'])})" for y in suivis[:3])))
        fiches += [section_argent(d, team_id, court, maintenant), section_recrutement(d, team_id, court, marche, joueurs),
                   section_jeunes(d, team_id, court), section_hpc(d, team_id, court, joueurs)]
        l, libre = finances(d, team_id, court, maintenant, libre, fait)
        lignes += l + entraineur(d, team_id, court, maintenant, libre, fait)
        lignes += haute_performance(d, team_id, court, maintenant)
        lignes += amical(d, team_id, court, maintenant)
        vu = capture(d, "players", team_id)
        notes.append(f"{nom} : effectif du {local(vu):%d/%m %H:%M}, {len(joueurs)} joueurs.")
    lignes.sort(key=lambda x: RANG[x[0]])
    fiches = [f for f in fiches if f]
    fiche = None
    if fiches:
        p = local(maintenant)
        fiche = "\n\n".join([f"# Team Soccer — fiche du {p:%d/%m %H:%M} (Chomelix Cows et Ben Ahmed Donkey)",
                             "En rouge sur la page (🔁 ici) : les cases à changer.",
                             "\n".join(["## À faire", "", "| Priorité | Catégorie | Action |", "|---|---|---|"]
                                       + [f"| {a} | {b} | {c.replace('|', '/')} |" for a, b, c in lignes]),
                             *fiches,
                             section_consignes(et)]) + "\n"
    dites, texte = etude.conclure(et, f"{local(maintenant):%d/%m/%Y à %H:%M}", compte_pages(d, maintenant), essais)
    return {"lignes": lignes, "notes": notes, "fiche": fiche, "demain": agenda_demain(d, maintenant), "etude": dites, "rapport_etude": texte}


# Calendrier du moteur de match (u 29/12) : bilan le dimanche (jour choisi : lendemain du match du samedi), dates fixées à part.
AGENDA = BASE / "agenda.txt"
JOUR_BILAN_MOTEUR = 6


# « AAAA-MM-JJ texte », ou « AAAA-MM-JJ ? [mot|autre mot] question » : une question revient chaque jour tant qu'aucune ligne du
# registre (depuis la veille de la question) ne contient un de ces mots.
LIGNE_AGENDA = re.compile(r"(\d{4}-\d\d-\d\d) (?:\? \[([^\]]+)\] )?(.+)")


def agenda() -> list:
    """[(jour, mots de la réponse ou None, texte)]."""
    lignes = AGENDA.read_text(encoding="utf-8").splitlines() if AGENDA.exists() else []
    return [m.groups() for m in map(LIGNE_AGENDA.match, lignes) if m]


def rendez_vous(jour, questions=True) -> list:
    """Textes du calendrier pour ce jour, puis le bilan hebdomadaire."""
    res = [texte for quand, mots, texte in agenda() if quand == jour.isoformat() and (questions or not mots)]
    if jour.weekday() == JOUR_BILAN_MOTEUR:
        res.append("Moteur de match : bilan de la semaine")
    return res


def questions_ouvertes(jour, fait) -> list:
    """Questions posées jusqu'à ce jour et sans réponse au registre (`fait` = registre du jour)."""
    res = []
    for quand, mots, texte in agenda():
        if not mots or quand > jour.isoformat():
            continue
        depuis = (dt.date.fromisoformat(quand) - dt.timedelta(days=1)).isoformat()
        passes = [f.read_text(encoding="utf-8") for f in sorted(REGISTRES.glob("fait-????-??-??.md")) if depuis <= f.stem[5:] < jour.isoformat()]
        registre, mots = "\n".join([*passes, fait]), tuple(mots.split("|"))
        if not (plan_commun.fait_pour(registre, mots) or plan_commun.fait_pour(registre, mots, ("export",))):
            res.append(texte)
    return res


def agenda_demain(d, maintenant) -> list:
    """[(heure, rendez-vous)] du lendemain : matchs des deux clubs et routines (transferts, jeunes, finances, gymnase, HPC)."""
    jour = local(maintenant).date() + dt.timedelta(days=1)
    res = []
    for m in sorted((m for m in d.get("matchs") or [] if m["status"] == "scheduled" and local(m["match_date"]).date() == jour),
                    key=lambda m: instant(m["match_date"])):
        court = next((c for t, _, c, _ in CLUBS if t == m["my_team_id"]), None)
        if court:
            coup = local(m["match_date"])
            res.append((f"{coup:%H:%M}", f"{court} : {adversaire_de(m)} ({m['competition']}), composition avant "
                                         f"{coup - dt.timedelta(hours=VERROU_H):%H:%M}"))
    res.append(("à toute heure", "Export Transferts des deux clubs, et révèle un jeune par club puis export Scout jeunes"))
    if jour.weekday() == 0:
        res.append(("après 00:05", "Export Finances des deux clubs ; paiement du Centre de Haute Performance possible"))
    if jour.weekday() == 3:
        res.append(("avant minuit", "Export Gymnase : la mise à jour de l'entraînement a lieu vendredi vers 01:00"))
    res += [("dans la journée", t) for t in rendez_vous(jour)]
    return res


def rendre(plan, maintenant, lien_fiche=None, exports_seuls=False) -> str:
    jour = local(maintenant).date() + dt.timedelta(days=1)
    plan = {**plan, "demain": [(f"{heure_paris.JOURS[jour.weekday()]} {jour:%d/%m}, {h}", t) for h, t in plan.get("demain") or ()]}
    return plan_commun.rendre(plan, maintenant, "Team Soccer", "(Chomelix Cows et Ben Ahmed Donkey)", lien_fiche, exports_seuls)


def main(argv=None, executer=None, base=BASE) -> int:
    def construire_et_noter(*a):
        plan = construire(*a)
        if plan.get("rapport_etude"):
            base.mkdir(parents=True, exist_ok=True)
            (base / etude.RAPPORT).write_text(plan["rapport_etude"], encoding="utf-8", newline="\n")
        return plan
    return plan_commun.main(argv, jeu="teamsoccer", doc=__doc__, lire_jeu=lire, construire=construire_et_noter, exports=exports,
                            rendre_jeu=rendre, base=base, executer=executer,
                            page=fiche_html_teamsoccer.ecrire)


if __name__ == "__main__":
    sys.exit(main())

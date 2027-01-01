"""Que faire aujourd'hui Hockey Nation, sans modèle ni agent (critères H1 à H7 de docs/journal-aujourdhui.md).

Même plan que le skill hockeynation-aujourdhui, qui fait foi : 5 blocs en deux temps. Lecture seule, 10 requêtes au plus
(executer() de sql.py), plus celles du classement de draft (priorité des scouts) et, à côté, celles des blocs du 29/12 (complements), 60 secondes au plus. Réutilise match_engine_etat.py (registre des règles, intervalle de Wilson).
  --temps 1  Lire : exports (bloc 1), scouts (bloc 2), matchs joués de nos 7 équipes (bloc 3)
  --temps 2  Agir : tactique PRO si déclenchée (bloc 4), entraînement (bloc 5), 5 actions au plus
Écrit outputs/hockeynation/aujourdhui-AAAA-MM-JJ.md (les deux temps), que-faire-AAAA-MM-JJ.md (plan court du temps 1, compté
par la porte P d'avancement.py, 16/12) et une ligne de durée dans le journal.
Aucun code interne dans le rendu : les règles sont dites en mots.

Usage : python -I pipelines/aujourdhui_hockeynation.py --temps 1|2 [--jour AAAA-MM-JJ] [--depuis AAAA-MM-JJ]
"""
import argparse
import datetime as dt
import json
import re
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))  # python -I n'ajoute pas le dossier du script
import aujourdhui as auj  # noqa: E402  (03/12 : lecteur unique lire_tout, registre « fait » unique lire_fait / deja)
import debut_saison_hockeynation as ds  # noqa: E402  (28/12)
import decisions_hockeynation as dh  # noqa: E402  (28/12)
import fiche_hockeynation  # noqa: E402  (30/12 : la grande fiche, une page pour tout)
import forme_hockeynation  # noqa: E402
import echange_hockeynation as ec  # noqa: E402  (29/12 : joueurs visés par un échange)
import etat_equipes_hockeynation as ee  # noqa: E402  (30/12 : équipes en attente, effectifs à relever)
import essai_lignes_hockeynation as el  # noqa: E402  (29/12 : échange de trios décidé, rappel puis jugement)
import fiche_tactique_hockeynation as ft  # noqa: E402  (28/12)
import fraicheur  # noqa: E402  (03/12 : porte de fraîcheur commune, seuils dans hockeynation.yaml)
import match_engine_etat as me  # noqa: E402
import projection_hockeynation as projection  # noqa: E402  (28/12 : fiche de saison)
import rapport_match_hockeynation as rmh  # noqa: E402
import recruteurs_hockeynation as rc  # noqa: E402  (29/12 : choix des recruteurs chaque jour)
import suivi_hockeynation as sv  # noqa: E402  (30/12 : une demande par match, un seul effectif)
import liens  # noqa: E402
import heure_paris  # noqa: E402  (16/12 : heure et jour de Paris, jamais ceux du conteneur)
import sql as sqlmod  # noqa: E402

RACINE = Path(__file__).resolve().parent.parent
BASE = RACINE / "outputs/hockeynation"
JOURNAL = RACINE / "docs/journal-aujourdhui.md"
EQUIPES = ("PRO", "FRM", "U21", "U17", "ISL", "ISL21", "HUA")  # ISL = équipe nationale d'Islande, ISL21 = Islande U21, HUA = Huaraz Lamas (tournoi)
EQUIPES_CLUB = ("PRO", "FRM", "U21", "U17")  # coach pick order et entraînement : équipes du club seulement
ACTIONS_MAX = 5
PAGES = BASE / "pages-fiches.json"  # 28/12 : {équipe: {url, titre, empreinte}} des fiches publiées (lien cité seulement si la page montre la fiche du jour)
FICHES_TACTIQUE = (("PRO", "PRO", "pro"), ("ISL", "Islande", "islande"), ("ISL21", "Islande U21", "islande-u21"), ("HUA", "Huaraz Lamas", "huaraz-lamas"))
# 03/12 (moteur unique, étape 1) : les tests ouverts sont des conseils exécutables (outputs/hockeynation/conseils.yaml, C-063 et
# C-064), cycle commun pipelines/conseils.py, mesures pipelines/hockeynation_mesures.py.


# 03/12 (moteur unique, étape 2) : mots du registre fait-*.md pour aujourdhui.deja ; un export est dit fait quand une même
# ligne cite le mot et un verbe d'export (hockeynation.yaml fraicheur.verbes_export).
MOTS_FAIT = {m: tuple((m, v) for v in fraicheur.config("hockeynation")["verbes_export"])
             for m in [u["mot"] for u in fraicheur.config("hockeynation")["exports_utiles"]] + ["matchs", "training"]}


def charger_conseils():
    import conseils as co
    return co.charger(co.config("hockeynation")["fichier"])
# News du club (03/12) : type de silver.hn_club_news → mots du rendu ; compétence de la news → code du plan d'entraînement
TYPES_NEWS = {"xp_joueur": "Expérience +1", "competence_plus": "Compétence +1", "competence_max": "Compétence au maximum",
              "coach_plus": "Coach +1", "coach_xp": "Coach : expérience +1", "scoute": "Joueur scouté"}
CODES_COMPETENCE = {"Skating": "SKA", "Endurance": "END", "Power": "PWR", "Shooting": "SHO", "Passing": "PAS", "Defending": "DEF",
                    "Checking": "CHK", "Discipline": "DSC", "Faceoffs": "FOF", "Positioning": "POS", "Reflexes": "REF",
                    "Pads": "PAD", "Blocker": "BLO", "Glove": "GLO", "Stick": "STK"}
CATEGORIES_SCOUT = {"A poste + nation": 0, "B poste": 1, "C nation": 2}

Q_DIVERS = """
select 'export' as k, to_jsonb(e) as v from gold.hn_exports_state e
union all select 'today', to_jsonb(t) from gold.hn_today t
union all select 'cap', to_jsonb(c) from silver.hn_cap_now c
union all select 'controle', to_jsonb(x) from gold.hn_tactique_controle x
union all select 'case', to_jsonb(l) from gold.hn_saisie_lignes l where l.controle <> 'ok'
union all select 'training', jsonb_build_object('team_level', team_level, 'dernier', max(captured_at), 'joueurs', count(*)) from silver.hn_training_log group by team_level
union all select 'mission', jsonb_build_object('scout', scout, 'day', day, 'reste', days_left) from silver.hn_scouting_assignments
union all select 'saisi_ordre', jsonb_build_object('team_level', t.level, 'releve', a.captured_at at time zone 'Europe/Paris',
 'noms', (select jsonb_agg(x.p->>'lastname' order by x.n) from jsonb_array_elements(a.body->'ordered') with ordinality x(p, n)))
 from (select distinct on (endpoint) endpoint, captured_at, body from silver.hn_api where route = '/club/:id/coach-pick-order'
 order by endpoint, captured_at desc) a join silver.hn_my_teams t on t.team_id::text = split_part(a.endpoint, '/', 3)
union all select 'saisi_reglage', jsonb_build_object('team_level', t.level, 'releve', a.captured_at at time zone 'Europe/Paris',
 'reglage', (select jsonb_object_agg(p->>'lastname', p->>'trainingOn') from jsonb_array_elements(a.body->'players') p where p->>'trainingOn' is not null))
 from (select distinct on (endpoint) endpoint, captured_at, body from silver.hn_api where route = '/club/:id/training-settings'
 order by endpoint, captured_at desc) a join silver.hn_my_teams t on t.team_id::text = split_part(a.endpoint, '/', 3)
union all select 'declare', to_jsonb(d) from silver.hn_declared d where d.detail ilike '%déjà scouté%'
union all select 'releve', jsonb_build_object('route', route, 'dernier', max(captured_at) at time zone 'Europe/Paris') from silver.hn_api
 where route in (""" + ", ".join(f"'{r}'" for r in (*ds.ROUTES.values(), ds.RECHERCHE)) + """) and (route <> '/team/:id/roster' or body->>'own' = 'true')
 and captured_at > now() - interval '40 days' group by route
union all select 'capture', to_jsonb(c) from gold.derniere_capture c where c.game = 'hockeynation'
union all select 'base', to_jsonb(b) from gold.base_taille b
union all select 'news', to_jsonb(n) from (select quand, type, joueur, competence, niveau, scout, coach, ligue from silver.hn_club_news
 where type <> 'autre' and quand >= (date_trunc('day', now() at time zone 'Europe/Paris') - interval '1 day') at time zone 'Europe/Paris') n
union all select 'roster_equipe', jsonb_build_object('team_level', team_level, 'dernier_paris', max(captured_at) at time zone 'Europe/Paris')
 from silver.hn_player_snapshots group by team_level
union all select 'agents_libres', jsonb_build_object('dernier_paris', max(captured_at) at time zone 'Europe/Paris')
 from silver.hn_api where endpoint like '/free-agent-center/%' and endpoint not like '%window-status%'
union all select 'programme', jsonb_build_object('team_id', substring(endpoint from '/team/([0-9a-f-]{36})/'),
 'dernier_paris', max(captured_at) at time zone 'Europe/Paris', 'age_h', round(extract(epoch from now() - max(captured_at)) / 3600))
 from silver.hn_api where route = '/team/:id/schedule' and captured_at > now() - interval '60 days' group by endpoint
union all select 'roster_hors_club', jsonb_build_object('team_id', e.id, 'dernier_paris', (select max(a.captured_at) at time zone 'Europe/Paris'
 from silver.hn_api a where a.route in ('/team/:id/roster', '/user-tournament-team/:id/roster') and a.captured_at > now() - interval '120 days'
 and a.endpoint in ('/team/' || e.id || '/roster', '/user-tournament-team/' || e.id || '/roster')))
 from (values """ + ", ".join(f"('{i}')" for i, e in me.EQUIPES_ID.items() if e not in EQUIPES_CLUB) + """) e(id)"""
Q_SCOUTS = "select scout, nb_total from gold.hn_scout_liste order by scout"
Q_CIBLES = "select scout, categorie, rang, joueur, poste, nation, rapports from gold.hn_scout_targets order by scout, categorie, rang"
Q_BOARD = "select scout, poste, nation from gold.hn_scout_board where statut = 'embauché' order by scout"
Q_JEUX = """
select g.game_id, coalesce(
 (select c.eq from (values """ + me._VALEURS + """) c(id, eq) where c.id in (g.teams->'home'->>'id', g.teams->'away'->>'id') limit 1),
 g.team_level, (select y.level from silver.hn_my_teams y where y.city || ' ' || y.nickname in (g.home, g.away) limit 1)) as equipe,
 g.game_type, g.scheduled_at, coalesce(g.my_result, case when d.result ? 'homeScore' and d.result ? 'awayScore' then
 case when ((d.result->>'homeScore')::int > (d.result->>'awayScore')::int) = (g.home_is_mine or coalesce(g.teams->'home'->>'id' in (""" + ", ".join(f"'{i}'" for i in me.EQUIPES_ID) + """), false))
 then 'W' else 'L' end end) as my_result, g.home, g.away, g.home_is_mine, (d.game_id is not null) as detail,
 (select y.level from silver.hn_my_teams y where y.city || ' ' || y.nickname in (g.home, g.away) limit 1) as equipe_nom,
 g.status, (g.scheduled_at < now() - interval '3 hours') as passe, (g.scheduled_at > now() + interval '1 hour') as modifiable
from silver.hn_games g left join silver.hn_game_detail d using (game_id)
where (g.home_is_mine or g.away_is_mine or exists (select 1 from silver.hn_my_teams y where y.city || ' ' || y.nickname in (g.home, g.away))
 or g.teams->'home'->>'id' in (""" + ", ".join(f"'{i}'" for i in me.EQUIPES_ID) + """)
 or g.teams->'away'->>'id' in (""" + ", ".join(f"'{i}'" for i in me.EQUIPES_ID) + """))
 and (g.scheduled_at >= (select day1 from gold.hn_today) or (g.scheduled_at > now() - interval '7 days'
 and '18f5fa55-a9ae-4ece-ba1c-a2866ff8d280' in (g.teams->'home'->>'id', g.teams->'away'->>'id'))) order by g.scheduled_at"""
# 16/12 : les matchs d'Islande et d'Islande U21 (WC) n'ont ni nom d'équipe ni côté « à nous » : lus par l'id de l'équipe.
# status et passe (coup d'envoi il y a plus de 3 h) : un match passé encore « à venir » = programme pas réexporté.
# 30/12 : le résultat se lit aussi dans la page du match exportée ; un programme plus vieux que le match ne le fait plus redemander.
# modifiable : lineup encore saisissable (verrouillage au coup d'envoi − 1 h, skill hockeynation-aujourdhui bloc 4).
NOMS = {"PRO": "PRO", "FRM": "FRM", "U21": "U21", "U17": "U17", "ISL": "Islande", "ISL21": "Islande U21", "HUA": "Huaraz Lamas"}
EQUIPES_HORS_CLUB = ("ISL", "ISL21", "HUA")  # leur programme n'est pas dans « Matchs (programme) » : export par équipe
# 16/12 : rang compté par compétition (rangs de bloc_matchs) : la compétition est dite, sinon deux « match n° 7 » le même jour.
COMPETITIONS = {"League": "match", "Playoffs": "match de playoffs", "UA Cup": "match de coupe UA", "FriendlyCup": "match de coupe amicale",
                "Tournament": "match de tournoi", "WC": "match de sélection"}
SANS_FICHE = "vide : lignes automatiques, sans notre choix (skill hockeynation-aujourdhui, blocs 3 et 4)"
Q_PLAN = "select team_level, ordre, joueur, competence, coach, marge, age, note from gold.hn_training_plan order by team_level, ordre"
REQUETES = {"divers": Q_DIVERS, "scouts": Q_SCOUTS, "cibles": Q_CIBLES, "board": Q_BOARD, "details": me.Q_MATCHS,
            "jeux": Q_JEUX, "gardiens": me.Q_GARDIENS, "plan": Q_PLAN,
            "tous": me.Q_TOUS, "gardiens_tous": me.Q_GARDIENS_TOUS}  # 25/11 : registre sur tous les matchs en base

try:
    from zoneinfo import ZoneInfo
    PARIS = ZoneInfo("Europe/Paris")
except Exception:  # noqa: BLE001 - tzdata absent : heure d'hiver
    PARIS = dt.timezone(dt.timedelta(hours=1))


def vers_dt(x):
    """datetime naïf à l'heure de Paris depuis une date, un datetime ou une chaîne ISO ; None si vide."""
    if x in (None, ""):
        return None
    if isinstance(x, dt.datetime):
        d = x
    elif isinstance(x, dt.date):
        d = dt.datetime.combine(x, dt.time())
    else:
        d = dt.datetime.fromisoformat(str(x).replace("Z", "+00:00"))
    return d.astimezone(PARIS).replace(tzinfo=None) if d.tzinfo else d


def vers_date(x):
    d = vers_dt(x)
    return d.date() if d else None


def lignes(donnees, nom):
    d = donnees.get(nom)
    if not d:
        return []
    cols, rows = d
    return [dict(zip(cols, r)) for r in rows]


def jeux_de(donnees):
    """Matchs de nos équipes (requête « jeux »). 16/12 : un match de coupe UA porte le niveau de la compétition (UACUP) et un id
    d'équipe propre à la coupe ; `equipe` hors de EQUIPES prend alors l'équipe de notre nom (equipe_nom, silver.hn_my_teams) :
    Chomelix Cows = PRO, Ben Ahmed Donkey = FRM (sortaient « équipe inconnue » et décalaient les numéros FRM)."""
    out = lignes(donnees, "jeux")
    for j in out:
        if j.get("equipe") not in EQUIPES and j.get("equipe_nom") in EQUIPES:
            j["equipe"] = j["equipe_nom"]
    return out


def divers(donnees, k):
    """Objets de la requête « divers » pour la clé k. Le transport HTTPS de sql.py rend une cellule jsonb en chaîne JSON : on la relit."""
    return [json.loads(r["v"]) if isinstance(r["v"], str) else r["v"] for r in lignes(donnees, "divers") if r["k"] == k]


def programmes(donnees):
    """{équipe: {dernier_paris, age_h}} : dernière capture du programme de chaque équipe (route /team/:id/schedule, lue par
    silver.hn_games ; ligne « programme » de divers, 16/12)."""
    out = {}
    for p in divers(donnees, "programme"):
        eq = me.EQUIPES_ID.get(str(p.get("team_id")))
        if eq and (eq not in out or float(p.get("age_h") or 0) < float(out[eq].get("age_h") or 0)):
            out[eq] = p
    return out


def etat_exports(donnees):
    """Lignes « export » (gold.hn_exports_state). 16/12 : « Matchs (programme) » est aussi rempli par les programmes des 4 équipes
    du club (/team/:id/schedule, lus par silver.hn_games) ; la vue ne regarde que /club/:id/game-overview et redemandait les
    matchs exportés le jour même. Âge retenu : le plus jeune des deux, l'âge des programmes étant celui du plus vieux des 4."""
    etat = [dict(e) for e in divers(donnees, "export")]
    progs = programmes(donnees)
    if all(eq in progs for eq in EQUIPES_CLUB):
        vieux = max((progs[eq] for eq in EQUIPES_CLUB), key=lambda p: float(p.get("age_h") or 0))
        for e in etat:
            if str(e.get("ecran", "")).startswith("Matchs (programme)") and float(vieux.get("age_h") or 0) < float(e.get("age_h") or 0):
                e["dernier_paris"], e["age_h"] = vieux.get("dernier_paris"), vieux.get("age_h")
    return etat


def est_passe(j, jour):
    """Coup d'envoi il y a plus de 3 h (colonne passe de la requête « jeux ») ; sans la colonne : date d'avant `jour`."""
    p = j.get("passe")
    return bool(p) if p is not None else vers_date(j["scheduled_at"]) < jour


def etat_equipe(jeux, eq, jour):
    """(passés encore « à venir », terminés sans résultat, à venir) des matchs de `eq` cette saison (16/12)."""
    mes = [j for j in jeux if j.get("equipe") == eq and not j.get("my_result")]
    termines = [j for j in mes if j.get("status") == "ended"]
    perimes = [j for j in mes if j.get("status") != "ended" and est_passe(j, jour)]
    prochains = [j for j in mes if j.get("status") != "ended" and not est_passe(j, jour)]
    return perimes, termines, prochains


def de(nom):
    """« de PRO », « d'Islande »."""
    return ("d'" if nom[:1] in "AEIOUYaeiouy" else "de ") + nom


def releve(progs, eq):
    p = progs.get(eq)
    return f"programme relevé le {str(p['dernier_paris'])[:16].replace('T', ' ')}" if p else "programme jamais relevé"


def quand(j):
    d = vers_dt(j["scheduled_at"])
    return f"{d:%d/%m %H:%M}" if d else "?"


def heure_fait(ligne, jour):
    """Heure de Paris d'une ligne du registre « [HH:MM UTC] … », None sinon."""
    m = re.search(r"\[(\d{2}):(\d{2}) utc\]", ligne)
    if not m:
        return None
    utc = dt.datetime.combine(jour, dt.time(int(m.group(1)), int(m.group(2))), tzinfo=dt.timezone.utc)
    return utc.astimezone(PARIS).replace(tzinfo=None)


def derniere_ligne(fait, jour, themes, verbes):
    """Heure de la dernière ligne du registre qui cite un des thèmes et un des verbes ; None s'il n'y en a pas."""
    hs = [heure_fait(l, jour) for l in fait if any(t in l for t in themes) and any(v in l for v in verbes)]
    hs = [h for h in hs if h]
    return max(hs) if hs else None


def nom_norme(s):
    """Nom comparable : minuscules, espaces simples (03/12, nom d'une news contre nom d'une cible)."""
    return re.sub(r"\s+", " ", str(s or "")).strip().lower()


def news(donnees):
    """News du club depuis la veille (ligne « news » de divers), de la plus récente à la plus ancienne ; [] si la vue manque."""
    return sorted(divers(donnees, "news"), key=lambda n: str(n.get("quand") or ""), reverse=True)


def en_mots(texte):
    """Retire les numéros de règle et les codes de saison du texte rendu."""
    t = re.sub(r"\b[LC]-\d{3}\s*", "", str(texte))
    return re.sub(r"\bS27\b", "saison en cours", re.sub(r"\bS26\b", "saison précédente", t)).strip()


# ---------------------------------------------------------------- bloc 1 : exports

def rosters_hors_club(donnees, jeux, jour):
    """{équipe: {"jour": date du dernier Roster ou None}} des sélections, et de Huaraz Lamas s'il lui reste un match à jouer (30/12 : cette ligne
    était recopiée à la main depuis la sortie d'etat_equipes_hockeynation.py)."""
    vus = {me.EQUIPES_ID.get(str(r.get("team_id"))): r.get("dernier_paris") for r in divers(donnees, "roster_hors_club")}
    return {eq: {"jour": str(vus[eq])[:10] if vus[eq] else None} for eq in EQUIPES_HORS_CLUB
            if eq in vus and (eq != "HUA" or etat_equipe(jeux, eq, jour)[2])}


def releves_du_plan(donnees):
    """{route ou écran: date-heure de Paris} : dernier relevé de chaque écran que le plan peut demander."""
    res = {x["route"]: vers_dt(x["dernier"]) for x in divers(donnees, "releve")}
    if not res:
        return {}
    res.update({e["ecran"]: vers_dt(e["dernier_paris"]) for e in etat_exports(donnees) if e.get("dernier_paris")})
    res.update({f"Roster {ee.NOMS[eq]}": vers_dt(r["dernier_paris"]) for r in divers(donnees, "roster_hors_club")
                if r.get("dernier_paris") and (eq := me.EQUIPES_ID.get(str(r.get("team_id"))))})
    return res


def match_a_preparer(jeux, eq, jour):
    """26/12 : prochain match de `eq` encore saisissable, aujourd'hui ou demain ; None sinon."""
    ouverts = [j for j in etat_equipe(jeux, eq, jour)[2] if j.get("modifiable") is not False]
    cible = min(ouverts, key=lambda j: vers_dt(j["scheduled_at"]), default=None)
    return cible if cible and vers_date(cible["scheduled_at"]) <= jour + dt.timedelta(days=1) else None


def fiches_actives():
    """FICHES_TACTIQUE sans les nations, tant que leurs coachs ne sont pas choisis (30/12, utilisateur : « là je ne peux rien faire »)."""
    return [f for f in FICHES_TACTIQUE if f[0] not in ee.en_attente()]


def heures_limites(jeux, jour):
    """26/12 : « <équipe> : match à HH:MM, saisie avant HH:MM » (coup d'envoi − 1 h) des équipes à fiche qui jouent ce jour."""
    res = []
    for eq, nom, _ in fiches_actives():
        j = match_a_preparer(jeux, eq, jour)
        if j and vers_date(j["scheduled_at"]) == jour:
            d = vers_dt(j["scheduled_at"])
            res.append(f"⏰ {nom} : match à {d:%H:%M}, saisie avant {d - dt.timedelta(hours=1):%H:%M}")
    return res


def sans_resultat(eq, passes):
    """26/12 : les matchs passés sans résultat, nommés (équipe, date, adversaire)."""
    return " ; ".join(f"{NOMS[eq]} {quand(j)} contre {adversaire(j) or 'adversaire inconnu'}" for j in passes)


FIN_MATCH = dt.timedelta(hours=3)  # même seuil que la colonne `passe` de la requête « jeux »
MATCH_UTILE_J = 2                  # au-delà, un match de tournoi ne sert plus à préparer le suivant
EXPORTS_DE_MATCH_PRO = ("Roster", "Lineups PRO")  # 26/12 : sans match PRO à préparer, aucun usage le jour même

def avant_saison(donnees):
    """27/12 : [(écran, relevé, pourquoi)] relevés avant le jour 1 de la saison en cours, donc périmés (effectifs, coachs…)."""
    today = divers(donnees, "today")
    rosters = {r["team_level"]: r.get("dernier_paris") for r in divers(donnees, "roster_equipe")}
    if not today or not today[0].get("day1") or not rosters:
        return []
    jour1 = vers_date(today[0]["day1"])
    dates = {e["ecran"]: e.get("dernier_paris") for e in divers(donnees, "export")}
    dates["Free Agent Center"] = next((a.get("dernier_paris") for a in divers(donnees, "agents_libres")), None)
    ecrans = [(f"Roster {eq}", rosters.get(eq), "âge, montées, draftés, contrats") for eq in EQUIPES_CLUB]
    ecrans += [(u["ecran"], dates[u["ecran"]], u["pourquoi"])
               for u in fraicheur.config("hockeynation").get("nouvelle_saison") or [] if u["ecran"] in dates]
    return [(e, r, p) for e, r, p in ecrans if not r or vers_dt(r).date() < jour1]


def pages_de_match(donnees, jeux, jour, texte):
    """[(action, écran)] : la page d'un match fini, pas encore en base. 30/12 (utilisateur : « ça fait la 10e fois que tu demandes le programme de
    Huaraz ») : elle donne le résultat ET l'analyse, le programme n'est plus demandé pour un résultat. Une demande par match, jamais répétée.
    Rien pour un match pas terminé, un match dont le programme a déjà été relevé après la fin sans que le résultat y soit, un match de plus de
    MATCH_UTILE_J jours suivi d'un autre. Le programme n'accompagne la page que s'il ne reste aucun match à venir en base (prochain adversaire)."""
    progs, attente, res = programmes(donnees), ee.en_attente(), []
    fait_club = auj.deja(texte, "matchs", MOTS_FAIT)
    for eq in EQUIPES:
        if eq in attente or ds.huaraz_fait(texte, auj.deja, NOMS[eq]) or (fait_club and eq in EQUIPES_CLUB):
            continue
        finis = sorted((j for j in jeux if j.get("equipe") == eq and (j.get("my_result") or eq in EQUIPES_HORS_CLUB and (j.get("status") == "ended" or est_passe(j, jour)))),
                       key=lambda j: vers_dt(j["scheduled_at"]))
        for j in finis:
            fin, releve_ = vers_dt(j["scheduled_at"]) + FIN_MATCH, vers_dt((progs.get(eq) or {}).get("dernier_paris"))
            utile = j is finis[-1] or eq == "HUA" and (jour - vers_date(j["scheduled_at"])).days <= MATCH_UTILE_J
            if j.get("detail") or not utile or (not j.get("my_result") and releve_ and releve_ >= fin) or \
                    sv.deja_demande(donnees.get("suivi"), j["game_id"], donnees.get("maintenant"), donnees.get("temps")):
                continue
            nom = f"{NOMS[eq]} contre {adversaire(j) or 'adversaire inconnu'} ({vers_date(j['scheduled_at']):%d/%m})"
            puis = f", puis le programme {de(NOMS[eq])}" if eq in EQUIPES_HORS_CLUB and j is finis[-1] and not etat_equipe(jeux, eq, jour)[2] else ""
            res.append((f"Exporte la page du match {nom}{puis} : résultat et analyse", f"page du match {nom}{puis}"))
            donnees.setdefault("a_noter", {}).setdefault("demandes", {})[str(j["game_id"])] = nom
    return res


def bloc_exports(donnees, fait, jour, jeux):
    """[(priorité, action)], [export à faire aujourd'hui]. Un export du registre n'est jamais redemandé (H1)."""
    # 03/12 (moteur unique, étape 2) : âges des exports utiles lus par fraicheur.exports_utiles (hockeynation.yaml)
    # registre commun (aujourdhui.deja) : une ligne qui cite le mot et un verbe d'export
    texte = "\n".join(fait)
    actions, a_faire = fraicheur.exports_utiles("hockeynation", etat_exports(donnees), lambda mot: auj.deja(texte, mot, MOTS_FAIT),
                                                donnees.get("maintenant"))  # 23/12 : News parues à 09:00
    if not match_a_preparer(jeux, "PRO", jour):
        gardes = [(a, f) for a, f in zip(actions, a_faire) if f not in EXPORTS_DE_MATCH_PRO]
        actions, a_faire = [a for a, _ in gardes], [f for _, f in gardes]
    perimes = avant_saison(donnees)
    if perimes:  # 27/12 : la base fait foi, le registre n'exempte pas
        ecrans = {e for e, _, _ in perimes}
        gardes = [(a, f) for a, f in zip(actions, a_faire) if f not in ecrans and f != "Roster"]
        actions = [("🟥 URGENT", f"Exporte {e} (" + (f"relevé du {vers_dt(r):%d/%m %H:%M}, avant la nouvelle saison" if r else "jamais relevé") + f") — {p}")
                   for e, r, p in perimes] + [a for a, _ in gardes]
        a_faire = [e for e, _, _ in perimes] + [f for _, f in gardes]
    releves = releves_du_plan(donnees)  # 29/12 : début de saison, relevés du jour ; 30/12 : seulement ce qui sert encore
    for prio, action, ecran in ds.exports_du_jour(releves, next(iter(divers(donnees, "today")), {}), donnees.get("maintenant"), donnees.get("ouverts")):
        if not any(ecran in f for f in a_faire):
            actions, a_faire = [*actions, (prio, action)], [*a_faire, ecran]
    noms = " ; ".join(sans_resultat(eq, p) for eq in EQUIPES_CLUB if (p := etat_equipe(jeux, eq, jour)[0]))
    if noms:
        actions = [(prio, a + f" — sans résultat : {noms}" if f == "Matchs (programme)" else a)
                   for (prio, a), f in zip(actions, a_faire)]
    for action, ecran in pages_de_match(donnees, jeux, jour, texte):
        actions.append(("🟧 IMPORTANT", action))
        a_faire.append(ecran)
    training = {t["team_level"]: t for t in divers(donnees, "training")}
    change = derniere_ligne(fait, jour, ("entraînement", "entrainement", "training"), ("changé", "modifié", "saisi"))
    manque = [eq for eq in ("PRO", "FRM") if eq not in training]
    vieux = [eq for eq, t in training.items() if change and vers_dt(t["dernier"]) < change and eq in ("PRO", "FRM")]
    if (manque or vieux) and "Training (journal)" not in a_faire and not (auj.deja(texte, "training", MOTS_FAIT) and not change):
        actions.append(("🟧 IMPORTANT", "Exporte Training (journal d'entraînement plus vieux que le dernier changement : " + ", ".join(manque + vieux) + ")"))
        a_faire.append("Training")
    for ecran in ee.a_reexporter(rosters_hors_club(donnees, jeux, jour), jour) + (donnees.get("echanges_exports") or []):  # 30/12 : plus rien à ajouter à la main
        actions.append(("🟧 IMPORTANT", f"Exporte {ecran}"))
        a_faire.append(ecran)
    return actions, a_faire


def adversaire(j):
    return j["away"] if j.get("home_is_mine") else j["home"]


# ---------------------------------------------------------------- bloc 2 : scouts

def heure_scouts_declares(fait, jour):
    """Heure de la dernière déclaration « scouts faits / placés / lancés » du registre du jour ; « - 21:59 — … » (Paris) ou
    « [HH:MM UTC] » ; sans heure lisible = fin de journée. None sans déclaration."""
    heures = []
    for l in fait:
        if "scouts" in l and any(v in l for v in ("faits", "placés", "lancés")):
            m = re.match(r"\s*-?\s*(\d{1,2}):(\d{2})\b", l)
            h = dt.datetime.combine(jour, dt.time(int(m.group(1)), int(m.group(2)))) if m else heure_fait(l, jour)
            heures.append(h or dt.datetime.combine(jour, dt.time(23, 59)))
    return max(heures) if heures else None


JOUR_SCOUTING = 4  # première mission possible de la saison (skill hockeynation-draft-scouting, [G:Scouting])


def jour1_saison(donnees):
    today = divers(donnees, "today")
    return vers_date(today[0]["day1"]) if today and today[0].get("day1") else None


def scouting_a_preparer(donnees, jour):
    """28/12 (utilisateur : « quid du scouting, tu m'as rien demandé, c'est ultra important ») : ligne du bloc Scouts tant que la classe de
    draft de la saison n'est pas en base (les cibles lues sont celles de la classe d'avant, déjà draftée) ; None sinon."""
    jour1 = jour1_saison(donnees)
    classe = next((e for e in divers(donnees, "export") if e.get("ecran") == "Draft class"), None)
    if not jour1 or not jour or not classe or (classe.get("dernier_paris") and vers_dt(classe["dernier_paris"]).date() >= jour1):
        return None
    debut = jour1 + dt.timedelta(days=JOUR_SCOUTING - 1)
    vu = f"relevé du {vers_dt(classe['dernier_paris']):%d/%m}" if classe.get("dernier_paris") else "jamais relevée"
    quand_ = f"première mission le {debut:%d/%m} (jour {JOUR_SCOUTING})" if jour < debut else f"missions ouvertes depuis le {debut:%d/%m} : chaque jour sans mission est perdu"
    return (f"Scouts : {quand_}. Classe de draft de la saison pas en base ({vu}) : exporte Draft class (chaque ligue où nous avons un choix), "
            "Scouting staff et Scouting budget ; je te rends une cible par scout.")


JOURS_FICHE_SAISON = 35  # agents libres et coachs ouverts jours 1 à 35 : la fiche de saison sert à les choisir


def fiche_saison(donnees, jour, briefs=None):
    """28/12 (utilisateur : « en début de saison tu dois me faire une fiche avec les couleurs, et des projections N+1, N+2, N+3 ») : ligne du
    que-faire des 35 premiers jours ; lien si la fiche de la saison est écrite, sinon elle est due. None hors de cette période."""
    jour1 = jour1_saison(donnees)
    if not jour1 or not jour1 <= jour < jour1 + dt.timedelta(days=JOURS_FICHE_SAISON):
        return None
    dossier = Path(briefs) if briefs else Path(__file__).resolve().parent.parent / "outputs" / "hockeynation" / "briefs"
    fiches = fiches_saison(dossier, jour1)
    if fiches:
        return ("Fiche de saison (4 équipes en couleurs, trous des 3 saisons à venir) : "
                f"[fiche du {vers_date(fiches[-1].name[:10]):%d/%m}](https://github.com/RoJo69100/assistant-jeux/blob/main/outputs/hockeynation/briefs/{fiches[-1].name})")
    return "Fiche de saison : à venir, je la génère dès que les 4 Roster de la saison sont en base (`pipelines/projection_hockeynation.py`)"


def fiches_saison(dossier, jour1):
    """Fiches de la saison en cours, la plus récente en dernier."""
    return [f for f in sorted(Path(dossier).glob("*-projection-s*.md")) if f.name[:10] >= jour1.isoformat()]


def fiche_saison_due(donnees, jour, dossier):
    """28/12 (utilisateur : « j'aime bien cette fiche, on est tout le temps ça en début de saison ») : numéro de la saison si la fiche est à écrire
    depuis la base (jours 1 à 35, les 4 Roster relevés depuis le jour 1, et aucune fiche lue en base depuis 7 jours) ; None sinon."""
    jour1, today = jour1_saison(donnees), divers(donnees, "today")
    if not jour1 or not jour1 <= jour < jour1 + dt.timedelta(days=JOURS_FICHE_SAISON) or not today[0].get("season"):
        return None
    releves = {x["team_level"]: x.get("dernier_paris") for x in divers(donnees, "roster_equipe")}
    if any(not releves.get(e) or vers_dt(releves[e]).date() < jour1 for e in ("PRO", "FRM", "U21", "U17")):
        return None
    base_ = [f for f in fiches_saison(dossier, jour1) if projection.EN_BASE in f.read_text(encoding="utf-8")]
    if base_ and (jour - vers_date(base_[-1].name[:10])).days < 7:
        return None
    return int(re.sub(r"\D", "", str(today[0]["season"])))


def scouts_en_mission(donnees, fait, jour):
    """26/12 : scouts à qui rien n'est à redonner. Un scout est libre seulement s'il n'a aucune mission en base, ou si les News le
    disent « scouté » après le jour de sa mission et après une déclaration « scouts faits » du jour. Sans la vue : personne.
    28/12 : une mission d'avant le jour 1 est finie (la saison passée ferme le scouting au jour 63) : elle n'occupe plus personne."""
    jour1 = jour1_saison(donnees)
    missions = {m["scout"]: vers_date(m["day"]) for m in divers(donnees, "mission") if not jour1 or vers_date(m["day"]) >= jour1}
    if not missions:
        return []
    declare = max(filter(None, (heure_scouts_declares(fait, jour), donnees.get("scouts_declares"))), default=None)  # 01/01 : la veille compte
    libres = set()
    for n in news(donnees):
        s, q = n.get("scout"), vers_dt(n.get("quand"))
        if n.get("type") == "scoute" and s in missions and q and q.date() > missions[s] and not (declare and q <= declare):
            libres.add(s)
    return sorted(set(missions) - libres)


def ligne_en_mission(noms):
    return [f"En mission, rien à placer : {', '.join(noms)}", ""] if noms else []

def noms_prioritaires(listes, par_ligue=30):
    """Noms normalisés des cibles de draft à scouter d'abord (23/12) : conformes aux talents non vus, meilleur score d'abord.
    listes = une sortie de draft_score_hockeynation.lignes_de par ligue ; 30 par ligue (seuil fixé par Claude, à valider)."""
    res = []
    for lg in listes:
        res += sorted((l for l in lg if l[6] == "non vus" and not l[7]), key=lambda l: l[0], reverse=True)[:par_ligue]
    return [nom_norme(l[2]) for l in sorted(res, key=lambda l: l[0], reverse=True)]


def lire_priorite():
    import draft_score_hockeynation as ds
    d = ds.lire()
    return noms_prioritaires([ds.lignes_de(d["classes"][ligue], d["effectif"]) for ligue in d["choix"]])


def tous_les_scouts(donnees, fait, jour=None):
    """30/12 (utilisateur : « tu m'as dit des choses différentes sur les scouts, sois cohérent ») : [{scout, reste, cibles}], la seule liste des scouts.
    reste : None s'il est libre, sinon les jours de mission qui restent (0 : fin pas lue). cibles : joueurs jamais vus, dans l'ordre : ceux de nos
    choix de draft (donnees["priorite"]), puis poste + nation, poste, nation ; un joueur n'est donné qu'à un scout, les scouts libres d'abord."""
    retires = {nom_norme(d.get("name", "")) for d in divers(donnees, "declare")}
    retires |= {nom_norme(n.get("joueur")) for n in news(donnees) if n.get("type") == "scoute" and n.get("joueur")}  # 03/12 : News
    for l in fait:
        m = re.search(r"\]\s*(.+?)\s+déjà scouté", l)
        if m:
            retires.add(m.group(1).strip())
    cibles, prio = lignes(donnees, "cibles"), {nom: i for i, nom in enumerate(donnees.get("priorite") or [])}
    partis, missions = set(scouts_en_mission(donnees, fait, jour)), {m["scout"]: m for m in divers(donnees, "mission")}
    noms = [s["scout"] for s in lignes(donnees, "scouts")] or sorted({c["scout"] for c in cibles} | partis)
    pris, par = set(), {}
    for s in sorted(noms, key=lambda s: s in partis):
        cands = [c for c in cibles if c["scout"] == s and not c.get("rapports") and nom_norme(c["joueur"]) not in pris
                 and not any(x and (x in nom_norme(c["joueur"]) or nom_norme(c["joueur"]) in x) for x in retires)]
        cands.sort(key=lambda c: (prio.get(nom_norme(c["joueur"]), len(prio)), CATEGORIES_SCOUT.get(c["categorie"], 9), c["rang"]))
        pris |= {nom_norme(c["joueur"]) for c in cands[:1]}
        m, reste = missions.get(s) or {}, None
        if s in partis:
            reste = max(0, m["reste"] - (jour - vers_date(m["day"])).days) if m.get("reste") is not None and m.get("day") and jour else 0
        par[s] = {"scout": s, "reste": reste, "cibles": cands}
    return [par[s] for s in noms]


def bloc_scouts(donnees, fait, jour=None):
    """[(scout, cible, poste, nation, catégorie, rapports, suivante)] des scouts libres ; « déjà scouté » retiré (H2)."""
    res = []
    for x in tous_les_scouts(donnees, fait, jour):
        if x["reste"] is not None:
            continue
        c = x["cibles"][0] if x["cibles"] else None
        suivante = cible_dite(x["cibles"][1]) if len(x["cibles"]) > 1 else "plus de cible"
        res.append((x["scout"], cible_dite(c), c["poste"], c["nation"], c["categorie"], c["rapports"] or 0, suivante) if c else
                   (x["scout"], "aucune cible sans rapport", "", "", "", "", suivante))
    return res


def cible_dite(c):
    return f"n° {c['rang']} {c['joueur']}"


def tableau_scouts(liste):
    """Tableau de la fiche : tous les scouts, où en est chacun, puis ses 3 joueurs suivants."""
    if not any(x["cibles"] or x["reste"] is not None for x in liste):
        return []
    dit = lambda n: "libre" if n is None else "fin pas lue" if not n else f"encore {n} jour{'s' if n > 1 else ''}"  # noqa: E731
    rangs = []
    for x in liste:
        c, libre = x["cibles"], x["reste"] is None
        rangs.append((x["scout"], dit(x["reste"]), (cible_dite(c[0]) if c else "plus personne à voir") if libre else "—", c[0]["poste"] if libre and c else "",
                      ", ".join(map(cible_dite, c[1:4] if libre else c[:3])) or "—"))
    return table(["Scout", "Mission", "À placer", "Poste", "Ensuite"], rangs) + ["", "Ordre : les joueurs que tes choix de draft peuvent prendre, au poste et au pays du scout.", ""]


# ---------------------------------------------------------------- un seul effectif : arrivées, « en trop », contrôle

def accorder(donnees, jour):
    """30/12 (utilisateur : « en trop ? Arnold ? pourtant il est dans la lineup » ; « tu ne parles pas de Jóhannesson ») : {lignes, bouger, trop, joueurs,
    jouent} depuis UN effectif (donnees["joueurs"]) et la composition PRO proposée. Le plan d'entraînement est rangé dans l'équipe où chacun doit être.
    None sans effectif lu : rien n'est affirmé."""
    joueurs = donnees.get("joueurs")
    if not joueurs:
        return None
    arrives, plus = sv.arrivees(joueurs, donnees.get("connus"), donnees.get("suivi"), jour), ()
    jouent, (date, ancienne) = sv.alignes((donnees.get("fiches") or {}).get("PRO")), donnees.get("fiche_pro") or (None, None)
    if jouent is None and ancienne and date >= max((a["depuis"] for a in arrives), default=""):  # une fiche d'avant une arrivée ne connaît pas ce joueur
        jouent = sv.alignes(ancienne)
        if any(not any(j["equipe"] == "PRO" and sv.meme(j["nom"], n) for j in joueurs) for n in jouent or ()):  # un aligné est parti depuis : plus bonne
            jouent = None
    if jouent is None and donnees.get("annees"):
        plus = [j["nom"] for j in donnees["annees"][0]["en_plus"]["PRO"]]
    dites, bouger = sv.lignes_arrivees(arrives, joueurs, jouent, plus, jour)
    donnees["plan_accorde"] = sv.deplacer(lignes(donnees, "plan"), joueurs, bouger)
    donnees.setdefault("a_noter", {})["arrivees"] = arrives
    return {"lignes": dites, "bouger": bouger, "jouent": jouent, "joueurs": joueurs, "trop": sv.phrase_en_trop(joueurs, jouent, bouger, (donnees.get("suivi") or {}).get("restent")) if jouent else []}


def bloc_news(donnees):
    """[(quand Paris, type en mots, joueur ou coach, détail)] des News du club depuis la veille (03/12)."""
    res = []
    for n in news(donnees):
        t = n.get("type")
        if t == "scoute":
            detail = ", ".join(x for x in (n.get("ligue"), f"par {n['scout']}" if n.get("scout") else None) if x)
        elif n.get("competence"):
            detail = f"{n['competence']} niveau {n.get('niveau', '?')}"
        else:
            detail = ""
        q = vers_dt(n.get("quand"))
        res.append((q.strftime("%d/%m %H:%M") if q else "?", TYPES_NEWS.get(t, t), n.get("joueur") or n.get("coach") or "", detail))
    return res


# ---------------------------------------------------------------- bloc 3 : matchs joués

def analyse_depuis(learnings, repli):
    """Date du dernier match analysé (en-tête de learnings.md) ; repli si absente."""
    m = re.search(r"Dernier match analysé\s*:\s*(\d{4}-\d{2}-\d{2})", learnings or "")
    return dt.date.fromisoformat(m.group(1)) if m else repli


def depuis_defaut(learnings, jour, base=BASE):
    """Matchs à lire : après la veille du dernier passage (fait-*.md ou aujourdhui-*.md d'avant `jour`) ou après le dernier
    match analysé de learnings.md, la plus récente des deux ; repli J-2. 30/11 : learnings.md arrêté au 04/11 faisait
    remonter 100 matchs."""
    passages = [dt.date.fromisoformat(m.group(1)) for f in Path(base).glob("*.md")
                if (m := re.fullmatch(r"(?:fait|aujourdhui)-(\d{4}-\d{2}-\d{2})\.md", f.name))]
    passages = [d for d in passages if d < jour]
    cands = [d for d in (analyse_depuis(learnings, None), max(passages) - dt.timedelta(days=1) if passages else None) if d]
    return max(cands) if cands else jour - dt.timedelta(days=2)


# 03/12 (moteur unique, étape 3) : moyennes, juge_match et regles_du_match sont dans pipelines/rapport_match_hockeynation.py
# (rapport par match PRO en fichier) ; le bloc 3 lit les mêmes fonctions (rmh.juger).


def bloc_matchs(donnees, jour, depuis, debut_saison, par_match=None):
    """(lignes du tableau des matchs, lignes des défaites, lignes du registre, alerte matchs sans équipe).
    par_match (03/12) : dict rempli {game_id: {equipe, jour, ligne, defaite, scheduled_at}} pour les rapports de match."""
    jeux = jeux_de(donnees)
    details = {d["game_id"]: d for d in lignes(donnees, "details")}
    gardiens = {}
    for g in lignes(donnees, "gardiens"):
        if g["tirs"] is not None and g["tirs"] > gardiens.get(g["game_id"], {"tirs": -1})["tirs"]:
            gardiens[g["game_id"]] = g
    # 25/11 (consigne de l'utilisateur) : comparaison sur TOUS les matchs de l'équipe en base (toutes saisons, tous types),
    # plus seulement la ligue de la saison en cours.
    eq_de = {str(j["game_id"]): j["equipe"] for j in jeux}
    saison = {eq: [] for eq in EQUIPES}
    for gid, d in details.items():
        eq = eq_de.get(str(gid)) or d.get("team_level")
        if eq in saison and d.get("my_result"):
            saison[eq].append(dict(d))
    saison_ligue = {eq: [m for m in ms if m["game_type"] == "League" and vers_date(m["jour"]) >= debut_saison] for eq, ms in saison.items()}
    rangs, amicaux = {}, {}
    for eq in EQUIPES:
        for gt in {j["game_type"] for j in jeux if j["equipe"] == eq and j["game_type"] != "Friendly"}:
            for k, j in enumerate([j for j in jeux if j["equipe"] == eq and j["game_type"] == gt], 1):
                rangs[j["game_id"]] = k
    for k, j in enumerate([j for j in jeux if j["game_type"] == "Friendly" and (j["home_is_mine"] is not None) and j["equipe"] in EQUIPES], 1):
        amicaux[j["game_id"]] = k
    tableau, defaites, inconnus = [], [], []
    for j in jeux:
        if not j.get("my_result") and j.get("equipe") in EQUIPES:
            continue
        eq = j.get("equipe")
        jouee = bool(j.get("my_result"))
        if eq not in EQUIPES:  # jamais ignoré : ligne « équipe inconnue » (H3)
            if jouee:
                inconnus.append(j)
            continue
        if vers_date(j["scheduled_at"]) <= depuis:
            continue
        d = details.get(j["game_id"])
        etiquette = eq + (" — expérience sans notre choix" if eq in ("FRM", "U21", "U17") else "")
        numero = (f"amical n° {amicaux.get(j['game_id'], '?')}" if j["game_type"] == "Friendly" else f"{COMPETITIONS.get(j['game_type'], 'match de ' + str(j['game_type']))} n° {rangs.get(j['game_id'], '?')}") + f" du {vers_date(j['scheduled_at'])} contre {adversaire(j)}"
        res = "Victoire" if j["my_result"] == "W" else "Défaite"
        if not d:
            tableau.append((etiquette, numero, res, "détail absent : exporte la page du match", "aucune règle concernée"))
            continue
        d = dict(d)
        pool = [m for m in saison[eq] if m["game_id"] != j["game_id"]]
        merite, regles, defaite = rmh.juger(j, d, pool, gardiens, saison_ligue[eq] or saison[eq])
        tableau.append((etiquette, numero, res, merite, regles))
        if defaite:
            defaites.append((etiquette, numero) + defaite)
        if par_match is not None:
            par_match[j["game_id"]] = {"equipe": eq, "jour": str(vers_date(j["scheduled_at"])), "scheduled_at": str(j["scheduled_at"]),
                                       "ligne": tableau[-1], "defaite": defaites[-1] if defaite else None}
    for j in inconnus:
        tableau.append(("équipe inconnue", f"match du {vers_date(j['scheduled_at'])}, {j['home']} contre {j['away']}", "Victoire" if j["my_result"] == "W" else "Défaite", "indéterminé : équipe inconnue, aucune comparaison", "aucune règle concernée"))
    # Registre : tous les matchs en base, toutes équipes, toutes saisons, autres clubs inclus (deux observations par match, 25/11).
    tous = [dict(d) for d in lignes(donnees, "tous")]
    registre = [f"{en_mots(r['regle'])} : {r['verdict']} (n = {r['n']} sur {len(tous)} équipes-matchs ; {r['mesure']})" for r in
                me.evaluer(tous, lignes(donnees, "gardiens_tous"), [], {}, complet=False, tous_types=True, propres=False)
                if re.match(r"L-0(01|02|04|06)", r["regle"])]
    return tableau, defaites, [en_mots(x) for x in registre], bool(inconnus)


# ---------------------------------------------------------------- bloc 4 : tactique PRO si déclenchée

def declencheurs(donnees, fait, jour, jeux):
    """Motifs qui déclenchent la tactique PRO (H4) ; liste vide = bloc absent."""
    motifs = []
    etat = {e["ecran"]: e for e in etat_exports(donnees)}
    lineups = vers_dt(etat.get("Lineups PRO", {}).get("dernier_paris"))
    change = derniere_ligne(fait, jour, ("lineup",), ("changée", "modifiée", "changement"))
    if lineups and change and lineups < change:
        motifs.append(f"la lineup exportée ({lineups:%H:%M}) est plus vieille que le dernier changement ({change:%H:%M})")
    # (b) case vide, hors poste, joueur parti : « cases différentes de la cible » n'en est pas un (c'est un écart à saisir)
    hors = [c for c in divers(donnees, "controle") if str(c.get("etat")) != "ok" and re.search(r"introuvable|hors poste|même joueur|vide|parti", str(c.get("controle")))]
    cases = divers(donnees, "case")
    if hors or cases:
        motifs.append(f"{len(cases)} case(s) de la lineup en défaut" + (" ; contrôles : " + ", ".join(str(c.get("controle")) for c in hors) if hors else ""))
    import hockeynation_mesures as hm  # 03/12 : conseils ouverts à échéance (outputs/hockeynation/conseils.yaml)
    for cid, reglage, n, debut in hm.a_echeance(charger_conseils(), jeux):
        motifs.append(f"conseil arrivé à échéance : {cid} {reglage} ({n} matchs joués depuis le {debut})")
    for eq in EQUIPES:
        dern = [j["my_result"] for j in jeux if j["equipe"] == eq and j["game_type"] == "League" and j["my_result"]][-2:]
        if dern == ["L", "L"]:
            motifs.append(f"deux défaites de suite en ligue pour {eq}")
    if any(("nouveau joueur" in l or "monté" in l or "signé" in l) for l in fait):
        motifs.append("nouveau joueur signalé dans le registre du jour")
    return motifs


# ---------------------------------------------------------------- bloc 5 : entraînement

def bloc_entrainement(donnees):
    """{équipe: [(ordre, joueur, compétence, coach)]} lu dans le plan ; sans compétence ouverte = fin de liste, sans proposition (H5)."""
    res = {eq: [] for eq in EQUIPES_CLUB}
    # 03/12 : une compétence passée au maximum dans les News depuis la veille n'est plus à entraîner (le Roster peut être plus vieux)
    maxees = [(nom_norme(n.get("joueur")), CODES_COMPETENCE.get(n.get("competence")), n.get("competence"), vers_dt(n.get("quand")))
              for n in news(donnees) if n.get("type") == "competence_max"]
    for r in donnees.get("plan_accorde") or lignes(donnees, "plan"):  # 30/12 : chacun dans l'équipe où il doit être (accorder)
        ouverte = r.get("competence") not in (None, "") and "plafonn" not in str(r["competence"]).lower()
        comp = r["competence"] if ouverte else "aucune compétence ouverte"
        nom = nom_norme(r["joueur"])
        m = next((x for x in maxees if ouverte and x[1] == r["competence"] and (x[0] == nom or x[0].endswith(" " + nom))), None)
        if m:
            comp = f"⚠ {m[2]} au maximum (news du {m[3]:%d/%m}) : choisis une autre compétence" if m[3] else f"⚠ {m[2]} au maximum (news) : choisis une autre compétence"
        res.setdefault(r["team_level"], []).append((r["ordre"] if r.get("ordre") is not None else "fin de liste", r["joueur"],
                                                    comp, (r.get("coach") or "") if ouverte else ""))
    return res


def saisie_entrainement(donnees, eq):
    """(relevé, noms dans l'ordre saisi, {nom: compétence réglée} ou None si l'écran des réglages n'est pas en base) ; None sans relevé de l'ordre."""
    ordre = next((s for s in divers(donnees, "saisi_ordre") if s["team_level"] == eq), None)
    reglage = next((s for s in divers(donnees, "saisi_reglage") if s["team_level"] == eq), None)
    if not ordre:
        return None
    return vers_dt(ordre["releve"]), ordre["noms"] or [], {nom_norme(k): v for k, v in (reglage.get("reglage") or {}).items()} if reglage else None


PAS_CLASSE, PAS_REGLE, SANS_OUVERTE = "pas classé", "pas réglée", "aucune compétence ouverte"


def ecarts_entrainement(donnees, plan):
    """26/12 : {équipe: (relevé, [(quoi, saisi en jeu, à mettre)])} du plan contre ce qui est saisi (ordre de choix ; compétence : `trainingOn`,
    PRO et FRM). Une équipe sans relevé est absente : son plan reste à vérifier en entier. 30/12 (utilisateur : « il manque Arhosuo, van Hoorn et
    Krenn ») : l'ordre couvre tout l'effectif, même plus long que celui du jeu ; un joueur arrivé, sans réglage, a sa ligne lui aussi."""
    res = {}
    for eq in EQUIPES_CLUB:
        if not plan.get(eq) or not (saisi := saisie_entrainement(donnees, eq)):
            continue
        releve_jeu, noms, reg = saisi
        cible = [j for rang, j, _, _ in plan[eq] if rang != "fin de liste"]
        ecarts = [(f"Rang {i}", noms[i - 1] if i <= len(noms) else PAS_CLASSE, voulu) for i, voulu in enumerate(cible, 1)
                  if i > len(noms) or nom_norme(noms[i - 1]) != nom_norme(voulu)]
        for _, joueur, comp, _coach in plan[eq] if eq in ("PRO", "FRM") and reg else ():
            actuel = reg.get(nom_norme(joueur), PAS_REGLE)
            if comp != SANS_OUVERTE and actuel != comp:
                ecarts.append((f"Compétence de {joueur}", actuel, comp))
        dit = (donnees.get("entrainement_fait") or {}).get(eq)
        res[eq] = (releve_jeu, [] if dit and dit > releve_jeu else ecarts)  # déclaré saisi après le relevé : fait
    return res


def ordre_complet(donnees, eq, rangs):
    """30/12 (utilisateur : « même si Jasiński ne change pas, il faut le mettre ») : tableau de toute l'équipe, dans l'ordre à saisir ; 🔁 = à changer."""
    _, noms, reg = saisie_entrainement(donnees, eq) or (None, [], None)
    place, regle = {nom_norme(n): i for i, n in enumerate(noms, 1)}, eq in ("PRO", "FRM")
    out = []
    for i, (rang, joueur, comp, _coach) in enumerate(rangs, 1):
        fin, k = rang == "fin de liste", place.get(nom_norme(joueur))
        actuel = (reg or {}).get(nom_norme(joueur), PAS_REGLE)
        change = not fin and (k != i or regle and reg and comp not in (SANS_OUVERTE, actuel))
        jeu = (f"rang {k}" if k else PAS_CLASSE) + (f", {actuel}" if regle and reg else "")
        out.append((("🔁 " if change else "") + str("à la fin" if fin else i), joueur, *((comp,) if regle else ()), jeu))
    return table(["Rang", "Joueur", *(("Compétence",) if regle else ()), "Dans le jeu"], out)


def saisie_fiche(eq, nom, chemin, texte, pages):
    """28/12 (utilisateur) : (phrase, tableau) de la fiche du jour : cases à changer (qui sort, qui entre, gain) ou pourquoi rien ne change,
    avec le lien de la page publiée (cases en rouge) et celui de la fiche."""
    page = pages.get(eq) or {}
    lien = f"[{page['titre']}]({page['url']}) · fiche {liens.md(chemin)}" if page.get("empreinte") == ft.empreinte(texte) else f"fiche {liens.md(chemin)}"
    dit = ft.bilan(texte)
    if rien_a_saisir(texte):
        return f"Rien à changer : la lineup exportée est celle de la {lien}" + (f". {dit}" if dit else ""), []
    cases = ft.cases_changees(texte)
    return f"Saisis la lineup {nom} : {lien}" + (f". {dit}" if dit else ""), table(["Case", "Sort", "Entre", "Gain"], cases) if cases else []


def rien_a_saisir(fiche):
    """26/12 : fiche comparée à la lineup exportée et aucune case marquée à changer."""
    return "Lineup A lue dans l'export Lineups" in fiche and not any(l.startswith("|") and "🔁" in l for l in fiche.splitlines())


# ---------------------------------------------------------------- rendu

def table(entetes, rows):
    out = ["| " + " | ".join(entetes) + " |", "|" + "---|" * len(entetes)]
    return out + ["| " + " | ".join(str(c).replace("|", "/") for c in r) + " |" for r in rows]


def scouts_vide(donnees):
    """Ligne « Scouts — vide : <cause> » quand le bloc 2 n'a aucune ligne (16/12 : jamais effacé en silence)."""
    e = next((x for x in etat_exports(donnees) if str(x.get("ecran", "")).startswith("Scouting staff")), None)
    rel = f"Scouting staff relevé le {str(e['dernier_paris'])[:16].replace('T', ' ')}" if e else "Scouting staff jamais relevé"
    return f"Scouts — vide : aucun scout dans gold.hn_scout_liste ni cible dans gold.hn_scout_targets ({rel})"


def couverture(donnees, jour, depuis, jeux, matchs, porte, motifs):
    """16/12 (point 7) : [(équipe, matchs, fiche tactique)] pour nos 7 équipes, chaque case avec son contenu ou « vide : <cause> »
    (cause = une donnée : relevé du programme, aucun match prévu, lignes automatiques…), et {eq: match} des fiches à générer
    (prochain match aujourd'hui ou demain, ou déclencheur PRO)."""
    progs = programmes(donnees)
    fiches = {eq: suffixe for eq, _, suffixe in FICHES_TACTIQUE}
    rows, a_generer = [], {}
    for eq in EQUIPES:
        perimes, termines, prochains = etat_equipe(jeux, eq, jour)
        joues = [m for m in matchs if str(m[0]).split(" — ")[0] == eq]
        proch = prochains[0] if prochains else None
        txt_proch = f"prochain le {quand(proch)} contre {adversaire(proch) or 'adversaire inconnu'}" if proch else "aucun match à venir en base"
        notes = ([f"{len(perimes)} passé(s) sans résultat (encore « à venir ») depuis le {quand(perimes[0])}, {releve(progs, eq)}"] if perimes else []) + \
                ([f"{len(termines)} terminé(s) sans résultat en base (le programme ne donne pas le score)"] if termines else [])
        if joues:
            v = sum(1 for m in joues if m[2] == "Victoire")
            cell = f"{len(joues)} joué(s) depuis le {depuis:%d/%m} ({v} V, {len(joues) - v} D) ; " + " ; ".join([txt_proch] + notes)
        elif notes:
            cell = "vide : " + " ; ".join(notes + [txt_proch])
        elif not [j for j in jeux if j.get("equipe") == eq]:
            cell = f"vide : aucun match en base cette saison ({releve(progs, eq)})"
        else:
            cell = f"vide : aucun match joué depuis le {depuis:%d/%m} ; {txt_proch}"
        if eq not in fiches:
            fiche = SANS_FICHE
        elif eq in ee.en_attente():
            fiche = "vide : coachs des nations pas encore choisis"
        else:
            chemin = f"outputs/hockeynation/briefs/{jour}-tactique-{fiches[eq]}.md"
            cible = next((j for j in prochains if j.get('modifiable') is not False), None)  # verrouillé = trop tard
            proche = cible is not None and vers_date(cible['scheduled_at']) <= jour + dt.timedelta(days=1)
            if eq == "PRO" and porte:
                fiche = "vide : porte de fraîcheur fermée (" + ", ".join(p[0] for p in porte) + " au-delà du seuil, Étape 0)"
            elif (RACINE / chemin).exists():
                fiche = f"fiche du jour : {liens.md(chemin)}"
            elif proche or (eq == "PRO" and motifs and cible):
                fiche = f"à générer : " + (f"match le {quand(cible)}" if proche else "déclencheur PRO") + " (ligne Tactique du temps 2)"
                a_generer[eq] = cible
            elif cible:
                fiche = f"vide : prochain match le {quand(cible)}, après demain"
            elif proch:
                fiche = f"vide : match du {quand(proch)} déjà verrouillé (coup d'envoi − 1 h), aucun autre à venir en base"
            else:
                fiche = "vide : aucun match à venir en base"
        rows.append((NOMS[eq], cell, fiche))
    return rows, a_generer


def plan_du_jour(donnees, jour, fait, learnings="", depuis=None):
    """Calcule les deux temps. Renvoie {'temps1', 'temps2', 'a_faire', 'inconnus'} (textes déjà rendus)."""
    jeux = jeux_de(donnees)
    today = divers(donnees, "today")
    debut_saison = vers_date(today[0]["day1"]) if today and today[0].get("day1") else dt.date(2026, 10, 25)
    depuis = depuis or analyse_depuis(learnings, jour - dt.timedelta(days=2))
    actions1, a_faire = bloc_exports(donnees, fait, jour, jeux)
    accord = accorder(donnees, jour)  # 30/12 : avant l'entraînement, qui lit le même effectif
    preparer = scouting_a_preparer(donnees, jour)  # 28/12 : classe de la saison absente = aucune cible, l'export est demandé
    scouts = [] if preparer else bloc_scouts(donnees, fait, jour)
    occupes = scouts_en_mission(donnees, fait, jour)
    absents = preparer or scouts_vide(donnees)
    sans_scout = [] if occupes and not preparer else [absents, ""]
    par_match = {}  # 03/12 : rapports de match PRO (rapport_match_hockeynation.ecrire)
    matchs, defaites, registre, inconnus = bloc_matchs(donnees, jour, depuis, debut_saison, par_match)
    cap = divers(donnees, "cap")
    urgent = [("🟥 URGENT", "Finances", f"Plafond salarial négatif ({cap[0]['cap_space']:,} $) : −30 % en match tant qu'il l'est".replace(",", " "))] if cap and cap[0].get("cap_space", 0) < 0 else []
    jour_saison = today[0].get("season_day") if today else "?"
    t1 = [f"# Hockey Nation — temps 1 : Lire (jour de saison {jour_saison}, {jour})", ""]
    if urgent:
        t1 += table(["Priorité", "Catégorie", "Action"], urgent) + [""]
    capture = divers(donnees, "capture")   # brique collecte (migration 077)
    limites = heures_limites(jeux, jour)
    for limite in limites:
        t1 += [limite, ""]
    t1 += ([capture[0]["ligne"], ""] if capture else [])
    base = divers(donnees, "base")   # brique base (migration 078)
    t1 += ([base[0]["ligne"], ""] if base else [])
    t1 += ["## 1. Exports", ""]
    t1 += table(["Priorité", "Catégorie", "Action"], [(p, "Export", a) for p, a in actions1]) + [""] if actions1 else ["Aucun export au-delà de son seuil.", ""]
    t1 += ["## 2. Scouts", ""] + (table(["Scout", "Cible", "Poste", "Nation", "Catégorie", "Rapports", "Suivante"], scouts) + [""] if scouts else sans_scout) + ligne_en_mission(occupes)
    nouvelles = bloc_news(donnees)   # 03/12 : News du club (scoutés retirés des cibles ci-dessus)
    if nouvelles:
        t1 += ["News depuis hier (joueurs scoutés retirés des cibles) :", ""] + table(["Quand", "Quoi", "Qui", "Détail"], nouvelles) + [""]
    motifs = declencheurs(donnees, fait, jour, jeux)
    # 03/12 (moteur unique, étape 2) : porte commune ; la base fait foi, pas le registre (30/11) ; vue en délai ≠ absente (01/12)
    porte = fraicheur.perimes("hockeynation", "tactique_pro", etat_exports(donnees), lisible=bool(donnees.get("divers")))
    if not match_a_preparer(jeux, "PRO", jour):
        porte = []
    cases, a_generer = couverture(donnees, jour, depuis, jeux, matchs, porte, motifs)   # 16/12 : aucun bloc vide en silence
    entetes_cases = ["Équipe", f"Matchs (depuis le {depuis:%d/%m})", "Fiche tactique"]
    t1 += ["## 3. Matchs joués de nos 7 équipes", ""] + table(entetes_cases, cases) + [""]
    t1 += table(["Équipe", "Match", "Résultat", "Mérité ou non", "Règle du registre"], matchs) + [""] if matchs else ["Aucun match joué depuis le dernier passage.", ""]
    if defaites:
        t1 += table(["Équipe", "Match perdu", "Échelle", "Pouvait-on gagner", "Changer la structure"], defaites) + [""]
    t1 += (["Registre du Match Engine :"] + [f"- {r}" for r in registre] + [""]) if registre else []
    t1 += ["Dis « actions » pour passer au temps 2.", "Exports à faire aujourd'hui : " + (" ; ".join(a_faire) if a_faire else "aucun")]
    plan = bloc_entrainement(donnees)
    acts = list(urgent)
    cases_jour = {}  # 28/12 : cases à changer par équipe
    fiches_jour = {}  # 26/12 : texte de la fiche par équipe, pour le plan court
    # 25/11 : une ligne Tactique par équipe à fiche (PRO, Islande, Islande U21, Huaraz), chacune avec le lien complet de sa fiche sur main
    # 16/12 : aussi quand l'équipe joue aujourd'hui ou demain sans fiche du jour (skill : fiche « dans tous les cas » pour ces 4 équipes)
    for eq, nom, suffixe in fiches_actives():
        if eq == "PRO" and not etat_equipe(jeux, "PRO", jour)[2]:  # 26/12 : aucun match PRO à venir, rien à saisir
            continue
        if eq == "PRO" and porte:   # étape 0 : aucune saisie de lineup PRO sur des exports trop vieux
            continue
        chemin = f"outputs/hockeynation/briefs/{jour}-tactique-{suffixe}.md"
        if not (RACINE / chemin).exists() and eq not in a_generer:  # sans fiche du jour, sans match proche ni déclencheur : case « vide »
            continue
        texte_fiche = (donnees.get("fiches") or {}).get(eq) or ((RACINE / chemin).read_text(encoding="utf-8") if (RACINE / chemin).exists() else None)
        if texte_fiche:
            fiches_jour[eq], cases_jour[eq] = saisie_fiche(eq, nom, chemin, texte_fiche, donnees.get("pages") or {})
            if rien_a_saisir(texte_fiche):
                continue
        else:  # 22/12 (utilisateur : « je ne génère rien, moi ») : ni commande, ni lien vers une fiche absente
            fiches_jour[eq] = f"Fiche {nom} à venir : je la génère et je te donne le lien, rien à lancer" + \
                (" : " + " ; ".join(motifs) if eq == "PRO" and motifs else "")
        acts.append(("🟧 IMPORTANT", "Tactique", fiches_jour[eq]))
    attente = [e.split()[1] for e, _, _ in avant_saison(donnees) if e.startswith("Roster ")]
    plan = {eq: v for eq, v in plan.items() if eq not in attente}  # 27/12 : jamais d'entraînement sur l'effectif d'avant
    saisi = ecarts_entrainement(donnees, plan)
    attend = donnees.get("mouvements_en_attente")  # 28/12 (utilisateur) : entraînement après les changements d'équipe
    gel = gel_entrainement(donnees)  # 30/12 : aussi quand un joueur est en route d'une de nos équipes à une autre
    plan, saisi = {k: v for k, v in plan.items() if k not in gel}, {k: v for k, v in saisi.items() if k not in gel}
    for eq in EQUIPES_CLUB:
        if eq in saisi:
            if saisi[eq][1]:
                acts.append(("🟧 IMPORTANT", "Entraînement", f"Change l'entraînement {eq} : {cases_dites(donnees, eq, plan, saisi)}, tableau ci-dessous"))
        elif plan.get(eq):
            acts.append(("🟧 IMPORTANT", "Entraînement", f"Vérifie et ressaisis l'ordre de choix {eq} ({len(plan[eq])} joueurs, tableau ci-dessous)"))
    ordre = {"🟥 URGENT": 0, "🟧 IMPORTANT": 1, "🟩 SUIVI": 2}
    acts.sort(key=lambda a: ordre[a[0]])
    t2 = [f"# Hockey Nation — temps 2 : Agir ({jour})", ""]
    if porte:
        t2 += fraicheur.etape0_porte("hockeynation", "tactique_pro", porte)  # 03/12 : format commun (Priorité | Catégorie | Action)
    t2 += table(["Priorité", "Catégorie", "Action"], acts[:ACTIONS_MAX]) + [""]
    if acts[ACTIONS_MAX:]:
        t2 += ["Autres actions (" + str(len(acts) - ACTIONS_MAX) + ") : " + " ; ".join(a[2] for a in acts[ACTIONS_MAX:]), ""]
    t2 += ["Cibles des scouts :", ""] + (table_scouts(scouts) + [""] if scouts else sans_scout) + ligne_en_mission(occupes)
    t2 += ["Fiches tactiques de nos 7 équipes :", ""] + table(entetes_cases, cases) + [""]
    for eq in EQUIPES_CLUB:
        if eq in saisi:
            releve_jeu, ecarts = saisi[eq]
            entete = f"relevé du jeu le {releve_jeu:%d/%m %H:%M}"
            t2 += ([f"Entraînement {eq} ({entete})", ""] + ordre_complet(donnees, eq, plan[eq]) if ecarts
                   else [f"Entraînement {eq} : rien à changer ({entete})"]) + [""]
        elif plan.get(eq):
            t2 += [f"Ordre de choix {eq}", ""] + table(["Ordre", "Joueur", "Compétence", "Coach"], plan[eq]) + [""]
    t2 += donnees.get("echanges_detail") or []  # 29/12 : comparaison complète des joueurs visés par un échange
    t2 += ["Exports à faire aujourd'hui : " + (" ; ".join(a_faire) if a_faire else "aucun")]
    etape0 = fraicheur.etape0_porte("hockeynation", "tactique_pro", porte) if porte else []
    pro_avenir = sorted(vers_dt(x["scheduled_at"]) for x in etat_equipe(jeux, "PRO", jour)[2])
    affichees, cases_affichees = dict(fiches_jour), dict(cases_jour)
    if affichees.get("PRO"):
        affichees["PRO"], cases_affichees["PRO"] = ds.resume_lineup(affichees["PRO"], cases_jour.get("PRO"), attend,
                                                                    pro_avenir[0].date() if pro_avenir else None, jour)
    if affichees.get("PRO") and (dite := donnees.get("lineup_pro_saisie")):  # 30/12 (utilisateur : « lineup, ok, je l'ai remplie »)
        affichees["PRO"], cases_affichees["PRO"] = f"Rien à changer aujourd'hui : tu l'as saisie le {dite:%d/%m}, je la vérifie au prochain export de Lineups PRO.", None
    saisies = blocs_a_saisir(jour, jeux, porte, etape0, affichees, plan, saisi, scouts, occupes, absents, cases_affichees, donnees, [] if preparer else tous_les_scouts(donnees, fait, jour))
    if attente:
        saisies = [x for x in saisies if x != "Rien à saisir."]
        for eq in attente:
            saisies += [f"Entraînement {eq} : après l'export Roster {eq} (effectif relevé avant la nouvelle saison)", ""]
    if attend:
        saisies = [*saisies, "Entraînement PRO, FRM et U21 : on attend que les joueurs qui changent d'équipe aient bougé.", ""]
    elif gel:
        noms = ", ".join(sorted({n for n, _, _ in donnees["en_mouvement"]}))
        saisies = [*saisies, f"Entraînement {' et '.join(e for e in EQUIPES_CLUB if e in gel)} : on attend que {noms} ait changé d'équipe.", ""]
    essai = donnees.get("essai_lignes") or []  # 29/12 (utilisateur) : l'échange décidé reste au plan tant que la base ne le montre pas
    if any("pas encore saisi" in x for x in essai):
        saisies = [x for x in saisies if x != "Rien à saisir."]
    saisies = [*saisies, *essai]
    mouvements = []
    if accord:
        calcules = {eq: v for eq, v in plan.items() if v}
        ecarts_ = sv.controle(accord["joueurs"], {eq: v for eq, v in calcules.items() if eq not in attente}, accord["jouent"], accord["bouger"], projection.partis())
        mouvements = ([f"⚠ Les effectifs ne sont pas d'accord, ne saisis pas ces joueurs : {' ; '.join(ecarts_)}. Exporte Roster.", ""] if ecarts_ else []) + \
            [y for l in accord["lignes"] for y in (f"- {l}", "")]
    if any("Bouge " in x for x in mouvements):
        saisies = [x for x in saisies if x != "Rien à saisir."]
    qf = que_faire_du_jour(donnees, jeux, jour, jour_saison, urgent, [*mouvements, *saisies], a_faire, matchs, nouvelles, capture, inconnus, accord)
    return {"temps1": liens.lier("\n".join(t1)), "temps2": liens.lier("\n".join(t2)), "que_faire": liens.lier(qf), "a_faire": a_faire,
            "inconnus": inconnus, "motifs": motifs, "actions": acts, "a_generer": a_generer, "par_match": par_match}


def gel_entrainement(donnees) -> set:
    """Équipes dont l'entraînement attend : offres aux agents libres en cours, ou joueur en route."""
    gel = {"PRO", "FRM", "U21"} if donnees.get("mouvements_en_attente") else set()
    return gel | {e for _, de, vers in donnees.get("en_mouvement") or () for e in (de, vers)}


def cases_dites(donnees, eq, plan, saisi):
    """« 14 cases » : les lignes du tableau complet qui changent (rang ou compétence)."""
    n = sum(l.startswith("| 🔁") for l in ordre_complet(donnees, eq, plan[eq])) or len(saisi[eq][1])
    return f"{n} case{'s' if n > 1 else ''}"


def table_scouts(scouts):
    return table(["Scout", "Cible", "Poste", "Suivante"], [(*s[:3], s[6]) for s in scouts])


def blocs_a_saisir(jour, jeux, porte, etape0, fiches_jour, plan, saisi, scouts, occupes, scouts_absents, cases_jour=None, donnees=None, liste=()):
    """26/12 (maquette approuvée) : « À saisir aujourd'hui » : matchs à préparer, entraînement, scouts. 30/12 : l'entraînement montre toute l'équipe,
    les scouts tiennent en une liste (tous_les_scouts)."""
    out, conformes, a_saisir = list(etape0), [], bool(etape0)
    for eq, nom, _ in fiches_actives():
        j = match_a_preparer(jeux, eq, jour)
        if not j and fiches_jour.get(eq):  # 28/12 : fiche d'un match plus lointain (PRO recalculée), le match visé est nommé
            j = min(etat_equipe(jeux, eq, jour)[2], key=lambda x: vers_dt(x["scheduled_at"]), default=None)
        texte = fiches_jour.get(eq) or ("Aucune saisie de lineup avant les exports de l'étape 0." if j and eq == "PRO" and porte else None)
        if not texte:
            continue
        titre = f"### {nom}"
        if j:
            d = vers_dt(j["scheduled_at"])
            limite, f = d - dt.timedelta(hours=1), "%H:%M" if d.date() == jour else "%d/%m %H:%M"
            titre += f" contre {adversaire(j) or 'adversaire inconnu'}, {d:{f}} — avant {limite:{f}}"
        out += [titre, "", texte, ""] + (cases_jour[eq] + [""] if (cases_jour or {}).get(eq) else [])
        a_saisir = a_saisir or not texte.startswith("Rien à changer")
    for eq in EQUIPES_CLUB:
        if eq in saisi:
            releve_jeu, ecarts = saisi[eq]
            if not ecarts:
                conformes.append(f"Entraînement {eq} : rien à changer (relevé du jeu le {releve_jeu:%d/%m %H:%M})")
                continue
            out += [f"### Entraînement {eq} (relevé du jeu le {releve_jeu:%d/%m %H:%M})", "", f"{cases_dites(donnees, eq, plan, saisi)} à changer", ""]
            out += ordre_complet(donnees, eq, plan[eq]) + [""]
        elif plan.get(eq):
            out += [f"### Ordre de choix {eq} (sans relevé du jeu : vérifie et ressaisis)", ""]
            out += table(["Ordre", "Joueur", "Compétence", "Coach"], plan[eq]) + [""]
        else:
            continue
        a_saisir = True
    for ligne in conformes:
        out += [ligne, ""]
    if tableau := tableau_scouts(liste):
        out += ["### Scouts", ""] + tableau
    elif not occupes:
        out += ["### Scouts", "", scouts_absents, ""] if scouts_absents.startswith("Scouts : ") else [scouts_absents, ""]
    out += ligne_en_mission(occupes)
    return out if a_saisir or scouts else out + ["Rien à saisir.", ""]


def dollars(n):
    return f"{n:,}".replace(",", " ") + " $"


# 30/12 (utilisateur : « oki pour les missions, une action ?? ») : (événement du calendrier du jeu, l'action qui en découle) ; {offres} : heure où les offres
# de la Frenzy ferment. Un événement sans action (début des missions de scouting, jour de paie…) va au détail.
ACTIONS_CALENDRIER = (("Free Agent Frenzy", "fais tes dernières offres aux agents libres avant {offres}"),
                      ("Fermeture fenêtre I ", "dernier jour, avant 21:00, pour les échanges, les agents libres et les coachs"),
                      ("Fermeture fenêtre II", "dernier jour, avant 21:00, pour les échanges"),
                      ("Youth Draft", "enregistre tes choix de draft une heure avant le début"))


def calendrier(donnees):
    """(lignes 🟥, lignes de détail) des événements du jour."""
    today = next(iter(divers(donnees, "today")), {})
    texte = today.get("today_events") or ""
    if not texte:
        return [], []
    f = ds.frenzy(today)
    actions = [a.format(offres=f"{f[0]:%H:%M}" if f else "la fermeture") for mot, a in ACTIONS_CALENDRIER if mot in texte]
    return [f"🟥 Aujourd'hui : {a}" for a in actions], [f"Calendrier du jeu : {texte}"]


def matchs_verrouilles(donnees, jeux, jour):
    """30/12 (utilisateur : « c'est comme si tu n'avais rien fait pour Huaraz Lamas ») : un match d'aujourd'hui ou de demain a toujours sa ligne. Ici ceux
    dont la composition ne se change plus (coup d'envoi dans moins d'une heure, ou match commencé) ; les autres sont dans « À saisir »."""
    res = []
    for eq, nom, _ in fiches_actives():
        for j in etat_equipe(jeux, eq, jour)[2]:
            d = vers_dt(j["scheduled_at"])
            if j.get("modifiable") is False and d.date() <= jour + dt.timedelta(days=1):
                parti = donnees.get("maintenant") and d <= donnees["maintenant"]
                jour_dit = "aujourd'hui" if d.date() == jour else "demain"
                res.append(f"Match : {nom} contre {adversaire(j) or 'adversaire inconnu'}, {jour_dit} {d:%H:%M} : "
                           + ("match commencé, " if parti else "trop tard pour changer, ") + "la composition enregistrée joue")
    return res


ISSUES = {("Victoire", "mérité"): "victoire méritée, nous avons eu plus d'occasions qu'eux", ("Victoire", "non mérité"): "victoire chanceuse, ils ont eu plus d'occasions que nous",
          ("Défaite", "mérité"): "défaite méritée, ils ont eu plus d'occasions que nous", ("Défaite", "non mérité"): "défaite malchanceuse, nous avions plus d'occasions qu'eux"}


def resultats(matchs, tournoi):
    """30/12 : « après le match : le résultat et une phrase utile ». Une ligne par match des équipes dont on fait la composition ; FRM, U21 et U17 en une
    ligne. tournoi : Huaraz Lamas a déjà sa phrase des 7 derniers jours."""
    out, auto = [], {}
    for etiquette, numero, res, merite, _ in matchs:
        eq, m = etiquette.split(" — ")[0], re.search(r"du \d{4}-(\d{2})-(\d{2}) contre (.+)$", numero)
        if eq in ("FRM", "U21", "U17"):
            auto.setdefault(eq, []).append(res)
        elif eq in NOMS and m and not (eq == "HUA" and tournoi):
            out.append(f"Joué : {NOMS[eq]} contre {m[3]} ({m[2]}/{m[1]}) : " + ISSUES.get((res, merite.split(",")[0]), res.lower()))
    if auto:
        dit = lambda n, mot: [f"{n} {mot}{'s' if n > 1 else ''}"] if n else []  # noqa: E731
        out.append("Joué : " + " ; ".join(f"{eq} {', '.join(dit(v.count('Victoire'), 'victoire') + dit(v.count('Défaite'), 'défaite'))}" for eq, v in auto.items()))
    return out


def news_en_bref(donnees, nouvelles):
    """30/12 (« très très long ») : les News en une phrase, compétences en français ; l'expérience gagnée reste au détail."""
    code = lambda n: ec.COMPETENCES.get(CODES_COMPETENCE.get(n.get("competence")), str(n.get("competence") or "").lower())  # noqa: E731
    ns = news(donnees)
    monte = [f"{sv.court(n['joueur'])} {code(n)} {n.get('niveau', '?')}" for n in ns if n.get("type") == "competence_plus" and n.get("joueur")]
    plein = [f"{sv.court(n['joueur'])} {code(n)}" for n in ns if n.get("type") == "competence_max" and n.get("joueur")]
    vus = [n["joueur"] for n in ns if n.get("type") == "scoute" and n.get("joueur")]
    parts = [f"{titre} : {', '.join(v)}" for titre, v in (("progrès", monte), ("au maximum", plein), ("scoutés", vus)) if v]
    return "News : " + (" ; ".join(parts) if parts else f"{len(nouvelles)} sans effet sur le plan" if nouvelles else "rien depuis hier")


def que_faire_du_jour(donnees, jeux, jour, jour_saison, urgent, saisies, a_faire, matchs, nouvelles, capture, inconnus, accord=None):
    """16/12 : que-faire du jour (outputs/hockeynation/que-faire-AAAA-MM-JJ.md, compté par la porte P d'avancement.py).
    26/12 (utilisateur : la forme de BasketVibe, maquette approuvée) : ce qu'il faut saisir, puis une ligne par sujet ; c'est
    aussi la sortie du temps 2. Le détail (temps 1 et 2) reste dans aujourdhui-AAAA-MM-JJ.md."""
    q = [f"# Que faire — Hockey Nation — {jour:%d/%m/%Y}", "", f"Jour de saison {jour_saison}.", ""]
    presse, detail_ = calendrier(donnees)
    q += [y for l in presse + detail_ for y in (l, "")]
    neufs = sv.refus_neufs(donnees.get("refus") or [], donnees.get("suivi"), jour)  # 30/12 : un refus se dit une fois
    donnees.setdefault("a_noter", {})["refus"] = [x["nom"] for x in neufs]
    q += ds.banniere_refus(neufs)
    q += [f"🟥 URGENT · {urgent[0][2]}", ""] if urgent else []
    q += [capture[0]["ligne"], ""] if capture and capture[0]["ligne"].startswith("⚠") else []
    releves, today = releves_du_plan(donnees), next(iter(divers(donnees, "today")), {})  # 29/12 : les exports d'abord, en tableau
    q += ds.tableau_exports(a_faire, releves, today, donnees.get("maintenant"), donnees.get("ouverts"))
    q += ["## À saisir aujourd'hui", ""] + saisies + ["---", ""] + [y for l in matchs_verrouilles(donnees, jeux, jour) for y in (l, "")]

    bilan, sans, calmes = [], [], []
    for eq in EQUIPES:
        joues = [m[2] for m in matchs if m[0].split(" —")[0] == eq]
        passes = [] if eq in ee.en_attente() else etat_equipe(jeux, eq, jour)[0]
        if joues:
            bilan.append(f"{NOMS[eq]} {joues.count('Victoire')} V, {joues.count('Défaite')} D")
        if passes:
            sans.append(f"{NOMS[eq]} {len(passes)}")
        if not joues and not passes:
            calmes.append(NOMS[eq])
    parts = (["joués : " + " ; ".join(bilan)] if bilan else []) + (["passés sans résultat en base : " + ", ".join(sans)] if sans else [])
    parts += ["rien à signaler : " + ", ".join(calmes)] if calmes else []
    if inconnus:
        parts.append(f"{sum(1 for m in matchs if m[0] == 'équipe inconnue')} match(s) d'une équipe inconnue, voir le détail")
    q += ["Matchs : " + " ; ".join(parts), ""] + [y for l in resultats(matchs, any("Huaraz Lamas" in x for x in donnees.get("debut_saison") or [])) for y in (l, "")]

    q += [news_en_bref(donnees, nouvelles), ""]

    cap = next(iter(divers(donnees, "cap")), None)
    negatif = bool(cap) and cap.get("cap_space", 0) < 0
    # 28/12 (utilisateur) : plus jamais « aucune » par défaut ; agents libres et coachs comparés à nos titulaires (decisions_hockeynation.py)
    deci = (["repasser sous le plafond salarial"] if negatif else []) + (donnees.get("decisions") or dh.lignes(None, None, None, None))
    debut = donnees.get("debut_saison") or []  # 28/12 : routine de début de saison ; ses tableaux remplacent les lignes de négociation
    deci = ds.filtrer_decisions(deci, debut)
    coachs, deci = ds.tableau_coachs(deci)
    q += ["Décisions : à toi de dire oui, aucune offre n'est faite sans ton accord"] + [f"- {x}" for x in deci] + [""] + ds.lignes_refus(donnees.get("refus") or []) + coachs
    q += (donnees.get("recruteurs") or []) + ([] if donnees.get("transferts_en_pause") else donnees.get("echanges") or [])  # 29/12 : refaits à chaque plan ; 01/01 : pause
    q += debut
    q += [y for l in (accord or {}).get("trop") or [] for y in (l, "")]
    q += [ligne, ""] if (ligne := fiche_saison(donnees, jour)) else []
    if not cap or cap.get("cap_space") is None:
        q += ["Finances : vide : salary cap absent de la base", ""]
    else:
        vu = vers_dt(cap.get("captured_at"))
        releve_cap = f"(relevé du {vu:%d/%m})" if vu else "(date du relevé inconnue)"
        q += [f"Finances : plafond négatif, {dollars(cap['cap_space'])} {releve_cap} — −30 % en match" if negatif else
              f"Finances : marge sous le plafond {dollars(cap['cap_space'])} {releve_cap} — rien à faire", ""]

    avenir = sorted(((vers_dt(j["scheduled_at"]), eq, j) for eq in EQUIPES for j in etat_equipe(jeux, eq, jour)[2]), key=lambda x: x[0])
    pro = next((x for x in avenir if x[1] == "PRO"), None)
    proches = [x for x in avenir if x[0].date() <= jour + dt.timedelta(days=1) and x is not pro and x[1] not in ee.en_attente()]
    autre = [] if proches else [x for x in avenir if x[1] != "PRO" and x[1] not in ee.en_attente()][:1]  # 30/12 : tous ceux d'aujourd'hui et de demain
    seul = lambda eq: " (le jeu fait les lignes, rien à saisir)" if eq in ("FRM", "U21", "U17") else ""  # noqa: E731
    prochains = [f"{NOMS[eq]} {d:%d/%m %H:%M} contre {adversaire(j) or 'adversaire inconnu'}{seul(eq)}" for d, eq, j in sorted([*([pro] if pro else []), *proches, *autre], key=lambda x: x[0])]
    prochains += [] if pro else ["aucun match PRO à venir en base"]
    q += ["Prochain match : " + " ; ".join(prochains), ""]
    demain = " ; ".join(ds.pour_demain(releves, today, donnees.get("maintenant"), donnees.get("ouverts"))).replace("News du club", "News du club (après 09:00)")
    q += [f"À exporter pour demain : {demain}", "",
          f"Détail : outputs/hockeynation/aujourdhui-{jour.isoformat()}.md"]
    return "\n".join(q)


def fiches_du_jour(donnees, jour, fait, res):
    """28/12 : génère les fiches attendues (match proche, déclencheur PRO) et refait celles du jour déjà écrites ; {équipe: texte}, erreurs."""
    from concurrent.futures import ThreadPoolExecutor
    jeux, textes, erreurs = jeux_de(donnees), {}, {}
    voulues = [(eq, nom) for eq, nom, _ in fiches_actives()
               if (eq in res["a_generer"] or ft.chemin(eq, jour).exists()) and etat_equipe(jeux, eq, jour)[2]]
    pool = ThreadPoolExecutor(4)
    travaux = {eq: pool.submit(ft.generer, eq, jour.isoformat()) for eq, _ in voulues}
    for eq, nom in voulues:
        try:
            txt, refus, _, _ = travaux[eq].result()
            if refus:
                erreurs[f"fiche {nom}"] = " ; ".join(refus)
                continue
            ft.chemin(eq, jour).write_text(txt + "\n", encoding="utf-8")
            textes[eq] = txt
        except (Exception, SystemExit) as e:  # noqa: BLE001 - le plan reste rendu, l'échec est dit
            erreurs[f"fiche {nom}"] = str(e)
    return textes, erreurs


def lire_decisions(donnees, jour, fait):
    """28/12 : lignes de « Décisions » lues en base (decisions_hockeynation)."""
    today, cap = divers(donnees, "today"), divers(donnees, "cap")
    r = sqlmod.executer(ft.Q_ROSTER.format(id=ft.ID["PRO"]))[1]
    en_route = [x[0] for x in sqlmod.executer(ft.Q_EN_ROUTE.format(id=ft.ID["PRO"]))[1]]
    d, jour1 = dh.lire(ft._json(r[0][0]) if r else {"players": []}, en_route, donnees.get("refus") or ()), jour1_saison(donnees)
    d["revoir_coachs"] = donnees.setdefault("ouverts", {})["coachs"] = dh.coachs_a_revoir(d, donnees["maintenant"], donnees.get("refus"), jour1)  # 30/12 : pourquoi, ou None
    donnees["staff"] = {k: d.get(k) for k in ("staff", "etat")}  # 30/12 : coachs en place, pour la grande fiche
    return dh.lignes(d, cap[0].get("cap_space") if cap else None, donnees["maintenant"], today[0].get("season_day") if today else None,
                     fait + ds.faits_recents(lambda j: auj.lire_fait(j, base=BASE), jour - dt.timedelta(days=1)),
                     ds.frenzy(today[0]) if today else None, jour1)


def requetes_a_cote(donnees):
    """29/12 : lectures des blocs nouveaux, lancées à côté du reste (debut_saison_hockeynation.a_cote)."""
    decision, cibles, jour1 = ft.lire_decision("HUA"), ec.lire_cibles(), jour1_saison(donnees)
    q = {"saisies": el.Q_SAISIES.format(id=ft.ID["HUA"], depuis=decision["date"])} if decision and decision.get("noms") else {}
    if jour1:
        q.update(recruteurs=rc.Q_RECRUTEURS, classe=rc.Q_CLASSE.format(jour1=jour1))
    if cibles:
        q["cibles"] = ec.requete(cibles)
    if equipes := ec.equipes_demandees(cibles):
        q["nos_joueurs"] = ec.requete_nos(equipes)
    return q


def lien_lineup(donnees, depuis):
    """Page publiée de la lineup Huaraz et dernière fiche écrite depuis la décision."""
    page = (donnees.get("pages") or {}).get("HUA") or {}
    fiches = [f for f in sorted(ft.BRIEFS.glob("*-tactique-huaraz-lamas.md")) if f.name[:10] >= depuis]
    return " · ".join(([f"[{page['titre']}]({page['url']})"] if page.get("url") else []) + ([f"fiche {liens.md(f'outputs/hockeynation/briefs/{fiches[-1].name}')}"] if fiches else []))


BLOCS_COTE = {"essai_lignes": "Huaraz Lamas : échange L3/L4", "recruteurs": "Recruteurs", "echanges": "Échanges demandés"}


def complements(donnees, jour, lus, saison):
    """29/12 : trois blocs du plan (échange de trios Huaraz, recruteurs, joueurs visés). Chacun est calculé à part : une lecture en échec ou
    une erreur donne une ligne qui le dit, jamais un plan coupé. lus : {nom: (colonnes, lignes) ou None} ; saison : données de ds.lire ou None."""
    dicts = lambda nom: None if lus.get(nom) is None else [dict(zip(lus[nom][0], r)) for r in lus[nom][1]]  # noqa: E731
    commun = {}

    def essai():
        decision = ft.lire_decision("HUA")
        if not decision or not decision.get("noms"):
            return []
        jeux = None if donnees.get("jeux") is None else [j for j in jeux_de(donnees) if j.get("equipe") == "HUA"]
        releves = None if lus.get("saisies") is None else [(x["captured_at"], x["lignes"]) for x in dicts("saisies")]
        fini = decision.get("verdict") and decision.get("juge_le") != jour.isoformat()  # jugé un autre jour : plus rien à mesurer
        joues = [] if fini else el.matchs_avec(jeux or [], releves, decision["cases"])
        mesure = ds.au_mieux(lambda _: el.lire_mesure(sqlmod.executer, joues, releves, decision["cases"], ft.ID["HUA"], me), None, 10) if joues else None
        donnees["essai_verdict"] = el.definitif(decision, mesure)
        return el.bloc(decision, NOMS["HUA"], jeux, releves, mesure, donnees["maintenant"], lien_lineup(donnees, decision["date"]))

    def effectif():
        """(réglages, joueurs, projection sur 3 saisons), déjà lus par la routine de début de saison ; lus ici après le jour 35."""
        if "effectif" not in commun:
            R, js, annees = (saison or {}).get("R") or projection.reglages(), (saison or {}).get("joueurs"), (saison or {}).get("annees")
            jour_saison = next(iter(divers(donnees, "today")), {}).get("season_day")
            if js is None and isinstance(jour_saison, int) and jour_saison > ds.DERNIER_JOUR:
                js = ds.au_mieux(lambda _: projection.effectif_base(), None, 20)
                annees = [projection.annee(js, n, R) for n in range(R["saisons"] + 1)] if js else None
            commun["effectif"] = R, js or [], annees
            donnees["joueurs"], donnees["annees"] = js or None, annees
        return commun["effectif"]

    def recruteurs():
        R, _, annees = effectif()
        besoins = {p: v[-1] / projection.QUOTA[p] for p, v in projection.besoins(annees, R)} if annees else None
        return rc.bloc(rc.entrees(lus.get("recruteurs"), lus.get("classe")), besoins, jour, divers(donnees, "today")[0]["season_day"])

    def echanges():
        cibles, (R, js, annees) = ec.lire_cibles(), effectif()
        e = rc.entrees(lus.get("recruteurs"), lus.get("classe")) or {"classe": None, "choix": []}
        lus_cibles, nos = dicts("cibles"), dicts("nos_joueurs")
        donnees["echanges_exports"] = ec.a_exporter(cibles, lus_cibles)
        joues = sum(j.get("equipe") == "PRO" and j.get("game_type") == "League" and bool(j.get("my_result")) for j in jeux_de(donnees)) if donnees.get("jeux") else 0
        rangs = R.get("rang_du_1er_tour") if joues < ec.MATCHS_CLASSEMENT else None  # 30/12 : où nous finirons, pas le rang d'avant le premier match
        # comparaison complète, choix par choix ou joueur par joueur, dans le détail du jour
        donnees["echanges_detail"] = ec.details(cibles, lus_cibles, e["classe"], e["choix"], js, annees, R, nos, rangs)
        donnees["echanges_fiches"] = ec.fiches_nouvelles(cibles, lus_cibles)
        return ec.bloc(cibles, lus_cibles, e["classe"], e["choix"], js, annees, R, jour, nos, rangs)
    for (cle, titre), faire in zip(BLOCS_COTE.items(), (essai, recruteurs, echanges)):
        try:
            donnees[cle] = faire()
        except (Exception, SystemExit) as e:  # noqa: BLE001 - le plan reste rendu, l'échec est dit
            donnees[cle] = [f"### {titre}", "", f"{titre} : pas calculé à ce passage ({type(e).__name__}), le reste du plan est complet.", ""]


def maintenant_paris():
    """Heure de Paris sans fuseau (pipelines/heure_paris.py) ; 16/12 : « généré le », journal et jour par défaut étaient en UTC."""
    return heure_paris.paris().replace(tzinfo=None)


def derniere_fiche_pro(donnees, jour):
    """(date, texte) de la dernière composition PRO calculée cette saison : dit qui joue tant que celle du jour n'est pas refaite."""
    vues = [f for f in sorted(ft.BRIEFS.glob("*-tactique-pro.md")) if (jour1_saison(donnees) or jour).isoformat() <= f.name[:10] <= jour.isoformat()]
    return (vues[-1].name[:10], vues[-1].read_text(encoding="utf-8")) if vues else None


def entrainement_declare(fait, jour):
    """31/12 (utilisateur : « j'ai refait entrainement pro all good ») : {équipe: heure} des entraînements dits ressaisis au registre du jour."""
    res = {}
    for l in fait:
        m, h = re.search(r"entra[iî]nement (pro|frm|u21|u17) (?:res)?saisi", l, re.I), re.match(r"\s*-?\s*(\d{1,2}):(\d{2})\b", l)
        if m and h:
            res[m[1].upper()] = dt.datetime.combine(jour, dt.time(int(h[1]), int(h[2])))
    return res


def lineup_pro_declaree(donnees, jour, lire=None):
    """Heure où l'utilisateur a dit avoir saisi la composition PRO (registre fait-*.md des 8 derniers jours), si elle est plus récente que la page
    Lineups PRO en base ; None sinon : la comparaison avec le jeu fait foi. La page est demandée la veille du match : tout y est vérifié."""
    lire, dites = lire or (lambda j: auj.lire_fait(j, base=BASE)), []
    for n in range(8):
        j = jour - dt.timedelta(days=n)
        for l in lire(j).splitlines():
            m = re.match(r"\s*-?\s*(\d{1,2}):(\d{2})\b", l)
            if re.search(r"\blineup pro\b[^.;]*\b(?:saisie|remplie|faite)\b", l) and not re.search(r"\bpas\b[^.;]*(?:saisie|remplie|faite)", l):
                dites.append(dt.datetime.combine(j, dt.time(int(m[1]), int(m[2])) if m else dt.time()))
    vus = [vers_dt(e.get("dernier_paris")) for e in divers(donnees, "export") if e.get("ecran") == "Lineups PRO" and e.get("dernier_paris")]
    return max(dites) if dites and max(dites) > max(vus, default=dt.datetime.min) else None


def scouts_declares_avant(jour, lire=None):
    """01/01 (utilisateur : « ils sont en train de scouter ») : dernière déclaration « scouts placés » des 8 derniers jours ; elle vaut
    jusqu'à un « Joueur scouté » plus récent."""
    lire = lire or (lambda j: auj.lire_fait(j, base=BASE))
    for n in range(8):
        j = jour - dt.timedelta(days=n)
        if h := heure_scouts_declares(lire(j).splitlines(), j):
            return h
    return None


def transferts_en_pause(chemin=None):
    """01/01 (utilisateur : « pour l'instant tout est point mort ») : `transferts_en_pause: true` du yaml du jeu ; à retirer quand il le redit."""
    texte = (chemin or RACINE / "docs/attentes/jeux/hockeynation.yaml").read_text(encoding="utf-8")
    return bool(re.search(r"^transferts_en_pause:\s*true\b", texte, re.M))


def lien_fiche(jour):
    """Lien de la grande fiche du jour, si elle est écrite."""
    f = BASE / f"fiche-{jour.isoformat()}.md"
    return f"https://github.com/RoJo69100/assistant-jeux/blob/main/outputs/hockeynation/{f.name}" if f.exists() else None


def noter(donnees, jour):
    """Ce que le plan affiché a demandé et dit : relu demain, jamais redemandé."""
    suivi, notes = donnees["suivi"], donnees.get("a_noter") or {}
    for match, nom in (notes.get("demandes") or {}).items():
        suivi["demandes"].setdefault(match, {"quand": donnees["maintenant"].isoformat(timespec="minutes"), "temps": donnees["temps"], "match": nom})
    if notes.get("arrivees") is not None:
        suivi["arrivees"] = notes["arrivees"]
    for nom in notes.get("refus") or ():
        suivi["refus"].setdefault(nom, jour.isoformat())
    sv.ecrire(suivi, jour)


def journaliser(etiquette, secondes, requetes):
    with JOURNAL.open("a", encoding="utf-8") as f:
        f.write(f"| {maintenant_paris():%Y-%m-%d %H:%M} | {etiquette} | {secondes:.1f} | {requetes} |\n")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--temps", type=int, choices=(1, 2), required=True)
    ap.add_argument("--jour", help="AAAA-MM-JJ (par défaut aujourd'hui)")
    ap.add_argument("--depuis", help="AAAA-MM-JJ : matchs joués après cette date (par défaut la veille du dernier passage, ou le dernier match analysé s'il est plus récent)")
    a = ap.parse_args()
    jour = dt.date.fromisoformat(a.jour) if a.jour else maintenant_paris().date()
    debut = time.time()
    donnees, erreurs, n = auj.lire_tout(ds.en_morceaux(sqlmod.executer, Q_DIVERS), requetes=REQUETES)  # 03/12 : lecteur unique (parallèle)
    a_cote = {}  # 29/12 : lectures des blocs nouveaux, un seul essai, en même temps que la suite
    if jour == maintenant_paris().date():
        try:
            a_cote = requetes_a_cote(donnees)
        except Exception as e:  # noqa: BLE001 - les blocs concernés le disent
            erreurs["blocs du jour"] = str(e)
    attendre = ds.a_cote(lambda q: sqlmod.executer(q, relances=False), a_cote)
    try:  # 23/12 : priorité draft des scouts ; illisible = dite, le plan reste rendu
        donnees["priorite"] = lire_priorite()
    except (Exception, SystemExit) as e:  # sql.py sort par sys.exit quand la base est injoignable
        erreurs["priorité draft des scouts"] = str(e)
    donnees["maintenant"] = maintenant_paris()
    learnings = (BASE / "learnings.md").read_text(encoding="utf-8") if (BASE / "learnings.md").exists() else ""
    depuis = dt.date.fromisoformat(a.depuis) if a.depuis else depuis_defaut(learnings, jour)
    fait = auj.lire_fait(jour, base=BASE).splitlines()  # 03/12 : registre unique
    if PAGES.exists():
        donnees["pages"] = json.loads(PAGES.read_text(encoding="utf-8"))
    donnees["suivi"], donnees["temps"] = sv.lire(), a.temps  # 30/12 : ce qui a déjà été demandé ou dit
    donnees["lineup_pro_saisie"] = lineup_pro_declaree(donnees, jour)
    donnees["entrainement_fait"] = entrainement_declare(fait, jour)
    donnees["scouts_declares"], donnees["transferts_en_pause"] = scouts_declares_avant(jour), transferts_en_pause()  # 01/01
    donnees["connus"] = json.loads(ee.SUIVI.read_text(encoding="utf-8")).get("equipes") if ee.SUIVI.exists() else None
    res = plan_du_jour(donnees, jour, fait, learnings, depuis)
    if jour == donnees["maintenant"].date():  # 29/12 : décisions et début de saison aux deux temps, fiches au temps 2
        try:  # 30/12 : lus d'abord, ils disent si Coach Center est à refaire
            donnees["refus"] = ds.lire_refus()
        except (Exception, SystemExit) as e:  # noqa: BLE001 - dit, le plan reste rendu
            erreurs["offres refusées"] = str(e)
        try:
            donnees["decisions"] = lire_decisions(donnees, jour, fait)
        except (Exception, SystemExit) as e:  # noqa: BLE001 - dit « non regardé » dans le plan
            erreurs["décisions"] = str(e)
        saison = None
        try:  # 28/12 : routine de début de saison, jusqu'au jour 35
            jour_saison = next(iter(divers(donnees, "today")), {}).get("season_day")
            if isinstance(jour_saison, int) and jour_saison <= ds.DERNIER_JOUR:
                saison = ds.lire()
                saison["moyennes"] = ds.moyennes_match(lignes(donnees, "tous"))
                ligne_jour, releves = next(iter(divers(donnees, "today")), {}), releves_du_plan(donnees)
                fin = ds.frenzy(ligne_jour)
                ouverts = ds.sujets_ouverts(saison, releves, fin, donnees["maintenant"])  # 30/12 : ce qui sert encore d'être exporté
                donnees.setdefault("ouverts", {}).update(ouverts)
                donnees["mouvements_en_attente"] = ouverts["agents_libres"]
                try:
                    donnees["en_mouvement"] = ds.ph.en_mouvement(sqlmod.executer)
                except (Exception, SystemExit) as e:  # noqa: BLE001 - joueurs en route pas lus : le reste du début de saison est rendu
                    erreurs["joueurs en route"] = str(e)
                donnees["debut_saison"] = ds.section(ds.apres_frenzy(saison, fin, donnees["maintenant"], releves.get(ds.RECHERCHE)), donnees["maintenant"])
        except (Exception, SystemExit) as e:  # noqa: BLE001 - le plan reste rendu, l'échec est dit
            erreurs["début de saison"] = str(e)
        lus = attendre()
        erreurs.update({nom: "lecture sans réponse" for nom in a_cote if lus[nom] is None})
        complements(donnees, jour, lus, saison)
        donnees["joueurs"], donnees["annees"] = (saison or {}).get("joueurs") or donnees.get("joueurs"), (saison or {}).get("annees") or donnees.get("annees")
        donnees["fiche_pro"] = derniere_fiche_pro(donnees, jour)
        try:
            if donnees.get("essai_verdict"):  # tranché : gardé dans le dépôt, la fiche en tient compte
                el.garder_verdict(ft.DECISIONS, "HUA", donnees["essai_verdict"], jour)
        except Exception as e:  # noqa: BLE001 - le verdict est au plan, il sera regardé demain
            erreurs["verdict de l'échange L3/L4 pas enregistré"] = str(e)
        try:
            if donnees.get("echanges_fiches"):  # 30/12 : joueur demandé en échange vu en base : sa fiche est gardée dans le dépôt
                ec.garder_fiches(donnees["echanges_fiches"])
        except Exception as e:  # noqa: BLE001 - la fiche est au plan, elle sera gardée demain
            erreurs["fiche d'un joueur demandé en échange pas enregistrée"] = str(e)
        if a.temps == 2:
            try:
                if numero := fiche_saison_due(donnees, jour, BASE / "briefs"):
                    projection.ecrire(numero, jour, projection.effectif_base())
            except (Exception, SystemExit) as e:  # noqa: BLE001 - le plan reste rendu, l'échec est dit
                erreurs["fiche de saison"] = str(e)
            pros = {j["nom"] for j in donnees.get("joueurs") or () if j["equipe"] == "PRO"}
            if any(x["nom"] in pros for x in sv.arrivees(donnees.get("joueurs") or [], donnees["connus"], donnees["suivi"], jour)):  # 30/12 : composition refaite avec lui
                res["a_generer"].setdefault("PRO", None)
            donnees["fiches"], ko = fiches_du_jour(donnees, jour, fait, res)
            erreurs.update(ko)
        res = plan_du_jour(donnees, jour, fait, learnings, depuis)
        try:  # 30/12 (utilisateur : « une belle fiche avec en rouge quand tu changes quelque chose ») : une seule page à publier pour tout
            donnees["grande"] = fiche_hockeynation.passer(sys.modules[__name__], donnees, res["que_faire"], saison, jour, a.temps, sqlmod.executer)
        except (Exception, SystemExit) as e:  # noqa: BLE001 - le plan sort avec ses tableaux, l'échec est dit
            erreurs["grande fiche"] = f"{type(e).__name__} {e}"
    sys.stdout.reconfigure(encoding="utf-8")
    if panne := ds.non_fiable(donnees, jour):
        print(panne)
        raise SystemExit(1)
    # 29/12 : la forme commune à tous les jeux (forme_hockeynation) ; au temps 1, la liste des exports d'abord, le détail dessous
    if a.temps == 1:
        print(forme_hockeynation.exports_seuls(res["que_faire"], donnees["maintenant"]) + "\n<!-- détail du temps 1, à garder pour toi -->\n" + res["temps1"])
    else:
        print(fiche_hockeynation.rendre(res["que_faire"], donnees["maintenant"], donnees.get("grande")), end="")
    try:  # 03/12 : un rapport par match PRO joué (fichier), conseils jugés à la fin de leur fenêtre
        for f in rmh.ecrire(res["par_match"], date=jour.isoformat()):
            print(f"Rapport de match écrit : {f.relative_to(RACINE)}")
    except Exception as e:  # base illisible : le plan reste rendu, l'échec est dit
        print(f"\nRapports de match non écrits : {e}")
    if erreurs:
        print("\nVues illisibles : " + " ; ".join(f"{k} ({v})" for k, v in erreurs.items()))
    fichier = BASE / f"aujourdhui-{jour.isoformat()}.md"
    fichier.parent.mkdir(parents=True, exist_ok=True)
    fichier.write_text(f"<!-- généré le {maintenant_paris():%Y-%m-%d %H:%M} -->\n{res['temps1']}\n\n{res['temps2']}\n", encoding="utf-8")
    # 16/12 : que-faire du jour, celui que compte la porte P (avancement.porte_plan)
    (BASE / f"que-faire-{jour.isoformat()}.md").write_text(fiche_hockeynation.fichier(res["que_faire"], donnees["maintenant"], donnees.get("grande")), encoding="utf-8")
    if jour == donnees["maintenant"].date():
        noter(donnees, jour)
    secondes = time.time() - debut
    journaliser(f"hockeynation temps {a.temps} ({jour})", secondes, n)
    if secondes > 60:
        print(f"\nDurée {secondes:.1f} s : au-dessus des 60 s du critère")
    return 0


if __name__ == "__main__":
    sys.exit(main())

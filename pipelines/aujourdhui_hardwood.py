#!/usr/bin/env python
"""« Que faire » Hardwood : une commande, sans agent. Lit la base, écrit outputs/hardwood/que-faire-AAAA-MM-JJ.md et la
fiche à saisir, affiche le tableau d'actions.

Usage : python -I pipelines/aujourdhui_hardwood.py [--exports] [--jour AAAA-MM-JJ] [--heure HH:MM]

Règles appliquées (docs/regles-utilisateur.md, docs/fiches/hardwood/resume.md) :
- un tableau d'actions et le lien de la fiche ; tout ce qui se recopie est dans la fiche, écran par écran, cases à changer en rouge
  (30/12 : fiche_hardwood.py, tactique_hardwood.py, entrainement_hardwood.py, recrutement_hardwood.py, page : fiche_html_hardwood.py) ;
- un export n'est demandé que s'il sert ; rien n'est redemandé après « fait » (registre du jour) ;
- la composition et les réglages enregistrés sont gardés : seuls les changements sont donnés ;
- walk-ons jamais exportés ni alignés ; recrues sans niveau « High », un grand d'au moins 2,02 m ;
- Game Tactics : le plan validé par les résultats (outputs/hardwood/learnings.md L-004, L-005), changé seulement si les
  matchs en base le condamnent et qu'un autre réglage fait nettement mieux ;
- 30/12 : le calendrier n'est demandé qu'au début de la saison (le score d'un match vient de sa page, nommée par le plan) ; les
  blessés viennent d'Alerts (alertes_hardwood.py), Roster une fois par semaine ; Player Development après chaque mise à jour du
  coaching (entrainement_hardwood.py).
"""
import datetime as dt
import json
import re
import sys
from pathlib import Path
from zoneinfo import ZoneInfo

sys.path.insert(0, str(Path(__file__).resolve().parent))  # python -I n'ajoute pas le dossier du script
import alertes_hardwood as alertes  # noqa: E402
import entrainement_hardwood as entrainement  # noqa: E402
import fiche_hardwood as fiche_md  # noqa: E402
import calendrier_exports  # noqa: E402
import fiche_html_hardwood  # noqa: E402
import heure_paris  # noqa: E402
import forme_commune
import plan_commun  # noqa: E402
import recrutement_hardwood as recrues  # noqa: E402
import tactique_hardwood as jeu  # noqa: E402
from alertes_hardwood import mois_jour  # noqa: E402
from recrutement_hardwood import GRAND_MIN_M, groupe  # noqa: E402,F401
from recrutement_hardwood import s as nb  # noqa: E402
from tactique_hardwood import entier, mode, montre  # noqa: E402
from plan_commun import IMPORTANT, RANG, SUIVI, URGENT, age_h, instant, lignes_exports, local  # noqa: E402,F401

RACINE = Path(__file__).resolve().parent.parent
BASE = RACINE / "outputs/hardwood"
CLUB = "Eureka Red Devils"

PACIFIQUE = ZoneInfo("America/Los_Angeles")   # le match est simulé à 9 h, heure du Pacifique
REFERENCE = (0, "o", 65, 15, 0)               # Pace, Emphasis, Zone %, Pressure %, Extend (L-004, L-005)
MODE_REFERENCE = "Staggered C"
MATCHS_POUR_JUGER = 3                         # seuil de confirmation du journal des enseignements
MINUTES_TITULAIRE_MIN, MINUTES_MOYEN = 15, 32  # écran Game Management
POINTS_URGENT, POINTS_UTILES = 40, 10         # plafond 45 ; on place par paquet de 10 ou plus (choisi par Claude)
GRAND_JOUABLE_M = 1.95                        # gold.hw_player_group_notes.height_ok
GAIN_COACH = 8                                # choisi par Claude : total des six notes
JOURS_FRAIS = {"statistics_id": 7, "conference_id": 3, "depth_chart_id": 7, "game_tactics_id": 14, "management": 14,
               "prospect_results": 7, "coaches_id": 7, "coach_results": 7, "roster_id": 7}  # choisi par Claude ; Roster : 30/12
MATCH_RECENT_H = 72
PAGES_MATCH_MAX = 5                           # pages de match demandées par passage
POSTES = ("PG", "SG", "SF", "PF", "C")
GROUPES = ("PG", "SG", "SF", "Grand")
RANGS = {1: "titulaire", 2: "2e", 3: "3e"}
COMPETITIONS = {"Conference": "conférence", "Non-Conference": "hors conférence", "Exhibition": "exhibition"}
ENGAGEABLES = ("HS SR", "JC SO")
OPTIONNELLES = ("vivier", "saison", "fatigue", "fiches", "classement", "coachs", "ajustements", "alertes", "developpement",
                "reglages", "stats")  # leur échec n'empêche pas de décider le reste
MOTS_EXPORT = {"Team (la page de ton équipe)": ("team",), "Alerts": ("alert",), "Player Development": ("development",),
               "Coaches puis Coach Search": ("coach",)}
SANS = ("Transferts", "Finances")             # n'existent pas dans ce jeu (u 30/12) : jamais nommés dans le que-faire

_sql = plan_commun.sql_json
REQUETES = {
    "own": _sql("select team_id, team_name, conference, captured_at from silver.hw_own"),
    "pages": _sql("select page_type, max(captured_at) as captured_at from silver.hw_pages group by page_type"),
    "roster": _sql("select player_id, name, pos, positions, class, height_m, si, pot, scholarship, injured, injury_days, "
                   "game_date_txt, captured_at, ins, os, rng, fin, reb, idef, pdef, iq, pass, hnd, drv, str, spd, sta from silver.hw_roster"),
    "stats": _sql("select name, g, min from silver.hw_player_stats"),
    "calendrier": _sql("select game_no, sim_time, game_date, game_type, visitor, home, is_home, my_result, visitor_pts, "
                       "home_pts, not_played, captured_at from silver.hw_schedule"),
    "saison": _sql("select game_id, game_day, game_type, opponent, my_result, my_margin, my_pace, my_emphasis, my_zone_pct, "
                   "my_pressure_pct, my_extend, rim_pct, three_pct, opp_rim_pct, opp_three_pct from gold.hw_season_games"),
    "fatigue": _sql("select game_id, my_overworked as noms, my_injuries as blesses from silver.hw_games"),
    "depth": _sql("select depth, pos, propose, actuel, controle from gold.hw_depth_suggest"),
    # 30/12 « prends le meilleur joueur » : qui peut jouer à chaque poste, avec sa note (mêmes conditions que la vue, sans préférence)
    "vivier": _sql(r"""select n.name, sl.pos, n.note, coalesce(st.plus_minus, 0) as pm from gold.hw_player_group_notes n
 join silver.hw_roster r on r.player_id = n.player_id cross join (values ('PG'), ('SG'), ('SF'), ('PF'), ('C')) sl(pos)
 left join silver.hw_management m on m.player_id = n.player_id
 left join silver.hw_player_stats st on st.name = left(r.name, 1) || '. ' || substr(r.name, strpos(r.name, ' ') + 1)
 where not r.injured and coalesce(m.red_shirt, 'non') <> 'oui' and n.height_ok
 and n.grp = case when sl.pos in ('PF', 'C') then 'Grand' else sl.pos end and coalesce(r.positions, '') ~ ('(^|\s)' || sl.pos || '(\s|$)')"""),
    "tactique": _sql("select pace, emphasis, zone_pct, pressure_pct, man_pct, extend, sub_mode from silver.hw_tactics "
                     "where block = 0"),
    "gestion": _sql("select name, green_light, off_positioning, max_minutes, foul_hook, red_shirt from silver.hw_management"),
    "ajustements": _sql(jeu.SQL_AJUSTEMENTS),
    "recrutement": _sql(
        r"select substring(p.text from 'Recruiting Point\(s\): (\d+)')::int as points, "
        r"substring(p.text from '(\d+) / \d+ Scholarships Available For Prospects Next Season')::int as bourses, "
        r"substring(p.text from 'Following Season:\s*(\d+(?:\s*-\s*\d+)?)') as suivante, "
        r"substring(p.text from 'Recruiting Round #(\d+)')::int as tour, substring(p.text from 'Recruiting Round #\d+ / (\d+)')::int as tours "
        "from silver.hw_pages p join silver.hw_own o on p.url_id = o.team_id where p.page_type = 'recruiting_id'"),
    "board": _sql("select verdict, rang, prospect, class, pos, height_m, state, si, pot, stars, teams_interested, we_offered, "
                  "contacts, engageable_cette_saison, coalesce(teams_high, (select max(p.teams_high) from silver.hw_prospects p "
                  "where p.prospect = b.prospect)) as teams_high from gold.hw_recruit_board b"),
    "notes": _sql("select groupe, name, note, part_fin_saison from gold.hw_roster_notes"),
    "fiches": _sql("select verdict, name, poste, class, state, height_m, si, pot, note_now, note_plafond, teams_interested, "
                   "we_offered from gold.hw_recrue_fiches"),
    "classement": _sql("select team, rank, conf_w, conf_l, pf, pa, streak from silver.hw_standings"),
    "coachs": _sql("select groupe, role, coach, age, total, rec from gold.hw_coach_board"),
    "alertes": _sql(alertes.SQL),
    "developpement": _sql(entrainement.SQL_EXPORTS),
    "reglages": _sql(entrainement.SQL_REGLAGES),
}


def lire(executer):
    return plan_commun.lire(executer, REQUETES)


def fr(x, decimales: int = 1) -> str:
    """2.03 -> « 2,03 », 4.0 -> « 4 »."""
    if x is None:
        return "?"
    texte = f"{float(x):.{decimales}f}"
    return texte.rstrip("0").rstrip(".").replace(".", ",") if "." in texte else texte


def deja(fait: str, *mots) -> bool:
    """Le registre du jour dit la chose saisie (les lignes « Export … » ne comptent pas)."""
    return plan_commun.fait_pour(fait, mots)


# ---------------------------------------------------------------------------
# Calendrier
# ---------------------------------------------------------------------------
def simulation(g):
    """Instant réel (9 h, Pacifique) où le match du calendrier est joué ; l'année vient de la date de la capture."""
    mj = mois_jour(g.get("sim_time"))
    if not mj or not g.get("captured_at"):
        return None
    mois, jour, _ = mj
    vu = instant(g["captured_at"]).astimezone(PACIFIQUE).date()
    try:
        d = dt.date(vu.year, mois, jour)
        if (d - vu).days < -180:      # capture fin décembre, match en janvier
            d = d.replace(year=vu.year + 1)
        elif (d - vu).days > 180:
            d = d.replace(year=vu.year - 1)
    except ValueError:
        return None
    return dt.datetime.combine(d, dt.time(9), PACIFIQUE)


def calendrier(d) -> list:
    return sorted(d["calendrier"], key=lambda g: g["game_no"])


def joue(g) -> bool:
    return g.get("my_result") in ("W", "L") or bool(g.get("passe"))


def a_l_heure(d, maintenant) -> dict:
    """Le calendrier à l'heure du plan (30/12 : le Schedule n'est plus redemandé après un match). Un match simulé est « passé » même
    si la page Schedule en base le dit à jouer ; son résultat et son écart viennent alors de la page du match."""
    cal = []
    for g in d.get("calendrier") or []:
        s = simulation(g)
        g = dict(g, passe=bool(s and s <= instant(maintenant)))
        f = feuille(d, g) if g["passe"] and g.get("my_result") not in ("W", "L") else None
        if f and f.get("my_result") in ("W", "L"):
            g["my_result"] = f["my_result"]
        cal.append(g)
    return dict(d, calendrier=cal)


def adversaire(g) -> str:
    return g["visitor"] if g["is_home"] else g["home"]


def lieu(g) -> str:
    return ("contre " if g["is_home"] else "chez ") + adversaire(g)


def joues_depuis(d, quand, maintenant) -> list:
    """Matchs simulés après `quand` (date d'un export) et avant maintenant : la page ne les connaît pas."""
    res = []
    for g in calendrier(d):
        s = simulation(g)
        if s and (quand is None or instant(quand) < s) and s <= instant(maintenant):
            res.append(g)
    return res


def prochain(d, maintenant):
    for g in calendrier(d):
        s = simulation(g)
        if g.get("not_played") and s and s > instant(maintenant):
            return g
    return None


def saison_finie(d) -> bool:
    """La page Schedule, prise après le dernier match, ne montre plus rien à jouer."""
    return bool(d["calendrier"]) and not any(g.get("not_played") for g in d["calendrier"])


def calendrier_epuise(d, maintenant) -> bool:
    """Plus aucun match à venir dans le calendrier en base : saison finie, ou tournoi pas encore affiché quand il a été exporté."""
    return bool(d["calendrier"]) and prochain(d, maintenant) is None


def matchs_sans_page(d, maintenant) -> list:
    """Matchs joués dont la page manque, le plus récent d'abord : ceux des trois derniers jours, et ceux sans score en base."""
    res = [g for g in calendrier(d) if simulation(g) and simulation(g) <= instant(maintenant) and not feuille(d, g)
           and (g.get("my_result") not in ("W", "L") or age_h(simulation(g), maintenant) <= MATCH_RECENT_H)]
    return res[::-1]


def fenetre_coachs(d) -> bool:
    """Les assistants se remplacent avant la saison de conférence ou après la saison."""
    return saison_finie(d) or (bool(d["calendrier"])
                               and not any(joue(g) and g.get("game_type") == "Conference" for g in d["calendrier"]))


def jour_de(s) -> dt.date:
    return dt.date.fromisoformat(str(s["game_day"])[:10])


def feuille(d, g):
    """La feuille de match (gold.hw_season_games) d'un match du calendrier, ou None."""
    mj = mois_jour(g.get("game_date"))
    if not mj:
        return None
    for s in sorted((s for s in d.get("saison") or [] if s.get("game_day")), key=jour_de, reverse=True):
        j = jour_de(s)
        if (j.month, j.day) == mj[:2] and mj[2] in (None, j.year):
            return s
    return None


# ---------------------------------------------------------------------------
# Exports
# ---------------------------------------------------------------------------
def bourses_suivantes(d):
    """Bourses libres la saison prochaine : la page Recruiting, sinon l'effectif ; None sans effectif."""
    lu = (d["recrutement"] or [{}])[0].get("bourses")
    return lu if lu is not None else recrues.plan_par_saison(d, 1)[0]["places"] if d["roster"] else None


def recherche(bourses) -> str:
    """L'écran et ses cases : sans bourse la saison prochaine, on cherche les juniors, que la case « next year only » cache."""
    return "Prospect Search, USA Central, " + ("Class Jr puis JC Fr, case « next year only » décochée" if bourses == 0 else "bouton Search")


def exports(d, maintenant, fait=""):
    """[(priorité, None, page, pourquoi, bloquant)] : chaque ligne a un usage dans le plan du jour."""
    d, res = a_l_heure(d, maintenant), []

    def ajoute(prio, page, pourquoi, bloquant=False, mots=None):
        if not plan_commun.fait_pour(fait, mots or MOTS_EXPORT.get(page, (page.lower(),)), ("export",)):
            res.append((prio, None, page, pourquoi, bloquant))

    pages = {p["page_type"]: instant(p["captured_at"]) for p in d["pages"]}

    def perimee(page_type):
        return age_h(pages.get(page_type), maintenant) > 24 * JOURS_FRAIS[page_type]

    finie, vu_calendrier = saison_finie(d), pages.get("schedule_id")
    if not d["own"]:
        ajoute(URGENT, "Team (la page de ton équipe)", "pour savoir quel club est le tien", True)
    if not d["calendrier"]:
        ajoute(URGENT, "Schedule", "le calendrier de la saison", True)
    elif calendrier_epuise(d, maintenant) and (not finie or age_h(vu_calendrier, maintenant) > 24 * 7):
        # 30/12 « schedule […] apres plus besoin, redemander au debut de saison » : une fois après le dernier match connu (tournoi),
        # puis une fois par semaine jusqu'au nouveau calendrier
        ajoute(IMPORTANT, "Schedule", "plus aucun match au calendrier en base")
    exports_effectif(d, maintenant, pages, ajoute)

    aujourdhui = local(maintenant).date()
    manquants = matchs_sans_page(d, maintenant)[:PAGES_MATCH_MAX]
    if "saison" in d.get("pannes", ()):  # u 02/01 : le match joué est demandé même si les feuilles ne se lisent pas
        manquants = [g for g in manquants if age_h(simulation(g), maintenant) <= 24]
    if manquants:
        for g in manquants:
            quand = local(simulation(g))
            # « page du match » au registre vaut pour ce match s'il est seul et joué avant aujourd'hui ; sinon il faut son nom
            general = ("page du match", "feuille", "match") if len(manquants) == 1 and quand.date() < aujourdhui else ()
            score = g.get("my_result") in ("W", "L")
            ajoute(IMPORTANT, f"la page du match {lieu(g)}, le {quand:%d/%m}", "pour l'analyser" if score else "le score et l'analyse",
                   mots=(adversaire(g).lower(), *general))

    vu = pages.get("recruiting_id")
    sim = dernier_sim(maintenant)
    if vu is None or (age_h(vu, maintenant) > 24 * 7 if finie else vu < sim):
        ajoute(IMPORTANT, "Recruiting", "tes points et tes offres du jour", True)
    elif points_illisibles(d):
        ajoute(IMPORTANT, "Recruiting", "points absents : exporte-la connecté", True)
    news = pages.get("news_id")
    if age_h(news, maintenant) > 24 * 7:  # u 02/01 : annonces du site, pas les alertes du club : une fois par semaine
        ajoute(IMPORTANT, "News", "les annonces du site, une fois par semaine")
    a_revoir = ecrans_a_revoir(d, maintenant, fait)
    for page, quand in a_revoir.items():
        ajoute(IMPORTANT, page, f"export du {quand:%d/%m}, à refaire avant de saisir", True)
    dev = pages.get("development_id")
    if not finie and (dev is None or dev < entrainement.dernier_coaching(maintenant)):
        ajoute(IMPORTANT, "Player Development", "les progrès de la dernière mise à jour")
    if perimee("prospect_results"):
        ajoute(SUIVI, recherche(bourses_suivantes(d)), "les nouvelles recrues à noter", mots=("prospect search",))
    if perimee("depth_chart_id") and "Depth Chart" not in a_revoir:
        ajoute(IMPORTANT, "Depth Chart", "pour ne donner que les changements")
    if (not d["tactique"] or perimee("game_tactics_id")) and "Game Tactics" not in a_revoir:
        ajoute(IMPORTANT, "Game Tactics", "pour ne donner que les changements")
    if perimee("management") and "Game Management" not in a_revoir:
        ajoute(IMPORTANT, "Game Management", "les minutes et les redshirts")
    if perimee("statistics_id"):
        ajoute(SUIVI, "Statistics", "pour choisir entre deux joueurs proches")
    if perimee("conference_id"):
        ajoute(SUIVI, "Conference", "le classement et le prochain adversaire")
    if fenetre_coachs(d) and (perimee("coaches_id") or perimee("coach_results")):
        ajoute(SUIVI, "Coaches puis Coach Search", "les assistants se changent en ce moment")
    return res


def points_illisibles(d) -> bool:
    return bool(d["recrutement"]) and d["recrutement"][0].get("points") is None


# écran -> (page en base, ce que le registre dit quand il est saisi)
ECRANS = {"Depth Chart": ("depth_chart_id", "depth chart"), "Game Management": ("management", "game management"),
          "Game Tactics": ("game_tactics_id", "game tactics")}


def ecrans_a_revoir(d, maintenant, fait) -> dict:
    """{écran: jour de sa dernière capture} : un changement serait proposé d'après un export d'avant aujourd'hui (u 31/12)."""
    pages = {p["page_type"]: local(instant(p["captured_at"])).date() for p in d["pages"]}
    anciens = {e: pages[t] for e, (t, _) in ECRANS.items() if t in pages and pages[t] < local(maintenant).date()}
    if not anciens or not d["roster"]:
        return {}
    d = meilleur_depth(avec_blesses(d, blessures(d, maintenant)))
    propose = {"Depth Chart": lambda: [x for x in composition(d, fait)[0] if x[2].startswith("Depth Chart :")],
               "Game Management": lambda: gestion(d, fait)[0]}
    # u 02/01 « encore Game Tactics ? » : jamais redemandé pour sa seule date
    return {e: quand for e, quand in anciens.items() if e in propose and propose[e]()}


def exports_effectif(d, maintenant, pages, ajoute) -> None:
    """Alerts après chaque match ; Roster seulement sans effectif, si Alerts ne suffit pas, ou une fois par semaine (30/12)."""
    if not d["roster"]:
        return ajoute(URGENT, "Roster", "ton effectif", True)
    b = blessures(d, maintenant)
    roster_frais = not joues_depuis(d, pages.get("roster_id"), maintenant)
    if "alertes" not in d.get("pannes", ()) and joues_depuis(d, b["vu"], maintenant):
        ajoute(URGENT, "Alerts", "les blessés du dernier match", not roster_frais)
    if b["statut"] == "panne":
        ajoute(URGENT, "Roster", "les blessés du dernier match", True)
    elif b["statut"] == "incomprise":
        ajoute(URGENT, "Roster", "Alerts pas comprise, je vérifie les blessés", True)
    elif b["effectif"]:
        ajoute(IMPORTANT, "Roster", "Alerts annonce un changement d'effectif")
    elif b["revenus"]:
        ajoute(IMPORTANT, "Roster", f"{b['revenus'][0]} n'est plus blessé")
    elif age_h(pages.get("roster_id"), maintenant) > 24 * JOURS_FRAIS["roster_id"]:
        ajoute(SUIVI, "Roster", "une fois par semaine")
    return None


# ---------------------------------------------------------------------------
# Blessés
# ---------------------------------------------------------------------------
def blessures(d, maintenant) -> dict:
    """Qui est blessé au prochain match, d'après Roster, les pages de match et Alerts. {statut, vu (capture d'Alerts), blesses {nom:
    durée}, revenus [noms], effectif, raison}. Statut : « roster » (pris après le dernier match), « alertes » (lue et comprise),
    « incomprise », « panne » (lecture en échec), « absente » (rien depuis le dernier match)."""
    pages = {p["page_type"]: instant(p["captured_at"]) for p in d["pages"]}
    vu_roster = pages.get("roster_id")
    suivant = prochain(d, maintenant)
    jour = alertes.date_jeu(suivant.get("game_date")) if suivant else None
    a = alertes.lire(d.get("alertes"), d["roster"], jour)
    vu = instant(a["vu"])
    frais = lambda quand: quand is not None and not joues_depuis(d, quand, maintenant)  # noqa: E731
    blesses, revenus = {}, []
    for r in d["roster"]:
        if not r.get("injured"):
            continue
        n, depuis = r.get("injury_days") or 0, alertes.date_jeu(r.get("game_date_txt"))
        blesses[r["name"]] = f"{n} jours" if n else ""
        if jour and depuis and not frais(vu_roster) and depuis + dt.timedelta(days=n) <= jour:
            revenus.append(r["name"])
    # la page du match nomme les blessés de ce match (« Jay Adkins (7 days) »), écriture connue
    noms, feuilles = alertes.Noms(d["roster"]), {}
    for g in joues_depuis(d, vu_roster, maintenant):
        f = feuille(d, g)
        texte = next((x.get("blesses") for x in d.get("fatigue") or [] if f and x.get("game_id") == f.get("game_id")), None)
        for bout in re.findall(r"[^()]+\(\d+ days?\)", str(texte or "")):
            jours, dit = alertes.duree(bout)
            for nom in noms.dans(bout):
                if jour is None or jour_de(f) + dt.timedelta(days=jours or 0) > jour:
                    feuilles[nom] = dit
    blesses.update(feuilles)
    res = {"vu": vu, "blesses": blesses, "effectif": "", "raison": a["raison"], "revenus": revenus, "feuilles": bool(feuilles)}
    if vu and frais(vu):
        manquants = [n for n in feuilles if n not in a["blesses"]]
        if a["comprise"] and manquants:
            a["comprise"], res["raison"] = False, f"{manquants[0]}, blessé au dernier match, n'y est pas"
        blesses.update(a["blesses"])
        res["revenus"] = [n for n in blesses if n not in a["blesses"] and (n in revenus or n in a["remis"])]
        res["effectif"] = a["effectif"] if vu_roster is None or vu > vu_roster else ""
    if "alertes" in d.get("pannes", ()) and not frais(vu_roster):
        res["statut"] = "panne"
    elif frais(vu_roster):
        res["statut"] = "roster"
    elif vu and frais(vu):
        res["statut"] = "alertes" if a["comprise"] else "incomprise"
    else:
        res["statut"] = "absente"
    return res


def note_blesses(d, b, maintenant) -> str:
    """Une phrase : les blessés et d'où on le sait. Jamais « aucun blessé » : seulement ce que la page cite."""
    boursiers = {r["name"] for r in d["roster"] if r.get("scholarship")}
    liste = ", ".join(n + (f" ({t})" if t else "") for n, t in b["blesses"].items() if n in boursiers)
    vu = next((p["captured_at"] for p in d["pages"] if p["page_type"] == "roster_id"), None)
    source = f"Alerts du {local(b['vu']):%d/%m %H:%M}" if b["statut"] in ("alertes", "incomprise") else \
        (f"Roster du {local(vu):%d/%m %H:%M}" if vu else "Roster") + (" et la page du match" if b["feuilles"] else "")
    if b["statut"] == "incomprise":
        return f"Blessés : je n'ai pas compris {source} ({b['raison']}) ; Roster tranchera." + (f" Connus : {liste}." if liste else "")
    texte = f"Blessés, d'après {source} : {liste}." if liste else f"Blessés : {source} n'en cite aucun parmi tes boursiers."
    return texte + (" Rien de lu depuis le dernier match." if b["statut"] in ("absente", "panne") else "")


def abrege(nom: str) -> str:
    prenom, _, famille = nom.partition(" ")
    return f"{prenom[:1]}. {famille}"


def avec_blesses(d, b) -> dict:
    """Les données comme si Roster avait dit les blessés d'Alerts et des pages de match : effectif marqué, depth chart refait sans eux.
    L'ordre reste celui de gold.hw_depth_suggest : on ne remplace qu'une case dont le joueur est blessé."""
    nouveaux = {n for n in b["blesses"] if any(r["name"] == n and not r.get("injured") for r in d["roster"])}
    if not nouveaux:
        return d
    roster = [dict(r, injured=True) if r["name"] in nouveaux else r for r in d["roster"]]
    absents = {r["name"] for r in roster if r.get("injured") or not r.get("scholarship")}
    absents |= {g["name"] for g in d["gestion"] if g.get("red_shirt") == "oui"}
    notes = {n["name"]: float(n.get("note") or 0) for n in d["notes"]}
    cases = {(r["pos"], int(r["depth"])): r for r in d["depth"]}
    pris, choix = set(), {}
    for k in RANGS:
        for p in ("PG", "C", "PF", "SF", "SG"):          # ordre du moteur
            prevus = [(cases.get((p, x)) or {}).get("propose") for x in RANGS]
            maitres = sorted((r["name"] for r in roster if re.search(rf"(?:^|\s){p}(?:\s|$)", str(r.get("positions") or ""))
                              and (p not in ("PF", "C") or float(r.get("height_m") or 0) >= GRAND_JOUABLE_M)), key=lambda n: -notes.get(n, 0))
            ordre = [prevus[k - 1], *prevus, *maitres]
            choix[p, k] = next((n for n in ordre if n and n not in absents and n not in pris), None)
            pris.add(choix[p, k])
    depth = []
    for r in d["depth"]:
        nom, actuel = choix[r["pos"], int(r["depth"])], r.get("actuel")
        court = str(actuel or "").replace(" (blessé)", "")
        blesse = "(blessé)" in str(actuel or "") or court in {abrege(n) for n in nouveaux}
        controle = "— vide" if nom is None else "✔" if court == abrege(nom) and not blesse else "🟧 à changer"
        depth.append(dict(r, propose=nom, actuel=(court + (" (blessé)" if blesse else "")) if actuel else None, controle=controle))
    return dict(d, roster=roster, depth=depth)


def lignes_datees(base, maintenant, mots):
    """(instant, ligne) des registres fait-AAAA-MM-JJ.md jusqu'à aujourd'hui qui disent la chose (`mots`) faite."""
    jour = local(maintenant).date()
    for f in sorted(Path(base).glob("fait-????-??-??.md")):
        d = dt.date.fromisoformat(f.stem[5:])
        if d > jour:
            continue
        for ligne in f.read_text(encoding="utf-8").splitlines():
            m = re.search(r"\[(\d{1,2}):(\d{2}) UTC\]", ligne)
            if not m or not plan_commun.fait_pour(ligne, mots):
                continue
            # le registre est daté à Paris : 23:30 UTC appartient au registre du lendemain
            for utc in (d, d - dt.timedelta(days=1)):
                t = dt.datetime(utc.year, utc.month, utc.day, int(m[1]), int(m[2]), tzinfo=dt.timezone.utc)
                if local(t).date() == d:
                    yield t, ligne
                    break


def dernier_placement(base, maintenant, mots=("points de recrutement", "contacts")):
    """Instant de la dernière saisie (`mots`, par défaut les points placés) des registres, ou None.
    29/12 : « corrige les points » — le solde d'une capture d'avant le placement était redonné à dépenser."""
    return max((t for t, _ in lignes_datees(base, maintenant, mots)), default=None)


def points_declares(base, maintenant, capture) -> dict:
    """{nom écrit: points} des lignes « … placés : Nom 7, Nom 7 — … » saisies après la capture Recruiting (30/12 : « change dans la fiche »)."""
    res = {}
    for t, ligne in lignes_datees(base, maintenant, ("points de recrutement",)):
        dit = re.search(r"placés\s*:\s*([^—]+)", ligne)
        if dit and capture and t > capture:
            for nom, n in re.findall(r"([^,·:0-9+]+?)\s*\+?(\d+)\s*(?=[,·]|$)", dit[1].strip()):
                res[nom.strip()] = res.get(nom.strip(), 0) + int(n)
    return res


def avec_points(d, mis: dict) -> dict:
    """Le solde et les contacts d'après les points déclarés placés (nom entier ou nom de famille sans homonyme) ; `d` n'est pas modifié."""
    board, total, a_preciser = [dict(b) for b in d["board"]], 0, []
    for nom, n in mis.items():
        trouves = [b for b in board if b["prospect"] == nom or b["prospect"].endswith(" " + nom)]
        if len(trouves) == 1:
            trouves[0]["contacts"] = (trouves[0].get("contacts") or 0) + n
            total += n
        else:
            a_preciser.append(nom)
    if not total:
        return {**d, "a_preciser": a_preciser} if a_preciser else d
    etat = [dict(e, points=max((e.get("points") or 0) - total, 0) if e.get("points") is not None else None) for e in d["recrutement"]]
    return {**d, "board": board, "recrutement": etat, "a_preciser": a_preciser, "solde_calcule": True}


def dernier_sim(maintenant) -> dt.datetime:
    """Dernier 9 h (Pacifique) passé : le recrutement est mis à jour après chaque journée."""
    p = instant(maintenant).astimezone(PACIFIQUE)
    s = p.replace(hour=9, minute=0, second=0, microsecond=0)
    return s if s <= p else s - dt.timedelta(days=1)


# ---------------------------------------------------------------------------
# Composition
# ---------------------------------------------------------------------------
def _court(nom: str) -> str:
    prenom, _, reste = str(nom).partition(" ")
    return f"{prenom[:1]}. {reste}" if reste else prenom


def meilleur_depth(d) -> dict:
    """u 30/12 : « s'il y a meilleur, prends le meilleur joueur » : les cinq titulaires au total de notes le plus haut (le +/- départage), puis les
    remplaçants ; un poste sans autre joueur est doublé par un titulaire d'ailleurs (le jeu le permet). Sans vivier lu : l'ordre de la vue."""
    vivier = d.get("vivier") or []
    if not vivier:
        return d
    blesses = {r["name"] for r in d.get("roster") or [] if r.get("injured")}
    par_poste = {p: sorted((v for v in vivier if v["pos"] == p and v["name"] not in blesses),
                           key=lambda v: (-float(v["note"] or 0), -float(v.get("pm") or 0), v["name"])) for p in POSTES}
    valeur = lambda v: float(v["note"] or 0) * 1000 + float(v.get("pm") or 0)  # noqa: E731
    memo = {}

    def mieux(i, pris):
        if i == len(POSTES):
            return 0.0, ()
        cle_ = (i, pris)
        if cle_ not in memo:
            choix = [(mieux(i + 1, pris)[0] - 10 ** 6, (None,) + mieux(i + 1, pris)[1])]  # poste laissé vide : seulement faute de joueur
            for v in par_poste[POSTES[i]]:
                if v["name"] not in pris:
                    total, suite = mieux(i + 1, pris | {v["name"]})
                    choix.append((total + valeur(v), (v["name"],) + suite))
            memo[cle_] = max(choix, key=lambda c: c[0])
        return memo[cle_]

    titulaires = dict(zip(POSTES, mieux(0, frozenset())[1]))
    pris, choix, doubles = {n for n in titulaires.values() if n}, {}, {}
    for p in POSTES:
        choix[p, 1] = titulaires[p]
    for k in (2, 3):
        for p in POSTES:
            libre = next((v["name"] for v in par_poste[p] if v["name"] not in pris), None)
            if libre:
                pris.add(libre)
            elif k == 2:
                libre = next((v["name"] for v in par_poste[p] if v["name"] != choix[p, 1]), None)
                if libre:
                    doubles[p, k] = next((q for q in POSTES if titulaires[q] == libre), None)
            choix[p, k] = libre
    actuels = {(r["pos"], int(r["depth"])): r.get("actuel") for r in d.get("depth") or []}
    depth = []
    for (p, k), nom in choix.items():
        actuel = actuels.get((p, k))
        saisi = bool(nom) and bool(actuel) and actuel == _court(nom)
        note = next((v["note"] for v in par_poste[p] if v["name"] == nom), None)
        depth.append({"pos": p, "depth": k, "propose": nom, "actuel": actuel, "double": doubles.get((p, k)), "note": note,
                      "controle": "✔" if saisi else "—" if not nom else "🟧 à changer" if actuel else "🟧 à saisir"})
    return dict(d, depth=depth)


def composition(d, fait):
    """(lignes, tableau de la fiche, note) à partir de gold.hw_depth_suggest (boursiers valides seulement)."""
    rangs = {(r["pos"], int(r["depth"])): r for r in d["depth"]}
    if not any(r.get("propose") for r in rangs.values()):
        return [(URGENT, "Question", "Depth chart : aucun boursier disponible trouvé, exporte Roster")], None, None
    lignes, changements, chez_les_titulaires = [], [], False
    for p in POSTES:
        if not (rangs.get((p, 1)) or {}).get("propose"):
            lignes.append((URGENT, "Composition", f"Depth Chart : aucun boursier disponible qui maîtrise {p} — "
                                                  "laisse le titulaire actuel et dis-le-moi"))
        for k in RANGS:
            r = rangs.get((p, k))
            if r and r.get("propose") and str(r.get("controle")).startswith("🟧"):
                changements.append(f"{p} {RANGS[k]} : {r['propose']} (au lieu de {r.get('actuel') or 'vide'})")
                chez_les_titulaires |= k == 1
    note = None
    if not changements:
        note = "Depth chart : rien (le proposé est déjà enregistré)."
    elif deja(fait, "depth chart", "composition"):
        note = "Depth chart : rien (saisi aujourd'hui, registre)."
    elif not any(r.get("actuel") for r in rangs.values()):
        lignes.append((URGENT, "Composition", "Depth Chart : saisis celui de la fiche (PG à C : titulaire, 2e, 3e)"))
    else:
        lignes.append((URGENT if chez_les_titulaires else IMPORTANT, "Composition", "Depth Chart : " + " ; ".join(changements)))
    return lignes, fiche_md.depth_chart(d["depth"], {n["name"]: n.get("note") for n in d["notes"]}, not deja(fait, "depth chart", "composition")), note


def exhibition(d, g):
    """Exhibition = test : elle ne compte ni au classement ni pour le redshirt."""
    jeunes = sorted((r for r in d["roster"] if r.get("scholarship") and not r.get("injured")
                     and r.get("class") in ("FR", "RS FR", "SO")), key=lambda r: -(r.get("si") or 0))[:5]
    if not jeunes:
        return []
    noms = ", ".join(f"{r['name']} ({r['pos']})" for r in jeunes)
    return [(IMPORTANT, "Composition", f"Exhibition {lieu(g)} : mets les jeunes boursiers titulaires ({noms}) — elle ne "
                                       "compte pas ; reviens au depth chart de la fiche ensuite")]


def gestion(d, fait):
    """(lignes, tableau de la fiche, note) : une ligne seulement pour ce qui contredit une règle de l'écran."""
    if not d["gestion"]:
        return [], "", None
    titulaires = {r["propose"] for r in d["depth"] if int(r["depth"]) == 1 and r.get("propose")}
    fautes, voulus = [], {}
    for g in d["gestion"]:
        minutes = g.get("max_minutes")
        if g.get("red_shirt") == "oui" and minutes:
            voulus[g["name"]] = 0
            fautes.append(f"{g['name']} (redshirt) : Playing Time 0 (actuel {minutes})")
        elif g.get("name") in titulaires and minutes is not None and minutes < MINUTES_TITULAIRE_MIN:
            voulus[g["name"]] = MINUTES_MOYEN
            fautes.append(f"{g['name']} (titulaire) : Playing Time {MINUTES_MOYEN} (actuel {minutes})")
    saisi = deja(fait, "game management")
    tableau = fiche_md.game_management(d["gestion"], d["roster"], voulus, not saisi)
    if not fautes:
        return [], tableau, "Game Management : rien (titulaires à 15 min ou plus, redshirts à 0)."
    if saisi:
        return [], tableau, "Game Management : rien (saisi aujourd'hui, registre)."
    return [(IMPORTANT, "Composition", "Game Management : " + " ; ".join(fautes))], tableau, None


# ---------------------------------------------------------------------------
# Tactique
# ---------------------------------------------------------------------------
def reglage_joue(s):
    return (entier(s.get("my_pace")), s.get("my_emphasis"), entier(s.get("my_zone_pct")), entier(s.get("my_pressure_pct")),
            entier(s.get("my_extend")))


def annee_de_saison(s) -> int:
    j = jour_de(s)
    return j.year if j.month >= 7 else j.year - 1


def bilan(matchs, reglage) -> tuple:
    r = [s["my_result"] for s in matchs if reglage_joue(s) == reglage]
    return r.count("W"), r.count("L")


def plan_reference(d):
    """(réglage à tenir, motif chiffré). Le plan validé, sauf si la saison en base le condamne et qu'un autre fait mieux."""
    officiels = [s for s in d["saison"] if s.get("game_day") and s.get("game_type") != "Exhibition"
                 and s.get("my_result") in ("W", "L")]
    courante = max((annee_de_saison(s) for s in officiels), default=None)
    saison = [s for s in officiels if annee_de_saison(s) == courante]
    v, def_ = bilan(saison, REFERENCE)
    attendus = sum(1 for g in d["calendrier"] if joue(g) and g.get("game_type") != "Exhibition")
    complet = len(saison) >= 0.8 * attendus  # des feuilles manquantes (les victoires, souvent) fausseraient le jugement
    if complet and v + def_ >= MATCHS_POUR_JUGER and v < def_:
        autres = {reglage_joue(s) for s in saison} - {REFERENCE}
        bons = []
        for r in autres:
            w, l = bilan(saison, r)
            if None not in r and w + l >= MATCHS_POUR_JUGER and w / (w + l) >= 0.6:
                bons.append((w / (w + l), w + l, r, w, l))
        if bons:
            _, _, r, w, l = max(bons, key=lambda x: (x[0], x[1]))
            return r, f"{w} V, {l} D avec lui cette saison, contre {v} V, {def_} D avec l'ancien réglage"
    if v + def_ == 0:
        return REFERENCE, "ce réglage a fait 6 victoires de suite au 07/11"
    return REFERENCE, f"{nb(v, 'victoire')} et {nb(def_, 'défaite')} avec ce réglage cette saison"


def tactique(d, fait):
    """(lignes, section « Game Start » de la fiche, note) : le début du match, dans l'ordre de l'écran."""
    if not d["tactique"]:
        return [], None, None
    a = d["tactique"][0]
    ref, motif = plan_reference(d)
    zone, pression = entier(a.get("zone_pct")), entier(a.get("pressure_pct"))
    mode_voulu = MODE_REFERENCE if ref == REFERENCE else a.get("sub_mode")
    rangs = [("Pace", entier(a.get("pace")), ref[0]), ("Inside/Outside Emphasis", a.get("emphasis"), ref[1]),
             ("Zone %", zone, ref[2]), ("Pressure %", pression, ref[3]), ("Extend", entier(a.get("extend")), ref[4]),
             ("Man % (reste)", None if None in (zone, pression) else 100 - zone - pression, 100 - ref[2] - ref[3]),
             ("Substitution Mode", a.get("sub_mode"), mode_voulu)]
    rangs = [(nom, actuel, voulu, mode(actuel) != mode(voulu) if nom == "Substitution Mode" else actuel != voulu) for nom, actuel, voulu in rangs]
    f = lambda nom, v: "?" if v is None else str(v) if "%" in nom else montre(v)  # noqa: E731
    changements = [f"{nom} {f(nom, voulu)} (actuel {f(nom, actuel)})" for nom, actuel, voulu, change in rangs if change and nom != "Man % (reste)"]
    saisi = deja(fait, "tactique", "game tactics")
    section = jeu.game_start(rangs, motif, not saisi)
    if not changements:
        return [], section, f"Tactique : rien (réglage enregistré = plan à tenir ; {motif})."
    if saisi:
        return [], section, "Tactique : rien (saisie aujourd'hui, registre)."
    return [(URGENT, "Tactique", "Game Tactics, Game Start : mets " + ", ".join(changements) + f" — {motif}")], section, None


# « Game Tactics saisies » déclaré : la mi-temps est sur cet écran (30/12, elle était redemandée)
MOTS_MI_TEMPS = ("ajustements", "half time", "game tactics")


def mi_temps(d, fait, ajustes=None):
    """(lignes, section « Half Time Adjustments » de la fiche, note) : un ajustement qui ne peut jamais servir remonte avant celui qui le masque."""
    if "ajustements" in d.get("pannes", ()):
        return [], None, "Ajustements de mi-temps illisibles, au prochain passage."
    if jeu.gardes(d["ajustements"], d.get("mi_temps_garde")):
        return [], jeu.half_time(d["ajustements"], False, garde=True), None
    phrase = jeu.phrase_mi_temps(d["ajustements"])
    vu = next((instant(p["captured_at"]) for p in d["pages"] if p["page_type"] == "game_tactics_id"), None)
    saisi = deja(fait, *MOTS_MI_TEMPS) or bool(ajustes and vu and vu < ajustes)
    section = jeu.half_time(d["ajustements"], not saisi)
    if not phrase:
        return [], section, None
    if saisi:
        return [], section, "Ajustements de mi-temps : saisis après le dernier export ; exporte Game Tactics pour le vérifier."
    return [(URGENT, "Tactique", phrase)], section, None


# ---------------------------------------------------------------------------
# Recrutement
# ---------------------------------------------------------------------------
def emplacements(d) -> list:
    """4 lignes (groupe, qui) : les départs d'abord (le mieux noté en premier), puis les postes les plus faibles."""
    notes = [n for n in d["notes"] if n.get("groupe") in GROUPES]
    partants = sorted((n for n in notes if n.get("part_fin_saison")),
                      key=lambda n: (-float(n.get("note") or 0), GROUPES.index(n["groupe"]), n["name"]))
    slots = [(n["groupe"], f"{n['name']} part") for n in partants][:4]
    reste = {g: max((float(n.get("note") or 0) for n in notes if n["groupe"] == g and not n.get("part_fin_saison")), default=0.0)
             for g in GROUPES}
    faibles = sorted(GROUPES, key=lambda g: (reste[g], GROUPES.index(g)))
    for g in faibles:
        if len(slots) < 4 and g not in [s for s, _ in slots]:
            slots.append((g, "renfort"))
    for g in faibles:
        if len(slots) < 4:
            slots.append((g, "renfort"))
    if "Grand" not in [s for s, _ in slots]:      # au moins un grand
        slots[-1] = ("Grand", "renfort")
    return slots


def candidats(d) -> list:
    """Recrues engageables de la liste actuelle (une recrue prise ailleurs n'y est plus), les meilleures d'abord."""
    board = {b["prospect"]: b for b in d["board"] if b.get("engageable_cette_saison") and b.get("class") in ENGAGEABLES}
    res, vus = [], set()
    for f in d["fiches"]:
        b = board.get(f["name"])
        vus.add(f["name"])
        if not b or not str(f["verdict"]).startswith(("🟥", "🟧")) or (recrues.hors_portee(b) and not b.get("contacts")):
            continue
        rang = 0 if str(f["verdict"]).startswith("🟥") else 2
        res.append({"nom": f["name"], "groupe": f["poste"], "classe": b["class"], "etat": b.get("state"),
                    "taille": f.get("height_m") or b.get("height_m"), "fiche": True, "now": f.get("note_now"),
                    "plafond": f.get("note_plafond"), "equipes": b.get("teams_interested"), "offerte": bool(b.get("we_offered")),
                    "cle": (not b.get("contacts"), rang, -float(f.get("note_plafond") or 0), -float(f.get("note_now") or 0),
                            b.get("teams_interested") or 0, f["name"])})
    rangs_board = {"cible": 1, "cible hors région": 3, "secondaire": 4}
    for nom, b in board.items():
        if nom in vus or b.get("verdict") not in rangs_board or (recrues.hors_portee(b) and not b.get("contacts")):
            continue
        res.append({"nom": nom, "groupe": groupe(b["pos"]), "classe": b["class"], "etat": b.get("state"),
                    "taille": b.get("height_m"), "fiche": False, "si": b.get("si"), "pot": b.get("pot"),
                    "equipes": b.get("teams_interested"), "offerte": bool(b.get("we_offered")),
                    "cle": (not b.get("contacts"), rangs_board[b["verdict"]], -(b.get("pot") or 0), -(b.get("si") or 0),
                            b.get("teams_interested") or 0, nom)})
    res = [c for c in res if c["groupe"] != "Grand" or float(c["taille"] or 0) >= GRAND_MIN_M]
    return sorted(res, key=lambda c: c["cle"])


def tableau_recrues(d) -> list:
    """[{groupe, qui, choix: [cible, remplaçant 1, remplaçant 2]}] : d'abord toutes les cibles, puis les remplaçants."""
    lignes = [{"groupe": g, "qui": q, "choix": []} for g, q in emplacements(d)]
    cands, pris = candidats(d), set()
    for _ in range(3):
        for ligne in lignes:
            c = next((c for c in cands if c["groupe"] == ligne["groupe"] and c["nom"] not in pris), None)
            if c:
                ligne["choix"].append(c)
                pris.add(c["nom"])
    return lignes


def cellule(c) -> str:
    if c is None:
        return "aucune en base"
    infos = [c["classe"], c.get("etat") or "?", f"{fr(c.get('taille'), 2)} m"]
    infos.append(f"note {fr(c.get('now'))} → {fr(c.get('plafond'))}" if c["fiche"]
                 else f"SI {c.get('si')} · pot {c.get('pot')}, page à ouvrir")
    if c.get("equipes") is not None:
        infos.append(f"{c['equipes']} éq.")
    if c.get("offerte"):
        infos.append("offerte")
    return f"{c['nom']} ({', '.join(infos)})"


def fiche_recrues(lignes, saison: str, mises=None) -> str:
    """Les 4 lignes de recrues qui peuvent signer pour la saison prochaine ; les points du jour sont dans la case de la cible."""
    t = [f"## Recrutement : les recrues de {saison}", "", "| Priorité | Poste (qui part) | Cible | Remplaçant 1 | Remplaçant 2 |", "|---|---|---|---|---|"]
    for i, ligne in enumerate(lignes):
        prio = SUIVI if ligne["qui"] == "renfort" else (URGENT if i < 2 else IMPORTANT)
        choix = [cellule(ligne["choix"][k] if k < len(ligne["choix"]) else None) for k in range(3)]
        if ligne["choix"] and (n := (mises or {}).get(ligne["choix"][0]["nom"])):
            choix[0] += f" : +{nb(n, 'point')} 🔁"
        t.append(f"| {prio} | {ligne['groupe']} ({ligne['qui']}) | {' | '.join(choix)} |")
    return "\n".join(t)


def attente_points(d, fait, bloque: bool, placement, points) -> str:
    """Pourquoi aucun point n'est à placer maintenant ; vide si on peut les placer."""
    vu = next((p["captured_at"] for p in d["pages"] if p["page_type"] == "recruiting_id"), None)
    if bloque or points is None:
        return "Les points du jour attendent l'export Recruiting" + ("." if points is None else f" ({points} au dernier export).")
    if d.get("solde_calcule"):
        return "Solde calculé d'après les points placés au registre ; le prochain export Recruiting le confirmera."
    if placement and vu and instant(vu) < placement:
        return "Points déjà placés après le dernier export Recruiting : nouveau solde au prochain."
    if deja(fait, "points", "contacts", "recrutement"):
        return "Points déjà placés aujourd'hui (registre)."
    if points < POINTS_UTILES:
        return f"On attend d'en avoir {POINTS_UTILES} : en dessous, on ne lance pas une recrue de plus."
    return ""


def etat_recrutement(d, fait, bloque: bool, placement) -> str:
    """La ligne montrée quand aucun point n'est placé : ce qu'on attend, ou ce qui manque."""
    if not d["recrutement"]:
        return ""
    points = d["recrutement"][0].get("points")
    if points is None:
        return ("- **Recrutement** : ton dernier export Recruiting n'affiche pas tes points : réexporte-la connecté, "
                "ou dis-moi le chiffre « Recruiting Point(s) ».")
    if not bloque and points < POINTS_UTILES:
        return (f"- **Recrutement** : {points} points sur 45, rien à placer aujourd'hui : on attend d'en avoir {POINTS_UTILES} "
                "(2 de plus par jour ; seuil choisi par moi).")
    attente = attente_points(d, fait, bloque, placement, points)
    return f"- **Recrutement** : {attente}" if attente else ""


def recrutement(d, fait, bloque: bool, maintenant, placement=None):
    """(lignes, sections de la fiche, note, points placés aujourd'hui)."""
    etat = d["recrutement"][0] if d["recrutement"] else {}
    points, bourses, plan = etat.get("points"), bourses_suivantes(d), recrues.plan_par_saison(d)
    attente = attente_points(d, fait, bloque, placement, points)
    a_placer = 0 if attente else max(points - recrues.reserve(etat), 0)
    if not d["board"]:
        lignes, bas, mises, note = [], None, {}, "Recrutement : il me manque la liste des recrues (Recruiting, Prospect Search)."
    elif bourses == 0:
        lignes, bas, mises, note = juniors(d, fait, plan[1], a_placer, bloque, maintenant)
    else:
        lignes, bas, mises, note = signables(d, fait, a_placer, bloque)
    recherchees, classes = (plan[1]["places"], recrues.JUNIORS) if bourses == 0 else (bourses or 0, ENGAGEABLES)
    deja_mis = sum(b.get("contacts") or 0 for b in d["board"] if b["class"] in classes)
    sections = [recrues.section_points(etat, sum(mises.values()), attente, recherchees, deja_mis, bourses == 0), recrues.section_plan(d, plan, etat.get("bourses")), bas]
    if d["board"]:
        sections.append("\n".join(recrues.simulation_high(d)))
    return lignes, sections, " ".join(x for x in (note, attente and f"Recrutement : {attente}") if x), sum(mises.values())


def ligne_points(mises: dict, points: int, visees: int, saison: str) -> tuple:
    noms = " · ".join(f"{nom} +{n}" for nom, n in mises.items())
    qui = f"{len(mises)} des {visees} recrues visées" if len(mises) < visees else nb(len(mises), "recrue")
    return (URGENT if points >= POINTS_URGENT else IMPORTANT, "Académie/Draft", f"Recruiting : place {points} points sur {qui} pour {saison} : {noms}")


def juniors(d, fait, saison, points: int, bloque: bool, maintenant):
    """Aucune bourse la saison prochaine (28/12 : « j'ai beaucoup de recrutements, il faut que je les utilise ») : les points vont aux HS JR
    et JC FR, qui arrivent la saison d'après, autant que de places (30/12 : « pk tu m'as parler simplement de tanner riggins et kaminski »)."""
    nom = recrues.nom_saison(d, saison["rang"])
    choix, manque = recrues.cibles(d, saison)
    mises, lignes = recrues.repartir(points, choix), []
    if mises:
        lignes.append(ligne_points(mises, points, len(choix), nom))
    vu = next((p["captured_at"] for p in d["pages"] if p["page_type"] == "prospect_results"), None)
    if manque and not deja(fait, "prospect search") and (not choix or age_h(vu, maintenant) > 24):
        postes = ", ".join(manque) if choix else f"{nb(saison['places'], 'place')} à remplir en {nom}"
        lignes.append((IMPORTANT, "Académie/Draft", f"{recherche(0)}, puis dis « fait » : aucune recrue en base pour {postes}"))
    return lignes, recrues.section_cibles(d, saison, choix, manque, mises, not bloque), mises, "Recrutement : aucune bourse la saison prochaine."


def signables(d, fait, points: int, bloque: bool):
    """Des bourses la saison prochaine : HS SR et JC SO, 4 lignes (règle utilisateur) ; points à parts égales sur les cibles, offres, pages."""
    tableau = tableau_recrues(d) if d["notes"] else []
    choisies = [ligne["choix"][0] for ligne in tableau if ligne["choix"]]
    saison = recrues.nom_saison(d, 1)
    if not choisies:
        bas = fiche_recrues(tableau, saison) if tableau else None
        return [(IMPORTANT, "Académie/Draft", f"{recherche(None)}, puis dis « fait » : aucune recrue en base ne peut signer")], bas, {}, None
    part, reste = divmod(points, len(choisies))
    mises = {c["nom"]: part + (1 if i < reste else 0) for i, c in enumerate(choisies)} if points else {}
    lignes = [ligne_points(mises, points, len(choisies), saison)] if mises else []
    a_offrir = [c["nom"] for c in choisies if not c["offerte"]]
    if not bloque and a_offrir and not deja(fait, "offre", "bourse"):
        lignes.append((IMPORTANT, "Académie/Draft", f"Recruiting : offre de bourse à {', '.join(a_offrir)} (gratuite ; la retirer remet l'intérêt à zéro)"))
    a_ouvrir = [c["nom"] for ligne in tableau for c in ligne["choix"] if not c["fiche"]]
    if not bloque and a_ouvrir:
        lignes.append((IMPORTANT, "Académie/Draft", f"Recruiting : ouvre la page joueur de {', '.join(a_ouvrir)}, puis dis « fait » : je les note"))
    return lignes, fiche_recrues(tableau, saison, mises), mises, None


# ---------------------------------------------------------------------------
# Coachs, matchs
# ---------------------------------------------------------------------------
def coachs(d, fait):
    """(lignes, tableau de la fiche, note) : un assistant nommé contre un meilleur libre, seulement quand le jeu le permet."""
    staff = [c for c in d["coachs"] if c.get("groupe") == "nous"]
    ouvert = fenetre_coachs(d)
    principal = "garde : le renvoyer fait chuter l'intérêt des recrues qu'on suit"
    decisions = {c["coach"]: principal if "head" in str(c.get("role")).lower() else
                 "garde" if ouvert else "garde : ne se change pas pendant la conférence" for c in staff}

    def rend(lignes, note):
        return lignes, fiche_md.coachs(staff, decisions), note

    if not ouvert:
        return rend([], "Coachs : rien (les assistants sont figés pendant la conférence).")
    nous = [c for c in staff if "assist" in str(c.get("role")).lower()]
    libres = [c for c in d["coachs"] if str(c.get("groupe")).startswith("libre")]
    if not nous or not libres:
        return rend([], "Coachs : il me manque Coaches et Coach Search.")
    pire, mieux = min(nous, key=lambda c: c["total"]), max(libres, key=lambda c: c["total"])
    gain = mieux["total"] - pire["total"]
    if gain < GAIN_COACH:
        return rend([], f"Coachs : rien (meilleur libre à {gain:+d} sur ton assistant le plus faible, il faut {GAIN_COACH:+d}).")
    if deja(fait, "coach"):
        return rend([], "Coachs : rien (fait aujourd'hui, registre).")
    decisions[pire["coach"]] = f"remplace par {mieux['coach']} (total {mieux['total']}) 🔁"
    return rend([(IMPORTANT, "Coachs", f"Coaches : remplace {pire['coach']} (total {pire['total']}) par {mieux['coach']} "
                                       f"(total {mieux['total']}, recrutement {mieux['rec']}) — un recrutement de coach par jour")], None)


def analyse(d, maintenant):
    """Dernier match officiel récent dont la page est en base : défaite chiffrée contre nos victoires, fatigue excessive."""
    joues = [g for g in calendrier(d) if joue(g) and g.get("game_type") != "Exhibition" and feuille(d, g)]
    if not joues or age_h(simulation(joues[-1]), maintenant) > MATCH_RECENT_H:
        return []
    g = joues[-1]
    s = feuille(d, g)
    lignes = []
    if g["my_result"] == "L":
        marge = abs(s.get("my_margin") or 0) or abs((g.get("visitor_pts") or 0) - (g.get("home_pts") or 0))
        victoires = [x for x in d["saison"] if x.get("my_result") == "W" and x.get("game_day")
                     and x.get("game_type") != "Exhibition" and annee_de_saison(x) == annee_de_saison(s)]

        def moyenne(cle):
            v = [float(x[cle]) for x in victoires if x.get(cle) is not None]
            return round(sum(v) / len(v)) if v else "?"

        def pct(cle):
            return "?" if s.get(cle) is None else round(float(s[cle]))

        lignes.append((IMPORTANT, "Analyse", (
            f"Défaite {lieu(g)} de {marge} points : eux à 3 points {pct('opp_three_pct')} % (dans nos victoires "
            f"{moyenne('opp_three_pct')} %), près du cercle {pct('opp_rim_pct')} % ({moyenne('opp_rim_pct')} %) ; nous à "
            f"3 points {pct('three_pct')} % ({moyenne('three_pct')} %)")))
    fatigues = str(next((x.get("noms") for x in d["fatigue"] if x.get("game_id") == s.get("game_id")), None) or "").strip()
    if fatigues and fatigues.lower() != "none":
        lignes.append((IMPORTANT, "Analyse", f"Fatigue excessive au dernier match : {fatigues} — elle dure jusqu'à la fin "
                                             "de saison, baisse son Playing Time"))
    return lignes


# u 30/12 : « marge ça veut dire quoi, tu peux faire expected défaite ou win et on voit »
AVANTAGE_DOMICILE, ECART_SERRE = 3.0, 5.0  # points


def ecart_moyen(d, nom):
    """Points marqués moins points encaissés par match d'après le classement ; None si inconnu."""
    c = next((c for c in d["classement"] if c.get("team") == nom), None)
    if not c or c.get("pf") is None or c.get("pa") is None:
        return None
    return float(c["pf"]) - float(c["pa"])


def bilan_adverse(d, nom) -> str:
    c = next((c for c in d["classement"] if c.get("team") == nom), None)
    e = ecart_moyen(d, nom)
    if e is None:
        return ""
    return f"{c['rank']}e, {c['conf_w']}-{c['conf_l']} en conférence, {f'{e:+.1f}'.replace('.', ',')} pts par match"


def cle_match(g) -> str:
    return f"{g.get('game_no')}|{adversaire(g)}|{g.get('sim_time')}"


def pronostic(d, g):
    """(« V » ou « D », serré ?) : notre écart moyen moins le leur, plus l'avantage du terrain ; None sans classement."""
    nous, eux = ecart_moyen(d, g["home"] if g["is_home"] else g["visitor"]), ecart_moyen(d, adversaire(g))
    if nous is None or eux is None:
        return None
    prevu = nous - eux + (AVANTAGE_DOMICILE if g["is_home"] else -AVANTAGE_DOMICILE)
    return ("V" if prevu >= 0 else "D"), abs(prevu) < ECART_SERRE


def dit_pronostic(p) -> str:
    if not p:
        return "⬜"
    return ("victoire attendue" if p[0] == "V" else "défaite attendue") + (", serré" if p[1] else "")


def suivi_pronostics(d, maintenant, anciens) -> tuple:
    """(pronostics à garder, phrase du bilan) : chaque match à venir garde le dernier pronostic fait avant lui ; joué, il est comparé."""
    gardes = dict(anciens or {})
    for _, g in restants(d, maintenant):
        p = pronostic(d, g)
        if p:
            gardes[cle_match(g)] = p[0]
    juges = [(gardes[cle_match(g)], g["my_result"]) for g in calendrier(d)
             if g.get("my_result") in ("W", "L") and cle_match(g) in gardes]
    justes = sum((prevu == "V") == (reel == "W") for prevu, reel in juges)
    return gardes, f"Mes pronostics jusqu'ici : {justes} juste{'s' if justes > 1 else ''} sur {len(juges)}." if juges else ""


def note_prochain(d, maintenant) -> str:
    g = prochain(d, maintenant)
    if not g:
        return "Prochain match : aucun au calendrier en base."
    eux = bilan_adverse(d, adversaire(g))
    return f"Prochain match : {lieu(g)} ({g['game_type']}), {jour_heure(simulation(g))}" + (f" ; eux : {eux}" if eux else "") + "."


def jour_heure(quand) -> str:
    """« mercredi 30/12 18:00 », heure de Paris."""
    p = local(quand)
    return f"{heure_paris.JOURS[p.weekday()]} {p:%d/%m %H:%M}"


def restants(d, maintenant) -> list:
    """[(instant, match)] des matchs à venir, dans l'ordre."""
    return [(simulation(g), g) for g in calendrier(d) if g.get("not_played") and simulation(g) and simulation(g) > instant(maintenant)]


def a_venir(d, maintenant, n=3) -> list:
    """[(quand, quoi)] des n prochains matchs et de la prochaine mise à jour de l'entraînement, pour la partie « Ensuite »."""
    res = [(q, f"{lieu(g)} ({COMPETITIONS.get(g['game_type'], g['game_type'])})") for q, g in restants(d, maintenant)[:n]]
    if res:
        fin = entrainement.prochain_coaching(maintenant) + dt.timedelta(hours=entrainement.FIN_DU_MATIN)
        res.append((fin, "Player Development à exporter (mise à jour de l'entraînement)"))
    return [(jour_heure(q), quoi) for q, quoi in sorted(res, key=lambda x: x[0])]


def tableau_matchs(d, maintenant, n=6, bilan="") -> str:
    lignes = [(jour_heure(q), adversaire(g), "domicile" if g["is_home"] else "extérieur", COMPETITIONS.get(g["game_type"], g["game_type"]),
               bilan_adverse(d, adversaire(g)) or "⬜", dit_pronostic(pronostic(d, g))) for q, g in restants(d, maintenant)[:n]]
    return fiche_md.prochains_matchs(lignes, bilan)


def etude(base=BASE) -> list:
    """Ce que la dernière étude du moteur (etude_me_hardwood.py) a trouvé, en une ou deux phrases sans jargon (30/12), puis son lien ;
    vide sans étude."""
    f = Path(base) / "etude-me.md"
    if not f.exists():
        return []
    t = f.read_text(encoding="utf-8")
    jour = re.search(r"(\d{2}/\d{2})/\d{4}", t.split("\n", 1)[0])
    bloc = t.partition("## En clair")[2].partition("\n## ")[0]
    return [*[l[2:].strip() for l in bloc.splitlines() if l.startswith("- ")][:2],
            f"Étude du moteur du {jour.group(1) if jour else 'dernier passage'} : {plan_commun.DEPOT}outputs/hardwood/etude-me.md"]


# ---------------------------------------------------------------------------
# Assemblage
# ---------------------------------------------------------------------------
def developpement(d, maintenant, fait, declare=None):
    """(lignes, sections de la fiche, note) de l'écran Player Development : UN entraînement supplémentaire pour l'équipe (30/12), et la
    progression entre deux exports. `declare` : (option, date, source) de la dernière déclaration de l'utilisateur."""
    boursiers = [r for r in d["roster"] if r.get("scholarship")]
    jour = lambda q: f"{local(q):%d/%m}"  # noqa: E731
    illisible = bool(set(d.get("pannes", ())) & {"developpement", "reglages"})
    opt, source = entrainement.actuel((d["reglages"] or [None])[0], declare, jour)
    liste = entrainement.besoins(boursiers, entrainement.minutes(boursiers, d["stats"], d["depth"]))
    voulu, pourquoi = entrainement.choisir(opt, liste)
    saisi = deja(fait, *entrainement.MOTS)
    change = voulu is not None and voulu != opt and not saisi
    sections = [entrainement.section(opt, voulu, pourquoi, source, liste, change)]
    noms = {r["name"] for r in boursiers}
    sections.append("\n".join(entrainement.evolution(d["developpement"], noms, jour, opt)))
    notes = ["Player Development illisible, au prochain passage."] if illisible else []
    if d["developpement"] and (absents := entrainement.non_lus(d["developpement"][0]["rangs"], noms)):
        notes.append(f"Player Development : boursiers pas lus sur la page : {', '.join(absents)}.")
    if not change:
        return [], sections, " ".join([f"Entraînement : {'saisi aujourd’hui (registre)' if saisi else f'garde {voulu or opt}'} ; {pourquoi}.", *notes])
    quand = f"avant {jour_heure(entrainement.prochain_coaching(maintenant))}"
    dit = lambda o: f"{o} ({entrainement.EN_FRANCAIS[o]})" if o in entrainement.EN_FRANCAIS else o  # noqa: E731  u 30/12
    action = (f"Player Development : passe Additional Training de {dit(opt)} à {dit(voulu)} {quand} — {pourquoi}" if opt else
              f"Player Development : règle Additional Training sur {dit(voulu)} {quand} — {pourquoi}")
    return [(IMPORTANT, "Entraînement", action)], sections, " ".join(notes) or None


def controles(d, maintenant, etat, places: int, attente_recrues: bool) -> str:
    """« quand est ce que tu decides ? » (30/12) : chaque décision, sa prochaine date, ce qui la déclenche et l'export qu'elle demande.
    `places` : points placés aujourd'hui ; `attente_recrues` : le solde affiché ne vaut plus (export attendu ou déjà dépensé)."""
    pages = {p["page_type"]: instant(p["captured_at"]) for p in d["pages"]}
    suivants, saison = restants(d, maintenant), recrues.nom_saison(d, 1)
    echeance = lambda page: f"{local(pages[page] + dt.timedelta(days=JOURS_FRAIS[page])):%d/%m}" if page in pages else "au plus tôt"  # noqa: E731
    match = f"avant le match de {jour_heure(suivants[0][0])}, puis avant chaque match" if suivants else "au prochain calendrier"
    apres = f"après le match de {jour_heure(suivants[0][0])}, puis après chaque match" if suivants else "au prochain match"
    dernier = f"après la saison (dernier match au calendrier : {local(suivants[-1][0]):%d/%m})" if suivants else "maintenant : la saison est finie"
    coaching = jour_heure(entrainement.prochain_coaching(maintenant))
    points = etat.get("points")
    if places:
        reprise = f"aujourd'hui, puis le {local(recrues.prochaine_depense(points - places, dernier_sim(maintenant), POINTS_UTILES)):%d/%m} ({POINTS_UTILES} points de nouveau)"
    elif attente_recrues or points is None:
        reprise = f"dès que l'export montre {POINTS_UTILES} points"
    else:
        reprise = f"le {local(recrues.prochaine_depense(points, dernier_sim(maintenant), POINTS_UTILES)):%d/%m} ({POINTS_UTILES} points)"
    adjoints = "maintenant, jusqu'au premier match de conférence" if fenetre_coachs(d) else dernier
    return fiche_md.calendrier([
        ("Composition et minutes", match, "blessés, fatigue, notes", "Alerts après chaque match"),
        ("Tactique (début du match, mi-temps)", apres, f"changée si ce réglage perd plus qu'il ne gagne sur {MATCHS_POUR_JUGER} matchs et qu'un autre gagne 6 fois sur 10",
         f"la page du match ; Game Tactics le {echeance('game_tactics_id')}"),
        ("Analyse", apres, "une défaite est expliquée par les tirs, comparée à nos victoires", "la page du match"),
        ("Entraînement supplémentaire", f"avant {coaching}, puis avant chaque jeudi et dimanche", "ce qui manque à ceux qui jouent, et si ça monte", "Player Development, le soir même après 21:00"),
        ("Points de recrutement", reprise, "les recrues déjà suivies d'abord, puis le plan par saison", "Recruiting"),
        ("Nouvelles recrues à suivre", f"le {echeance('prospect_results')}, puis chaque semaine", "région, potentiel, taille, équipes déjà dessus", "Prospect Search"),
        ("Signatures", f"saison {saison} : 5e mise à jour du recrutement pour les lycéens, plus tard pour les JC", "offre de bourse à chaque recrue suivie", "Recruiting"),
        ("Redshirts", "avant la fin de la saison", "case cochée, 5 matchs au plus, Playing Time 0", f"Game Management le {echeance('management')}"),
        ("Entraîneurs adjoints", adjoints, f"un libre qui fait au moins {GAIN_COACH} de mieux au total des six notes", "Coaches et Coach Search"),
        ("Entraîneur principal", dernier, "son âge et ses notes, contre l'intérêt des recrues qu'on perdrait", "Coaches et Coach Search"),
        ("Étude du moteur", "à chaque plan", "ce que les matchs joués prouvent sur nos réglages", "rien de plus"),
        ("Finances", "jamais", "ce jeu n'a ni budget ni transferts", "—")])


def construire(d, maintenant, fait="", erreurs=None, placement=None, ajustes=None, declare=None, pronostics=None):
    """{'lignes': [(priorité, catégorie, action)], 'notes': [str], 'fiche': str | None, 'demain', 'etude', 'sans'}."""
    erreurs = erreurs or {}
    bloquantes = {k: v for k, v in erreurs.items() if k not in OPTIONNELLES}
    if bloquantes:
        return plan_commun.lecture_incomplete(bloquantes, "hardwood")
    d = a_l_heure({**{k: (d.get(k) or []) for k in REQUETES}, "pannes": sorted(erreurs), "solde_calcule": d.get("solde_calcule"),
                    "mi_temps_garde": d.get("mi_temps_garde"), "a_dire": d.get("a_dire")}, maintenant)
    a_exporter = exports(d, maintenant, fait)
    lignes, notes, sections = lignes_exports(a_exporter), [], []
    bloque = {page for _, _, page, _, b in a_exporter if b}
    if not d["own"] or not d["roster"] or not d["calendrier"]:
        lignes.append((URGENT, "Question", "J'attends les exports ci-dessus avant de décider ; dis « fait » ensuite"))
        return {"lignes": lignes, "notes": [], "fiche": None, "sans": SANS}
    g = prochain(d, maintenant)
    b = blessures(d, maintenant)
    d = meilleur_depth(avec_blesses(d, b))
    a_revoir, visibles = ecrans_a_revoir(d, maintenant, fait), []
    for page, quand in a_revoir.items():
        fait += f"\n- {ECRANS[page][1]} saisi"  # ni ligne ni case rouge sur cet écran
        visibles.append(f"- **{page}** : je ne te dis pas quoi changer, ton dernier export date du {quand:%d/%m} "
                        "(tu as pu modifier depuis).")
    attendus, minutes = [x for x in ("Alerts", "Roster") if x in bloque], None
    if attendus:
        lignes.append((URGENT, "Question", f"Depth chart et minutes : j'attends {' et '.join(attendus)} d'après le dernier match"))
        sections.append(f"## Depth Chart\n\n⬜ En attente : {' et '.join(attendus)} dit qui est blessé.")
        if b["statut"] == "incomprise":
            notes.append(note_blesses(d, b, maintenant))
    else:
        notes.append(note_blesses(d, b, maintenant))
        comp, tableau, note = composition(d, fait)
        if g and g.get("game_type") == "Exhibition":
            lignes += exhibition(d, g)
        else:
            lignes += comp
            notes.append(note)
        sections.append(tableau)
        l, minutes, note = gestion(d, fait)
        lignes += l
        notes.append(note)
    for partie in (tactique(d, fait), mi_temps(d, fait, ajustes)):
        lignes += partie[0]
        sections.append(partie[1])
        notes.append(partie[2])
    sections.append(minutes)
    l, tableaux, note = developpement(d, maintenant, fait, declare)
    lignes += l
    sections += tableaux
    notes.append(note)
    # export dit fait ou refusé mais aucune capture depuis la mise à jour du jeu : le solde en base est périmé
    vu = next((instant(p["captured_at"]) for p in d["pages"] if p["page_type"] == "recruiting_id"), None)
    perime = vu is None or (age_h(vu, maintenant) > 24 * 7 if saison_finie(d) else vu < dernier_sim(maintenant))
    attente = "Recruiting" in bloque or perime
    l, tableaux, note, places = recrutement(d, fait, attente, maintenant, placement)
    lignes += l
    sections += tableaux
    notes.append(note)
    if not places:
        visibles.append(etat_recrutement(d, fait, attente, placement))
    if "coachs" not in erreurs:
        l, tableau, note = coachs(d, fait)
        lignes += l
        sections.append(tableau)
        notes.append(note)
    etat = d["recrutement"][0] if d["recrutement"] else {}
    sections.append(controles(d, maintenant, etat, places, attente or bool(placement and vu and vu < placement)))
    lignes += analyse(d, maintenant)
    if "saison" in erreurs:
        notes.append("Feuilles de match illisibles : tactique gardée sur le plan validé, pas d'analyse.")
    if "fiches" in erreurs:
        notes.append("Fiches recrues illisibles (requête trop longue) : classement sur la liste des prospects seulement.")
    notes.append(note_prochain(d, maintenant))
    notes.append(plan_commun.derniere_capture([p["captured_at"] for p in d["pages"]], maintenant))
    lignes.sort(key=lambda x: RANG[x[0]])
    gardes, bilan = suivi_pronostics(d, maintenant, pronostics)
    sections = [fiche_md.a_faire(lignes), tableau_matchs(d, maintenant, bilan=bilan), *sections, calendrier_exports.de("hardwood", d, maintenant)]
    fiche = "\n\n".join([f"# Hardwood — fiche du {local(maintenant):%d/%m %H:%M} ({CLUB})", *[s for s in sections if s]]) + "\n"
    visibles = [v for v in visibles if v] + list(d.get("a_dire") or [])
    if visibles and not any(c not in ("Export", "Question", "Analyse") for _, c, _ in lignes):
        visibles = [forme_commune.VIDE, "", *visibles]
    return {"details": {"faire": visibles} if visibles else {}, "lignes": lignes, "notes": [n for n in notes if n], "fiche": fiche, "demain": a_venir(d, maintenant), "etude": etude(),
            "sans": SANS + tuple("Tactique" if p == "Game Tactics" else "Composition" for p in a_revoir),
            "pronostics": gardes}


def rendre(plan, maintenant, lien_fiche=None, exports_seuls=False) -> str:
    return plan_commun.rendre(plan, maintenant, "Hardwood", f"({CLUB})", lien_fiche, exports_seuls)


def registres_dits(base, maintenant) -> dict:
    """Ce que l'utilisateur garde en l'état (mi-temps-garde.json) et ce qu'on lui doit de dire ce jour (a-dire-AAAA-MM-JJ.md)."""
    garde, a_dire = Path(base) / "mi-temps-garde.json", Path(base) / f"a-dire-{local(maintenant).date().isoformat()}.md"
    return {"mi_temps_garde": json.loads(garde.read_text(encoding="utf-8"))["seuils"] if garde.exists() else None,
            "a_dire": [x for x in a_dire.read_text(encoding="utf-8").splitlines() if x.strip()] if a_dire.exists() else []}


def main(argv=None, executer=None, base=BASE) -> int:
    def avec_registres(d, maintenant, fait, erreurs):
        registre = Path(base) / "pronostics.json"
        anciens = json.loads(registre.read_text(encoding="utf-8")) if registre.exists() else {}
        capture = next((instant(p["captured_at"]) for p in d["pages"] if p["page_type"] == "recruiting_id"), None)
        d = avec_points(d, points_declares(base, maintenant, capture))
        d = {**d, **registres_dits(base, maintenant)}
        plan = construire(d, maintenant, fait, erreurs, dernier_placement(base, maintenant),
                          dernier_placement(base, maintenant, MOTS_MI_TEMPS), entrainement.reglage_declare(base), anciens)
        if d.get("a_preciser"):
            plan["notes"].append(f"Points placés sur « {', '.join(d['a_preciser'])} » : plusieurs recrues ou aucune à ce nom, donne le nom entier.")
        if plan["pronostics"] != anciens:
            registre.parent.mkdir(parents=True, exist_ok=True)
            registre.write_text(json.dumps(plan["pronostics"], ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        return plan

    return plan_commun.main(argv, jeu="hardwood", doc=__doc__, lire_jeu=lire, construire=avec_registres, exports=exports,
                            rendre_jeu=rendre, base=base, executer=executer, page=fiche_html_hardwood.ecrire)


if __name__ == "__main__":
    sys.exit(main())

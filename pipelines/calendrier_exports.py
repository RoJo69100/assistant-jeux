"""Les exports de la semaine, jour par jour, pour chaque jeu (utilisateur, 30/12 : « est-ce qu'il y a un calendrier qui me dit […] quand tu
demanderas les exports »).

Aucune règle n'est recopiée ici : on rejoue la fonction d'exports du jeu pour les 7 prochains jours, à l'heure de la liste de la nuit (00:30), en
supposant que chaque liste est faite le matin même à 10:00. Une règle changée dans le jeu change donc le calendrier. Les pages de match viennent du calendrier des matchs : elles
sont demandées au premier passage qui suit le match. BasketVibe a son propre calendrier (calendrier_basketvibe.py).
Fonctions pures. Test : pipelines/test_calendrier_exports.py.
"""
import copy
import datetime as dt
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from plan_commun import instant, local  # noqa: E402

JOURS = 7
LISTE, FAIT = dt.time(0, 30), dt.time(10, 0)  # tâches planifiées de 00:21 à 00:41 ; exports du matin, choisi par Claude
NOMS = ("lun", "mar", "mer", "jeu", "ven", "sam", "dim")
TITRE = "## Exports de la semaine"


def listes(maintenant) -> list:
    """Les 7 prochaines listes de la nuit, heure de Paris."""
    ici = local(maintenant)
    return [dt.datetime.combine(ici.date() + dt.timedelta(days=i), LISTE, ici.tzinfo) for i in range(1, JOURS + 1)]


def derouler(demander, faire, etat, maintenant) -> list:
    """[(heure de la liste, [page, …])]. `demander(etat, t)` : pages demandées ; `faire(etat, pages, t)` : l'état une fois ces exports faits."""
    etat = copy.deepcopy(etat)
    etat = faire(etat, demander(etat, maintenant), instant(maintenant))  # la liste d'aujourd'hui est faite
    res = []
    for t in listes(maintenant):
        pages = demander(etat, t)
        res.append((t, pages))
        etat = faire(etat, pages, dt.datetime.combine(t.date(), FAIT, t.tzinfo))
    return res


def section(jours: list, matchs: list) -> str:
    """Le tableau de la fiche. `matchs` : [(coup d'envoi, « adversaire (genre) », page à exporter ensuite ou None)]. Les pages demandées tous les jours
    sont dites une fois, au-dessus."""
    if not jours:
        return ""
    fixes = [p for p in jours[0][1] if all(p in ps for _, ps in jours)]
    lignes, avant = [], jours[0][0] - dt.timedelta(days=1)
    for t, pages in jours:
        du_jour = sorted((m for m in matchs if local(m[0]).date() == t.date()), key=lambda m: instant(m[0]))
        apres = [m[2] for m in matchs if m[2] and avant < instant(m[0]) + dt.timedelta(hours=2) <= t]
        demande = [p for p in dict.fromkeys([*apres, *pages]) if p not in fixes]
        lignes.append(f"| {NOMS[t.weekday()]} {t:%d/%m} | " + ("<br>".join(f"{local(q):%H:%M} {nom}" for q, nom, _ in du_jour) or "—") + " | "
                      + ("<br>".join(demande) or ("rien d'autre" if fixes else "rien")) + " |")
        avant = t
    return "\n".join([TITRE, "", *([f"Chaque jour : {', '.join(fixes)}.", ""] if fixes else []), "| Jour | Matchs | Ce que je te demanderai |", "|---|---|---|", *lignes])


def de(jeu: str, *a) -> str:
    """La section du jeu ; jamais d'exception : une règle illisible coûte cette section, pas le plan."""
    try:
        return globals()[jeu](*a)
    except Exception as x:  # noqa: BLE001
        print(f"calendrier des exports ({jeu}) pas calculé : {type(x).__name__} {str(x)[:200]}", file=sys.stderr)
        return ""


# ---- Six Zero League ----------------------------------------------------------------------------------------------------------

ADRESSES_SZ = {"Équipe → Players": "/teams/mine/players", "Équipe → Tactique": "/teams/mine/tactics/default", "Équipe → Training": "/teams/mine/training",
               "Transferts": "/transfers", "Finances": "/finances/mine", "Équipe → U18": "/teams/mine/u18", "Infrastructure": "/infrastructure/mine"}


def sixzeroleague(d, maintenant) -> str:
    import aujourdhui_sixzeroleague as sz
    demander = lambda e, t: [x[2] for x in sz.exports(e, t) if x[2] in ADRESSES_SZ or x[2] == "League"]  # noqa: E731

    def faire(e, pages, t):
        e["captures"] = [*e["captures"], *({"endpoint": ADRESSES_SZ[p], "captured_at": t} for p in pages if p in ADRESSES_SZ)]
        e.update({k: e.get(k) or [{}] for k in ("finances", "entrainement", "tactique") if k in e})
        if "League" in pages:
            e["calendrier"] = [dict(s, captured_at=t) for s in e["calendrier"]]
        return e
    return section(derouler(demander, faire, d, maintenant), [(s["scheduled_at"], f"{sz.etiquette(s)} {s.get('opponent') or '?'}", f"page du match {s.get('opponent') or '?'}")
                                                              for s in sz.mes_matchs(d) if instant(s["scheduled_at"]) > instant(maintenant)])


# ---- Hardwood -----------------------------------------------------------------------------------------------------------------

TYPES_HW = {"Recruiting": "recruiting_id", "News": "news_id", "Player Development": "development_id", "Prospect Search (USA Central, bouton Search)": "prospect_results",
            "Depth Chart": "depth_chart_id", "Game Tactics": "game_tactics_id", "Game Management": "management", "Statistics": "statistics_id",
            "Conference": "conference_id", "Coaches puis Coach Search": "coaches_id", "Schedule": "schedule_id", "Roster": "roster_id"}


def hardwood(d, maintenant) -> str:
    import aujourdhui_hardwood as hw
    # après un match : Alerts et sa page ; les blessés font redemander Roster, ce qu'on ne sait pas d'avance
    # Schedule : une fois, le nouveau calendrier n'est pas connu d'avance
    demander = lambda e, t: [x[2] for x in hw.exports(e, t) if x[2] in TYPES_HW and not (x[2] == "Roster" and "semaine" not in x[3])  # noqa: E731
                             and not (x[2] == "Schedule" and e.get("schedule_fait")) and "à refaire" not in x[3]]  # dépend de la saisie du jour

    def faire(e, pages, t):
        types = {TYPES_HW[p] for p in pages} | ({"coach_results"} if "Coaches puis Coach Search" in pages else set())
        e["pages"] = [p for p in e["pages"] if p["page_type"] not in types] + [{"page_type": x, "captured_at": t} for x in types]
        e["tactique"] = e.get("tactique") or [{}]
        e["schedule_fait"] = e.get("schedule_fait") or "Schedule" in pages
        return e
    return section(derouler(demander, faire, d, maintenant), [(s, f"{hw.lieu(g)}", f"Alerts, puis la page du match {hw.lieu(g)}")
                                                              for g in hw.calendrier(d) if (s := hw.simulation(g)) and s > instant(maintenant)])


# ---- Team Soccer --------------------------------------------------------------------------------------------------------------

TABLES_TS = {"Matchs": "matches", "Effectif": "players", "Finances": "team_finances", "Stade": "stadiums", "Scout jeunes": "youth_academies",
             "Transferts": "transfer_listings", "Gymnase (entraînement)": "player_training_assignments", "Ligue": "series", "Forum": "forum_posts"}


def teamsoccer(d, maintenant) -> str:
    import aujourdhui_teamsoccer as ts
    court = {**{c[1]: c[2] for c in ts.CLUBS}, **{c[0]: c[2] for c in ts.CLUBS}}
    demander = lambda e, t: [(x[2], x[1]) for x in ts.exports(e, t) if x[2] in TABLES_TS]  # noqa: E731

    def faire(e, pages, t):
        for page, nom in pages:
            club = next((c for c in ts.CLUBS if c[1] == nom), None)
            e["captures"] = [*(e["captures"] or []), {"endpoint": TABLES_TS[page], "q_team_id": club[0] if club else None, "marche": club[3] if club else None, "quand": t}]
            if page == "Finances":
                e["finances"] = [dict(f, captured_at=t) if f["team_id"] == club[0] else f for f in e["finances"] or []]
        return e
    jours = []
    for t, pages in derouler(demander, faire, d, maintenant):
        par = {}
        for page, nom in pages:
            par.setdefault(page, []).append(court.get(nom))
        jours.append((t, [p if None in noms or len(noms) == len(ts.CLUBS) else f"{p}, {noms[0]}" for p, noms in par.items()]))
    return section(jours, [(m["match_date"], f"{ts.adversaire_de(m)} ({m['competition']}, {court[m['my_team_id']]})",
                            f"page du match {ts.adversaire_de(m)}") for m in d["matchs"] or [] if m["my_team_id"] in court and instant(m["match_date"]) > instant(maintenant)
                           and m["status"] not in ("cancelled", "postponed", "forfeit")])


# ---- Derby Manager ------------------------------------------------------------------------------------------------------------

PAGES_DM = {"Équipe": "Équipe", "Finances": "Finances", "School": "School", "Installations": "Installations", "Graduates": "Graduates",
            "Marché": "Marché", "Transferts": "Transferts", "Classement de la ligue": "Classement"}


def derbymanager(d, maintenant) -> str:
    import aujourdhui_derbymanager as dm
    demander = lambda e, t: [x[2] for x in dm.exports(e, t) if x[2] in PAGES_DM]  # noqa: E731

    def faire(e, pages, t):
        faites = {PAGES_DM[p] for p in pages}
        e["exports"] = [dict(x, derniere=t.isoformat()) if any(x["page"].startswith(p) for p in faites) else x for x in e["exports"] or []]
        return e
    return section(derouler(demander, faire, d, maintenant),
                   [(dm.coup(m), f"{m['opponent']} ({dm.genre(m)})", "rapport des matchs") for m in dm.a_venir(d, maintenant)])


# ---- Tennis Web Manager -------------------------------------------------------------------------------------------------------

def tenniswebmanager(etat, maintenant) -> str:
    """Les tours (lundi et jeudi 8 h) et l'export demandé, selon la règle du jeu (dernier relevé périmé)."""
    import aujourdhui_tenniswebmanager as tw
    demander = lambda e, t: ["les deux fiches, le journal, le calendrier, les tournois (CSV)"] if tw.exports(e, tw.tour_a_preparer(t)) else []  # noqa: E731

    def faire(e, pages, t):
        if pages:
            e["releves"][-1].update(tour=tw.tour_a_preparer(t) - 1, date=t.date().isoformat())
        return e
    ici = local(maintenant)
    premier = tw.tour_a_preparer(maintenant)
    tours = [(dt.datetime.combine(tw.date_tour(n), dt.time(tw.HEURE_DU_TOUR), ici.tzinfo), f"tour {tw.nom_tour(n)}", None)
             for n in range(premier, premier + 3)]
    return section(derouler(demander, faire, etat, maintenant), tours)


# ---- Hockey Nation ------------------------------------------------------------------------------------------------------------

def hockeynation(releves, today, maintenant, ouverts=None, matchs=()) -> str:
    """Les écrans des règles de début de saison, tant qu'ils servent ; `matchs` : [(coup d'envoi, « équipe contre adversaire », page)]."""
    import debut_saison_hockeynation as ds
    if not releves or maintenant is None or not isinstance(today.get("season_day"), int):
        return ""
    demander = lambda e, t: [x for _, _, x in ds.exports_du_jour(e["releves"], {**today, "season_day": today["season_day"] + (local(t).date() - local(maintenant).date()).days},  # noqa: E731
                                                                 local(t).replace(tzinfo=None), e["ouverts"])]

    def faire(e, pages, t):
        dits, vu = " ; ".join(pages), local(t).replace(tzinfo=None)
        if "Coach Center" in dits:          # demandé une fois pour choisir : ensuite la raison n'est plus là
            e["ouverts"]["coachs"] = None
        if "Contract talks" in dits:
            e["ouverts"]["reponses"] = None
        e["releves"].update({r: vu for ecran, r in ds.ROUTES.items() if ecran in dits}, **({ds.RECHERCHE: vu} if ds.LIBRES in pages else {}))
        return e
    return section(derouler(demander, faire, {"releves": dict(releves), "ouverts": dict(ouverts or {})}, maintenant), list(matchs))

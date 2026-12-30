"""Les lectures du 29/12 du plan Hockey Nation sur le vrai SQL : les vues du dépôt, chargées dans un PostgreSQL jetable.

  python -I pipelines/test_hockeynation_sql.py   (code 1 si un cas se trompe)

Aucune base du projet n'est touchée ; sans serveur utilisable : « NON JOUÉ », code 0 (pg_jetable.py).
"""
import datetime as dt
import sys
import uuid
from pathlib import Path

ICI = Path(__file__).resolve().parent
sys.path.insert(0, str(ICI))
import aujourdhui_hockeynation as hn  # noqa: E402
import echange_hockeynation as ec  # noqa: E402
import essai_lignes_hockeynation as el  # noqa: E402
import match_engine_etat as me  # noqa: E402
import pg_jetable  # noqa: E402
import recruteurs_hockeynation as rc  # noqa: E402
import test_echange_hockeynation as te  # noqa: E402
import test_essai_lignes_hockeynation as tl  # noqa: E402

# définitions des vues lues, dans l'ordre où elles ont été créées
SQL = ["sql/silver/015_hn_base.sql", "sql/gold/019_hn_gold.sql", "sql/silver/016_hn_league.sql", "sql/silver/019_hn_games_team_level.sql",
       "sql/silver/021_hn_fixes_2026_10_25.sql", "sql/gold/021_hn_fixes_2026_10_25.sql", "sql/silver/023_hn_trade_offers.sql", "sql/gold/027_hn_decisions.sql",
       "sql/silver/056_hn_games_team_level_repli.sql", "create view gold.hn_today as select current_date - 3 as day1"]
ISL21, U21 = (next(i for i, e in me.EQUIPES_ID.items() if e == eq) for eq in ("ISL21", "U21"))
HUA, PRO, LIGUE = hn.ft.ID["HUA"], hn.ft.ID["PRO"], str(uuid.uuid5(uuid.NAMESPACE_DNS, "ligue"))
NATIONS = {n: str(uuid.uuid5(uuid.NAMESPACE_DNS, n)) for n in ("Canada", "Germany", "Iceland")}
JOUR1 = "2026-12-27"


def uid(x):
    return str(uuid.uuid5(uuid.NAMESPACE_DNS, x))


def patineur(nom, poste, rang=None, note=None, comp=None, forts=None, faible=None, pays="Canada", age=17, **k):
    """Joueur comme l'API le rend ; comp : {compétence: (niveau, au plafond)} ; note=None : pas encore repéré."""
    return {"id": uid(nom), "firstname": "A", "lastname": nom, "age": age, "draftRank": rang, "rating": note, "positions": [poste], "nationId": NATIONS[pays],
            "skater": True, "scoutedTimes": k.pop("vus", 0), "skills": [{"id": i, "lvl": n, "max": m} for i, (n, m) in comp.items()] if comp else k.pop("skills", None),
            "talents": {"strongest": forts, "weakest": faible} if forts else None, "team": {"city": "X", "nickname": "Y", "own": k.pop("own", False)}, **k}


HUIT = {"SKA": (2, True), "END": (6, False), "PWR": (6, False), "SHO": (3, True), "PAS": (5, False), "DEF": (10, True), "CHK": (8, False), "DSC": (4, True)}
THORSSON = patineur("Þórsson", "LD", None, 56, HUIT, ["DEF", "CHK"], "SKA", "Iceland", 18)
VEILLE, MATIN, SOIR = "2026-12-22T10:00:00Z", "2026-12-28T10:00:00Z", "2026-12-28T20:00:00Z"


# 30/12 : trois Sveinbjörnsson ; celui que Louisville propose n'est vu qu'à Louisville (son U21, puis la page des échanges, sans ses compétences)
KARL, ARNI = (patineur("Sveinbjörnsson", p, None, n, HUIT, ["DEF", "CHK"], "SKA", "Iceland", 19) for p, n in (("RD", 50), ("LD", 43)))
KARL, ARNI = {**KARL, "id": uid("karl"), "firstname": "Karl"}, {**ARNI, "id": uid("arni"), "firstname": "Árni"}
SVE = te.SVE


def evenements():
    t3 = [tl.CASES[f"L3 {p}"] for p in ("LW", "C", "RW")]
    return [{"id": "e1", "num": 1, "time": 100, "period": 1, "type": "Shot", "shooter": t3[0], "goalie": "g"},
            {"id": "e2", "num": 2, "time": 300, "period": 1, "type": "Shot", "shooter": "x", "goalie": "g"},
            {"id": "e3", "num": 3, "time": 303, "period": 1, "type": "Hit", "hitter": t3[1], "victim": "x"}]


def nouvelle(quand, contenu, **liens):
    """Une News comme l'API la rend."""
    return {"date": quand, "content": contenu, "links": [{"name": n, "text": x} for n, x in liens.items()]}


def fin_de_contrat(nom, statut, *offres, humeur="happy", salaire=1000000):
    """Joueur de la page Contract talks ; offres : salaires demandés, tour après tour."""
    talk = {"status": statut, "mood": humeur, "logs": [{"salary": x} for x in offres], "salary": offres[-1], "years": 3} if statut else None
    return {"firstname": "A", "lastname": nom, "age": 26, "rating": 70, "goalie": False, "contracts": [{"salary": salaire}], "contractTalk": talk}


def pages():
    maintenant = dt.datetime.now(dt.timezone.utc)
    il_y_a = lambda h: (maintenant - dt.timedelta(hours=h)).isoformat()  # noqa: E731
    nous = lambda own=True: {"id": HUA, "city": "Huaraz", "nickname": "Lamas", "own": own, "level": "TOUR"}  # noqa: E731
    eux = {"id": uid("rivaux"), "city": "Oslo", "nickname": "Owls", "own": False, "level": "TOUR"}
    match = {"id": uid("match"), "type": "Tournament", "scheduledAt": il_y_a(20), "status": "ended", "teams": {"home": nous(), "away": eux}, "homeScore": 2, "awayScore": 5}
    detail = {"id": uid("match"), "scheduledAt": il_y_a(20), "result": {"homeScore": 2, "awayScore": 5},
              "teams": {"home": {**nous(), "stats": {"shots": 33, "ppAttempts": 5}}, "away": {**eux, "stats": {"shots": 29, "ppAttempts": 1}}},
              "summary": {"scoring": [{"teamId": HUA, "strength": "PP"}, {"teamId": HUA, "strength": "EVEN"}, {"teamId": eux["id"], "strength": "PP"}]},
              "events": evenements(), "boxscore": {}, "players": {"home": [{"id": v, "lastname": v, "skater": True} for l in tl.lignes().values() for v in l.values()], "away": []}}
    sans = {**match, "id": uid("sans"), "scheduledAt": il_y_a(40)}
    # 30/12 : programme relevé avant le match (aucun score), puis page du match exportée
    lu = {"id": uid("lu"), "type": "Tournament", "scheduledAt": il_y_a(10), "status": "scheduled", "teams": {"home": eux, "away": nous()}}
    page_lue = {**detail, "id": uid("lu"), "scheduledAt": il_y_a(10), "result": {"homeScore": 0, "awayScore": 2}, "teams": {"home": detail["teams"]["away"], "away": detail["teams"]["home"]}, "events": []}
    return [
        ("/world", {"nations": [{"id": i, "name": n, "abbr": n[:3]} for n, i in NATIONS.items()]}, VEILLE),
        ("/season-current", {"seasonNumber": 28}, MATIN),
        (f"/league/{LIGUE}/draft-class?season=27", {"draftees": [patineur("Ancien", "LD", 30, 50, HUIT, ["DEF", "CHK"], "SKA", vus=3)]}, VEILLE),
        (f"/league/{LIGUE}/draft-class?season=28", {"draftees": [patineur("Vu", "LD", 5, 52, HUIT, ["DEF", "CHK"], "SKA", vus=3), patineur("Moitie", "C", 9, 48, vus=1, forts=["SHO", "PAS"], faible="DSC"),
                                                                   patineur("Inconnu", "G", 60, pays="Germany"), patineur("Maison", "RW", 40, 45, HUIT, ["DEF", "CHK"], "SKA", own=True)]}, MATIN),
        (f"/club/{PRO}/draft-picks", [{"id": uid(f"p{t}"), "round": t, "rank": r, "leagueId": LIGUE, "team": eux} for t, r in ((1, 2), (2, 22))], MATIN),
        (f"/club/{PRO}/scouting-staff", [{"id": uid("chef"), "firstname": "D", "lastname": "Chef", "age": 60, "position": "RD", "nationId": NATIONS["Canada"], "job": {"head": True, "contract": {"salary": 1500}}},
                                         {"id": uid("adj"), "firstname": "Z", "lastname": "Adjoint", "age": 47, "position": "LW", "nationId": NATIONS["Germany"], "job": {"head": False, "contract": {"salary": 1000}}}], MATIN),
        (f"/club/{PRO}/scouting-assignments", [{"id": uid("m1"), "scoutId": uid("chef"), "leagueId": LIGUE, "duration": 7, "daysElapsed": 2, "daysLeft": 5}], MATIN),
        ("/office/scout-applications", {"canHire": True, "applications": [{"scout": {"id": uid("cand"), "firstname": "C", "lastname": "Andidat", "age": 50, "position": "G", "nationId": NATIONS["Germany"]}}]}, SOIR),
        (f"/club/{PRO}/scouting-budget-overview", {"numScouts": 2, "maxScouts": 8, "budgetLeft": 595000, "seasonBudget": 300000, "projections": {"budgetNextSeason": 745000}, "headScoutHired": True}, MATIN),
        (f"/player/{THORSSON['id']}", THORSSON, il_y_a(30)),
        ("/trade-center/search", [{**THORSSON, "rating": 55}, patineur("Autre", "C", None, 60, HUIT, ["DEF", "CHK"], "SKA")], il_y_a(60)),
        (f"/team/{HUA}/lineups", [{"id": "A", "lines": tl.lignes(False)}], il_y_a(200)),
        (f"/team/{HUA}/lineups", [{"id": "A", "lines": tl.lignes()}], il_y_a(25)),
        (f"/team/{HUA}/schedule", [match, sans, lu], il_y_a(1)),
        (f"/game/{uid('lu')}", page_lue, il_y_a(1)),
        (f"/game/{uid('match')}", detail, il_y_a(1)),
        (f"/user-tournament-team/{HUA}/roster", {"id": HUA, "own": True, "level": "TOUR", "players": []}, il_y_a(48)),
        (f"/team/{uid('louisville')}/roster", {"id": uid("louisville"), "own": False, "city": "Louisville", "nickname": "Colonels", "level": "U21", "players": [KARL]}, il_y_a(47)),
        (f"/team/{ISL21}/roster", {"id": ISL21, "own": True, "city": "Iceland", "nickname": None, "level": "U21N", "players": [ARNI]}, il_y_a(46)),
        (f"/team/{U21}/roster", {"id": U21, "own": True, "city": "M", "nickname": "Sheep", "level": "U21", "players": [
            {**patineur("Libre", "LW", None, 44, HUIT, ["DEF", "CHK"], "SKA"), "tradable": True}, {**patineur("Bloque", "RW", None, 48, HUIT, ["DEF", "CHK"], "SKA"), "tradable": False}]}, il_y_a(45)),
        (f"/club/{PRO}/expiring-players", [fin_de_contrat("Attend", "waiting_for_gm", 2000000), fin_de_contrat("Repond", "waiting_for_gm", 2000000, 1800000), fin_de_contrat("Rien", None)], il_y_a(20)),
        (f"/club/{PRO}/news", {"news": [
            nouvelle(il_y_a(5), "{coach} rejected your offer as Head Coach of the {team1}. He accepted the offer as Head Coach of the {team2}.", coach="Simo Neuf", team1="Cows", team2="Hawks"),
            nouvelle(il_y_a(6), "{player} rejected your offer.", player="Dennis Libre"), nouvelle(il_y_a(80), "{coach} rejected your offer as Assistant Coach of the {team1}.", coach="Vieux Refus", team1="Cows"),
            nouvelle(il_y_a(4), "The agent of {player} answered your contract offer.", player="A Repond"), nouvelle(il_y_a(30), "The agent of {player} answered your contract offer.", player="A Attend"),
            nouvelle(il_y_a(3), "{player} improved his Skating.", player="A Rien")]}, il_y_a(1)),
        ("/trade-center/trade-offers", [{"id": uid("offre"), "teams": {}, "assets": {"offering": [{"player": {k: v for k, v in KARL.items() if k not in ("skills", "talents")}}], "receiving": [{"draftPick": {"round": 1}}]}}], il_y_a(1)),
    ]


def lignes(lu):
    return [dict(zip(lu[0], r)) for r in lu[1]]


def cas(connexion, executer):
    def essai(q):
        try:
            return executer(q), None
        except Exception as e:  # noqa: BLE001
            return None, str(e)[:300]
    requetes = {"recruteurs": rc.Q_RECRUTEURS, "classe": rc.Q_CLASSE.format(jour1=JOUR1), "cibles": ec.requete([te.CIBLE, SVE, {"nom": "O'Neil"}]), "nos_joueurs": ec.requete_nos(["U21"]),
                "saisies": el.Q_SAISIES.format(id=HUA, depuis=(dt.date.today() - dt.timedelta(days=3)).isoformat()), "tournoi": hn.ds.Q_TOURNOI,
                "refus": hn.ds.Q_REFUS, "reponses": hn.ds.Q_REPONSES, "negos": hn.ds.Q_NEGOS}
    pg_jetable.inserer(connexion, "hockeynation", "api", [])
    for nom, q in requetes.items():
        r, x = essai(q)
        yield f"base vide, {nom} : aucune erreur, aucune ligne", x is None and r[1] == [], x or r
    hors_club = next("select" + b[len("select"):] for b in hn.Q_DIVERS.split("\nunion all ") if "'roster_hors_club'" in b)
    vide, x = essai(hors_club)
    yield "base vide, Roster hors club : une ligne par équipe, sans date", x is None and len(vide[1]) == 3 and all(hn.json.loads(v)["dernier_paris"] is None if isinstance(v, str)
                                                                                                                else v["dernier_paris"] is None for _, v in vide[1]), x or vide
    pg_jetable.inserer(connexion, "hockeynation", "api", [("x", "https://hockey-nation.com", "https://hockey-nation.com/api" + u, {"status": 200, "body": c}, q) for u, c, q in pages()])
    lus = {}
    for nom, q in requetes.items():
        lus[nom], x = essai(q)
        yield f"{nom} : lecture sans erreur", x is None, x
        yield f"{nom} : passe par public.sql_ro (une colonne nommée « t » y casse la réponse)", "t" not in lus[nom][0], lus[nom][0]
        yield f"{nom} : tient dans une adresse HTTPS", len(q) < 4000, len(q)
    if None in lus.values():
        return

    e = rc.entrees(lus["recruteurs"], lus["classe"])
    yield "recruteurs : poste, pays, salaire, chef", [(s["nom"], s["poste"], s["pays"], s["salaire"], s["chef"]) for s in sorted(e["scouts"], key=lambda s: s["nom"])] == \
        [("D Chef", "RD", "Canada", 1500, True), ("Z Adjoint", "LW", "Germany", 1000, False)], e["scouts"]
    yield "candidatures, budget et choix", (e["candidats"][0]["nom"], e["candidats"][0]["pays"], e["budget"]["budget_left"], sorted(c["rang"] for c in e["choix"]), e["choix"][0]["ligue"]) == \
        ("C Andidat", "Germany", 595000, [2, 22], LIGUE), e
    par = {x["nom"][2:]: x for x in e["classe"]}
    yield "classe : la saison passée n'est pas la saison en cours", (par["Ancien"]["actuelle"], par["Vu"]["actuelle"]) == (False, True), par
    yield "classe : pas encore repéré, sans note ni potentiel, sans erreur", (par["Inconnu"]["note"], par["Inconnu"]["pot_max"], par["Inconnu"]["rapports"], par["Inconnu"]["vues"]) == (None, None, 0, 0), par["Inconnu"]
    yield "classe : un seul rapport = aucun potentiel (il vaudrait la note)", (par["Moitie"]["pot_max"], par["Moitie"]["vues"]) == (None, 0), par["Moitie"]
    yield "classe : potentiel d'un joueur entièrement vu", par["Vu"]["vues"] == 8 and par["Vu"]["pot_min"] >= 52 and par["Vu"]["pot_max"] > par["Vu"]["pot_min"], par["Vu"]
    yield "classe : nos U17 reconnus", par["Maison"]["a_nous"] is True and par["Vu"]["a_nous"] is False, par["Maison"]
    texte = "\n".join(rc.bloc(e, {"LD": 1.0}, dt.date(2026, 12, 29), 4))
    yield "le bloc des recruteurs se calcule sur ces lignes", "### Recruteurs" in texte and "joueur" in texte, texte

    r, x = essai(hors_club)
    vus = {me.EQUIPES_ID[v["team_id"]]: v["dernier_paris"] for v in (hn.json.loads(v) if isinstance(v, str) else v for _, v in (r or [0, []])[1])}
    yield "Roster hors club : les deux adresses possibles sont lues, l'équipe jamais vue reste sans date", x is None and bool(vus["HUA"]) and bool(vus["ISL21"]) and vus["ISL"] is None, x or vus
    r, x = essai(next(b for b in hn.Q_DIVERS.split("\nunion all ") if b.startswith("select 'releve'")))
    yield "relevés du plan : lecture sans erreur", x is None, x
    r, x = essai(next(b for b in hn.Q_DIVERS.split("\nunion all ") if b.startswith("select 'mission'")))
    m = [hn.json.loads(v) if isinstance(v, str) else v for _, v in (r or [0, []])[1]]
    yield "missions des scouts : les jours qui restent (30/12)", x is None and [(y["scout"], y["reste"]) for y in m] == [("D Chef", 5)], x or m
    sve = {y["prenom"]: y for y in lignes(lus["cibles"]) if y["nom"] == "Sveinbjörnsson"}
    yield "homonymes : chacun avec les clubs où il est vu", set(sve) == {"Karl", "Árni"} and "Louisville Colonels U21" in sve["Karl"]["clubs"] and "Louisville" not in sve["Árni"]["clubs"], sve
    f = ec.fiche(SVE, lignes(lus["cibles"]))
    yield "joueur demandé en échange : ses compétences viennent de l'effectif, même si la page des échanges est plus récente", (f["prenom"], f["note"]) == ("Karl", 50) and f["pot_max"] >= 50, f
    yield "nos joueurs demandés : échangeable ou non, et potentiel min", {y["nom"]: (y["echangeable"], y["pot_min"] is not None) for y in lignes(lus["nos_joueurs"])} == \
        {"A Libre": (True, True), "A Bloque": (False, True)}, lus["nos_joueurs"]
    f = ec.fiche(te.CIBLE, lignes(lus["cibles"]))
    yield "joueur visé : la page du joueur, plus récente, l'emporte sur la recherche", sum(y["nom"] == "Þórsson" for y in lignes(lus["cibles"])) == 1 and (f["note"], f["comp"]["DEF"], f["plafonnees"]) == (56, 10, 4), lus["cibles"]
    yield "joueur visé : potentiel calculé par la base", f["pot_min"] is not None and f["pot_max"] >= f["pot_min"] >= 56, f

    releves = [(x["captured_at"], x["lignes"]) for x in lignes(lus["saisies"])]
    yield "lineups : seulement depuis la décision, l'échange est vu", len(releves) == 1 and el.saisie_le(releves, tl.CASES) is not None, releves
    joues = [{"game_id": uid("match"), "scheduled_at": next(c for u, c, _ in pages() if u.endswith("/schedule"))[0]["scheduledAt"], "my_result": "L", "detail": True}]
    joues = el.matchs_avec(joues, releves, tl.CASES)
    m = el.lire_mesure(executer, joues, releves, tl.CASES, HUA, me)
    yield "trios : tirs lus dans la page du match", m == {"matchs": 1, "L3": {"tirs": (1, 1), "buts": (0, 0)}, "L4": {"tirs": (0, 0), "buts": (0, 0)}}, m

    refus = [hn.ds.refus_de(x) for x in lignes(lus["refus"])]  # 30/12
    yield "refus : coach et joueur des deux derniers jours, avec leur heure", [(x["nom"], x["role"], x["vers"]) for x in refus] == [("Simo Neuf", "Head coach", "Hawks"), ("Dennis Libre", "Joueur", "?")] \
        and all(hn.vers_dt(x["quand"]) for x in refus), refus
    negos = lignes(lus["negos"])
    yield "prolongations : première demande, demande du moment, nombre de tours", {x["nom"][2:]: (x["statut"], x["premiere"], x["demande"], x["ans"], x["tours"]) for x in negos} == \
        {"Attend": ("waiting_for_gm", 2000000, 2000000, 3, 1), "Repond": ("waiting_for_gm", 2000000, 1800000, 3, 2), "Rien": (None, None, None, None, None)}, negos
    yield "réponse d'un joueur : seulement une News de contrat plus récente que la page Contract talks", hn.ds.reponses(negos, lignes(lus["reponses"])) == ["A Repond"], lus["reponses"]

    r, x = essai(hn.Q_JEUX)
    jeux = {str(y["game_id"]): y for y in (lignes(r) if r else [])}
    yield "matchs : résultat lu dans la page du match quand le programme date d'avant (30/12, « 10e fois que tu demandes le programme de Huaraz »)", x is None and \
        {n: (jeux[uid(n)]["equipe"], jeux[uid(n)]["my_result"], jeux[uid(n)]["detail"]) for n in ("match", "sans", "lu")} == {"match": ("HUA", "L", True), "sans": ("HUA", "L", False), "lu": ("HUA", "W", True)}, x or jeux

    t = {x["home_score"] is not None and x["tirs_dom"]: x for x in lignes(lus["tournoi"])}
    yield "tournoi : tirs, supériorités et buts en supériorité de chaque côté", (t[33]["tirs_ext"], t[33]["av_dom"], t[33]["av_ext"], t[33]["bav_dom"], t[33]["bav_ext"]) == (29, 5, 1, 1, 1), t
    bloc = hn.ds.tournoi(lignes(lus["tournoi"]), {"reussite": 0.107, "sup": 0.18, "inf": 0.82, "n": 304})
    yield "tournoi : lecture du match, et la page absente dite", any("perdu dans le but et à la finition : réussite au tir 6 % contre 17 %" in x for x in bloc) and any("page du match pas en base" in x for x in bloc), bloc


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(pg_jetable.jouer(SQL, cas))

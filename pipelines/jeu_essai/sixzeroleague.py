"""Jeu d'essai Six Zero League (joueurs et adversaires inventés) pour les deux familles de tests :

- `vues(maintenant)` : les lignes telles que aujourdhui_sixzeroleague.lire les rend (tests de règles, sans base) ;
- `captures(maintenant)` : les mêmes faits sous forme d'appels d'API capturés (test du vrai SQL sur un Postgres jetable).

Scénario : deux journées par jour (13:00 et 21:00, Paris) ; six journées jouées, la septième aujourd'hui à 13:00 ; la
sixième perdue et exportée. 15 joueurs, deux par rôle et un troisième ailier droit ; le titulaire LB est blessé ; le
second gardien travaille l'attaque. Tout est exporté il y a une heure.
"""
import datetime as dt
from zoneinfo import ZoneInfo

PARIS = ZoneInfo("Europe/Paris")
CLUB = "Chomelix Cow"
ROLES = ("GK", "CB", "LB", "RB", "LW", "RW", "P")


def uid(n: int) -> str:
    return f"00000000-0000-0000-0000-{n:012d}"


TEAM_ID = uid(900)
ADVERSAIRES = [(uid(901), "Alpha HB", True), (uid(902), "Bravo HC", False), (uid(903), "Charlie Handball", True)]

# (n, nom, rôle, rôles appris, âge, note au rôle, salaire, blessé, focus (groupe, compétence))
JOUEURS = [
    (1, "Gil Portier", "GK", [], 29, 12, 140, False, ("Goalkeeping", "Reflexes")),
    (2, "Noa Relais", "GK", [], 22, 9, 80, False, ("Attack", "Ball Control")),
    (3, "Sim Meneur", "CB", [], 20, 11, 100, False, ("Attack", "Passing")),
    (4, "Dan Appui", "CB", [], 27, 8, 90, False, ("Attack", "Passing")),
    (5, "Art Canon", "LB", [], 26, 14, 160, True, ("Attack", "Shooting")),
    (6, "Leo Releve", "LB", [], 23, 11, 110, False, ("Attack", "Shooting")),
    (7, "Rog Droit", "RB", [], 27, 13, 150, False, ("Attack", "Passing")),
    (8, "Bar Second", "RB", [], 30, 11, 130, False, ("Attack", "Technique")),
    (9, "Lef Gauche", "LW", [], 27, 15, 170, False, ("Attack", "Shooting")),
    (10, "Sun Aile", "LW", [], 29, 12, 120, False, ("Physical", "Speed")),
    (11, "Dup Fusee", "RW", [], 19, 13, 100, False, ("Attack", "Shooting")),
    (12, "Gab Vif", "RW", [], 25, 11, 110, False, ("Physical", "Speed")),
    (13, "Lem Trois", "RW", [], 22, 8, 90, False, ("Attack", "Shooting")),
    (14, "Ben Pivot", "P", [], 20, 12, 100, False, ("Attack", "Shooting")),
    (15, "Che Roc", "P", [], 24, 10, 110, False, ("Physical", "Strength")),
]
SEPT = {"GK": 1, "CB": 3, "LB": 5, "RB": 7, "LW": 9, "RW": 11, "P": 14}
BANCS = {"GK": 2, "CB": 4, "LB": 6, "RB": 8, "LW": 10, "RW": 12, "P": 15}
REGLAGES = [(1, "Formation d'attaque", "5-1"), (2, "Formation de défense", "6-0"), (3, "Places de défense", "pivot RB"),
            (4, "Direction d'attaque", "right-center"), (5, "Agressivité", "normal"), (6, "Ordres de match", "aucun")]


def notes_par_role(n, role, note):
    """roleOveralls : la note au rôle, moins ailleurs (le gardien ne vaut presque rien dans le champ, et inversement)."""
    if role == "GK":
        return {r: (note if r == "GK" else 2) for r in ROLES}
    return {r: (note if r == role else 1 if r == "GK" else max(1, note - 3)) for r in ROLES}


def utc(x: dt.datetime) -> str:
    return x.astimezone(dt.timezone.utc).isoformat()


def journees(maintenant):
    """18 journées, 13:00 et 21:00 ; la 7e est aujourd'hui à 13:00. (journée, coup d'envoi, adversaire, domicile)."""
    jour = maintenant.astimezone(PARIS).date()
    res = []
    for j in range(1, 19):
        rang = j - 7                                   # 0 = J7 aujourd'hui 13:00
        d = jour + dt.timedelta(days=rang // 2)
        heure = 13 if rang % 2 == 0 else 21
        res.append((j, dt.datetime(d.year, d.month, d.day, heure, tzinfo=PARIS), ADVERSAIRES[j % 3], j % 2 == 1))
    return res


def score(j):
    """(nous, eux) des journées jouées : la 6e est perdue."""
    return (24, 31) if j == 6 else (28, 25)


def joueur(n):
    return next(x for x in JOUEURS if x[0] == n)


def stats_j6():
    moi = {"teamId": TEAM_ID, "goals": 24, "shots": 45, "shotsOnTarget": 36, "saves": 8, "turnovers": 18, "steals": 4,
           "blocks": 1, "exclusions": 6, "yellowCards": 1, "redCards": 0, "sevenMeterGoals": 2, "sevenMeterShots": 3,
           "possessionSeconds": 1700}
    eux = dict(moi, teamId=journees_adversaire(6), goals=31, shots=48, shotsOnTarget=40, saves=12, turnovers=11,
               exclusions=3, possessionSeconds=1900)
    return {"teams": [moi, eux], "players": [], "incidents": []}


def journees_adversaire(j):
    return ADVERSAIRES[j % 3][0]


def match_id(j):
    return uid(500 + j)


ANNONCES = [  # (n, nom, rôle, âge, note, salaire, mise de départ, retraite)
    (101, "Max Recrue", "LB", 22, 16, 150, 3000, False),
    (102, "Vic Ancien", "RB", 31, 18, 200, 2000, False),
    (103, "Luc Luxe", "P", 21, 19, 250, 90000, False),
    (104, "Tim Moyen", "CB", 23, 12, 90, 1000, False),
]


# ---------------------------------------------------------------------------
# Les lignes des vues (tests de règles)
# ---------------------------------------------------------------------------
def vues(maintenant):
    m = maintenant.astimezone(PARIS)
    recu = utc(m - dt.timedelta(hours=1))
    jour = journees(m)
    joueurs = [{"player_id": uid(n), "name": nom, "role": role, "secondary_roles": appris, "age": age, "overall": note,
                "wage": salaire, "injured": blesse, "injured_until": None, "suspended": False, "retiring": False, "for_sale": False,
                "role_overalls": notes_par_role(n, role, note), "as_of": m.date().isoformat()}
               for n, nom, role, appris, age, note, salaire, blesse, _ in JOUEURS]
    calendrier = [{"step_index": j, "competition": "league", "round": j, "scheduled_at": utc(quand),
                   "status": "complete" if j <= 6 else "pending", "opponent": adv[1],
                   "venue": "domicile" if dom else "extérieur", "opponent_is_bot": adv[2], "i_play": True,
                   "match_id": match_id(j), "captured_at": recu}
                  for j, quand, adv, dom in jour]
    rencontres = [{"round": j, "match_id": match_id(j), "home_team_id": TEAM_ID if dom else adv[0],
                   "away_team_id": adv[0] if dom else TEAM_ID,
                   "home_score": (score(j)[0] if dom else score(j)[1]) if j <= 6 else None,
                   "away_score": (score(j)[1] if dom else score(j)[0]) if j <= 6 else None}
                  for j, _, adv, dom in jour]
    endpoints = ["/teams/mine", "/teams/mine/players", "/teams/mine/tactics/default", "/seasons/current",
                 "/seasons/current/my-competition", "/teams/mine/training", "/finances/mine", "/teams/mine/u18",
                 "/transfers", "/news", "/infrastructure/mine", f"/matches/{match_id(6)}/stats"]
    return {
        "ventes": [],
        "equipe": [{"team_id": TEAM_ID, "name": CLUB}],
        "joueurs": joueurs,
        "tactique": [{"kind": genre, "slot": poste, "player_id": uid(n)}
                     for genre, choix in (("titulaire", SEPT), ("remplaçant", BANCS)) for poste, n in choix.items()],
        "reglages": [{"ordre": o, "reglage": r, "valeur": v} for o, r, v in REGLAGES],
        "calendrier": calendrier,
        "rencontres": rencontres,
        "classement": [{"played": 6, "wins": 5}],
        "feuilles": [{"match_id": match_id(j)} for j in range(1, 7)],
        "matchs": [{"match_id": match_id(6), "opponent": jour[5][2][1], "result": "L", "goals": 24, "opp_goals": 31,
                    "turnovers": 18, "opp_turnovers": 11, "shot_pct": 53.3, "opp_shot_pct": 64.6, "save_pct": 20.0,
                    "opp_save_pct": 33.3, "exclusions": 6, "opp_exclusions": 3, "captured_at": recu}],
        "finances": [{"balance": 12000, "sponsor": "Trident", "sponsor_can_choose": False, "sponsor_offers": [],
                      "fc_net": 800, "fc_expenses": 3000, "forecast": {"weekNumber": 4}}],
        "entrainement": [{"intensity": "normal", "player_id": uid(n), "focus_group": focus[0], "focus_skill": focus[1]}
                         for n, *_, focus in JOUEURS],
        "u18": [{"available": False, "squad_full": False, "next_pick_at": utc(m + dt.timedelta(days=5)), "prospects": []}],
        "marche": [{"player_id": uid(n), "name": nom, "role": role, "age": age, "overall": note, "wage": salaire,
                    "retiring": retraite, "starting_price": prix, "current_bid": None, "next_bid": prix,
                    "highest_bidder": None, "seller": "Delta HB"}
                   for n, nom, role, age, note, salaire, prix, retraite in ANNONCES],
        "infrastructure": [{"facility": "Arena", "target_level": 8, "cost": 6000, "payback_cycles_worst": 40.0}],
        "niveaux": [{"facility": f, "current_level": n, "level": n + 1, "cost": c, "weekly_maintenance": e, "effect_label": x, "actuel": "niveau actuel"}
                    for f, n, c, e, x in (("Arena", 7, 6000, 130, "+1,250 € per home match"),
                                          ("TrainingFacilities", 6, 6200, 299, "+36% training gains"))],
        "captures": [{"endpoint": e, "captured_at": recu} for e in endpoints],
    }


# ---------------------------------------------------------------------------
# Les appels d'API capturés (test du vrai SQL)
# ---------------------------------------------------------------------------
def captures(maintenant):
    """Lignes de bronze.raw_pages : (page_type, page_url, source_url, payload, captured_at)."""
    m = maintenant.astimezone(PARIS)
    recu = utc(m - dt.timedelta(hours=1))
    jour = journees(m)

    def appel(endpoint, body, quand=recu):
        url = f"https://sixzeroleague.com/api{endpoint}"
        return ("app_overview", "https://sixzeroleague.com/app", url, {"status": 200, "method": "GET", "body": body}, quand)

    joueurs = [{"id": uid(n), "name": nom, "role": role, "secondaryRoles": appris, "number": n, "age": age, "height": 190,
                "preferredHand": "right", "country": "FR", "overall": note, "wage": salaire, "injured": blesse,
                "injuredUntil": None, "suspended": False, "retiring": False, "forSale": False, "attributes": {"workEthic": 40, "shooting": 12},
                "trainingProgress": {}, "courtOveralls": {"attack": notes_par_role(n, role, note), "defense": {}}}
               for n, nom, role, appris, age, note, salaire, blesse, _ in JOUEURS]
    parti = {"id": uid(99), "name": "Old Parti", "role": "LB", "secondaryRoles": [], "age": 25, "overall": 30, "wage": 90,
             "injured": False, "suspended": False, "retiring": False, "forSale": False, "attributes": {},
             "courtOveralls": {"attack": {r: 30 for r in ROLES}, "defense": {}}}
    tactique = {"attackFormation": "5-1", "defenseFormation": "6-0", "autoFilled": False,
                "defenseSpots": {"pivot": "RB"}, "attackDirection": "right-center", "aggression": "normal", "orders": [],
                "assignments": [{"simulationRole": poste, "playerId": uid(n)} for poste, n in SEPT.items()],
                "substitutes": [{"simulationRole": poste, "playerId": uid(n)} for poste, n in BANCS.items()]}
    saison = {"steps": [{"stepIndex": j, "label": f"Round {j}", "competitionType": "league", "roundNumber": j,
                         "scheduledAt": utc(quand), "status": "complete" if j <= 6 else "pending"}
                        for j, quand, _, _ in jour]}
    rondes = []
    for j, _, adv, dom in jour:
        f = {"round": j, "matchId": match_id(j), "status": "complete" if j <= 6 else "pending",
             "homeTeamName": CLUB if dom else adv[1], "awayTeamName": adv[1] if dom else CLUB,
             "homeTeamId": TEAM_ID if dom else adv[0], "awayTeamId": adv[0] if dom else TEAM_ID,
             "homeScore": (score(j)[0] if dom else score(j)[1]) if j <= 6 else None,
             "awayScore": (score(j)[1] if dom else score(j)[0]) if j <= 6 else None,
             "homeTeamIsBot": False if dom else adv[2], "awayTeamIsBot": adv[2] if dom else False}
        rondes.append({"round": j, "fixtures": [f]})
    competition = {"name": "Vanadium", "division": 5, "currentRound": 7, "totalRounds": 18,
                   "teams": [{"teamId": TEAM_ID, "name": CLUB, "isBot": False}],
                   "standings": [{"position": 1, "teamId": TEAM_ID, "played": 6, "wins": 5, "draws": 0, "losses": 1,
                                  "points": 10, "goalsFor": 164, "goalsAgainst": 156, "goalDifference": 8, "form": "WWWWL"}],
                   "rounds": rondes}
    plan = {"intensity": "normal", "players": [{"playerId": uid(n), "group": f[0], "skill": f[1]} for n, *_, f in JOUEURS]}
    finances = {"balance": 12000,
                "sponsor": {"current": {"name": "Trident", "weekly": 900, "leagueWinBonus": 200}, "canChoose": False,
                            "offers": []},
                "forecast": {"revenue": 3800, "expenses": 3000, "net": 800, "wages": 1700, "homeFixtures": 1, "weekNumber": 4}}
    annonces = [{"id": uid(1000 + n), "playerId": uid(n), "name": nom, "role": role, "age": age, "overall": note,
                 "wage": salaire, "retiring": retraite, "startingPrice": prix, "currentBid": None, "nextBid": prix,
                 "isFreeAgent": False, "sellerIsBot": False, "sellerTeamName": "Delta HB", "highestBidderName": None,
                 "attributes": {}}
                for n, nom, role, age, note, salaire, prix, retraite in ANNONCES]
    arena = {"type": "Arena", "level": 7, "levels": [
        {"level": 7, "effectLabel": "+1,000 € per home match", "weeklyMaintenance": 100, "upgradeCostFromCurrent": 0},
        {"level": 8, "effectLabel": "+1,250 € per home match", "weeklyMaintenance": 130, "upgradeCostFromCurrent": 6000}]}
    hier = utc(m - dt.timedelta(days=4))
    return [
        appel("/teams/mine/players", joueurs + [parti], hier),
        appel("/teams/mine", {"id": TEAM_ID, "name": CLUB, "rating": 40, "country": "FR"}),
        appel("/teams/mine/players", joueurs),
        appel("/teams/mine/tactics/default", tactique),
        appel("/seasons/current", saison),
        appel("/seasons/current/my-competition", competition),
        appel("/teams/mine/training", plan),
        appel("/finances/mine", finances),
        appel("/teams/mine/u18", {"available": False, "squadFull": False, "nextPickAt": utc(m + dt.timedelta(days=5)),
                                  "prospects": []}),
        appel("/transfers", {"settleAfterRound": 8, "listings": annonces}),
        appel("/infrastructure/mine", {"facilities": [arena]}),
        appel(f"/matches/{match_id(6)}/stats", stats_j6()),
    ]


# ---------------------------------------------------------------------------
# Une saison entière pour l'étude du moteur : J1 le mercredi 18/11/2026, puis samedi 19:00 et mercredi 21:00 ; dix clubs,
# tous contre tous. J1 à J6 avant la 0.6.8 du 08/12, J7 à J18 après. Défense 5-1 jusqu'à J12, 3-2-1 ensuite.
# ---------------------------------------------------------------------------
CLUBS = [(TEAM_ID, CLUB)] + [(uid(910 + i), f"Club {x}") for i, x in enumerate("ABCDEFGHI")]
# journée: (nos buts, leurs buts, nos tirs, leurs tirs, nos arrêts, leurs arrêts, nos pertes, nos exclusions, notre avance à la pause)
NOS_MATCHS = {1: (26, 24, 45, 46, 11, 9, 14, 4, 2), 2: (20, 27, 44, 47, 8, 13, 15, 5, -4), 3: (27, 25, 46, 47, 11, 9, 13, 4, 1),
              4: (23, 26, 47, 46, 8, 12, 14, 4, -3), 5: (28, 24, 47, 46, 12, 9, 15, 5, 3), 6: (21, 29, 45, 48, 7, 13, 14, 4, -5),
              7: (30, 27, 48, 47, 11, 8, 13, 4, 2), 8: (22, 29, 47, 49, 8, 13, 14, 5, -5), 9: (29, 28, 47, 47, 11, 9, 15, 4, 1),
              10: (21, 28, 46, 48, 7, 13, 13, 5, -4), 11: (28, 27, 46, 46, 11, 9, 14, 4, 2), 12: (24, 28, 49, 48, 8, 14, 15, 4, -3),
              13: (30, 20, 48, 47, 14, 8, 14, 5, 5), 14: (21, 22, 46, 49, 12, 13, 13, 4, -1), 15: (29, 21, 47, 48, 14, 9, 15, 5, 4),
              16: (22, 23, 47, 50, 12, 13, 14, 4, -2), 17: (28, 20, 46, 46, 14, 9, 13, 5, 3), 18: (20, 21, 44, 47, 12, 12, 15, 4, -1)}


def reglages_saison(j) -> dict:
    return {"attackFormation": "5-1", "defenseFormation": "5-1" if j <= 12 else "3-2-1", "attackDirection": "left-center",
            "aggression": "normal"}


def coup_d_envoi(j) -> dt.datetime:
    jour = dt.date(2026, 11, 18) + dt.timedelta(days=(j - 1) // 2 * 7 + (3 if j % 2 == 0 else 0))
    return dt.datetime.combine(jour, dt.time(19 if j % 2 == 0 else 21), PARIS)


def saison(j) -> list:
    """Les cinq matchs d'une journée : [(domicile, extérieur, buts, buts)], numéros de CLUBS ; le nôtre en premier."""
    tour = (j - 1) % 9
    ronde = [0] + [(tour + i) % 9 + 1 for i in range(9)]
    res = []
    for a, b in ((ronde[i], ronde[9 - i]) for i in range(5)):
        if 0 in (a, b):
            adv = a + b
            nous, eux = NOS_MATCHS[j][:2]
            res.insert(0, (0, adv, nous, eux) if j % 2 else (adv, 0, eux, nous))
        else:                                       # le petit numéro est le plus fort ; avant la 0.6.8 il perd une fois sur deux
            x = (28, 22) if (a < b) == (j >= 7 or (a + b + j) % 2 == 0) else (22, 28)
            res.append((a, b, *x))
    return res


def id_saison(j, rang=0) -> str:
    return uid(5000 + 10 * j + rang)


def feuille_saison(j) -> dict:
    """Réponse de /matches/<id>/stats, à la structure lue par les vues : teams, players (playerId = '<équipe>-<joueur>'), incidents."""
    dom, ext, *_ = saison(j)[0]
    adv = CLUBS[dom + ext][0]
    nous, eux, tirs, leurs_tirs, arrets, leurs, pertes, exclusions, avance = NOS_MATCHS[j]

    def equipe(t, buts, tentes, stops, contre, perdues, exclus, tactique):
        return {"teamId": t, "goals": buts, "shots": tentes, "shotsOnTarget": buts + contre, "saves": stops, "turnovers": perdues,
                "steals": 5, "blocks": 2, "exclusions": exclus, "yellowCards": 2, "redCards": 0, "sevenMeterGoals": 2,
                "sevenMeterShots": 3, "possessionSeconds": 1800, "tactics": tactique}

    def joueurs(t, buts, tentes, stops, encaisses, notres):
        """Le pivot marque 7 fois sur 8, l'ailier droit tire les trois 7 m, les autres se partagent le reste."""
        res = []
        reste_b, reste_t = buts - 7 - 2, tentes - 8 - 3
        for i, r in enumerate(ROLES):
            b = t_ = 0
            if r == "P":
                b, t_ = 7, 8
            elif r != "GK":
                b, t_ = reste_b // 5 + (i <= reste_b % 5), reste_t // 5 + (i <= reste_t % 5)
            sept = r == "RW"
            res.append({"teamId": t, "playerId": f"{t}-{uid(SEPT[r]) if notres else uid(700 + i)}",
                        "name": joueur(SEPT[r])[1] if notres else f"Adverse {r}", "role": r, "number": i + 1,
                        "goals": b + 2 * sept, "shots": t_ + 3 * sept, "sevenMeterGoals": 2 * sept, "sevenMeterShots": 3 * sept,
                        "saves": stops if r == "GK" else 0, "goalsConceded": encaisses if r == "GK" else 0, "steals": 0, "blocks": 0,
                        "technicalFouls": int(r == "CB"), "exclusions": int(r == "LB"), "yellowCards": 0, "redCards": 0})
        return res

    notre_pause = nous // 2 + 1
    leur_pause = notre_pause - avance
    a, b = (notre_pause, leur_pause) if dom == 0 else (leur_pause, notre_pause)
    fin = (nous, eux) if dom == 0 else (eux, nous)
    but = {"kind": "goal", "detail": None, "teamId": TEAM_ID, "playerId": f"{TEAM_ID}-{uid(1)}", "playerName": "Gil Portier"}
    return {"teams": [equipe(adv, eux, leurs_tirs, leurs, arrets, 13, 4, dict(reglages_saison(1), defenseFormation="6-0")),
                      equipe(TEAM_ID, nous, tirs, arrets, leurs, pertes, exclusions, {} if j == 11 else reglages_saison(j))],
            "players": joueurs(TEAM_ID, nous, tirs, arrets, eux, True) + joueurs(adv, eux, leurs_tirs, leurs, nous, False),
            "incidents": [dict(but, clockSeconds=1700, homeScore=a, awayScore=b),
                          dict(but, clockSeconds=3500, homeScore=fin[0], awayScore=fin[1])]}


def reglages_enregistres(maintenant) -> list:
    """[(capturé le, réglages)] : avant J11 (la feuille de J11 est vide), puis le changement de défense avant J13."""
    return [(q, reglages_saison(j)) for q, j in ((dt.datetime(2026, 12, 21, 20, tzinfo=PARIS), 11),
                                                 (dt.datetime(2026, 12, 29, 10, tzinfo=PARIS), 12),
                                                 (dt.datetime(2026, 12, 30, 12, tzinfo=PARIS), 13)) if q <= maintenant]


def saison_vues(maintenant, joues, feuilles) -> dict:
    """vues(maintenant) avec cette saison : `joues` journées jouées, `feuilles` = journées dont la page est en base."""
    d = vues(maintenant)
    recu = d["captures"][0]["captured_at"]
    d["calendrier"], d["rencontres"] = [], []
    for j in range(1, 19):
        dom, ext, bd, be = saison(j)[0]
        fini = j <= joues
        d["calendrier"].append({"step_index": j, "competition": "league", "round": j, "scheduled_at": utc(coup_d_envoi(j)),
                                "status": "complete" if fini else "pending", "opponent": CLUBS[dom + ext][1],
                                "venue": "domicile" if dom == 0 else "extérieur", "opponent_is_bot": False, "i_play": True,
                                "match_id": id_saison(j), "captured_at": recu})
        d["rencontres"].append({"round": j, "match_id": id_saison(j), "home_team_id": CLUBS[dom][0], "away_team_id": CLUBS[ext][0],
                                "home_score": bd if fini else None, "away_score": be if fini else None})
    d["feuilles"] = [{"match_id": id_saison(j)} for j in feuilles]
    d["matchs"] = [{k: x[k] for k in ("match_id", "opponent", "result", "goals", "opp_goals", "turnovers", "shot_pct", "opp_shot_pct",
                                      "save_pct", "exclusions", "captured_at")} | {"opp_turnovers": 13, "opp_save_pct": 30.0, "opp_exclusions": 4}
                   for x in saison_etude(maintenant, joues, feuilles)["feuilles"]]
    return d


def saison_etude(maintenant, joues, feuilles) -> dict:
    """Les lectures de etude_me_sixzeroleague telles que les vues les rendent (vérifié par test_sixzeroleague_sql.py)."""
    d = {"feuilles": [], "joueurs": [], "tactiques": [], "pauses": []}
    for j in feuilles:
        corps, mid = feuille_saison(j), id_saison(j)
        eux, nous = corps["teams"]
        dom, ext, *_ = saison(j)[0]
        d["feuilles"].append({
            "match_id": mid, "round": j, "competition": "league", "opponent": CLUBS[dom + ext][1], "venue": "home" if dom == 0 else "away",
            "result": "W" if nous["goals"] > eux["goals"] else "L", "goals": nous["goals"], "opp_goals": eux["goals"],
            "shots": nous["shots"], "opp_shots": eux["shots"], "shot_pct": round(100 * nous["goals"] / nous["shots"], 1),
            "opp_shot_pct": round(100 * eux["goals"] / eux["shots"], 1),
            "save_pct": round(100 * nous["saves"] / eux["shotsOnTarget"], 1), "turnovers": nous["turnovers"],
            "exclusions": nous["exclusions"], "seven_m_shots": 3, "played_at": None,
            "captured_at": utc(maintenant - dt.timedelta(hours=1))})
        d["joueurs"] += [{"match_id": mid, "is_mine": p["teamId"] == TEAM_ID, "player_id": p["playerId"][-36:], "name": p["name"],
                          "role": p["role"], "goals": p["goals"], "shots": p["shots"], "seven_m_goals": p["sevenMeterGoals"],
                          "seven_m_shots": p["sevenMeterShots"], "saves": p["saves"], "goals_conceded": p["goalsConceded"],
                          "technical_fouls": p["technicalFouls"], "exclusions": p["exclusions"]} for p in corps["players"]]
        d["tactiques"].append({"match_id": mid, "tactique": nous["tactics"]})
        d["pauses"].append({"match_id": mid, "home_score": corps["incidents"][0]["homeScore"],
                            "away_score": corps["incidents"][0]["awayScore"]})
    d["horaires"] = [{"round": j, "scheduled_at": utc(coup_d_envoi(j))} for j in range(1, 19)]
    d["enregistres"] = [{"captured_at": utc(q), **r} for q, r in reglages_enregistres(maintenant)]
    jours = [(maintenant.astimezone(PARIS) - x).date() for x in (dt.timedelta(days=4), dt.timedelta(hours=1))]
    d["notes"] = [{"player_id": uid(n), "day": x.isoformat(), "overall": note} for n, _, _, _, _, note, *_ in JOUEURS for x in jours]
    d["ligue"] = [{"round": j, "match_id": id_saison(j, rang), "home_team_id": CLUBS[a][0], "away_team_id": CLUBS[b][0],
                   "home_score": x, "away_score": y} for j in range(1, joues + 1) for rang, (a, b, x, y) in enumerate(saison(j))]
    return d


def saison_captures(maintenant, joues, feuilles) -> list:
    """Les mêmes faits en appels d'API : captures(maintenant) avec le calendrier, la compétition et les feuilles de la saison."""
    recu = utc(maintenant - dt.timedelta(hours=1))
    base = [c for c in captures(maintenant) if not c[2].endswith(("/seasons/current", "/my-competition", "/stats", "/tactics/default"))]

    def appel(endpoint, body, quand=recu):
        return ("app_overview", "https://sixzeroleague.com/app", f"https://sixzeroleague.com/api{endpoint}",
                {"status": 200, "method": "GET", "body": body}, quand)

    etapes = [{"stepIndex": j, "label": f"Round {j}", "competitionType": "league", "roundNumber": j,
               "scheduledAt": utc(coup_d_envoi(j)), "status": "complete" if j <= joues else "pending"} for j in range(1, 19)]
    rondes = [{"round": j, "fixtures": [
        {"round": j, "matchId": id_saison(j, rang), "status": "complete" if j <= joues else "pending", "homeTeamName": CLUBS[a][1],
         "awayTeamName": CLUBS[b][1], "homeTeamId": CLUBS[a][0], "awayTeamId": CLUBS[b][0], "homeScore": x if j <= joues else None,
         "awayScore": y if j <= joues else None, "homeTeamIsBot": False, "awayTeamIsBot": False}
        for rang, (a, b, x, y) in enumerate(saison(j))]} for j in range(1, 19)]
    tactique = next(c[3]["body"] for c in captures(maintenant) if c[2].endswith("/tactics/default"))
    return base + [
        appel("/seasons/current", {"steps": etapes}),
        appel("/seasons/current/my-competition", {"name": "Bireme", "division": 4, "currentRound": joues + 1, "totalRounds": 18,
                                                  "teams": [], "standings": [], "rounds": rondes}),
        *[appel("/teams/mine/tactics/default", dict(tactique, **r), utc(q)) for q, r in reglages_enregistres(maintenant)],
        *[appel(f"/matches/{id_saison(j)}/stats", feuille_saison(j)) for j in feuilles]]

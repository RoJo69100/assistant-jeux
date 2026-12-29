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
                 "/transfers", "/infrastructure/mine", f"/matches/{match_id(6)}/stats"]
    return {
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
                    "opp_save_pct": 33.3, "exclusions": 6, "opp_exclusions": 3}],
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

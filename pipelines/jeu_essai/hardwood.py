"""Jeu d'essai Hardwood (joueurs de jeu repris des briefs, identifiants et chiffres inventés) pour les deux familles de tests :

- `vues(maintenant)` : les lignes telles que aujourdhui_hardwood.lire les rend (tests de règles, sans base) ;
- `captures(maintenant)` : les mêmes faits sous forme de pages capturées (test du vrai SQL sur un Postgres jetable).

Scénario : saison de conférence, match hier (perdu) et ce soir ; 13 boursiers dont un SG blessé, 2 walk-ons ; trois
boursiers partent en fin de saison ; tout est exporté il y a une heure.
"""
import datetime as dt

CLUB, TEAM_ID = "Eureka Red Devils", 940
MOIS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
JOURS = ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")
# Date du jeu : mois en toutes lettres (gold.hw_season_games la lit avec « Month DD, YYYY »).
MOIS_LONGS = ("January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November",
              "December")
REGLAGES = ("ins", "os", "rng", "fin", "reb", "idef", "pdef", "iq", "pass", "hnd", "drv", "str", "spd", "sta")

# (identifiant, prénom, nom, poste, positions, classe, taille, SI, pot, boursier, blessure en jours, compétence clé, plus-minus)
JOUEURS = [
    (101, "Al", "Corey", "PG", "PG", "SR", 1.86, 130, 12, True, 0, 15, 12),
    (102, "Ben", "McCormick", "PG", "PG", "SO", 1.84, 100, 11, True, 0, 11, 2),
    (103, "Cal", "Young", "PG", "PG", "FR", 1.83, 90, 12, True, 0, 9, 0),
    (104, "Jay", "Adkins", "SG", "SG", "JR", 1.93, 135, 12, True, 7, 15, 9),
    (105, "Max", "McDowell", "SG", "SG", "SO", 1.92, 114, 12, True, 0, 12, 4),
    (106, "Kit", "Wilkerson", "SG", "SG SF", "FR", 1.94, 97, 11, True, 0, 10, 1),
    (107, "Tom", "Harkins", "SF", "SF", "SR", 1.99, 127, 12, True, 0, 13, 8),
    (108, "Abe", "Rush", "SF", "SF", "JR", 1.98, 111, 11, True, 0, 11, 2),
    (109, "Ugo", "Barbieri", "PF", "PF", "RS SR", 2.02, 115, 11, True, 0, 12, 6),
    (110, "Roy", "Simmons", "PF", "PF", "SO", 2.01, 96, 11, True, 0, 9, 1),
    (111, "Gus", "Howell", "C", "C", "JR", 2.08, 128, 13, True, 0, 14, 10),
    (112, "Ian", "McCleary", "C", "C", "SO", 2.05, 112, 12, True, 0, 12, 3),
    (113, "Ned", "Chance", "C", "C", "FR", 2.03, 92, 12, True, 0, 9, 0),
    (114, "Sam", "Wallace", "C", "C", "FR", 2.10, 150, 14, False, 0, 19, 0),   # walk-on redshirt, très fort
    (115, "Joe", "Doe", "PG", "PG SG", "SO", 1.90, 160, 14, False, 0, 19, 0),  # walk-on, très fort
]
NOMS = {j[0]: f"{j[1]} {j[2]}" for j in JOUEURS}
# notes /5 telles que gold.hw_roster_notes les calcule pour les boursiers ci-dessus
NOTES = {101: 4.5, 102: 2.5, 103: 1.5, 104: 4.5, 105: 3.0, 106: 2.0, 107: 4.0, 108: 3.0, 109: 3.0, 110: 2.0, 111: 4.0,
         112: 3.0, 113: 1.5}
ENREGISTRE = {"PG": (101, 102, 103), "SG": (104, 105, 106), "SF": (107, 108, 106), "PF": (109, 110, None),
              "C": (111, 112, 113)}
HABITUELS = tuple(ENREGISTRE[p][0] for p in ENREGISTRE)   # titulaires de la saison (colonne GS)
PROPOSE = {"PG": (101, 102, 103), "SG": (105, 106, None), "SF": (107, 108, None), "PF": (109, 110, None),
           "C": (111, 112, 113)}


def utc(x: dt.datetime) -> str:
    return x.astimezone(dt.timezone.utc).isoformat()


def abrege(pid) -> str:
    prenom, nom = NOMS[pid].split(" ", 1)
    return f"{prenom[0]}. {nom}"


def date_reelle(d: dt.date) -> str:
    return f"{JOURS[d.weekday()]} {MOIS[d.month - 1]} {d.day}th @ 9:00 am PST"


def date_du_jeu(d: dt.date) -> str:
    return f"{MOIS_LONGS[d.month - 1]} {d.day}th, 2054"


def matchs(maintenant):
    """(numéro, jours par rapport à aujourd'hui, type, adversaire, chez nous, (nous, eux) ou None, identifiant de feuille)."""
    return [
        (1, -18, "Exhibition", "Loras", True, (60, 70), 7000),
        (2, -6, "Non-Conference", "Lehigh", True, (80, 71), 7001),
        (3, -5, "Conference", "Austin", False, (77, 70), 7002),
        (4, -4, "Conference", "Coe", True, (88, 60), 7003),
        (5, -2, "Conference", "Knox", True, (75, 68), 7004),
        (6, -1, "Conference", "Western", False, (70, 82), 7005),
        (7, 0, "Conference", "Wartburg", True, None, None),
        (8, 1, "Conference", "Coe", False, None, None),
    ]


def pages_types():
    return ("team", "roster_id", "schedule_id", "statistics_id", "conference_id", "recruiting_id", "news_id", "prospect_results",
            "depth_chart_id", "game_tactics_id", "management", "game_id", "player_id", "coaches_id", "coach_results", "alerts",
            "development_id")


# Liste de recrutement : (nom, classe, poste, taille, État, SI, pot, étoiles, équipes, offerte, suivie)
RECRUES = [
    ("Lyle Tolliver", "HS SR", "PG", 1.88, "Ohio", 88, 13, 2, 2, True, True),
    ("Bo Sturgeon", "JC SO", "PG", 1.85, "Illinois", 84, 12, 2, 1, False, False),
    ("Don Woodling", "HS SR", "PF", 2.05, "Indiana", 95, 13, 3, 3, False, True),
    ("Lee Little", "HS SR", "C", 1.98, "Missouri", 96, 14, 3, 1, False, False),
    ("Luke Binder", "HS SR", "C", 2.08, "Ohio", 86, 12, 2, 1, False, False),
    ("Kay Simon", "HS SR", "SG", 1.93, "Missouri", 90, 12, 2, 3, True, True),
    ("Ray Hall", "JC SO", "SG", 1.91, "Ohio", 80, 11, 1, 0, False, False),
    ("Vic Norris", "HS SR", "SF", 1.99, "Illinois", 92, 12, 2, 2, False, False),
    ("Zed Abroad", "HS SR", "SF", 1.97, "Texas", 91, 12, 2, 4, False, False),
    ("Fil Future", "HS JR", "PG", 1.90, "Ohio", 90, 16, 3, 1, False, False),
    ("Pat Junk", "HS SR", "SF", 1.96, "Ohio", 70, 9, 1, 0, False, False),
]
VERDICTS = {("HS SR", True): "cible", ("JC SO", True): "cible"}
REGION = ("Illinois", "Indiana", "Missouri", "Ohio", "West Virginia")
POINTS, BOURSES, TOUR, TOURS, CONTACTS = 42, 3, 11, 53, 4
# Half Time Adjustments par défaut : un seul réglé, comme le n° 1 de l'écran réel du 28/12 (les quatre autres : Inactive)
AJUSTEMENT = {"trigger": "Point differential", "lower_threshold": ">=  -10", "upper_threshold": "none", "pace": "0", "emphasis": "o", "zone_pct": "55",
              "pressure_pct": "30", "extend": "-2", "sub_mode": "Staggered B"}
INACTIF = {"trigger": "Inactive", "lower_threshold": ">=  0", "upper_threshold": "<=  0", "pace": "0", "emphasis": "~", "zone_pct": "0", "pressure_pct": "0",
           "extend": "NC", "sub_mode": "Staggered A"}


def ajustements(*actifs) -> list:
    """Les cinq blocs de l'écran : ceux donnés, puis Inactive."""
    return [dict({**INACTIF, **a}, block=i) for i, a in enumerate((list(actifs) + [{}] * 5)[:5], 1)]


def verdict(classe, etoiles, pot, etat) -> str:
    if classe not in ("HS SR", "JC SO"):
        return "futur"
    if etoiles >= 4:
        return "dur (4-5 étoiles en D3)"
    if pot >= 12:
        return "cible" if etat in REGION else "cible hors région"
    return "secondaire" if pot >= 11 else "écarter (pot ≤ 10)"


def vues(maintenant):
    exporte = utc(maintenant - dt.timedelta(hours=1))
    jour = maintenant.date()
    calendrier, saison = [], []
    for no, ecart, genre, adv, chez_nous, score, feuille in matchs(maintenant):
        d = jour + dt.timedelta(days=ecart)
        nous, eux = score if score else (None, None)
        calendrier.append({"game_no": no, "sim_time": date_reelle(d), "game_date": date_du_jeu(d), "game_type": genre,
                           "visitor": adv if chez_nous else "Eureka", "home": "Eureka" if chez_nous else adv,
                           "is_home": chez_nous, "my_result": None if score is None else ("W" if nous > eux else "L"),
                           "visitor_pts": None if score is None else (eux if chez_nous else nous),
                           "home_pts": None if score is None else (nous if chez_nous else eux),
                           "not_played": score is None, "captured_at": exporte})
        if feuille:
            saison.append({"game_id": feuille, "game_day": f"2054-{d.month:02d}-{d.day:02d}", "game_type": genre,
                           "opponent": adv, "my_result": "W" if nous > eux else "L", "my_margin": nous - eux,
                           "my_pace": 0, "my_emphasis": "o", "my_zone_pct": 65, "my_pressure_pct": 15, "my_extend": 0,
                           "rim_pct": 62 if nous > eux else 50, "three_pct": 39 if nous > eux else 30,
                           "opp_rim_pct": 66 if nous > eux else 84, "opp_three_pct": 31 if nous > eux else 45})
    roster = [{"player_id": p, "name": f"{pr} {n}", "pos": pos, "positions": positions, "class": cl, "height_m": h, "si": si,
               "pot": pot, "scholarship": b, "injured": bl > 0, "injury_days": bl, "game_date_txt": date_du_jeu(jour),
               "captured_at": exporte, **notes_affichees(pos, cle)} for p, pr, n, pos, positions, cl, h, si, pot, b, bl, cle, _ in JOUEURS]
    depth = []
    for poste, rangs in PROPOSE.items():
        for k, pid in enumerate(rangs, 1):
            ancien = ENREGISTRE[poste][k - 1]
            actuel = None if ancien is None else abrege(ancien) + (" (blessé)" if ancien == 104 else "")
            if pid is None:
                controle = "— vide (un joueur peut doubler deux postes)"
            else:
                controle = "✔" if ancien == pid else "🟧 à changer"
            depth.append({"depth": k, "pos": poste, "propose": NOMS.get(pid), "actuel": actuel, "controle": controle})
    groupe = {"PG": "PG", "SG": "SG", "SF": "SF", "PF": "Grand", "C": "Grand"}
    notes = [{"groupe": groupe[pos], "name": f"{pr} {n}", "note": NOTES[p], "part_fin_saison": cl in ("SR", "RS SR")}
             for p, pr, n, pos, _, cl, _, _, _, b, _, _, _ in JOUEURS if b]
    board = [{"verdict": verdict(cl, et, pot, etat), "rang": i, "prospect": nom, "class": cl, "pos": pos, "height_m": h,
              "state": etat, "si": si, "pot": pot, "teams_interested": eq, "we_offered": off,
              "contacts": CONTACTS if suivie else None, "engageable_cette_saison": cl in ("HS SR", "JC SO")}
             for i, (nom, cl, pos, h, etat, si, pot, et, eq, off, suivie) in enumerate(RECRUES, 1)]

    def fiche(nom, v, poste, now, plafond, taille):
        r = next((r for r in board if r["prospect"] == nom), {})
        return {"verdict": v, "name": nom, "poste": poste, "class": r.get("class"), "state": r.get("state"),
                "height_m": taille, "si": r.get("si"), "pot": r.get("pot"), "note_now": now, "note_plafond": plafond,
                "teams_interested": r.get("teams_interested"), "we_offered": r.get("we_offered")}

    fiches = [fiche("Lyle Tolliver", "🟥 offrir", "PG", 2.5, 4.5, 1.90), fiche("Don Woodling", "🟧 réserve", "Grand", 2.5, 4.0, 2.05),
              fiche("Pat Junk", "— rejeter (plafond < 3,5)", "SF", 1.0, 1.5, 1.96),
              fiche("Gone Guy", "🟥 offrir", "PG", 4.0, 5.0, 1.90)]   # pris ailleurs : plus dans la liste
    total = {"McNair": 45, "Alpha": 30, "Brady": 25, "Gamma": 33}
    coachs = [{"groupe": "nous", "role": "Head Coach" if n == "McNair" else "Assistant Coach", "coach": n, "age": 50, "total": t,
               "rec": 3 if n == "McNair" else 8} for n, t in total.items()]
    coachs += [{"groupe": "libre (meilleur total, < 55 ans)", "role": "Libre", "coach": "Schmidt", "age": 41, "total": 44, "rec": 14}]
    return {
        "own": [{"team_id": TEAM_ID, "team_name": CLUB, "conference": "VI.26", "captured_at": exporte}],
        "pages": [{"page_type": p, "captured_at": exporte} for p in pages_types()],
        "roster": roster,
        "calendrier": calendrier,
        "saison": saison,
        "fatigue": [{"game_id": s["game_id"], "noms": "none", "blesses": "Jay Adkins (7 days)"} for s in saison],
        "depth": depth,
        "tactique": [{"pace": "0", "emphasis": "o", "zone_pct": 65, "pressure_pct": 15, "man_pct": 20, "extend": "-2",
                      "sub_mode": "Staggered C"}],
        "stats": [{"name": abrege(j[0]), "g": 5, "min": 30} for j in JOUEURS if j[0] <= 113],
        "gestion": [{"name": f"{pr} {n}", "green_light": 3, "off_positioning": 3, "foul_hook": "average", "max_minutes": 0 if p == 114 else 32, "red_shirt": "oui" if p == 114 else "non"}
                    for p, pr, n, *_ in JOUEURS],
        "recrutement": [{"points": POINTS, "bourses": BOURSES, "suivante": "1 - 10", "tour": TOUR, "tours": TOURS}],
        "board": board,
        "vivier": [],  # sans vivier : l'ordre de gold.hw_depth_suggest
        "notes": notes,
        "fiches": fiches,
        "classement": [{"team": "Wartburg", "rank": 2, "conf_w": 4, "conf_l": 1, "pf": 80.5, "pa": 72.0, "streak": "W2"}],
        "coachs": coachs,
        "ajustements": ajustements(AJUSTEMENT),
        "alertes": [alerte(maintenant)],
        "developpement": [{"jour": str((maintenant - dt.timedelta(days=j)).date()), "captured_at": utc(q),
                           "rangs": [[str(c) for c in rang] for rang in rangs_developpement(j)]} for j, q in exports_developpement(maintenant)],
        "reglages": [{"captured_at": exporte, "champs": champs_entrainement(), "code": "", "texte": "Player Development"}],
    }


# ---------------------------------------------------------------------------
# Alerts et Player Development
# ---------------------------------------------------------------------------
def alerte(maintenant, *phrases, rangs=(), code="", il_y_a_h=1, page_type="alerts"):
    """Une page Alerts telle que alertes_hardwood la lit. Structure inventée : la vraie page n'avait jamais été vue le 30/12."""
    phrases = phrases or (f"{date_du_jeu(maintenant.date() - dt.timedelta(days=1))} Jay Adkins was injured (7 days)",)
    return {"page_type": page_type, "page_url": f"{BASE_URL}/{page_type}", "captured_at": utc(maintenant - dt.timedelta(hours=il_y_a_h)),
            "texte": _entete(maintenant) + "HomeNewsTeamMailForumHelpSearch\nTeam Alerts\n" + "\n".join(phrases),
            "tableaux": [_table(rangs, ("Date", "Player", "Alert"))] if rangs else [], "code": code}


def exports_developpement(maintenant):
    """[(jours en arrière, instant)] : aujourd'hui, la mise à jour du coaching d'avant, le début de saison."""
    return [(0, maintenant - dt.timedelta(hours=1)), (4, maintenant - dt.timedelta(days=4)), (18, maintenant - dt.timedelta(days=18))]


# hausse affichée de la compétence clé à la dernière mise à jour ; une valeur négative = baisse affichée
PROGRES = {103: 2, 105: 1, 111: 1, 107: -1}


def rangs_developpement(jours):
    """Lignes de /development/<id>, colonnes de silver.hw_development : classe, poste, nom, âge, taille, puis valeur et flèche des
    14 compétences, SI et sa flèche, potentiel."""
    rangs = []
    for p, pr, n, pos, _, cl, h, si, pot, _, _, cle, _ in JOUEURS:
        notes, plus = notes_affichees(pos, cle), PROGRES.get(p, 0)
        cles = CLES.get(pos, ("ins", "reb"))
        if jours:
            notes[cles[0]] -= plus
            si -= plus + (3 if jours > 7 else 0)
        cellules = [x for c in REGLAGES for x in (notes[c], "↑" if not jours and plus > 0 and c == cles[0] else "")]
        rangs.append([cl, pos, f"{pr} {n}", 20, h, *cellules, si, "↑" if not jours and plus > 0 else "", pot])
    return rangs


ENTRAINEMENTS = ("None", "Post Moves", "Shooting", "Foul Shooting", "Ball Handling & Passing", "Video / Film Work", "Defense", "Fitness",
                 "Strength Training")
REGLE = "Shooting"   # 30/12 : un seul réglage pour toute l'équipe (déclaré par l'utilisateur ; le nom du champ est inventé)


def champs_entrainement(option=REGLE):
    return [{"name": "additional_training", "key": "additional_training", "value": str(ENTRAINEMENTS.index(option)), "text": option}]


def html_entrainement(option=REGLE):
    return "<select>" + "".join(f'<option value="{i}"{" selected=" + chr(34) * 2 if o == option else ""}>{o.replace("&", "&amp;")}</option>'
                                for i, o in enumerate(ENTRAINEMENTS)) + "</select>"


# ---------------------------------------------------------------------------
# Pages brutes (test du vrai SQL)
# ---------------------------------------------------------------------------
BASE_URL = "https://onlinecollegebasketball.org"


def _table(rows, headers=()):
    return {"headers": list(headers), "rows": [[("" if c is None else str(c)) for c in r] for r in rows]}


def _entete(maintenant) -> str:
    return f"Game Date: {date_du_jeu(maintenant.date())}\n"


CLES = {"PG": ("iq", "pass", "hnd", "spd"), "SG": ("os", "spd"), "SF": ("os", "idef", "pdef", "spd")}


def notes_affichees(pos, cle) -> dict:
    return {**{r: 8 for r in REGLAGES}, **{c: cle for c in CLES.get(pos, ("ins", "reb"))}}


def page_effectif(maintenant):
    rows, liens = [], []
    for p, pr, n, pos, positions, cl, h, si, pot, boursier, blesse, cle, _ in JOUEURS:
        notes = notes_affichees(pos, cle)
        nom = f"{pr} {n}" + (f" +{blesse}" if blesse else "")
        rows.append([pos, "", p - 100, nom, h] + [notes[r] for r in REGLAGES] + [positions, si, pot, 3, cl, "✔" if boursier else ""])
        liens.append(f'<a href="/player/{p}">{pr} {n}</a>')
    return {"text": _entete(maintenant) + "\nEureka Roster\n", "tables": [_table(rows)], "html": "".join(liens)}


def page_calendrier(maintenant):
    rows = []
    for _, ecart, genre, adv, chez_nous, score, _ in matchs(maintenant):
        d = maintenant.date() + dt.timedelta(days=ecart)
        nous, eux = score if score else (None, None)
        resultat = "NPY" if score is None else (f"{'W' if nous > eux else 'L'} {eux if chez_nous else nous} - "
                                                f"{nous if chez_nous else eux}")
        rows.append([date_reelle(d), date_du_jeu(d), genre, adv if chez_nous else "Eureka", "Eureka" if chez_nous else adv,
                     resultat, "", "NPY" if score is None else "1,200"])
    return {"text": _entete(maintenant), "tables": [_table(rows)]}


def page_match(maintenant, ecart, genre, adv, chez_nous, score):
    d = maintenant.date() + dt.timedelta(days=ecart)
    nous, eux = score
    gagne = nous > eux
    visiteur, domicile = (adv, "Eureka") if chez_nous else ("Eureka", adv)
    pts_v, pts_d = (eux, nous) if chez_nous else (nous, eux)
    tirs = {"Eureka": (31 if gagne else 25, 6 if gagne else 5), adv: (33 if gagne else 42, 6 if gagne else 9)}
    zones = "".join(f"\n{e}: At the rim ({a}/50) Inside (5/10) Mid-range (4/12) Beyond the Arc ({t}/20)"
                    for e, (a, t) in ((visiteur, tirs[visiteur]), (domicile, tirs[domicile])))
    defense = "".join(f"\n{e}: Man-To-Man (20%) Zone (65%) Pressure (15%) 2nd Chance (10%) Transition (12%) Int. Foul (3%)"
                      "\nExtend: Start 0, End of 1st Half 0, Start of 2nd Half 0, End of Regulation 0"
                      for e in (visiteur, domicile))
    si = "".join(f"\n{e}: {v} / {v + 2}" for e, v in ((visiteur, 119.0), (domicile, 121.0)))
    # Ordre du site : le visiteur puis l'équipe à domicile (match 1319737).
    blesses = "\n".join(f"{e}:  {'Jay Adkins (7 days)' if e == 'Eureka' else 'Zed Autre'}" for e in (visiteur, domicile))
    nous_surmenes = "none" if gagne else "Abe Rush, Gus Howell"
    surmenes = "\n".join(f"{e}:  {nous_surmenes if e == 'Eureka' else 'Zed Autre'}" for e in (visiteur, domicile))
    texte = (_entete(maintenant) + "HomeNewsTeamMailForumHelpSearch\n"
             f"{visiteur} {pts_v} - {domicile} {pts_d}\nDate: {date_du_jeu(d)} Game: College [{genre}]\n"
             "1st Half:  Offense  Pace 0, Emphasis o - Defense  Man-to-Man 20%, Zone 65%, Pressure 15%, Extend 0 - Sub-Mode "
             f"Staggered C\n2nd Half:  same{zones}{defense}{si}\nInjuries\n{blesses}\n \nOverworked\n{surmenes}\n\n"
             "Simulated: today\nColorful Dialog")
    return {"text": texte, "tables": [_table([]), _table([])]}


def page_depth(enregistre=ENREGISTRE):
    rows = []
    for k in (1, 2, 3):
        r = [""] * 15
        r[0] = k
        for poste, col in (("PG", 2), ("SG", 5), ("SF", 8), ("PF", 11), ("C", 14)):
            pid = enregistre[poste][k - 1]
            r[col] = "" if pid is None else abrege(pid)
        rows.append(r)
    return {"text": "Depth Chart", "tables": [_table(rows)]}


def page_tactique(extend="-2", mi_temps=None):
    valeurs = {"pace-0": "0", "emphasis-0": "o", "zone-0": "65", "pressure-0": "15", "extended-0": extend, "sub_mode-0": "Staggered C"}
    noms = {"trigger": "ttype-{}", "lower_threshold": "threshold-{}l", "upper_threshold": "threshold-{}u", "pace": "pace-{}", "emphasis": "emphasis-{}",
            "zone_pct": "zone-{}", "pressure_pct": "pressure-{}", "extend": "extended-{}", "sub_mode": "sub_mode-{}"}
    for a in mi_temps or ajustements(AJUSTEMENT):
        valeurs.update({nom.format(a["block"]): a[cle] for cle, nom in noms.items()})
    return {"text": "Game Tactics", "fields": [{"name": n, "value": "3", "text": v} for n, v in valeurs.items()], "tables": []}


def page_gestion():
    html = ""
    for p, *_ in JOUEURS:
        minutes, coche = (0, ' checked=""') if p == 114 else (32, "")
        html += (f'<span id="green_light_{p}"><select><option value="3" selected=""></option></select></span>'
                 f'<span id="offensive_positioning_{p}"><select><option value="3" selected=""></option></select></span>'
                 f'<span id="playing_time_{p}"><select><option value="{minutes}" selected="">{minutes}</option></select></span>'
                 f'<span id="foul_hook_{p}"><select><option selected="">average</option></select></span>'
                 f'<span id="red_shirt_select_{p}"><input type="checkbox"{coche}></span>')
    return {"text": "Game Management", "html": html, "tables": []}


def page_statistiques(habituels=HABITUELS):
    rows = [[abrege(p), 5, 5 if p in habituels else 0, 30, 4, 9, 44.4, 1, 3, 33.3, 2, 2, 100, 11, "", "", "", 1, 3, 4, 2, 1, 0, "", 1, 2, 0, "", 20, 0, pm]
            for p, *_, pm in JOUEURS if p <= 113]
    return {"text": "Statistics", "tables": [_table(rows)]}


def page_recrutement(maintenant):
    rows = [[cl, "", nom, h, pos, f"Town, {etat}", CONTACTS, si, pot, et, "Passing", "12 ppg", "✔" if off else "", "High",
             f"{eq} Team(s)"] for nom, cl, pos, h, etat, si, pot, et, eq, off, suivie in RECRUES if suivie]
    texte = (_entete(maintenant) + f"Recruiting Round #{TOUR} / {TOURS}\n"
             f"Recruiting Point(s): {POINTS} / 45 Max\n{BOURSES} / 13 Scholarships Available For Prospects Next Season Following Season: 1 - 10\n")
    entetes = ["Class", "", "Prospect", "Ht", "Pos", "Hometown", "Contacts", "SI", "Pot", "Stars", "Top Skills", "HS Stats",
               "Offer", "Interest", "Competition"]
    return {"text": texte, "tables": [_table(rows, entetes)]}


def page_recherche():
    rows = [[i, cl, "", nom, h, pos, f"Town, {etat}", si, pot, et, "Passing", "12 ppg",
             ", ".join(f"Uni{k} (High)" for k in range(eq))]
            for i, (nom, cl, pos, h, etat, si, pot, et, eq, _, _) in enumerate(RECRUES, 1)]
    return {"text": "Prospect Search", "tables": [_table(rows)]}


def page_recrue(nom, positions, taille, valeurs, evaluation):
    s = dict(zip(("si", "pot") + REGLAGES, valeurs))
    paires = [("Skill Index", "si", "Inside Shot", "ins"), ("Outside Shot", "os", "Shooting Range", "rng"),
              ("Finishing", "fin", "Rebounding", "reb"), ("Interior Defense", "idef", "Perimeter Defense", "pdef"),
              ("Basketball IQ", "iq", "Passing", "pass"), ("Ball Handling", "hnd", "Driving", "drv"),
              ("Strength", "str", "Speed", "spd")]
    rows = [[f"Position(s): {positions}"], ["Class: High School Senior   "], [f"Height: {taille} m"]]
    rows += [["", f"{a}:", s[x], f"{b}:", s[y]] for a, x, b, y in paires]
    rows += [["", "Potential:", s["pot"]], ["", "Stamina:", s["sta"], "", ""],
             [f"Recruiting Evaluation: {evaluation} Projected Height: {taille} m"], ["College List: Eureka (Low)"]]
    return {"text": nom, "tables": [_table(rows, [f"{nom} [ID #999]"])]}


def page_classement():
    r = [""] * 26
    r[0], r[1], r[2], r[3], r[11], r[12], r[14], r[15], r[21], r[24], r[25] = (2, "Wartburg", 4, 1, 8, 3, 80.5, 72.0, "W2", 0.5, 0.4)
    return {"text": "Conference\nVI.26 Conference\n", "tables": [_table([["", "sous-entête"], r])]}


def page_coachs():
    rows = [["Head Coach" if n == "McNair" else "Assistant Coach", "", n, 50, "", a, a, a, a, a, rec, 3, "", "$1.0M"]
            for n, a, rec in (("McNair", 8, 3), ("Alpha", 5, 5), ("Brady", 4, 5), ("Gamma", 6, 3))]
    return {"text": "Coaches", "tables": [_table(rows)]}


def page_marche_coachs():
    return {"text": "Coach Search\nTo Replace: Assistant Coach Brady\n",
            "tables": [_table([["", "Schmidt", "Available", 41, 5, 7, 7, 7, 7, 7, 14, "$0.9M"]])]}


def captures(maintenant, habituels=HABITUELS, enregistre=ENREGISTRE):
    """[(page_type, page_url, source_url, payload, capturé le)]"""
    quand = utc(maintenant - dt.timedelta(hours=1))
    res = []

    def ajoute(page_type, chemin, payload):
        res.append((page_type, BASE_URL + chemin, None, dict(payload, title="OCB"), quand))

    ajoute("team", "/team", {"text": _entete(maintenant) + f"Team: {CLUB} [ID #{TEAM_ID}]\nConference: VI.26 [Division 3]\n"
                                      "Rating: 5.1\nPrestige: 3\n", "tables": []})
    ajoute("roster_id", f"/roster/{TEAM_ID}", page_effectif(maintenant))
    ajoute("schedule_id", f"/schedule/{TEAM_ID}", page_calendrier(maintenant))
    ajoute("statistics_id", f"/statistics/{TEAM_ID}", page_statistiques(habituels))
    ajoute("conference_id", "/conference/26", page_classement())
    ajoute("recruiting_id", f"/recruiting/{TEAM_ID}", page_recrutement(maintenant))
    ajoute("prospect_results", "/prospect_results", page_recherche())
    ajoute("depth_chart_id", f"/depth_chart/{TEAM_ID}", page_depth(enregistre))
    ajoute("game_tactics_id", f"/game_tactics/{TEAM_ID}", page_tactique())
    ajoute("management", "/management", page_gestion())
    for _, ecart, genre, adv, chez_nous, score, feuille in matchs(maintenant):
        if feuille:
            ajoute("game_id", f"/game/{feuille}", page_match(maintenant, ecart, genre, adv, chez_nous, score))
    #                 SI  pot  ins os rng fin reb idef pdef iq pass hnd drv str spd sta
    ajoute("player_id", "/player/5001", page_recrue("Lyle Tolliver", "PG", "1.90", (88, 13, 6, 11, 10, 9, 5, 6, 8, 12, 13, 13, 11, 8, 14, 12),
                                                     "Can be a skilled passer. Will be very quick."))
    ajoute("player_id", "/player/5002", page_recrue("Don Woodling", "PF", "2.05", (95, 13, 12, 5, 3, 9, 12, 11, 7, 10, 7, 6, 6, 13, 9, 11),
                                                     "Can be a decent rebounder. Above average post moves."))
    ajoute("player_id", "/player/5003", page_recrue("Gone Guy", "PG", "1.90", (120, 13, 6, 11, 10, 9, 5, 6, 8, 15, 15, 15, 11, 8, 15, 12),
                                                     "Can be a skilled passer."))
    ajoute("coaches_id", f"/coaches/{TEAM_ID}", page_coachs())
    ajoute("coach_results", "/coach_results", page_marche_coachs())
    a = alerte(maintenant)
    ajoute("alerts", "/alerts", {"text": a["texte"], "tables": a["tableaux"], "html": "<p>Team Alerts</p>"})
    for jours, q in exports_developpement(maintenant):
        res.append(("development_id", f"{BASE_URL}/development/{TEAM_ID}", None,
                    {"title": "OCB", "text": "Player Development", "tables": [_table(rangs_developpement(jours))],
                     "fields": champs_entrainement(), "html": html_entrainement()}, utc(q)))
    return res

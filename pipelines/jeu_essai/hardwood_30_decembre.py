"""Hardwood, la situation du 30/12/2026 à 10:46 rejouée sans base : la journée que l'utilisateur a commentée.

Vrai (outputs/hardwood : effectif du 28/12, plan et fiche du 30/12, étude du moteur) : les 13 boursiers, leurs classes, SI, potentiel, notes sur
5 et redshirts ; le depth chart et le Game Start ; l'ajustement n° 1 et la condition du n° 2 ; 26 points, 0 bourse puis 9 places ; 10 V, 3 D ;
les trois prochains matchs ; les noms des cinq premières recrues ; Shooting déclaré ; les compétences citées par le plan du 30/12.
Inventé, faute de base : les autres compétences, les réglages du n° 2, les recrues « Exemple », le poste des recrues hors Riggins et Kaminski,
les points déjà mis sur chacune, le texte d'Alerts, les adjoints, les deux derniers matchs et le numéro de la mise à jour du recrutement.
"""
import datetime as dt
from zoneinfo import ZoneInfo

import hardwood as essai

MAINTENANT = dt.datetime(2026, 12, 30, 10, 46, tzinfo=ZoneInfo("Europe/Paris"))
DECLARE = ("Shooting", dt.date(2026, 12, 30), "déclaré par toi")
JEU = dt.date(2055, 12, 29)
RIEN = {k: 9 for k in essai.REGLAGES}

# nom, poste, positions, classe, taille, SI, pot, note /5, redshirt, minutes jouées cette saison, compétences connues
JOUEURS = [
    ("Kurt McCormick", "PG", "PG", "JR", 1.88, 121, 10, 3.5, False, 241, {"iq": 13, "pass": 12, "hnd": 13}),
    ("Nelson Sturgeon", "PG", "PG", "FR", 1.85, 97, 12, 2.0, True, 0, {}),
    ("Lyle Tolliver", "PG", "PG SF", "FR", 1.95, 106, 10, 2.0, True, 0, {}),
    ("Mathew McDowell", "SG", "SG PG", "JR", 1.92, 129, 11, 3.5, False, 258, {"os": 10}),
    ("Don Wilkerson", "SG", "SG SF", "JR", 1.96, 112, 10, 3.5, False, 161, {"os": 12}),
    ("Preston Rush", "SF", "SF", "JR", 1.98, 118, 11, 3.0, False, 236, {"os": 12, "idef": 8, "pdef": 10}),
    ("Drew Young", "PF", "PF", "JR", 2.01, 121, 10, 2.0, False, 250, {"ins": 8}),
    ("Charlie Marshall", "PF", "PF C", "FR", 2.05, 62, 11, 1.0, True, 0, {"ins": 5}),
    ("Fred Howell", "C", "C", "JR", 2.08, 124, 10, 3.5, False, 203, {"ins": 11}),
    ("Dale Wallace", "C", "C PF", "RS JR", 2.04, 116, 11, 3.0, False, 70, {"ins": 11}),
    ("K.J. Simon", "C", "C SG PF SF", "JR", 1.91, 124, 11, 2.5, True, 0, {}),
    ("Larry Chance", "C", "C", "JR", 2.06, 99, 9, 1.5, False, 40, {}),
    ("Darnel McCleary", "C", "C", "JR", 2.05, 92, 10, 1.0, False, 20, {}),
]
DEPTH = {"PG": ("Kurt McCormick",), "SG": ("Mathew McDowell",), "SF": ("Preston Rush", "Don Wilkerson"), "PF": ("Drew Young", "Dale Wallace"),
         "C": ("Fred Howell", "Larry Chance", "Darnel McCleary")}
AJUSTEMENTS = essai.ajustements(essai.AJUSTEMENT, dict(essai.AJUSTEMENT, lower_threshold=">=  20", pace="-2", zone_pct="65", pressure_pct="10", extend="0",
                                                       sub_mode="Staggered A"))
# nom, classe, poste, taille, État, SI, pot, équipes dessus, points déjà mis
RECRUES = [
    ("Tanner Riggins", "HS JR", "C", 2.06, "Indiana", 96, 12, 1, 7), ("Curt Kaminski", "HS JR", "PF", 2.04, "Illinois", 94, 12, 2, 7),
    ("Mario Ochoa", "JC FR", "SG", 1.93, "Ohio", 104, 12, 1, 7), ("Adrian Curran", "HS JR", "SF", 1.98, "Missouri", 97, 13, 0, None),
    ("Patrick Silver", "JC FR", "SG", 1.91, "Indiana", 101, 12, 1, None), ("Exemple Un", "HS JR", "PG", 1.86, "Ohio", 95, 12, 1, None),
    ("Exemple Deux", "JC FR", "C", 2.07, "Illinois", 99, 12, 2, None), ("Exemple Trois", "HS JR", "PF", 2.03, "Ohio", 90, 13, 0, None),
    ("Exemple Quatre", "HS JR", "SF", 1.99, "Indiana", 88, 12, 1, None), ("Exemple Cinq", "JC FR", "PF", 2.05, "Texas", 108, 14, 1, None),
    ("Exemple Six", "HS JR", "C", 2.10, "Missouri", 93, 12, 0, None), ("Exemple Couru", "HS JR", "SG", 1.94, "Ohio", 120, 14, 9, None),
    ("Exemple Petit", "JC FR", "C", 1.98, "Ohio", 118, 13, 0, None), ("Chris Combs", "JC SO", "SF", 2.01, "Ohio", 114, 13, 5, None),
    ("David Lang", "HS SR", "C", 2.06, "Indiana", 110, 12, 3, None)]
RESULTATS = "WLWWWWWWWWLLW"      # 13 matchs officiels, 10 V 3 D ; l'ordre est inventé
SUITE = [("Houston Christian", True), ("Luther", False), ("Colorado College", False), ("Exemple State", True), ("Exemple Tech", False)]
PROGRES = {"Preston Rush": (4, ("os", "pdef", "pass")), "Fred Howell": (4, ("reb", "pass", "drv")), "Charlie Marshall": (2, ("rng", "fin"))}


def notes(j) -> dict:
    return {**RIEN, **j[10]}


def rangs_developpement(avant=False) -> list:
    """La page Player Development du 30/12, ou celle du 12/12 (`avant`), sans les progrès affichés le 30/12."""
    rangs = []
    for j in JOUEURS:
        n, (si, cles) = notes(j), PROGRES.get(j[0], (0, ()))
        rangs.append([j[3], j[1], j[0], "20", str(j[4]), *[x for c in essai.REGLAGES for x in (str(n[c] - (avant and c in cles)), "↑" if not avant and c in cles else "")],
                      str(j[5] - (si if avant else 0)), "", str(j[6])])
    return rangs


def vues() -> dict:
    exporte = essai.utc(MAINTENANT - dt.timedelta(hours=1))
    jour, passes = MAINTENANT.date(), len(RESULTATS)
    calendrier, saison = [], []
    for i in range(passes + len(SUITE)):
        ecart = i - passes                                # le dernier match joué était hier ; un match par jour
        adv, chez_nous = SUITE[ecart] if ecart >= 0 else (f"Adversaire {i + 1}", i % 2 == 0)
        gagne = ecart < 0 and RESULTATS[i] == "W"
        d, dj = jour + dt.timedelta(days=ecart), JEU + dt.timedelta(days=ecart + 1)
        date_jeu = f"{essai.MOIS_LONGS[dj.month - 1]} {dj.day}th, {dj.year}"
        pts = (75, 68) if gagne else (66, 75)
        calendrier.append({"game_no": i + 1, "sim_time": essai.date_reelle(d), "game_date": date_jeu, "game_type": "Conference" if i >= 10 else "Non-Conference",
                           "visitor": adv if chez_nous else "Eureka", "home": "Eureka" if chez_nous else adv, "is_home": chez_nous,
                           "my_result": None if ecart >= 0 else RESULTATS[i], "visitor_pts": None if ecart >= 0 else pts[chez_nous],
                           "home_pts": None if ecart >= 0 else pts[not chez_nous], "not_played": ecart >= 0, "captured_at": exporte})
        if ecart < 0:
            saison.append({"game_id": 9000 + i, "game_day": dj.isoformat(), "game_type": calendrier[-1]["game_type"], "opponent": adv, "my_result": RESULTATS[i],
                           "my_margin": pts[0] - pts[1], "my_pace": 0, "my_emphasis": "o", "my_zone_pct": 65, "my_pressure_pct": 15, "my_extend": 0,
                           "rim_pct": 60, "three_pct": 35, "opp_rim_pct": 66, "opp_three_pct": 31})
    groupe = {"PF": "Grand", "C": "Grand"}
    d = essai.vues(MAINTENANT)
    d.update({
        "roster": [{"player_id": 200 + i, "name": j[0], "pos": j[1], "positions": j[2], "class": j[3], "height_m": j[4], "si": j[5], "pot": j[6], "scholarship": True,
                    "injured": False, "injury_days": 0, "game_date_txt": f"December {JEU.day}th, {JEU.year}", "captured_at": exporte, **notes(j)} for i, j in enumerate(JOUEURS)],
        "stats": [{"name": f"{j[0][0]}. {j[0].split(' ', 1)[1]}", "g": 13, "min": j[9] / 13} for j in JOUEURS if j[9]],
        "calendrier": calendrier, "saison": saison, "fatigue": [{"game_id": s["game_id"], "noms": "none", "blesses": "none"} for s in saison],
        "depth": [{"depth": k, "pos": p, "propose": noms[k - 1] if k <= len(noms) else None, "actuel": f"{noms[k - 1][0]}. {noms[k - 1].split(' ', 1)[1]}" if k <= len(noms) else None,
                   "controle": "✔" if k <= len(noms) else "— vide"} for p, noms in DEPTH.items() for k in (1, 2, 3)],
        "tactique": [{"pace": "0", "emphasis": "o", "zone_pct": 65, "pressure_pct": 15, "man_pct": 20, "extend": "0", "sub_mode": "Staggered C"}],
        "ajustements": AJUSTEMENTS,
        "gestion": [{"name": j[0], "green_light": 3, "off_positioning": 3, "foul_hook": "average", "max_minutes": 0 if j[8] else 32,
                     "red_shirt": "oui" if j[8] else "impossible"} for j in JOUEURS],
        "recrutement": [{"points": 26, "bourses": 0, "suivante": "1 - 10", "tour": 16, "tours": 53}],
        "board": [{"verdict": "futur" if cl in ("HS JR", "JC FR") else "cible", "rang": i, "prospect": n, "class": cl, "pos": pos, "height_m": h, "state": etat, "si": si, "pot": pot,
                   "stars": 2, "teams_interested": eq, "we_offered": False, "contacts": mis, "engageable_cette_saison": cl in ("HS SR", "JC SO")}
                  for i, (n, cl, pos, h, etat, si, pot, eq, mis) in enumerate(RECRUES, 1)],
        "notes": [{"groupe": groupe.get(j[1], j[1]), "name": j[0], "note": j[7], "part_fin_saison": False} for j in JOUEURS],
        "fiches": [],
        "classement": [{"team": "Houston Christian", "rank": 3, "conf_w": 3, "conf_l": 0, "pf": 76.0, "pa": 68.6, "streak": "W3"}],
        "coachs": [{"groupe": "nous", "role": role, "coach": n, "age": age, "total": total, "rec": rec} for role, n, age, total, rec in (
            ("Head Coach", "Darius McNair", 67, 48, 3), ("Assistant Coach", "Adjoint Exemple A", 41, 30, 6), ("Assistant Coach", "Adjoint Exemple B", 44, 33, 8),
            ("Assistant Coach", "Adjoint Exemple C", 39, 28, 5))],
        "alertes": [essai.alerte(MAINTENANT, "Practice went well")],
        "developpement": [{"jour": "2026-12-29", "captured_at": exporte, "rangs": rangs_developpement()},
                          {"jour": "2026-12-12", "captured_at": "2026-12-12T10:00:00+00:00", "rangs": rangs_developpement(True)}],
        "reglages": [{"captured_at": exporte, "champs": [], "code": "", "texte": "Player Development"}]})
    return d

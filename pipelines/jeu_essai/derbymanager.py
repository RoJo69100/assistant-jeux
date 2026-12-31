"""Données d'essai Derby Manager, aux colonnes de aujourdhui_derbymanager.REQUETES (joueurs inventés, sans base)."""
import datetime as dt

# (nom, ligne, rang, poste, note, condition, emplacement, contrat en jours, âge)
EFFECTIF = [
    ("Gardien Un", "GK", 1, "GK", 13.4, 70, "GK (GK)", 60, 21), ("Gardien Deux", "GK", 2, "GK", 12.2, 100, "S1", 60, 26),
    ("Gauche", "D", 1, "DL", 16.0, 90, "DL (FB)", 60, 22), ("Axe Un", "D", 2, "DC", 15.0, 85, "DLC (CD)", 60, 24),
    ("Axe Deux", "D", 3, "DC", 14.0, 85, "DC (CD)", 60, 25), ("Axe Trois", "D", 4, "DC", 13.0, 82, "DRC (CD)", 60, 25),
    ("Droite", "D", 5, "DR", 12.0, 81, "DR (FB)", 60, 25), ("Fatigue", "D", 6, "DC", 18.0, 60, None, 60, 24),
    ("Mil Gauche", "M", 1, "DML", 14.0, 90, "DML (WM)", 60, 24), ("Mil Axe", "M", 2, "DMC", 13.0, 90, "DMLC (BWM)", 3, 27),
    ("Mil Meneur", "M", 3, "DMC", 15.0, 90, "DMRC (DLP)", 5, 26), ("Mil Droit", "M", 4, "DMR", 12.0, 90, "DMR (DWG)", 60, 21),
    ("Mil Banc", "M", 5, "DMC", 11.0, 90, None, 60, 21), ("Avant Un", "F", 1, "FC", 13.0, 95, "FC (CF)", 60, 21),
    ("Avant Deux", "F", 2, "FC", 11.0, 100, None, 60, 31), ("Mil Second", "M", 6, "DMC", 10.0, 90, None, 60, 20),
]


def utc(t: dt.datetime) -> str:
    return t.astimezone(dt.timezone.utc).isoformat()


def joueurs(maintenant) -> list:
    return [{"name": n, "ligne": li, "rang_ligne": r, "poste_jeu": pos, "note_poste": note, "condition": cond, "slot": slot,
             "contract_days": jours, "age": age, "blessure": None, "veut_retraite": False, "statut_contrat": "Rotation", "salary": 30000,
             "price": 5000000, "sub_policy": "AUTOA", "intensite_conseillee": "MED", "captured_at": utc(maintenant)}
            for n, li, r, pos, note, cond, slot, jours, age in EFFECTIF]


def match(quand: dt.datetime, adversaire, resultat=None, pour=None, contre=None, domicile=True) -> dict:
    return {"coup_envoi": quand.replace(tzinfo=None).isoformat(), "competition": "Scotland - Premier Division", "is_home": domicile,
            "opponent": adversaire, "opp_rank": "6th", "pour": pour, "contre": contre, "my_result": resultat}


def vues(maintenant: dt.datetime) -> dict:
    """Page d'équipe, marché et transferts d'il y a une heure ; finances, school et installations jamais reçues."""
    recent = utc(maintenant - dt.timedelta(hours=1))
    midi = maintenant.replace(hour=12, minute=0, second=0, microsecond=0)
    j = joueurs(maintenant)
    return {
        "exports": [{"team_id": 547, "page": "Équipe (effectif + entraînement + calendrier)", "derniere": recent},
                    *({"team_id": 547, "page": p, "derniere": None} for p in ("Rapport des matchs (JSON)", "Finances", "Installations",
                                                                             "School", "Graduates")),
                    {"team_id": None, "page": "Marché", "derniere": recent}, {"team_id": None, "page": "Transferts conclus", "derniere": recent},
                    {"team_id": None, "page": "Classement de la ligue", "derniere": None}],
        "joueurs": j,
        "matchs": [match(midi - dt.timedelta(days=1), "Celtic", "L", 0, 2, False), match(midi + dt.timedelta(days=1), "Aberdeen")],
        "rapports": [{"dernier": None}],
        "reglages": [{"nom": n, "valeur": v} for n, v in (("defensive_line", "0"), ("pass_type", "2"), ("pass_focus", "2"),
                                                         ("shot_focus", "2"), ("headers", "2"), ("counters", "on"))],
        "coups": [{"name": x["name"], "finition": i, "precision": 20 - i, "passe": 5, "xp": 0, "pen_regle": None, "fk_regle": None,
                   "cor_regle": None, "cap_regle": None} for i, x in enumerate(j)],
        "entrainement": [{"name": x["name"], "grp_name": {"GK": "Goalkeepers", "D": "Defenders", "M": "Midfielders", "F": "Forwards"}[x["ligne"]],
                          "group_training": "Aerial", "intensity": "MED"} for x in j],
        "plan_entrainement": [{"groupe": "Defenders", "competence": "Aerial", "moyenne": 11.8},
                              {"groupe": "Defenders", "competence": "Anticipation", "moyenne": 11.8},
                              {"groupe": "Midfielders", "competence": "Tackling", "moyenne": 8.0},
                              {"groupe": "Forwards", "competence": "Headers", "moyenne": None}],
        "finances": [],
        "marche": [{"name": "Cible", "pos": "DC", "age": 24, "tier": "Solid player", "price": 8000000, "salary": 40000, "decision": None,
                    "gain_sur": 1.5, "gain_milieu": 3.0}],
        "ecole": [],
    }

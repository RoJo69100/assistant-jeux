"""26/12 (utilisateur : « on a aucune piste d'amélioration », puis « Coder la ligne ») : le plan court compte les matchs officiels selon
que la fiche a été suivie, peu suivie ou absente. Sans base.
  python -I pipelines/test_suivi_fiches.py   (code 1 si un cas se trompe)
"""
import datetime as dt
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import plan_court as pc  # noqa: E402
import suivi_fiches as sf  # noqa: E402

COLS = ["fixture_id", "jour", "competition", "opponent", "my_result", "margin", "name", "min", "off", "role", "tir", "agress"]
JOUR, MAINT = dt.date(2026, 12, 25), dt.datetime(2026, 12, 25, 22, 0)


def match(i, jour, adv, marge, joueurs):
    """joueurs = [(nom, min, off, role, tir, agress)] ; vide : page du match absente (jointure sans joueur)."""
    tete = (i, jour, "league", adv, "W" if marge > 0 else "L", marge)
    return [tete + tuple(j) for j in joueurs] or [tete + (None,) * 6]


def fiche(*joueurs, fichier="briefs/2026-12-05-tactique-x.md"):
    return {"fichier": fichier, "joueurs": [dict(zip(("nom", "minutes", "off", "role", "tir", "agress"), j)) for j in joueurs]}


def donnees(*matchs):
    return {"suivi_officiels": (COLS, [l for m in matchs for l in m])}


BON, AUTRE = ("Thibault Bonnet", 36.0, 5, 4, 2, 3), ("Oscar Richard", 24.0, 3, 3, 3, 3)
F = fiche(("Bonnet", 36, 5, 4, 2, 3), ("Richard", 24, 3, 3, 3, 3), ("Baron", 0, 1, 1, 1, 1))
J = dt.date(2026, 12, 6)


def dic(*js):
    return [dict(zip(COLS[6:], j)) for j in js]


FICHES = {"Suivi": F, "Peu": F, "Sans": None, "Vide": F}


def fiche_de(genre, adversaire, d, jour):
    if adversaire == "Cassée":
        raise ValueError("fiche illisible")
    return FICHES.get(adversaire)


M = [match("1", "2026-12-06", "Suivi", 8, [BON, AUTRE]), match("2", "2026-12-07", "Suivi", -9, [BON, AUTRE]),
     match("3", "2026-12-08", "Peu", -14, [("Thibault Bonnet", 36.0, 1, 1, 1, 1), AUTRE]),
     match("4", "2026-12-09", "Sans", 21, [("Thibault Bonnet", 48.0, 5, 4, 2, 3)])]
T = sf.ligne(donnees(*M), fiche_de)
vide = sf.ligne(donnees(match("5", "2026-12-06", "Vide", 3, [])), fiche_de)
cassee = sf.ligne(donnees(match("6", "2026-12-06", "Cassée", 3, [BON])), fiche_de)
assez = sf.ligne(donnees(*[match(f"s{i}", "2026-12-06", "Suivi", 5, [BON]) for i in range(10)],
                         *[match(f"n{i}", "2026-12-06", "Sans", 5, [BON]) for i in range(10)]), fiche_de)


def lire_ko(executer, jour=None, requetes=None):
    return {k: None for k in requetes}, {k: "HTTP 500" for k in requetes}, 1


ko = {}
sf.charger(lire_ko, None, ko)

EM = ["fixture_id", "competition_kind", "day", "opponent", "played", "my_result", "coup_envoi_paris"]
COUPE = ("c1", "coupe", "2026-12-25", "Landis Club", True, "L", "2026-12-25T18:00:00")


def plan(etat, suivi):
    d = {"etat_match": (EM, etat), "scores_joues": (["fixture_id", "my_pts", "opp_pts"], []), **suivi}
    return pc.construire({"actions": []}, d, JOUR, MAINT, police="", fiches=[]).splitlines()


def rang(L, debut):
    return next((i for i, l in enumerate(L) if l.startswith(debut)), None)


avec, sans, echec = plan([COUPE], donnees(*M)), plan([], donnees(*M)), plan([COUPE], ko)
rejeu = plan([COUPE], {})

CAS = [
    ("compte, bilan et marge par groupe", T.startswith("4 officiels depuis le 02/12 : fiche suivie 2 (1 V 1 D, −0,5) · "
                                                       "peu suivie 1 (0 V 1 D, −14) · sans fiche 1 (1 V 0 D, +21)")),
    ("plus de 36 min", "plus de 36 min 1 (1 V 0 D, +21)" in T),
    ("peu de matchs : dit", T.endswith("trop peu pour conclure")),
    ("10 matchs avec et 10 sans : la réserve disparaît", "trop peu" not in assez),
    ("80 % des réglages : suivie", sf.classer(dic(("Thibault Bonnet", 36, 5, 4, 2, 3), ("Oscar Richard", 24, 3, 3, 3, 1)), F, J) == "suivie"),
    ("moins de 80 % : peu suivie", sf.classer(dic(("Thibault Bonnet", 36, 5, 4, 2, 3), ("Oscar Richard", 24, 3, 3, 1, 1)), F, J) == "peu suivie"),
    ("banc et joueur hors fiche : non comparés",
     sf.classer(dic(BON, ("Oscar Richard", 0, 1, 1, 1, 1), ("Nolan Baron", 5, 3, 3, 3, 3), ("Sacha Leclerc", 30, 1, 1, 1, 1)), F, J) == "suivie"),
    ("fiche du match aller (plus de 7 jours) : sans fiche",
     sf.classer(dic(BON), fiche(("Bonnet", 36, 5, 4, 2, 3), fichier="briefs/2026-11-10-tactique.md"), J) == "sans fiche"),
    ("page du match absente : inconnu, jamais suivie", "inconnu 1" in vide and "fiche suivie 0" in vide and "plus de 36 min 0" in vide),
    ("fiche illisible : inconnu, pas d'arrêt", "inconnu 1" in cassee),
    ("aucun inconnu : le mot n'apparaît pas", "inconnu" not in T),
    ("requête en échec : « suivi non calculé »", sf.ligne(ko, fiche_de) == "Suivi des fiches : non calculé (base illisible)"),
    ("rejeu ou aucun match : aucune ligne", sf.ligne({}, fiche_de) is None and sf.ligne(donnees(), fiche_de) is None),
    ("plan : la ligne suit les matchs, avant les exports",
     rang(avec, "- coupe 25/12") < rang(avec, "4 officiels depuis") < rang(avec, "Exports à faire")),
    ("plan sans match : la ligne ouvre le plan", rang(sans, "4 officiels depuis") == 2),
    ("plan : requête en échec, le plan sort quand même", rang(echec, "Suivi des fiches : non calculé") is not None and rang(echec, "Exports à faire") is not None),
    ("plan en rejeu : aucune ligne", rang(rejeu, "4 officiels") is None and not any("Suivi des fiches" in l for l in rejeu)),
]
for nom, ok in CAS:
    print(("OK    " if ok else "ÉCHEC ") + nom)
sys.exit(0 if all(ok for _, ok in CAS) else 1)

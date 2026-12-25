"""25/12 (utilisateur : « il te manque pas quelque chose ? qu'est ce qu'il y avait aujourd'hui ? ») : le plan court s'ouvre sur le
match officiel du jour et les matchs joués depuis 24 h, résultat compris.
  python -I pipelines/test_matchs_joues.py   (code 1 si un cas se trompe)
"""
import datetime as dt
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import plan_court as pc  # noqa: E402

JOUR, MAINT = dt.date(2026, 12, 25), dt.datetime(2026, 12, 25, 22, 0)
EM = ["fixture_id", "competition_kind", "day", "opponent", "played", "my_result", "coup_envoi_paris"]


def donnees(matchs, scores=()):
    return {"etat_match": (EM, list(matchs)), "scores_joues": (["fixture_id", "my_pts", "opp_pts"], list(scores))}


COUPE = ("c1", "coupe", "2026-12-25", "Landis Club", True, "L", "2026-12-25T18:00:00")
AMI = ("a1", "amical", "2026-12-25", "Nitra Outlaws", True, "W", "2026-12-25T08:00:00")
VIEUX = ("v1", "ligue", "2026-12-21", "Žirmūnai", True, "W", "2026-12-21T20:00:00")
A_JOUER = ("c2", "coupe", "2026-12-25", "Adv Soir", False, None, "2026-12-25T23:00:00")

L = pc.bloc_matchs(donnees([VIEUX, AMI, COUPE], [("c1", 92, 106)]), JOUR, MAINT)
T = "\n".join(L)
vide = pc.bloc_matchs(donnees([VIEUX]), JOUR, MAINT)
venir = "\n".join(pc.bloc_matchs(donnees([A_JOUER]), JOUR, MAINT))
plan = pc.construire({"actions": []}, donnees([COUPE], [("c1", 92, 106)]), JOUR, MAINT, police="", fiches=[]).splitlines()

CAS = [
    ("coupe jouée : défaite avec le score", "coupe 25/12 Landis Club : défaite 92-106" in T),
    ("la coupe passe avant l'amical", T.find("Landis") < T.find("Nitra")),
    ("sans score en base : résultat seul", "amical 25/12 Nitra Outlaws : victoire" in T),
    ("match de plus de 24 h : absent", "Žirmūnai" not in T and vide == []),
    ("match officiel à jouer aujourd'hui : en tête avec son heure", "coupe 23:00 Adv Soir" in venir),
    ("plan court : le bloc suit le titre, avant « Exports à faire »",
     next(i for i, l in enumerate(plan) if "Landis Club" in l) < next(i for i, l in enumerate(plan) if l.startswith("Exports à faire"))),
]
# réglages joués contre la fiche (25/12 : après chaque match, les écarts d'office)
RJ = ["fixture_id", "name", "min", "off", "role", "tir", "agress"]
FICHE = {"fichier": "briefs/2026-12-24-tactique-coupe-landis-club-25-12.md", "joueurs": [
    {"nom": "Bonnet", "minutes": 36, "off": 5, "role": 4, "tir": 2, "agress": 5},
    {"nom": "Richard", "minutes": 36, "off": 1, "role": 1, "tir": 1, "agress": 5},
    {"nom": "Baron", "minutes": 0, "off": 3, "role": 3, "tir": 2, "agress": 5}]}


def regl(lignes, fiche=FICHE):
    d = donnees([COUPE], [("c1", 92, 106)])
    d["reglages_joues"] = (RJ, lignes)
    return "\n".join(pc.bloc_matchs(d, JOUR, MAINT, fiche_de=lambda *_: fiche))


ecart = regl([("c1", "Thibault Bonnet", 36, 5, 5, 5, 3), ("c1", "Oscar Richard", 36, 1, 1, 3, 3), ("c1", "Nolan Baron", 0, 1, 1, 3, 3)])
egal = regl([("c1", "Thibault Bonnet", 36, 5, 4, 2, 5)])
CAS += [
    ("écarts nommés joueur par joueur", "Bonnet rôle 5 (fiche 4), tir 5 (fiche 2)" in ecart and "Richard tir 3 (fiche 1)" in ecart),
    ("même écart d'agressivité pour tous : dit une fois", ecart.count("agressivité") == 1 and "agressivité 3 (fiche 5) pour tous" in ecart),
    ("joueur resté sur le banc : ignoré", "Baron" not in ecart),
    ("lien vers la fiche", "2026-12-24-tactique-coupe-landis-club-25-12.md" in ecart),
    ("saisie conforme : dite", "réglages joués = fiche" in egal),
    ("pas de fiche : dit, sans comparaison", "pas de fiche" in regl([("c1", "Thibault Bonnet", 36, 5, 4, 2, 5)], None)),
    ("page du match non exportée : réglages inconnus", "réglages joués : inconnus" in regl([])),
]
for nom, ok in CAS:
    print(("OK    " if ok else "ÉCHEC ") + nom)
sys.exit(0 if all(ok for _, ok in CAS) else 1)

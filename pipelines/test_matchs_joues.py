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
for nom, ok in CAS:
    print(("OK    " if ok else "ÉCHEC ") + nom)
sys.exit(0 if all(ok for _, ok in CAS) else 1)

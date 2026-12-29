"""Rami : combien de coachings Indoor encore d'ici la fin de la saison 1 ? Effet sur tous ses objectifs de saison 2.

Usage : python -I coaching_saison2.py

Moulinette des règles, adversaires fixés au niveau supposé pour le plan actuel (2 coachings) : seul l'écart avec ce plan compte.
Indoor à l'intersaison = 1 (point du 28/12) + coachings + 3 points d'intersaison (+ 1 déplacement par coaching, 2 au plus,
pris à Coupeur de têtes), 10 au maximum. Les autres dispositions ne sont pas modélisées.
"""
import sys
from pathlib import Path

ICI = Path(__file__).resolve().parent
sys.path[:0] = [str(ICI), str(ICI.parents[2] / "pipelines")]
import aujourdhui_tenniswebmanager as twm  # noqa: E402
import coaching_ou_xp  # noqa: E402
import saison2_moulinette as m  # noqa: E402
import simulation_saison2 as s2  # noqa: E402


def fin_de_saison(coachings):
    """Compétences de Rami en fin de saison 1 avec ce nombre de coachings entre S32 et S46, le reste en entraînement."""
    j = twm.lire_etat()["releves"][-1]["joueurs"]["Rami"]
    v = {k: j["competences"][k] + j.get("xp_en_attente", {}).get(k, 0) for k in twm.NOMS}
    v = twm.eroder(twm.eroder(v))                                     # tours 30 et 31, sans XP
    for tour in range(15):
        if tour >= coachings:
            v, _ = twm.repartir(v, twm.XP_ENTRAINEMENT, twm.CIBLES_XP["Rami"])
        v = twm.eroder(v)
    return tuple(v[k] for k in twm.NOMS)


def comparer(coachings, deplacements, essais=6000):
    """(points de départ, rang Indoor, {objectif: chance de titre})."""
    ancien, indoor = s2.DEPART["Rami"], s2.BONUS_INDOOR["Rami"]
    rang = min(10, 4 + coachings + (min(coachings, 2) if deplacements else 0))
    try:
        s2.DEPART["Rami"] = m.depart(fin_de_saison(coachings), "Rami")
        s2.BONUS_INDOOR["Rami"] = coaching_ou_xp.BONUS[rang]
        bilan, _ = s2.simuler("Rami", essais=essais, reference=ancien)
        chances = {t["nom"]: bilan[s]["titre"] / max(1, bilan[s]["joue"])
                   for s, t in sorted(s2.CALENDRIERS["Rami"].items()) if not isinstance(t, str) and t["objectif"]}
        return sum(s2.DEPART["Rami"]), rang, chances
    finally:
        s2.DEPART["Rami"], s2.BONUS_INDOOR["Rami"] = ancien, indoor


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    for deplacements in (False, True):
        for k in (0, 1, 2, 3, 5):
            total, rang, chances = comparer(k, deplacements)
            print(f"dépl={int(deplacements)} k={k} départ={total} indoor={rang} somme={sum(chances.values()):.2f} "
                  + " ".join(f"{n.split()[0]}={c:.0%}" for n, c in chances.items()))

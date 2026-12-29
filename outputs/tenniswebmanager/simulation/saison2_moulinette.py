"""Saison 2 avec la moulinette des règles : départ = (total de fin de saison 1 - 200) / 2,5 + 120.

Usage : python -I saison2_moulinette.py
"""
import sys
from pathlib import Path

ICI = Path(__file__).resolve().parent
sys.path[:0] = [str(ICI), str(ICI.parents[2] / "pipelines")]
import aujourdhui_tenniswebmanager as twm  # noqa: E402
import simulation_saison2 as s2  # noqa: E402

ANCIEN = {"Rami": (24, 24, 36, 36, 7, 24, 24, 24), "Ragnheidur": (24, 24, 24, 24, 24, 33, 12, 34)}    # 199 points, avant le 29/12
SURFACES = {"Rami": ("dur",), "Ragnheidur": ("terre", "herbe")}


def budget(total):
    return min(total, (total - 200) / 2.5 + 120)


def depart(v, joueur):
    """Le budget dans les compétences remplies, sans dépasser la fin de saison : poids des surfaces visées, sous 25 d'abord."""
    reste, sortie = round(budget(sum(v))), [0] * 8
    ordre = sorted(range(8), key=lambda i: -sum(s2.POIDS[x][i] for x in SURFACES[joueur]))
    for plafond in (24, 999):
        for i in ordre:
            plus = min(reste, max(0, min(plafond, int(v[i])) - sortie[i]))
            sortie[i] += plus
            reste -= plus
    return tuple(sortie)


def fins_de_saison():
    """{joueur: compétences de fin de saison 1 prévues}, dans l'ordre de la simulation."""
    etat = twm.lire_etat()
    return {twm.JOUEURS[nom]: tuple(twm.saison1(nom, etat["releves"][-1], None, choix=etat.get("choix"))[1][c] for c in twm.NOMS)
            for nom in twm.JOUEURS}


def chances(joueur, reference):
    bilan, _ = s2.simuler(joueur, reference=reference)
    return {t["nom"]: bilan[s]["titre"] / max(1, bilan[s]["joue"])
            for s, t in sorted(s2.CALENDRIERS[joueur].items()) if not isinstance(t, str) and t["objectif"]}


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    for joueur, v in fins_de_saison().items():
        neuf = depart(v, joueur)
        print(f"\n{joueur} : fin S1 {sum(v):.0f} -> départ {sum(neuf)} {dict(zip(s2.NOMS_COMPETENCES, neuf))} (fin S1 {[int(x) for x in v]})")
        s2.DEPART[joueur] = neuf
        eux, moi = chances(joueur, None), chances(joueur, ANCIEN[joueur])
        for nom in eux:
            print(f"| {nom} | {eux[nom]:.0%} | {moi[nom]:.0%} |")

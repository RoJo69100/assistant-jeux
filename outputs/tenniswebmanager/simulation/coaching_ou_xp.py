"""Ragnheiður : coaching mental ou entraînement de S32 à S46 ? Effet sur Roland-Garros et Wimbledon (saison 2).

Usage : python -I coaching_ou_xp.py

Une ligne par nombre de coachings (sur 15 tours), pour les deux lectures de la moulinette (A, B : programme.md).
Les écarts de niveau face aux adversaires sont supposés : comparer les lignes entre elles, pas lire les pourcentages.
Point du coaching du 28/12 et trois points d'intersaison compris, 30 points au plus (règles lues le 29/12) ; chaque point va où il augmente le plus la chance de titre.
Tête de série ou non : sans tête de série, Coupeur de têtes joue dès le 3e tour (corrigé le 29/12, il manquait).
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import simulation_saison2 as s2  # noqa: E402

BONUS = (0, 5, 10, 15, 20, 25, 29, 33, 36, 38, 40)
DEPART = (24, 10, 41, 0, 0, 52, 0, 54)      # fiche du 23/12, XP en attente posé, deux tours d'érosion (même ordre que s2)
ORDRE_S1 = (3, 4, 1, 6, 0, 2, 5, 7)
TOURS = 15
PLAFOND = 30                                # points de disposition, toutes confondues
CALAGE = -70                                # donne environ 3 chances sur 10 au plan tout entraînement, comme programme.md


def ajouter(v, xp, ordre):
    v = list(v)
    for palier in (24, 49, 74):
        for i in ordre:
            plus = min(xp, max(0, palier - v[i]))
            v[i] += plus
            xp -= plus
    return v


def eroder(v):
    return [x - int(x // 25) for x in v]


def moulinette(v, lecture):
    """Compétences de départ : le total de la lecture, réparti au mieux terre + herbe, sans dépasser la fin de saison."""
    t = sum(v)
    formule = (t - 200) / 2.5 + 120                                     # formule de la page des règles
    apres = {"A": formule, "B": t if t < 200 else formule}[lecture]
    reste, sortie = min(t, apres), [0] * 8
    poids = [a + b for a, b in zip(s2.POIDS["terre"], s2.POIDS["herbe"])]
    for plafond in (24, 999):               # sous 25 d'abord : rien ne s'use
        for i in sorted(range(8), key=lambda i: -poids[i]):
            plus = min(reste, max(0, min(plafond, v[i]) - sortie[i]))
            sortie[i] += plus
            reste -= plus
    return sortie


def niveaux(v):
    """Niveau technique au départ de Roland-Garros (terre) et de Wimbledon (herbe)."""
    calendrier, sortie, s = s2.CALENDRIERS["Ragnheidur"], {}, 1
    while s <= 27:
        if s in (22, 27):
            sortie[s] = sum(p * x for p, x in zip(s2.POIDS["terre" if s == 22 else "herbe"], v))
        t = calendrier.get(s, "T")
        n = 2 if not isinstance(t, str) and t["cat"] in ("GC", "1000x2") else 1
        xp = {"R": 0, "T": 8}.get(t) if isinstance(t, str) else (17 if n == 2 else 10)
        for k in range(n):
            v = eroder(ajouter(v, xp / n, s2.ordre_de("Ragnheidur", s + k)))
        s += n
    return sortie[22], sortie[27]


def chance_set(match):
    """Chance de gagner un set qui donne cette chance de gagner en deux sets gagnants."""
    bas, haut = 0.0, 1.0
    for _ in range(40):
        m = (bas + haut) / 2
        bas, haut = (m, haut) if m * m * (3 - 2 * m) < match else (bas, m)
    return bas


def titre(decalage, rangs, tete_de_serie=True):
    r = 1.0
    for i, ecart in enumerate(s2.ECARTS["GC"]):
        x = ecart + 55 + decalage + (BONUS[rangs["Premiers tours"]] if i < 3 else 0) + (BONUS[rangs["Dernier carré"]] if i >= 5 else 0)
        x += BONUS[rangs["Coupeur de têtes"]] if not tete_de_serie and i >= 2 else 0
        p, decisif = chance_set(s2.chance_match(x)), chance_set(s2.chance_match(x + BONUS[rangs["Sang froid"]]))
        r *= p * p + 2 * p * (1 - p) * decisif
    return r


def dispositions(points, tete_de_serie=True):
    rangs = {"Premiers tours": 3, "Sang froid": 6, "Dernier carré": 7, "Coupeur de têtes": 3}
    for _ in range(points):
        libres = [k for k in rangs if rangs[k] < 10]
        if libres and sum(rangs.values()) < PLAFOND:
            k = max(libres, key=lambda k: titre(CALAGE, {**rangs, k: rangs[k] + 1}, tete_de_serie))
            rangs[k] += 1
    return rangs


def comparer(lecture, tete_de_serie=True):
    """[(coachings, total fin de saison 1, chance Roland-Garros, chance Wimbledon)]."""
    lignes, base = [], None
    for coachings in range(TOURS + 1):
        v = list(DEPART)
        for tour in range(TOURS):
            v = eroder(ajouter(v, 8, ORDRE_S1) if tour < TOURS - coachings else v)
        n = niveaux(moulinette(v, lecture))
        base = base or n
        r = dispositions(coachings + 3, tete_de_serie)
        lignes.append((coachings, sum(v), *(titre(CALAGE + n[i] - base[i], r, tete_de_serie) for i in (0, 1))))
    return lignes


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    for lecture, tete in ((x, y) for x in "AB" for y in (True, False)):
        print(f"\nLecture {lecture}, {'tête de série' if tete else 'pas tête de série'}\n| Coachings | Total fin S1 | Roland-Garros | Wimbledon |\n|---|---|---|---|")
        for c, total, rg, w in comparer(lecture, tete):
            print(f"| {c} | {total} | {rg:.0%} | {w:.0%} |")

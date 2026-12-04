"""Réglages de l'écran 2 (Off. focus, Tir, Agress.) et zone défensive de l'écran 3 pour les fiches de ligue BasketVibe (05/12/2026).

Règles approuvées par l'utilisateur le 05/12 00:07 (« ok » sur les quatre réponses par défaut) ; seuils et sources dans
docs/attentes/jeux/basketvibe.yaml, bloc fiche_ligue.reglages. Fonctions pures, appelées par fiche_ligue_basketvibe.py.
1. Agressivité : agressive (cran 4, écran 5) si fatigue estimée au coup d'envoi ≤ fatigue_max, sinon équilibrée (cran 2, écran 3).
   Effets [M§6.3, skill basketvibe-tactique 03] : +14 en duel, fatigue ×1,65, blessure ×2.
2. Off. focus : dans chaque quart Q1-Q4, Primary pour le meilleur marqueur (pts/36 de la saison de ligue) des cinq, Low pour le plus
   faible ; un joueur à la fois Primary et Low dans deux quarts = Normal ; moins de min_minutes en ligue = inconnu = Normal.
3. Tir : écart compétence Trois points − Deux points (silver.bv_player_daily) → 1 (2 pts) à 5 (3 pts), seuils fixés par Claude.
4. Zone par adversaire : part de tirs à 3 (fg3a / fga, saison officielle) comparée aux points de bascule calculés depuis les effets
   de la zone [M§6.6.2, skill 04] : Perimeter (3P% −d, 2P% +o), Rim (2P% −d, 3P% +o), Middle neutre.
"""

AGRESS_ECRAN = lambda cran: int(cran) + 1  # noqa: E731  (écran 1-5 = cran 0-4, skill basketvibe-tactique 03)


def agressivite(fatigue, R: dict) -> int:
    """Valeur écran ; fatigue inconnue = équilibrée (on ne prend pas ×1,65 de fatigue à l'aveugle)."""
    a = R["agress"]
    if fatigue is not None and float(fatigue) <= float(a["fatigue_max"]):
        return AGRESS_ECRAN(a["cran_agressif"])
    return AGRESS_ECRAN(a["cran_equilibre"])


def pts36(j: dict, R: dict):
    m = j.get("min_ligue")
    if m is None or float(m) < float(R["off_focus"]["min_minutes"]) or j.get("pts_ligue") is None:
        return None
    return 36.0 * float(j["pts_ligue"]) / float(m)


def off_focus(joueurs: list, cinq: dict, quarts: list, R: dict) -> dict:
    """{nom: valeur écran} pour tous les joueurs ; Primary / Low par quart, Normal ailleurs."""
    o = R["off_focus"]
    p = {j["nom"]: pts36(j, R) for j in joueurs}
    prim, low = set(), set()
    for q in quarts:
        connus = sorted((n for n in cinq[q].values() if p.get(n) is not None), key=lambda n: (-p[n], n))
        if len(connus) >= 2:
            prim.add(connus[0])
            low.add(connus[-1])
    res = {}
    for j in joueurs:
        n = j["nom"]
        res[n] = o["normal"] if (n in prim and n in low) else o["primary"] if n in prim else o["low"] if n in low else o["normal"]
    return res


def tir(j: dict, R: dict) -> int:
    """Écart Trois points − Deux points → valeur écran (seuils `tir.paliers`, du plus haut au plus bas) ; compétence inconnue = 3."""
    t = R["tir"]
    if j.get("trois") is None or j.get("deux") is None:
        return t["neutre"]
    e = float(j["trois"]) - float(j["deux"])
    for seuil, val in t["paliers_haut"]:
        if e >= float(seuil):
            return int(val)
    for seuil, val in t["paliers_bas"]:
        if e <= float(seuil):
            return int(val)
    return t["neutre"]


def bascules(Z: dict) -> tuple:
    """(part 3 pts au-dessus de laquelle Perimeter gagne, part au-dessous de laquelle Rim gagne), en points par tir :
    Perimeter gagne si 3·d·s > 2·o·(1−s) ; Rim gagne si 2·d·(1−s) > 3·o·s."""
    d, o = float(Z["effet_defendu"]), float(Z["effet_ouvert"])
    return 2 * o / (3 * d + 2 * o), 2 * d / (2 * d + 3 * o)


def zone(tirs: tuple, Z: dict) -> str:
    """tirs = (fga, fg3a) cumulés sur la saison officielle de l'adversaire ; moins de fga_min tirs = Middle (inconnu)."""
    if not tirs or tirs[0] is None or float(tirs[0]) < float(Z["fga_min"]):
        return Z["neutre"]
    s = float(tirs[1] or 0) / float(tirs[0])
    haut, bas = bascules(Z)
    return "Perimeter" if s > haut else "Rim" if s < bas else Z["neutre"]


def part3(tirs: tuple):
    return None if not tirs or not tirs[0] else round(100.0 * float(tirs[1] or 0) / float(tirs[0]), 1)

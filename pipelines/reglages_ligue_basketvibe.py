"""Réglages de l'écran 2 (Off. focus, Tir, Agress.) et zone défensive de l'écran 3 pour les fiches de ligue BasketVibe (05/12/2026).

Règles approuvées par l'utilisateur le 05/12 00:07 (« ok » sur les quatre réponses par défaut) ; seuils et sources dans
docs/attentes/jeux/basketvibe.yaml, bloc fiche_ligue.reglages. Fonctions pures, appelées par fiche_ligue_basketvibe.py.
1. Agressivité : agressive (cran 4, écran 5) si fatigue estimée au coup d'envoi ≤ fatigue_max, sinon équilibrée (cran 2, écran 3).
   Effets [M§6.3, skill basketvibe-tactique 03] : +14 en duel, fatigue ×1,65, blessure ×2.
2. Off. focus : dans chaque quart Q1-Q4, Primary pour le meilleur marqueur (pts/36 de la saison de ligue) des cinq, Low pour le plus
   faible ; un joueur à la fois Primary et Low dans deux quarts = Normal ; moins de min_minutes en ligue = inconnu = Normal.
3. Tir : écart compétence Trois points − Deux points (silver.bv_player_daily) → 1 (2 pts) à 5 (3 pts), seuils fixés par Claude ;
   09/12 : PF et C plafonnés à 3, à 2 si Deux points ≥ Trois points (rétro 05/12 point 6, skill 07).
3b. Rôle (09/12) : passeur (1) pour le PG de la composition à la Passe la plus haute, scoreur (5) pour le Primary, sinon 3.
4. Zone par adversaire : part de tirs à 3 (fg3a / fga, saison officielle) comparée aux points de bascule calculés depuis les effets
   de la zone [M§6.6.2, skill 04] : Perimeter (3P% −d, 2P% +o), Rim (2P% −d, 3P% +o), Middle neutre.
22/12 (utilisateur, conception docs/superpowers/specs/2026-12-22-tactique-mesuree-design.md) : quand la fiche porte `adresse` (tirs réussis
et tentés du joueur sur 60 jours), Tir = écart de points par tir (3 pts − 2 pts) et Rôle = classement des points par tir des joueurs
alignés ; zone : seuils mesurés (`zone.seuils`). Sans `adresse` (données figées d'avant) : règles du 05/12 et du 09/12.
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


def points_par_tir(j: dict) -> tuple:
    """(points par tir à 2, points par tir à 3, points par tir, tirs à 2, tirs à 3) de j["adresse"] = {r2, t2, r3, t3} (réussis, tentés)."""
    a = j.get("adresse") or {}
    r2, t2, r3, t3 = (float(a.get(k) or 0) for k in ("r2", "t2", "r3", "t3"))
    return (2 * r2 / t2 if t2 else None, 3 * r3 / t3 if t3 else None, (2 * r2 + 3 * r3) / (t2 + t3) if t2 + t3 else None, t2, t3)


def tir_mesure(j: dict, R: dict):
    """22/12 : valeur écran du Tir d'après l'écart de points par tir (3 pts − 2 pts) ; None si moins de `min_tirs` tirs à 2 ou à 3."""
    m = R["tir"].get("mesure")
    p2, p3, _, t2, t3 = points_par_tir(j)
    if not m or min(t2, t3) < float(m["min_tirs"]):
        return None
    return next((int(v) for seuil, v in m["paliers"] if p3 - p2 <= float(seuil) + 1e-9), int(m["au_dessus"]))


def tir(j: dict, R: dict) -> int:
    """22/12 : tir_mesure si le joueur a assez tiré ; sinon tir_competences, plafonné à `mesure.max_sans_preuve` (jamais 4 ou 5 sans
    écart prouvé). Données sans `adresse` : tir_competences seul. Plafond des intérieurs dans tous les cas."""
    if j.get("adresse") is None or not R["tir"].get("mesure"):
        return tir_competences(j, R)
    v = tir_mesure(j, R)
    return min(tir_competences(j, R), int(R["tir"]["mesure"]["max_sans_preuve"])) if v is None else min(v, plafond_tir(j, R))


def tir_competences(j: dict, R: dict) -> int:
    """Écart Trois points − Deux points → valeur écran (seuils `tir.paliers`, du plus haut au plus bas) ; compétence inconnue = 3."""
    t = R["tir"]
    if j.get("trois") is None or j.get("deux") is None:
        return t["neutre"]
    e = float(j["trois"]) - float(j["deux"])
    v = t["neutre"]
    for seuil, val in t["paliers_haut"]:
        if e >= float(seuil):
            v = int(val)
            break
    else:
        for seuil, val in t["paliers_bas"]:
            if e <= float(seuil):
                v = int(val)
                break
    return min(v, plafond_tir(j, R))


def plafond_tir(j: dict, R: dict) -> int:
    """09/12 (rétro 05/12 point 6) : PF et C plafonnés à 3, à 2 si Deux points ≥ Trois points [M§7.1, skill 07] ; sinon 5."""
    p = R["tir"].get("plafond_interieurs")
    if not p or j.get("poste") not in p["postes"]:
        return 5
    if j.get("deux") is not None and j.get("trois") is not None and float(j["deux"]) >= float(j["trois"]):
        return int(p["max_si_deux_ge_trois"])
    return int(p["max"])


def role(joueurs: list, cinq: dict, quarts: list, off: dict, R: dict) -> dict:
    """{nom: valeur écran du Rôle} (09/12, rétro 05/12 point 6) : passeur (1) pour le joueur placé PG dans la composition Q1-Q4
    à la Passe la plus haute (Passe inconnue : aucun passeur) ; scoreur (5) pour le joueur Primary (Off. focus = primary) ;
    les deux à la fois = neutre ; les autres neutre (3). `off` = sortie de off_focus()."""
    r = R.get("role")
    if not r:
        return {j["nom"]: 3 for j in joueurs}
    par_nom = {j["nom"]: j for j in joueurs}
    pg = {cinq[q].get("PG") for q in quarts} - {None}
    connus = [n for n in pg if (par_nom.get(n) or {}).get("passe") is not None]
    passeur = max(connus, key=lambda n: (float(par_nom[n]["passe"]), n)) if connus else None
    res = {}
    m = r.get("mesure")
    if m and any(j.get("adresse") is not None for j in joueurs):  # 22/12 : classement des points par tir des joueurs alignés
        alignes = {n for q in quarts for n in cinq[q].values()}
        pt = {}
        for j in joueurs:
            _, _, p, t2, t3 = points_par_tir(j)
            if j["nom"] in alignes and j["nom"] != passeur and t2 + t3 >= float(m["min_tirs"]):
                pt[j["nom"]] = p
        ordre = sorted(pt, key=lambda n: (-pt[n], n))
        res = {j["nom"]: r["neutre"] for j in joueurs}
        for n, v in zip(reversed(ordre), m["bas"]):
            res[n] = int(v)
        for n, v in zip(ordre, m["haut"]):  # peu de joueurs connus : le haut l'emporte
            res[n] = int(v)
        if passeur:
            res[passeur] = r["passeur"]
        return res
    for j in joueurs:
        n = j["nom"]
        prim = off.get(n) == R["off_focus"]["primary"]
        res[n] = r["neutre"] if (prim and n == passeur) else r["scoreur"] if prim else r["passeur"] if n == passeur else r["neutre"]
    return res


def bascules(Z: dict) -> tuple:
    """(part 3 pts au-dessus de laquelle Perimeter gagne, part au-dessous de laquelle Rim gagne), en points par tir :
    Perimeter gagne si 3·d·s > 2·o·(1−s) ; Rim gagne si 2·d·(1−s) > 3·o·s. 22/12 : `seuils` du yaml (effets mesurés) s'ils existent."""
    if Z.get("seuils"):
        return float(Z["seuils"]["perimeter"]), float(Z["seuils"]["rim"])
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

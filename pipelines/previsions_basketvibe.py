"""Prévisions chiffrées d'une fiche de ligue ou de coupe BasketVibe, jugées après le match (22/12/2026, demande de l'utilisateur :
« on a mis ça, on s'attend à ça, est-ce que c'est validé après le résultat »).

  python -I pipelines/previsions_basketvibe.py        bilan des prévisions jugées, par réglage
prevoir() est pure et rend trois conseils au plus (Rôle et Off. focus, Tir, Zone), chacun avec un critère machine de type `p`
(conseils_basketvibe.mesurer) : liste d'attendus {qui, mesure, attendu, bas, haut} à 80 %. Le rapport d'après-match compte ceux qui tombent
dans l'intervalle ; un joueur à moins de `min_minutes` n'est pas compté. Effets et seuils : yaml fiche_ligue.previsions
(docs/etudes/2026-12-22-curseurs-et-defense.md).
Attendu d'un joueur = moyenne de ses matchs récents, chacun ramené aux réglages neutres, plus l'effet des réglages de la fiche.
"""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

MESURES = {"tirs36": ("tirs / 36 min", lambda r: r["fga"]), "tirs3_36": ("tirs à 3 / 36 min", lambda r: r["fg3a"])}
BILAN = re.compile(r"\((\d+) sur (\d+) dans l'intervalle\)")


def _joueur(j: dict, reglages: dict, cle: str, P: dict):
    """Attendu d'un joueur pour une mesure ; None si moins de `matchs_min` matchs. reglages : {role, focus, tir} à l'écran (1-5)."""
    E, f = P["effets"][cle], MESURES[cle][1]
    eff = lambda r: sum(float(b) * (float(r[k]) - 3) for k, b in E.items())  # noqa: E731
    v = [36 * float(f(h)) / float(h["min"]) - eff(h) for h in j.get("historique") or []
         if float(h["min"]) >= P["min_minutes"] and all(h.get(k) is not None for k in E)]
    if len(v) < P["matchs_min"]:
        return None
    m = sum(v) / len(v)
    sd = (sum((x - m) ** 2 for x in v) / (len(v) - 1)) ** 0.5
    a, d = m + eff(reglages), P["z"] * sd * (1 + 1 / len(v)) ** 0.5
    return {"qui": j["nom"], "mesure": cle, "attendu": round(max(a, 0), 1), "bas": round(max(a - d, 0), 1), "haut": round(max(a + d, 0), 1)}


def _zone(donnees: dict, foc: dict, P: dict) -> list:
    """Réussite adverse attendue à 2 et à 3 points (%) : joueurs de l'aperçu, pondérés par leurs tirs de la saison, plus l'effet de leur zone."""
    Z, res = P["zone"], []
    adr = donnees.get("adresse_adv") or {}
    for cle, r, t in (("adv2", "r2", "t2"), ("adv3", "r3", "t3")):
        moy, k = Z["moyenne"][cle], Z["tirs_ramenes"]
        n = sum(a[t] for a in adr.values())
        if n < Z["tirs_min"]:
            continue
        p = sum(a[t] * ((a[r] + k * moy / 100) / (a[t] + k) + Z["effets"][foc[nom][1]][cle] / 100) for nom, a in adr.items()) / n
        sd = (p * (1 - p) / Z["tirs_match"][cle] + (Z["ecart_match"] / 100) ** 2) ** 0.5
        res.append({"qui": "adversaire", "mesure": cle, "attendu": round(100 * p, 1), "bas": round(100 * (p - P["z"] * sd), 1),
                    "haut": round(100 * (p + P["z"] * sd), 1)})
    return res


def prevoir(donnees: dict, cfg: dict, reg: dict, foc: dict, minutes: dict) -> list:
    """[(réglage, [attendus])] ; reg : {nom: (Off. focus, Rôle, Tir, Agress.)} ; foc : {adversaire: (focus, zone)}."""
    P = cfg["fiche"].get("previsions")
    if not P:
        return []
    joueurs = [j for j in donnees["joueurs"] if minutes.get(j["nom"], 0) > 0]
    r = {j["nom"]: dict(zip(("focus", "role", "tir"), reg[j["nom"]])) for j in joueurs}
    blocs = [("Rôle et Off. focus", [_joueur(j, r[j["nom"]], "tirs36", P) for j in joueurs]),
             ("Tir", [_joueur(j, r[j["nom"]], "tirs3_36", P) for j in joueurs]), ("Zone", _zone(donnees, foc, P))]
    return [(n, [x for x in xs if x]) for n, xs in blocs if any(xs)]


def conseils(previsions: list, match: dict, P: dict) -> list:
    """Brouillons de conseils (conseils_basketvibe.enregistrer) : un par réglage, critère `p`."""
    return [{"match": match, "reglage": f"Prévision {n}",
             "critere": [{"type": "p", "mesure": f"prévisions {n} dans l'intervalle (%)", "vue": "gold.bv_match_player_lines, silver.bv_match_player_stats",
                          "comparaison": ">=", "seuil": P["part_min"], "fenetre": "match", "min_minutes": P["min_minutes"], "attendus": xs}]}
            for n, xs in previsions]


def mesurer(k: dict, d: dict) -> tuple:
    """(% des attendus dans leur intervalle ou None, libellé avec chaque écart) sur les données du rapport d'après-match."""
    bons, vus, hors = 0, 0, []
    for x in k["attendus"]:
        if x["mesure"] in MESURES:
            j = next((j for j in d["joueurs"] if j["name"] == x["qui"] or j["name"].endswith(" " + x["qui"])), None)
            if j is None or float(j.get("min") or 0) < k["min_minutes"]:
                continue
            v = 36 * float(MESURES[x["mesure"]][1](j) or 0) / float(j["min"])
        else:
            tr = [(float(a.get("fgm") or 0), float(a.get("fga") or 0), float(a.get("fg3m") or 0), float(a.get("fg3a") or 0)) for a in d["adverses"]]
            r, t = (sum(a[0] - a[2] for a in tr), sum(a[1] - a[3] for a in tr)) if x["mesure"] == "adv2" else (sum(a[2] for a in tr), sum(a[3] for a in tr))
            if not t or not any("fg3a" in a for a in d["adverses"]):
                continue
            v = 100 * r / t
        vus += 1
        if x["bas"] - 0.05 <= v <= x["haut"] + 0.05:
            bons += 1
        else:
            nom = {"adv2": "réussite adverse à 2", "adv3": "réussite adverse à 3"}.get(x["mesure"], x["qui"])
            hors.append(f"{nom} {v:.1f} au lieu de {x['attendu']:.1f}".replace(".", ","))
    return (None if not vus else round(100 * bons / vus)), \
        f"{k['mesure']} ({bons} sur {vus} dans l'intervalle)" + (f" [hors : {' ; '.join(hors)}]" if hors else "")


def bilan(tous: list) -> dict:
    """{réglage: (prévisions justes, prévisions jugées, matchs)} des conseils « Prévision … » jugés."""
    res = {}
    for c in tous:
        if not str(c.get("reglage")).startswith("Prévision ") or c.get("statut") not in ("conforme", "non conforme"):
            continue
        for t in c.get("detail") or []:
            m = BILAN.search(str(t))
            if m:
                a, b, n = res.get(c["reglage"][10:], (0, 0, 0))
                res[c["reglage"][10:]] = (a + int(m.group(1)), b + int(m.group(2)), n + 1)
    return res


def ligne_bilan(tous: list) -> str:
    b = bilan(tous)
    if not b:
        return "prévisions : aucune jugée (première : prochain match de ligue ou de coupe)"
    return "prévisions justes (80 % attendus) : " + ", ".join(f"{n} {x} sur {y} en {m} match{'s' if m > 1 else ''}" for n, (x, y, m) in sorted(b.items()))


def lignes(previsions: list) -> list:
    """Section d'annexe de la fiche : ce qu'on attend, réglage par réglage."""
    if not previsions:
        return []
    c = lambda x: f"{x:.1f}".replace(".", ",")  # noqa: E731
    noms = {"adv2": "réussite adverse à 2 points (%)", "adv3": "réussite adverse à 3 points (%)"}
    L = ["### Prévisions (8 sur 10 doivent tomber dans l'intervalle ; jugées par le rapport d'après-match)"]
    for n, xs in previsions:
        u = "" if n == "Zone" else f" ({MESURES[xs[0]['mesure']][0]})"
        L.append(f"- {n}{u} : " + " ; ".join(f"{noms.get(x['mesure'], x['qui'])} {c(x['attendu'])} [{c(x['bas'])} ; {c(x['haut'])}]" for x in xs))
    return L + [""]


if __name__ == "__main__":
    import conseils_basketvibe as cs
    print(ligne_bilan(cs.charger()))

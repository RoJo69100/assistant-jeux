"""Rapport de match commun (moteur unique, étape 3 du 03/12/2026 : docs/etudes/2026-12-03-moteur-unique.md, section 4).

Squelette generer(donnees, cfg, jeu) : refus (match sans résultat, compétition non couverte…) puis rendu du jeu. Partie commune :
- résultat lu par `my_result` (jamais le score brut) : à la charge de jeu.refus / jeu.rendre ;
- facteurs contre les moyennes victoires et défaites (facteurs, déplacé tel quel de rapport_match_basketvibe.py) ;
- jugement des conseils : cycle commun pipelines/conseils.py (Hockey Nation : rapport_match_hockeynation.ecrire, après chaque
  match PRO exporté).
Le contenu propre au jeu reste dans le module du jeu : quarts et pistes BasketVibe (rapport_match_basketvibe.rendre), xG et
gardien Hockey Nation (rapport_match_hockeynation.juge_match, regles_du_match).
Le module du jeu fournit refus(donnees, cfg) -> raison | None et rendre(donnees, cfg) -> texte.
"""
IMPOSSIBLE = 1


def facteurs(donnees: dict, cfg: dict) -> tuple:
    """(lignes du tableau [nom, nous, adv, diff, moy V, moy D, écart], facteur principal ou None)."""
    m, F = donnees["match"], donnees["facteurs"]
    res = m["my_result"]
    lignes, cands = [], []
    for f in cfg["facteurs"]:
        k, s = f["cle"], f["sens"]
        nous, adv = m.get(k), m.get("opp_" + k)
        if nous is None or adv is None:
            lignes.append([f["nom"], nous, adv, None, None, None, None])
            continue
        d = s * (float(nous) - float(adv))
        moy = {r: (F[r][k], F[r]["opp_" + k]) if F.get(r) else (None, None) for r in ("W", "L")}
        ref = moy.get(res, (None, None))
        e = None if ref[0] is None else round(d - s * (float(ref[0]) - float(ref[1])), 1)
        lignes.append([f["nom"], nous, adv, d, moy["W"], moy["L"], e])
        if e is not None:
            cands.append((e, f["nom"]))
    if not cands:
        return lignes, None
    princ = max(cands) if res == "W" else min(cands)
    return lignes, princ


def generer(donnees: dict, cfg: dict, jeu) -> tuple:
    """(code, texte) : 0 et le rapport ; IMPOSSIBLE et la raison. Fonction pure si jeu.refus et jeu.rendre le sont."""
    raison = jeu.refus(donnees, cfg)
    if raison:
        return IMPOSSIBLE, raison
    return 0, jeu.rendre(donnees, cfg)

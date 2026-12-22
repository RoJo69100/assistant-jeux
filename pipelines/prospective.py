"""Prospective d'un joueur BasketVibe (règles de l'utilisateur du 21/12/2026, docs/regles-utilisateur.md) : académie et marché.

« Son potentiel et sa valeur de départ selon son entraînement vont nous amener là. » Un seul calcul pour les deux domaines :
- jeune (≤ age_bascule) : PS au poste projeté saison par saison, comparé à celui du titulaire à la même date ;
- « garder » s'il dépasse le titulaire dans les `horizon_saisons` saisons, ou s'il atteint `monstre_ps` avant 30 ans ;
- plus vieux : effet direct (écart d'aujourd'hui), puis déclin dès 31 ans.

Règles de progression : skill basketvibe-entrainement 02 à 05 [M§8.2-8.5]. Gain hebdomadaire = (1,0 principale ; 0,5 secondaire)
× potentiel × niveau × âge. Âge entre 19 et 29 ans : interpolé (gold.bv_age_factor), donc confiance moyenne ; déclin : gold.bv_age_decline.
Hypothèses : 8 entraînements par saison, aucune blessure, principale et secondaire = les deux compétences qui font le plus monter le PS.
Fonctions pures, aucune requête. Seuils : `prospective` de docs/attentes/jeux/basketvibe.yaml. Tests : test_prospective.py.
"""
SEMAINES = 8
COMPETENCES = ("two_point", "three_point", "passing", "ball_handling", "defense", "rebounding", "athleticism", "stamina")
MULT_POTENTIEL = {1: 0.45, 2: 0.65, 3: 0.83, 4: 1.0, 5: 1.15, 6: 1.35, 7: 1.5, 8: 1.6, 9: 1.85, 10: 2.2}
MULT_AGE = {19: 0.94, 20: 0.89, 21: 0.83, 22: 0.78, 23: 0.72, 24: 0.67, 25: 0.61, 26: 0.49, 27: 0.37, 28: 0.24, 29: 0.12}
PERTE_TSP = {31: 8, 32: 12, 33: 16, 34: 24, 35: 32, 36: 35, 37: 38, 38: 40}
NIVEAUX = ((70, 1.0), (75, 0.88), (80, 0.75), (85, 0.63), (90, 0.5), (95, 0.21), (99, 0.0))
AGE_SOMMET = 30  # l'entraînement n'apporte plus rien à 30 ans


def mult_age(age: int) -> float:
    return 1.0 if age <= 18 else MULT_AGE.get(age, 0.0)


def mult_niveau(v: float) -> float:
    if v <= 70:
        return 1.0
    for (a, x), (b, y) in zip(NIVEAUX, NIVEAUX[1:]):
        if v <= b:
            return x + (y - x) * (v - a) / (b - a)
    return 0.0


def ps(valeurs: dict, poids: dict) -> float:
    return sum(valeurs[c] * poids[c] for c in COMPETENCES)


def saison(valeurs: dict, age: int, potentiel: int, poids: dict) -> dict:
    """Compétences après une saison d'entraînement (ou de déclin dès 31 ans)."""
    v = dict(valeurs)
    if age > AGE_SOMMET:
        perte = PERTE_TSP.get(age, 40) / len(COMPETENCES)
        return {c: max(0.0, x - perte) for c, x in v.items()}
    f = mult_age(age) * MULT_POTENTIEL[potentiel]
    for _ in range(SEMAINES):
        choix = sorted(COMPETENCES, key=lambda c: -poids[c] * mult_niveau(v[c]))[:2]
        for c, base in zip(choix, (1.0, 0.5)):
            v[c] = min(99.0, v[c] + base * f * mult_niveau(v[c]))
    return v


def trajectoire(valeurs: dict, age: int, potentiel: int, poids: dict, saisons: int) -> list:
    """PS aujourd'hui puis à la fin de chaque saison : saisons + 1 valeurs."""
    v, res = dict(valeurs), [ps(valeurs, poids)]
    for s in range(saisons):
        v = saison(v, age + s, potentiel, poids)
        res.append(ps(v, poids))
    return res


def _f(x):
    try:
        return None if x in (None, "") else float(x)
    except (TypeError, ValueError):
        return None


def valeurs(ligne: dict):
    """Les 8 compétences d'une ligne : valeur exacte (marché, effectif), sinon milieu de fourchette (`_min`/`_max`, académie).
    None s'il en manque une : aucune prospective n'est inventée."""
    res = {}
    for c in COMPETENCES:
        v, bas, haut = _f(ligne.get(c)), _f(ligne.get(c + "_min")), _f(ligne.get(c + "_max"))
        if v is None and None not in (bas, haut):
            v = (bas + haut) / 2
        if v is None:
            return None
        res[c] = v
    return res


def poids_du_poste(lignes: list, poste: str):
    """{compétence: poids} de gold.bv_ps_weight (requête ps_poids) ; None si incomplet."""
    w = {r.get("skill"): _f(r.get(str(poste or "").lower())) for r in lignes or []}
    return w if all(w.get(c) is not None for c in COMPETENCES) else None


def titulaire_du_poste(effectif: list, poste: str, poids: dict):
    """(nom, âge, compétences) du meilleur PS de l'effectif dont c'est le poste ; None si aucun n'est mesurable."""
    c = [(r["name"], int(float(r["age"])), valeurs(r)) for r in effectif or [] if r.get("position") == poste and _f(r.get("age")) is not None]
    return max((x for x in c if x[2]), key=lambda x: ps(x[2], poids), default=None)


def juger(v: dict, age: int, potentiel: int, poids: dict, titulaire, cfg: dict) -> dict:
    """Règle du 21/12 : garder s'il dépasse le titulaire dans l'horizon, ou s'il devient un « monstre » avant la fin de sa progression."""
    n = int(cfg["horizon_saisons"])
    lui = trajectoire(v, age, potentiel, poids, max(n, AGE_SOMMET - age))
    nom, t = None, None
    if titulaire is not None:
        nom, age_t, vt = titulaire
        t = trajectoire(vt, age_t, int(cfg["potentiel_titulaire"]), poids, n)
    quand = next((i for i in range(n + 1) if t is not None and lui[i] > t[i]), None)
    sommet = max(lui)
    monstre = sommet >= float(cfg["monstre_ps"])
    return {"garder": quand is not None or monstre or t is None, "quand": quand, "monstre": monstre, "ps": lui[:n + 1], "sommet": sommet,
            "titulaire": nom, "ps_titulaire": t, "potentiel": potentiel}


def evaluer(donnees_poids: list, effectif: list, ligne: dict, potentiel, cfg: dict):
    """juger() d'une ligne d'académie ou de marché ; potentiel = numéro 1-10 ou catégorie (low / decent / solid / high, bas de la
    catégorie : prudent). None si une compétence, un poids ou l'âge manque."""
    poids, v, age = poids_du_poste(donnees_poids, ligne.get("position")), valeurs(ligne), _f(ligne.get("age"))
    if None in (poids, v, age) or not effectif:
        return None
    pot = potentiel if isinstance(potentiel, int) else cfg["potentiel_categorie"].get(str(potentiel).lower())
    if pot is None:
        return None
    return juger(v, int(age), pot, poids, titulaire_du_poste(effectif, ligne["position"], poids), cfg)


def _v(x: float) -> str:
    return f"{x:.1f}".replace(".", ",")


def texte(j: dict) -> str:
    n = len(j["ps"]) - 1
    s = f"potentiel {j['potentiel']} : PS {_v(j['ps'][0])} → {_v(j['ps'][min(2, n)])} à 2 saisons → {_v(j['ps'][n])} à {n} saisons"
    if j["titulaire"]:
        cible = f"{j['titulaire']} ({_v(j['ps_titulaire'][n])} à {n} saisons)"
        s += (f", dépasse {cible} " + ("dès aujourd'hui" if j["quand"] == 0 else f"à la saison {j['quand']}") if j["quand"] is not None
              else f", reste sous {cible}")
    return s + f", sommet {_v(j['sommet'])}" + (" (monstre)" if j["monstre"] else "")


def perte_ps(age) -> float:
    """PS perdu dans la saison par le déclin (dès 31 ans) : la perte est la même sur chaque compétence, les poids somment à 1."""
    return PERTE_TSP.get(int(age), 0 if int(age) <= AGE_SOMMET else 40) / len(COMPETENCES)

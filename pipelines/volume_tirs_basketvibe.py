"""« Plus gros volume de tirs » adverse BasketVibe : un seul calcul pour le générateur de fiche (fiche_ligue_basketvibe.py)
et le validateur (valider_fiche_basketvibe.py) — étape 1d-i, 03/12/2026.

Part de tirs moyenne de chaque joueur adverse (consigne de l'utilisateur du 03/12, YAML fiche_ligue.intense.fenetre) :
FGA du joueur / FGA de son équipe, moyenne sur les matchs officiels (ligue, coupe) qu'il a joués dans la saison courante de
l'adversaire. Candidat = joueur à matchs_faible_min (3) matchs joués ou plus ; aucun candidat : dernier match seul ; aucun
match : inconnu.
"""
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
CONFIG = RACINE / "docs" / "attentes" / "jeux" / "basketvibe.yaml"


def charger_fenetre(chemin=CONFIG) -> dict:
    """Seuils de la fenêtre (YAML fiche_ligue.intense.fenetre) : matchs_min, matchs_faible_min, source."""
    import yaml
    return yaml.safe_load(Path(chemin).read_text(encoding="utf-8"))["fiche_ligue"]["intense"]["fenetre"]


def fenetre(tirs, W: dict) -> dict:
    """tirs : matchs officiels de la saison de l'adversaire, du plus récent au plus ancien, [{"jour", "contre", "fga": {nom: fga}}].
    Retour : {"mode" (saison / dernier / inconnu), "n" (matchs de la saison), "matchs" (utilisés), "parts": {nom: (part %, matchs
    joués)}, "cible": {noms candidats}}. Un match sans tir enregistré (total 0) est ignoré."""
    tous = [m for m in tirs or [] if sum(float(v or 0) for v in m["fga"].values()) > 0]

    def moyennes(matchs):
        cumul = {}
        for m in matchs:
            tot = sum(float(v or 0) for v in m["fga"].values())
            for nom, v in m["fga"].items():
                cumul.setdefault(nom, []).append(100.0 * float(v or 0) / tot)
        return {nom: (round(sum(x) / len(x), 1), len(x)) for nom, x in cumul.items()}

    parts = moyennes(tous)
    cible = {nom for nom, (_, k) in parts.items() if k >= W["matchs_faible_min"]}
    if cible:
        return {"mode": "saison", "n": len(tous), "matchs": tous, "parts": parts, "cible": cible}
    parts = moyennes(tous[:1])
    return {"mode": "dernier" if tous else "inconnu", "n": len(tous), "matchs": tous[:1], "parts": parts, "cible": set(parts)}


def charger_disponibilite(chemin=CONFIG) -> dict:
    import yaml
    return yaml.safe_load(Path(chemin).read_text(encoding="utf-8"))["fiche_ligue"]["intense"]["disponibilite"]


def indisponibles(tirs, noms, D: dict) -> dict:
    """{nom d'aperçu: (matchs joués, matchs regardés)} des joueurs écartés de l'Intense (L-043, consigne du 03/12) : joués dans
    moins de `joues_min` des `derniers` matchs officiels de leur équipe (matchs avec tirs, du plus récent ; joué = entré en jeu).
    Moins de `derniers` matchs en base : seuil = min(joues_min, matchs regardés). Aucun match : {} (parts inconnues de toute façon)."""
    recents = [m for m in tirs or [] if sum(float(v or 0) for v in m["fga"].values()) > 0][:D["derniers"]]
    if not recents:
        return {}
    seuil = min(D["joues_min"], len(recents))
    res = {}
    for n in noms:
        k = sum(trouver({x: 1 for x in m["fga"]}, n) is not None for m in recents)
        if k < seuil:
            res[n] = (k, len(recents))
    return res


def trouver(parts: dict, nom: str):
    """Valeur de `parts` pour un nom d'aperçu (nom de famille) : nom exact, ou nom complet finissant par « nom » ; sinon None."""
    return next((v for k, v in sorted(parts.items()) if k == nom or k.endswith(" " + nom)), None)


def parts_noms(f: dict, noms) -> dict:
    """{nom d'aperçu: (part %, matchs joués) ou None} : candidats de la fenêtre seulement."""
    p = {k: v for k, v in f["parts"].items() if k in f["cible"]}
    return {n: trouver(p, n) for n in noms}


def cible(parts: dict, cle_tri=lambda n: n):
    """Nom au plus gros volume (part connue) ou None ; départage : clé de tri du nom."""
    connus = sorted((n for n, v in parts.items() if v is not None), key=lambda n: (-parts[n], cle_tri(n)))
    return connus[0] if connus else None


def lire_tirs(adversaire: str, jour_match, lignes) -> list:
    """Matchs officiels (ligue, coupe) terminés de l'adversaire avant le match, dans la saison de son dernier match officiel,
    du plus récent au plus ancien : [{"jour", "contre", "fga": {nom complet: fga}}] (silver.bv_matches, bv_match_player_stats,
    période 0, joueurs entrés en jeu : min > 0). `lignes(sql)` → liste de dicts."""
    lit = lambda v: "'" + str(v).replace("'", "''") + "'"  # noqa: E731
    a, j = lit(adversaire), lit(str(jour_match)[:10])
    rows = lignes(
        "with o as (select fixture_id, season_id, match_day, case when home_team = " + a + " then away_team else home_team end as contre "
        f"from silver.bv_matches where competition in ('league', 'cup') and status = 'finished' and {a} in (home_team, away_team) "
        f"and match_day < {j}), s as (select season_id from o order by match_day desc limit 1) "
        "select o.fixture_id, o.match_day, o.contre, p.name, p.fga from o join silver.bv_match_player_stats p "
        f"on p.fixture_id = o.fixture_id and p.period = 0 and p.team = {a} and p.min > 0 where o.season_id = (select season_id from s) "
        "order by o.match_day desc, o.fixture_id, p.name")
    res = {}
    for r in rows:
        m = res.setdefault(r["fixture_id"], {"jour": str(r["match_day"])[:10], "contre": r["contre"], "fga": {}})
        m["fga"][r["name"]] = float(r["fga"] or 0)
    return list(res.values())

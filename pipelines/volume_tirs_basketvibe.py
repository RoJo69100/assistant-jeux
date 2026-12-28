"""« Plus gros volume de tirs » adverse BasketVibe : un seul calcul pour le générateur de fiche (fiche_ligue_basketvibe.py)
et le validateur (valider_fiche_basketvibe.py) — étape 1d-i, 03/12/2026.

Part de tirs moyenne de chaque joueur adverse (consigne de l'utilisateur du 03/12, YAML fiche_ligue.intense.fenetre) :
FGA du joueur / FGA de son équipe, moyenne sur les derniers matchs officiels (ligue, coupe) de l'adversaire qu'il a joués. 28/12
(utilisateur : « pourquoi on revient à 0 à chaque saison ») : la fenêtre = les `matchs_max` derniers matchs officiels en base, saison
précédente comprise, au lieu de la seule saison courante. Candidat = joueur à matchs_faible_min (3) matchs joués ou plus ; aucun candidat : dernier match seul ; aucun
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
    """tirs : derniers matchs officiels de l'adversaire (lire_tirs), du plus récent au plus ancien, [{"jour", "contre", "fga": {nom: fga}}].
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


def _derniers_matchs(adversaire: str, jour_match, maxi=None) -> str:
    """Clause « with » SQL : `d` = lignes joueur × match des `maxi` derniers matchs officiels (ligue, coupe)
    terminés de l'adversaire avant le match ET dont les statistiques sont en base, toutes saisons (28/12). `maxi` : matchs_max du yaml."""
    lit = lambda v: "'" + str(v).replace("'", "''") + "'"  # noqa: E731
    a, j = lit(adversaire), lit(str(jour_match)[:10])
    n = int(maxi or charger_fenetre()["matchs_max"])
    return (
        "with o as (select fixture_id, match_day, case when home_team = " + a + " then away_team else home_team end as contre "
        f"from silver.bv_matches where competition in ('league', 'cup') and status = 'finished' and {a} in (home_team, away_team) "
        f"and match_day < {j}), r as (select o.fixture_id, o.match_day, o.contre, p.name, p.fga, p.fg3a, p.fgm, p.fg3m, "
        "dense_rank() over (order by o.match_day desc, o.fixture_id) as rang from o join silver.bv_match_player_stats p "
        f"on p.fixture_id = o.fixture_id and p.period = 0 and p.team = {a} and p.min > 0), d as (select * from r where rang <= {n}) ")


def lire_volumes(adversaire: str, jour_match, lignes) -> list:
    """[{name, fga, fg3a, fgm, fg3m}] cumulés sur les mêmes matchs que lire_tirs (zone et adresse adverses)."""
    return lignes(_derniers_matchs(adversaire, jour_match) + "select name, sum(fga) as fga, sum(fg3a) as fg3a, sum(fgm) as fgm, "
                  "sum(fg3m) as fg3m from d group by name")


def zones_apercu(volumes: list, noms) -> dict:
    """{nom d'aperçu: (fga, fg3a)} des adversaires dont les tirs sont en base (règle de zone, reglages_ligue_basketvibe.zone)."""
    par_nom = {r["name"]: (float(r["fga"] or 0), float(r["fg3a"] or 0)) for r in volumes}
    return {n: v for n in noms if (v := trouver(par_nom, str(n))) is not None}


def lire_adresse(jour_match, lignes, jours: int) -> dict:
    """{nom complet: {r2, t2, r3, t3}} : tirs réussis et tentés de nos joueurs sur `jours` jours avant le match, tous matchs (22/12)."""
    import datetime as dt
    j = dt.date.fromisoformat(str(jour_match)[:10])
    return {r["name"]: {k: float(r[k] or 0) for k in ("r2", "t2", "r3", "t3")} for r in lignes(
        "select p.name, sum(p.fgm - p.fg3m) as r2, sum(p.fga - p.fg3a) as t2, sum(p.fg3m) as r3, sum(p.fg3a) as t3 "
        "from silver.bv_match_player_stats p join silver.bv_matches m on m.fixture_id = p.fixture_id where p.is_mine and p.period = 0 "
        f"and m.status = 'finished' and m.match_day < '{j}' and m.match_day >= '{j - dt.timedelta(days=jours)}' group by p.name")}


def lire_tirs(adversaire: str, jour_match, lignes) -> list:
    """Derniers matchs officiels (ligue, coupe) terminés de l'adversaire avant le match, saison précédente comprise (28/12),
    du plus récent au plus ancien : [{"jour", "contre", "fga": {nom complet: fga}}] (silver.bv_matches, bv_match_player_stats,
    période 0, joueurs entrés en jeu : min > 0). `lignes(sql)` → liste de dicts."""
    rows = lignes(_derniers_matchs(adversaire, jour_match) + "select fixture_id, match_day, contre, name, fga from d "
                  "order by match_day desc, fixture_id, name")
    res = {}
    for r in rows:
        m = res.setdefault(r["fixture_id"], {"jour": str(r["match_day"])[:10], "contre": r["contre"], "fga": {}})
        m["fga"][r["name"]] = float(r["fga"] or 0)
    return list(res.values())

"""Indice de neutralisation d'un adversaire BasketVibe (09/12/2026, consigne de l'utilisateur) — DÉDUIT, jamais observé.

Aucune page de la base n'enregistre le focus défensif ni la zone qu'un adversaire applique à nos joueurs (09/12 : 0 ligne adverse sur
83 lignes de silver.bv_match_tactics). On le déduit donc : pour chaque match de ligue de l'équipe étudiée (saison courante, page
d'après-match en base), écart de pts/36 du meilleur marqueur de l'équipe d'en face (meilleur pts/36 de saison, ce match exclu)
par rapport à sa moyenne de saison (ce match exclu). Moyenne des écarts et intervalle de confiance (bootstrap sur les matchs).
Témoin : le même indice calculé pour toutes les équipes de la ligue (choisir le meilleur marqueur sur une moyenne bruitée donne un
écart négatif attendu même sans focus : régression vers la moyenne) ; seule la différence avec ce témoin dit quelque chose.

  python -I pipelines/neutralisation_basketvibe.py <équipe> <jour AAAA-MM-JJ> [--figer f.json]
  python -I pipelines/neutralisation_basketvibe.py --donnees f.json <équipe>

Seuils : docs/attentes/jeux/basketvibe.yaml, fiche_ligue.anticipation. lire() est la seule lecture de la base (requêtes courtes,
une semaine de matchs par requête, l'une après l'autre) ; indice(), temoin() et lignes() sont pures.
"""
import datetime as dt
import json
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

RACINE = Path(__file__).resolve().parent.parent
CONFIG = RACINE / "docs" / "attentes" / "jeux" / "basketvibe.yaml"


def charger_config(chemin=CONFIG) -> dict:
    import yaml
    return yaml.safe_load(Path(chemin).read_text(encoding="utf-8"))["fiche_ligue"]["anticipation"]


def _lit(s) -> str:
    return "'" + str(s).replace("'", "''") + "'"


def lire(jour, executer=None, pas_jours=7) -> dict:
    """Lignes joueur-match (période 0 = match entier) des matchs de ligue terminés de la saison du dernier match de ligue terminé
    avant `jour` ; une requête par tranche de `pas_jours` jours, l'une après l'autre (discipline base du 09/12)."""
    if executer is None:
        import sql as sqlmod
        executer = sqlmod.executer

    def lignes(q):
        cols, rows = executer(q)
        return [dict(zip(cols, r)) for r in rows]

    j = _lit(str(jour)[:10])
    s = lignes("select season_id, min(match_day) as debut from silver.bv_matches where competition = 'league' and status = 'finished' "
               f"and season_id = (select season_id from silver.bv_matches where competition = 'league' and status = 'finished' "
               f"and match_day < {j} order by match_day desc limit 1) group by season_id")
    if not s:
        return {"saison": None, "jour": str(jour)[:10], "lignes": []}
    saison, debut = s[0]["season_id"], dt.date.fromisoformat(str(s[0]["debut"])[:10])
    fin = dt.date.fromisoformat(str(jour)[:10]) - dt.timedelta(days=1)
    out, a = [], debut
    while a <= fin:
        b = min(a + dt.timedelta(days=pas_jours - 1), fin)
        out += lignes(
            "select p.fixture_id, m.match_day as day, p.team, p.player_id, p.name, p.position, p.min, p.pts "
            "from silver.bv_matches m join silver.bv_match_player_stats p on p.fixture_id = m.fixture_id and p.period = 0 and p.min > 0 "
            f"where m.competition = 'league' and m.status = 'finished' and m.season_id = {_lit(saison)} "
            f"and m.match_day between {_lit(a)} and {_lit(b)}")
        a = b + dt.timedelta(days=1)
    norm = [{"fixture_id": str(r["fixture_id"]), "day": str(r["day"])[:10], "team": r["team"], "player_id": str(r["player_id"]),
             "name": r["name"], "position": r["position"], "min": float(r["min"] or 0), "pts": float(r["pts"] or 0)} for r in out]
    return {"saison": str(saison), "jour": str(jour)[:10], "lignes": norm}


def _ecarts(rows: list, defenseurs, cfg: dict) -> tuple:
    """([écart par match], [détail], exclus) pour les équipes de `defenseurs` (None = toutes) : écart de pts/36 du meilleur marqueur
    d'en face (moyenne de saison, ce match exclu) dans ce match."""
    tot, par_match = {}, {}
    for r in rows:
        t = tot.setdefault(r["player_id"], [0.0, 0.0])
        t[0] += r["pts"]
        t[1] += r["min"]
        par_match.setdefault(r["fixture_id"], []).append(r)
    ecarts, details, exclus = [], [], 0
    for fx, lignes in sorted(par_match.items(), key=lambda kv: (kv[1][0]["day"], kv[0])):
        equipes = sorted({r["team"] for r in lignes})
        if len(equipes) != 2:
            continue
        for d in equipes:
            if defenseurs is not None and d not in defenseurs:
                continue
            face = [r for r in lignes if r["team"] != d]
            cand = []
            for r in face:
                reste_min = tot[r["player_id"]][1] - r["min"]
                if r["min"] >= cfg["min_match"] and reste_min >= cfg["min_saison"]:
                    cand.append((36.0 * (tot[r["player_id"]][0] - r["pts"]) / reste_min, r))
            if not cand:
                exclus += 1
                continue
            base, r = max(cand, key=lambda c: (c[0], c[1]["name"]))
            e = 36.0 * r["pts"] / r["min"] - base
            ecarts.append(e)
            details.append({"day": r["day"], "defense": d, "attaque": r["team"], "joueur": r["name"], "poste": r["position"],
                            "min": r["min"], "pts36_match": round(36.0 * r["pts"] / r["min"], 1), "pts36_saison": round(base, 1),
                            "ecart": round(e, 1)})
    return ecarts, details, exclus


def _ic(vals: list, cfg: dict) -> tuple:
    if len(vals) < 2:
        return None, None
    rnd = random.Random(cfg["graine"])
    n, moy = len(vals), []
    for _ in range(cfg["tirages"]):
        moy.append(sum(vals[rnd.randrange(n)] for _ in range(n)) / n)
    moy.sort()
    return moy[int(0.025 * len(moy))], moy[int(0.975 * len(moy)) - 1]


def indice(donnees: dict, equipe: str, cfg: dict) -> dict:
    """Indice de `equipe` : {n, moyenne, ic, exclus, details} ; n = 0 si aucun match."""
    e, det, ex = _ecarts(donnees["lignes"], {equipe}, cfg)
    det = det[-cfg["derniers_matchs"]:] if cfg.get("derniers_matchs") else det
    e = [x["ecart"] for x in det]
    bas, haut = _ic(e, cfg)
    return {"equipe": equipe, "n": len(e), "moyenne": round(sum(e) / len(e), 1) if e else None,
            "ic": None if bas is None else (round(bas, 1), round(haut, 1)), "exclus": ex, "details": det}


def temoin(donnees: dict, cfg: dict) -> dict:
    """Même indice sur toutes les équipes-matchs de la saison (témoin de régression vers la moyenne)."""
    e, _, ex = _ecarts(donnees["lignes"], None, cfg)
    bas, haut = _ic(e, cfg)
    return {"n": len(e), "moyenne": round(sum(e) / len(e), 1) if e else None,
            "ic": None if bas is None else (round(bas, 1), round(haut, 1)), "exclus": ex}


def verdict(ind: dict, tem: dict) -> str:
    """« neutralise plus que la ligue » si l'IC de l'équipe est entièrement sous la moyenne du témoin ; « moins » s'il est
    au-dessus ; sinon « indistinct de la ligue » ; « inconnu » sans IC."""
    if not ind.get("ic") or tem.get("moyenne") is None:
        return "inconnu"
    if ind["ic"][1] < tem["moyenne"]:
        return "neutralise plus que la ligue"
    if ind["ic"][0] > tem["moyenne"]:
        return "neutralise moins que la ligue"
    return "indistinct de la ligue"


def _v(x) -> str:
    return "inconnu" if x is None else (f"{x:+.1f}").replace(".", ",").replace("-", "−")


def resume(ind: dict, tem: dict) -> str:
    ic = lambda d: "" if not d.get("ic") else f" [{_v(d['ic'][0])} ; {_v(d['ic'][1])}]"  # noqa: E731
    return (f"{ind['equipe']} : {_v(ind['moyenne'])} pts/36{ic(ind)} ({ind['n']} matchs) ; ligue : {_v(tem['moyenne'])}{ic(tem)} "
            f"({tem['n']} équipes-matchs) → {verdict(ind, tem)} (déduit)")


def lignes(ind: dict, tem: dict) -> list:
    L = [f"- Indice de neutralisation (déduit) : {resume(ind, tem)}"]
    L += [f"  - {d['day'][8:10]}/{d['day'][5:7]} contre {d['attaque']} : {d['joueur']} ({d['poste']}, {d['min']:.0f} min) "
          f"{str(d['pts36_match']).replace('.', ',')} pts/36 contre {str(d['pts36_saison']).replace('.', ',')} → {_v(d['ecart'])}"
          for d in ind["details"]]
    return L


def main(argv) -> int:
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("equipe")
    ap.add_argument("jour", nargs="?")
    ap.add_argument("--donnees")
    ap.add_argument("--figer")
    a = ap.parse_args(argv)
    cfg = charger_config()
    d = json.loads(Path(a.donnees).read_text(encoding="utf-8")) if a.donnees else lire(a.jour)
    if a.figer:
        Path(a.figer).write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")
    ind, tem = indice(d, a.equipe, cfg), temoin(d, cfg)
    print("\n".join(lignes(ind, tem)))
    return 0 if ind["n"] else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

"""Indice de neutralisation d'un adversaire BasketVibe (09/12/2026, consigne de l'utilisateur) — DÉDUIT, jamais observé.

Aucune page de la base n'enregistre le focus défensif ni la zone qu'un adversaire applique à nos joueurs (09/12 : 0 ligne adverse sur
83 lignes de silver.bv_match_tactics). On le déduit donc : pour chaque match de ligue de l'équipe étudiée (les `saisons` dernières
saisons, 28/12 : plus de retour à 0 en début de saison ; page d'après-match en base), écart de pts/36 du meilleur marqueur de l'équipe d'en face (meilleur pts/36 de saison, ce match exclu)
par rapport à sa moyenne de saison (ce match exclu). Moyenne des écarts et intervalle de confiance (bootstrap sur les matchs).
Témoin : le même indice calculé pour toutes les équipes de la ligue (choisir le meilleur marqueur sur une moyenne bruitée donne un
écart négatif attendu même sans focus : régression vers la moyenne) ; seule la différence avec ce témoin dit quelque chose.
28/12 (utilisateur : « tu regardes plusieurs matchs, si les meilleurs joueurs adverses marquaient moins, ça veut dire qu'ils font ça ») :
- le trait existe : 71 équipes, une moitié de leurs matchs prédit l'autre (corrélation 0,39 ; hasard −0,26 à 0,20), 13 équipes visent le
  meilleur marqueur plus que la ligue ;
- match sans repère (joueurs d'en face jamais vus ailleurs : club d'une autre ligue dont seuls quelques matchs sont exportés) : meilleur
  marqueur du match contre la moyenne de tous les meilleurs marqueurs de la saison (corrélation 0,65 avec l'indice, par équipe) ;
- moins de `matchs_min` matchs : aucun verdict (inconnu), et le plan demande l'export des matchs (etat_jour.matchs_adversaire).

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


def lire(jour, executer=None, pas_jours=7, saisons=None) -> dict:
    """Lignes joueur-match (période 0 = match entier) des matchs de ligue terminés des `saisons` dernières saisons (28/12) ayant un match
    de ligue terminé avant `jour` ; une requête par tranche de `pas_jours` jours, l'une après l'autre (discipline base du 09/12)."""
    if executer is None:
        import sql as sqlmod
        executer = sqlmod.executer

    def lignes(q):
        cols, rows = executer(q)
        return [dict(zip(cols, r)) for r in rows]

    j = _lit(str(jour)[:10])
    s = lignes("select season_id, min(match_day) as debut from silver.bv_matches where competition = 'league' and status = 'finished' "
               f"and season_id is not null and match_day < {j} group by season_id order by max(match_day) desc "
               f"limit {int(saisons or charger_config().get('saisons') or 1)}")
    if not s:
        return {"saison": None, "jour": str(jour)[:10], "lignes": []}
    saison, debut = s[0]["season_id"], min(dt.date.fromisoformat(str(x["debut"])[:10]) for x in s)
    fin = dt.date.fromisoformat(str(jour)[:10]) - dt.timedelta(days=1)
    out, a = [], debut
    while a <= fin:
        b = min(a + dt.timedelta(days=pas_jours - 1), fin)
        out += lignes(
            "select p.fixture_id, m.season_id as saison, m.match_day as day, p.team, p.player_id, p.name, p.position, p.min, p.pts "
            "from silver.bv_matches m join silver.bv_match_player_stats p on p.fixture_id = m.fixture_id and p.period = 0 and p.min > 0 "
            f"where m.competition = 'league' and m.status = 'finished' and m.season_id in ({', '.join(_lit(x['season_id']) for x in s)}) "
            f"and m.match_day between {_lit(a)} and {_lit(b)}")
        a = b + dt.timedelta(days=1)
    norm = [{"fixture_id": str(r["fixture_id"]), "saison": str(r.get("saison") or saison), "day": str(r["day"])[:10], "team": r["team"], "player_id": str(r["player_id"]),
             "name": r["name"], "position": r["position"], "min": float(r["min"] or 0), "pts": float(r["pts"] or 0)} for r in out]
    return {"saison": str(saison), "jour": str(jour)[:10], "lignes": norm}


def _ecarts(rows: list, defenseurs, cfg: dict) -> tuple:
    """([écart par match], [détail], [matchs sans repère : (day, défense, attaque, saison, meilleur marqueur du match)]) pour les équipes de
    `defenseurs` (None = toutes) : écart de pts/36 du meilleur marqueur d'en face (moyenne de la même saison, ce match exclu) dans ce match."""
    tot, par_match = {}, {}
    for r in rows:
        t = tot.setdefault((r.get("saison"), r["player_id"]), [0.0, 0.0])
        t[0] += r["pts"]
        t[1] += r["min"]
        par_match.setdefault(r["fixture_id"], []).append(r)
    ecarts, details, exclus = [], [], []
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
                pts, mn = tot[(r.get("saison"), r["player_id"])]
                reste_min = mn - r["min"]
                if r["min"] >= cfg["min_match"] and reste_min >= cfg["min_saison"]:
                    cand.append((36.0 * (pts - r["pts"]) / reste_min, r))
            if not cand:
                m = _meilleur(face, cfg)
                exclus += [(m, d)] if m else []
                continue
            base, r = max(cand, key=lambda c: (c[0], c[1]["name"]))
            e = 36.0 * r["pts"] / r["min"] - base
            ecarts.append(e)
            details.append({"day": r["day"], "defense": d, "attaque": r["team"], "joueur": r["name"], "poste": r["position"],
                            "min": r["min"], "pts36_match": round(36.0 * r["pts"] / r["min"], 1), "pts36_saison": round(base, 1),
                            "ecart": round(e, 1)})
    return ecarts, details, exclus


def _meilleur(face: list, cfg: dict):
    """Ligne du meilleur marqueur du match (points) parmi les joueurs à `min_match` minutes ou plus ; None sinon."""
    return max((r for r in face if r["min"] >= cfg["min_match"]), key=lambda r: (r["pts"], r["name"]), default=None)


def _repere_ligue(rows: list, cfg: dict) -> dict:
    """{saison: pts/36 moyens du meilleur marqueur d'un match} sur toutes les équipes-matchs de la saison (28/12)."""
    eq, res = {}, {}
    for r in rows:
        eq.setdefault((r.get("saison"), r["fixture_id"], r["team"]), []).append(r)
    for (s, _, _), L in eq.items():
        m = _meilleur(L, cfg)
        if m:
            res.setdefault(s, []).append(36.0 * m["pts"] / m["min"])
    return {s: sum(v) / len(v) for s, v in res.items()}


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
    """Indice de `equipe` : {n, moyenne, ic, exclus, details} ; n = 0 si aucun match. 28/12 : un match sans repère compte par le meilleur
    marqueur du match contre celui de la ligue, remis à l'échelle du témoin (`repere` = ligue) ; moins de `matchs_min` matchs : ic None."""
    e, det, sans = _ecarts(donnees["lignes"], {equipe}, cfg)
    if sans:
        ref, tem = _repere_ligue(donnees["lignes"], cfg), temoin(donnees, cfg)["moyenne"] or 0.0
        for r, d in sans:
            p, base = 36.0 * r["pts"] / r["min"], ref[r.get("saison")]
            det.append({"day": r["day"], "defense": d, "attaque": r["team"], "joueur": r["name"], "poste": r["position"], "min": r["min"],
                        "pts36_match": round(p, 1), "pts36_saison": round(base, 1), "ecart": round(p - base + tem, 1), "repere": "ligue"})
        det.sort(key=lambda x: x["day"])
    det = det[-cfg["derniers_matchs"]:] if cfg.get("derniers_matchs") else det
    e = [x["ecart"] for x in det]
    bas, haut = _ic(e, cfg) if len(e) >= int(cfg.get("matchs_min") or 2) else (None, None)
    return {"equipe": equipe, "n": len(e), "moyenne": round(sum(e) / len(e), 1) if e else None,
            "ic": None if bas is None else (round(bas, 1), round(haut, 1)), "exclus": 0, "details": det}


def temoin(donnees: dict, cfg: dict) -> dict:
    """Même indice sur toutes les équipes-matchs lues (témoin de régression vers la moyenne)."""
    e, _, ex = _ecarts(donnees["lignes"], None, cfg)
    bas, haut = _ic(e, cfg)
    return {"n": len(e), "moyenne": round(sum(e) / len(e), 1) if e else None,
            "ic": None if bas is None else (round(bas, 1), round(haut, 1)), "exclus": len(ex)}


def verdict(ind: dict, tem: dict) -> str:
    """« neutralise plus que la ligue » si l'IC de l'équipe est entièrement sous la moyenne du témoin ; « moins » s'il est
    au-dessus ; sinon « indistinct de la ligue » ; « inconnu » sans IC (moins de `matchs_min` matchs)."""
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
          f"{str(d['pts36_match']).replace('.', ',')} pts/36 contre {str(d['pts36_saison']).replace('.', ',')}{' (moyenne des meilleurs marqueurs)' if d.get('repere') else ''} → {_v(d['ecart'])}"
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

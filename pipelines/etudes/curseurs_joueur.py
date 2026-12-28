"""Effet de nos quatre curseurs (Rôle, Off. focus, Tir, Agress.) sur ce que fait le joueur (22/12/2026, lecture seule).

  python -I pipelines/etudes/curseurs_joueur.py
Unité : joueur-match (10 min ou plus). Régression avec effet fixe joueur × type de match × version (le joueur est comparé à lui-même, dans la même
version du moteur), les quatre curseurs ensemble ; intervalle à 95 % par tirage de matchs entiers. Association, pas cause : les
réglages ont été choisis, pas tirés au sort. Second tableau : points par tir à 2 et à 3 de chaque joueur (le bon réglage de Tir).
"""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import sql as sqlmod  # noqa: E402

CURSEURS = ["role", "focus", "tir", "agress"]
MESURES = {"tirs/36": lambda r: 36 * r["fga"] / r["min"], "tirs à 3/36": lambda r: 36 * r["fg3a"] / r["min"],
           "passes déc./36": lambda r: 36 * r["ast"] / r["min"], "pertes/36": lambda r: 36 * r["tov"] / r["min"],
           "fautes/36": lambda r: 36 * r["pf"] / r["min"], "points par tir": lambda r: (r["pts"] - r["ftm"]) / r["fga"] if r["fga"] >= 4 else None,
           "éval/36": lambda r: 36 * r["eval"] / r["min"]}


def lire(q):
    c, l = sqlmod.executer(q)
    return [dict(zip(c, x)) for x in l]


def version(comp, jour):
    j = str(jour)[:10]
    if comp == "friendly":
        return ("v7" if j >= "2026-12-29" else "?" if j >= "2026-12-28" else "v6" if j >= "2026-12-05"
                else "?" if j >= "2026-11-29" else "v5" if j >= "2026-10-28" else "v4")
    return "v3" if j < "2026-10-27" else "v4" if j < "2026-11-27" else "v5" if j < "2026-12-21" else "?" if j < "2026-12-22" else "v6"


def donnees():
    base = ("from silver.bv_match_tactics t join silver.bv_my_team me on me.team_id = t.team_id "
            "cross join lateral jsonb_array_elements(t.player_directives) d(v)")
    dirs = {(r["f"], r["p"]): r for r in lire(
        "select t.fixture_id::text f, d.v->>'player_id' p, (d.v->>'role_tier')::int role, (d.v->>'offensive_focus_tier')::int focus, "
        f"(d.v->>'shot_tier')::int tir, (d.v->>'defense_tier')::int agress {base}")}
    rows = lire("select s.fixture_id::text f, s.player_id::text p, s.name, m.competition comp, m.match_day jour, s.min, s.pts, s.fgm, s.fga, s.fg3m, "
                "s.fg3a, s.ftm, s.ast, s.tov, s.pf, s.eval from silver.bv_match_player_stats s join silver.bv_matches m using (fixture_id) "
                "where s.period = 0 and s.is_mine and s.min >= 10 and m.status = 'finished'")
    res = []
    for r in rows:
        d = dirs.get((r["f"], r["p"]))
        if d and all(d[k] is not None for k in CURSEURS):
            r = {k: (float(v) if k in ("min", "pts", "fgm", "fga", "fg3m", "fg3a", "ftm", "ast", "tov", "pf", "eval") else v) for k, v in r.items()}
            res.append(dict(r, **{k: d[k] for k in CURSEURS}, g=(r["p"], r["comp"] == "friendly", version(r["comp"], r["jour"]))))
    return res, rows


def pente(rows, y):
    X = np.array([[r[k] for k in CURSEURS] for r in rows], float)
    Y = np.array(y, float)
    g = {}
    for i, r in enumerate(rows):
        g.setdefault(r["g"], []).append(i)
    for ix in g.values():
        X[ix] -= X[ix].mean(0)
        Y[ix] -= Y[ix].mean()
    return np.linalg.lstsq(X.T @ X + 1e-6 * np.eye(4), X.T @ Y, rcond=None)[0]


def main():
    R, tous = donnees()
    rng = np.random.default_rng(20261116)
    print(f"{len(R)} joueurs-matchs, {len({r['f'] for r in R})} matchs")
    for k in CURSEURS:
        n = {}
        for r in R:
            n[r[k] + 1] = n.get(r[k] + 1, 0) + 1
        print(f"  {k} (écran) : " + ", ".join(f"{a} → {b}" for a, b in sorted(n.items())))
    print("\neffet d'un cran de plus | " + " | ".join(CURSEURS))
    for nom, f in MESURES.items():
        rows = [r for r in R if f(r) is not None]
        y = [f(r) for r in rows]
        est = pente(rows, y)
        par = {}
        for i, r in enumerate(rows):
            par.setdefault(r["f"], []).append(i)
        cles, B = list(par), []
        for _ in range(600):
            ix = [i for c in rng.integers(0, len(cles), len(cles)) for i in par[cles[c]]]
            B.append(pente([rows[i] for i in ix], [y[i] for i in ix]))
        lo, hi = np.percentile(B, [2.5, 97.5], axis=0)
        print(f"{nom} | " + " | ".join(f"{e:+.2f} [{a:+.2f} ; {b:+.2f}]{' *' if a * b > 0 else ''}" for e, a, b in zip(est, lo, hi)))
    print("\njoueur | tirs à 2 | points par tir à 2 | tirs à 3 | points par tir à 3 | écart 3 − 2 [IC 95 %] (depuis le 28/10)")
    J = {}
    for r in tous:
        if str(r["jour"])[:10] >= "2026-10-28":
            J.setdefault(r["name"], []).append([float(r[k]) for k in ("fgm", "fga", "fg3m", "fg3a")])
    for n, v in sorted(J.items(), key=lambda x: -len(x[1])):
        a = np.array(v)
        ecart = lambda s: 3 * s[2] / max(s[3], 1) - 2 * (s[0] - s[2]) / max(s[1] - s[3], 1)  # noqa: E731
        s = a.sum(0)
        b = [ecart(a[rng.integers(0, len(a), len(a))].sum(0)) for _ in range(2000)]
        lo, hi = np.percentile(b, [2.5, 97.5])
        print(f"{n} | {s[1] - s[3]:.0f} | {2 * (s[0] - s[2]) / max(s[1] - s[3], 1):.2f} | {s[3]:.0f} | {3 * s[2] / max(s[3], 1):.2f} | {ecart(s):+.2f} [{lo:+.2f} ; {hi:+.2f}]")


if __name__ == "__main__":
    main()

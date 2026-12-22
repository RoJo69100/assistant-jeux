"""Les matchs joués prédisent-ils la marge d'un quart mieux que l'ajustement au poste ? (22/12/2026, lecture seule)

  python -I pipelines/etudes/compo_performance.py
Unité : quart Q1-Q4 de nos matchs depuis le 28/10 dont les cinq joueurs sont connus. x1 = somme de l'ajustement au poste du jour (gold.bv_slot_fit) ;
x2 = somme de l'évaluation / 36 min de chaque joueur sur ses AUTRES matchs (le match étudié est retiré), ramenée vers la moyenne (108 min).
Marge et x comparés dans le même match (la force de l'adversaire s'annule). Intervalle : tirage de matchs entiers. Association, pas cause.
"""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import sql as sqlmod  # noqa: E402

POSTES = ("PG", "SG", "SF", "PF", "C")


def lire(q):
    c, r = sqlmod.executer(q)
    return [dict(zip(c, x)) for x in r]


def js(v):
    return json.loads(v) if isinstance(v, str) else v


def main():
    fit = {(str(r["player_id"]), r["slot"]): float(r["fit"]) for r in lire("select player_id, slot, fit from gold.bv_slot_fit") if r["fit"] is not None}
    M = lire("select t.fixture_id::text f, m.competition comp, m.my_side cote, m.quarter_scores qs, t.lineup_by_quarter lq from silver.bv_match_tactics t "
             "join silver.bv_my_team me on me.team_id = t.team_id join silver.bv_matches m on m.fixture_id = t.fixture_id "
             "where m.status = 'finished' and m.my_side is not null and m.match_day >= '2026-10-28'")
    ev = {}
    for r in lire("select s.player_id::text p, s.fixture_id::text f, s.min, s.eval from silver.bv_match_player_stats s join silver.bv_matches m "
                  "on m.fixture_id = s.fixture_id where s.is_mine and s.period = 0 and s.min > 0 and m.match_day >= '2026-10-28'"):
        ev.setdefault(r["p"], {})[r["f"]] = (float(r["min"]), float(r["eval"] or 0))
    tm = sum(m for v in ev.values() for m, _ in v.values())
    moy = 36 * sum(e for v in ev.values() for _, e in v.values()) / tm

    def perf(p, f):
        a = [x for k, x in ev.get(p, {}).items() if k != f]
        return 36 * (sum(e for _, e in a) + moy / 36 * 108) / (sum(m for m, _ in a) + 108)
    Y, X, G, n_in = [], [], [], 0
    for m in M:
        qs, lq = js(m["qs"]), js(m["lq"])
        moi, eux = (m["cote"] + "_points", ("away" if m["cote"] == "home" else "home") + "_points")
        for i in range(4):
            ids = [str(x) for x in (lq or [[]] * 4)[i]] if lq and len(lq) > i else []
            s = next((q for q in qs or [] if int(q["period"]) == i + 1), None)
            if len(ids) != 5 or s is None or any((p, z) not in fit for p, z in zip(ids, POSTES)):
                n_in += 1
                continue
            Y.append(s[moi] - s[eux])
            X.append([sum(fit[(p, z)] for p, z in zip(ids, POSTES)), sum(perf(p, m["f"]) for p in ids)])
            G.append((m["f"], m["comp"]))
    Y, X = np.array(Y, float), np.array(X, float)
    print(f"{len(Y)} quarts, {len(set(G))} matchs ; {n_in} quarts écartés (joueur parti ou composition inconnue)")
    rng = np.random.default_rng(20261116)

    def calc(groupes, cols):
        xs, ys = [], []
        for ix in groupes:
            xs.append(X[ix][:, cols] - X[ix][:, cols].mean(0))
            ys.append(Y[ix] - Y[ix].mean())
        a, b = np.vstack(xs), np.concatenate(ys)
        c = np.linalg.lstsq(a, b, rcond=None)[0]
        return c, 1 - ((b - a @ c) ** 2).sum() / (b ** 2).sum()
    for nom, garde in (("tous", None), ("ligue et coupe", ("league", "cup"))):
        idx = {}
        for i, g in enumerate(G):
            if garde is None or g[1] in garde:
                idx.setdefault(g[0], []).append(i)
        gr = [np.array(v) for v in idx.values() if len(v) >= 2]
        print(f"== {nom} : {len(gr)} matchs, écart type dans le match : ajustement {np.std(np.concatenate([X[g, 0] - X[g, 0].mean() for g in gr])):.1f}, "
              f"évaluation {np.std(np.concatenate([X[g, 1] - X[g, 1].mean() for g in gr])):.1f}")
        for lib, cols in (("ajustement seul", [0]), ("évaluation seule", [1]), ("les deux", [0, 1])):
            c, r2 = calc(gr, cols)
            B = np.array([calc([gr[k] for k in rng.integers(0, len(gr), len(gr))], cols)[0] for _ in range(1000)])
            lo, hi = np.percentile(B, [2.5, 97.5], axis=0)
            print(f"{lib} | " + " | ".join(f"{e:+.3f} [{a:+.3f} ; {b:+.3f}]" for e, a, b in zip(c, lo, hi)) + f" | R² {100 * r2:.1f} %")


if __name__ == "__main__":
    main()

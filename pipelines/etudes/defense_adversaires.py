"""Effet de nos réglages défensifs (focus et zone) sur chaque adversaire visé (22/12/2026, lecture seule).

  python -I pipelines/etudes/defense_adversaires.py
Unité : adversaire-match (10 min ou plus), comparé à ses AUTRES matchs en base du même type (60 min ou plus). Zone : area_step 1 = Perimeter,
3 = Middle, 5 = Rim. Intervalles à 95 % par tirage de matchs entiers. Association, pas cause.
"""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import sql as sqlmod  # noqa: E402

ZONES = {1: "Perimeter", 2: "Per.-Middle", 3: "Middle", 4: "Middle-Rim", 5: "Rim"}
ORDRE = ["give_up", "light", "normal", "intense", "off", "lock"]


def lire(q):
    c, l = sqlmod.executer(q)
    return [dict(zip(c, x)) for x in l]


def main():
    F = lire("select t.fixture_id::text f, d.v->>'opponent_player_id' p, d.v->>'focus' focus, (d.v->>'area_step')::int zone, m.match_day jour, "
             "m.competition comp from silver.bv_match_tactics t join silver.bv_my_team me on me.team_id = t.team_id "
             "join silver.bv_matches m using (fixture_id) cross join lateral jsonb_array_elements(t.defensive_focus) d(v) "
             "where m.status = 'finished' and m.match_day >= '2026-10-28'")
    ids = sorted({r["p"] for r in F if r["p"]})
    S = []
    for i in range(0, len(ids), 250):
        bloc = ",".join(f"'{x}'" for x in ids[i:i + 250])
        S += lire("select s.fixture_id::text f, s.player_id::text p, m.competition comp, s.min, s.pts, s.fgm, s.fga, s.fg3m, s.fg3a "
                  "from silver.bv_match_player_stats s join silver.bv_matches m using (fixture_id) where s.period = 0 and s.min > 0 "
                  f"and m.match_day >= '2026-10-28' and s.player_id in ({bloc})")
    K = ("min", "pts", "fgm", "fga", "fg3m", "fg3a")
    par = {}
    for r in S:
        par.setdefault((r["p"], r["comp"] == "friendly"), {})[r["f"]] = np.array([float(r[k]) for k in K])
    obs = []
    for r in F:
        h = par.get((r["p"], r["comp"] == "friendly"), {})
        x = h.get(r["f"])
        if x is None or x[0] < 10:
            continue
        autres = sum((v for f, v in h.items() if f != r["f"]), np.zeros(6))
        obs.append(dict(f=r["f"], focus=r["focus"], zone=r["zone"], x=x, a=autres))
    base = sum((o["x"] for o in obs), np.zeros(6))
    p2, p3 = (base[2] - base[4]) / (base[3] - base[5]), base[4] / base[5]
    print(f"{len(obs)} adversaires-matchs, {len({o['f'] for o in obs})} matchs, dont {sum(o['a'][0] >= 60 for o in obs)} avec 60 min ailleurs ; "
          f"moyenne : 2 pts {100 * p2:.1f} %, 3 pts {100 * p3:.1f} %")
    rng = np.random.default_rng(20261116)

    def mesure(g):
        """réussite à 2 et 3 moins l'attendu du joueur (ses autres matchs, ramené vers la moyenne : 40 tirs) ; pts et tirs /36 moins les siens."""
        t2 = sum(o["x"][3] - o["x"][5] for o in g)
        t3 = sum(o["x"][5] for o in g)
        e2 = sum((o["x"][3] - o["x"][5]) * (o["a"][2] - o["a"][4] + 40 * p2) / (o["a"][3] - o["a"][5] + 40) for o in g)
        e3 = sum(o["x"][5] * (o["a"][4] + 40 * p3) / (o["a"][5] + 40) for o in g)
        s = [o for o in g if o["a"][0] >= 60]
        m = sum(o["x"][0] for o in s)
        d = [36 * sum(o["x"][k] - o["a"][k] / o["a"][0] * o["x"][0] for o in s) / m if m else np.nan for k in (1, 3)]
        return np.array([100 * (sum(o["x"][2] - o["x"][4] for o in g) - e2) / max(t2, 1), 100 * (sum(o["x"][4] for o in g) - e3) / max(t3, 1), *d]), t2, t3, len(s)

    def ligne(nom, g):
        m, t2, t3, ns = mesure(g)
        fx = {}
        for o in g:
            fx.setdefault(o["f"], []).append(o)
        c = list(fx)
        B = [mesure([o for i in rng.integers(0, len(c), len(c)) for o in fx[c[i]]])[0] for _ in range(500)]
        lo, hi = np.nanpercentile(B, [2.5, 97.5], axis=0)
        print(f"{nom} | {len(g)} ({len(c)} matchs, {ns}) | {t2:.0f} / {t3:.0f} | " + " | ".join(f"{e:+.1f} [{a:+.1f} ; {b:+.1f}]" for e, a, b in zip(m, lo, hi)))

    print("\nréglage | n | tirs 2 / 3 | réussite 2 pts | réussite 3 pts | pts/36 | tirs/36")
    for z in sorted({o["zone"] for o in obs if o["zone"]}):
        ligne("zone " + ZONES.get(z, str(z)), [o for o in obs if o["zone"] == z])
    for f in sorted({o["focus"] for o in obs if o["focus"]}, key=lambda x: ORDRE.index(x) if x in ORDRE else 9):
        g = [o for o in obs if o["focus"] == f]
        if len({o["f"] for o in g}) >= 3:
            ligne("focus " + f, g)


if __name__ == "__main__":
    main()

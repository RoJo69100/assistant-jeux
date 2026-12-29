"""Compare deux modèles de jeu sur les scores de Wimbledon (250 matchs) : jeu en 4 points contre un tirage serveur / deux tirages relanceur.

Usage : python -I calib_jeu.py <export.csv>
"""
import math
import sys
from functools import lru_cache
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import calib  # noqa: E402
from load import load  # noqa: E402


def hold_four_points(k, s, d):
    """Modèle précédent : jeu de tennis en 4 points, écart réduit par k, avantage serveur s."""
    return calib.game(min(.95, max(.05, calib.table(k * d) + s)))


def hold_two_draws(k, s, d):
    """Modèle joueur : le serveur gagne sur un tirage ; sinon balle de break, et s'il la sauve on recommence."""
    p = min(.95, max(.05, calib.table(k * d) + s))
    return p / (1 - (1 - p) * p)


def set_scores(hold_a, hold_b, point, target):
    """Loi des scores d'un set vu de A, à partir des probabilités de tenir son service et d'un point de tie-break."""
    out = {}
    for first_a in (True, False):
        states = {(0, 0): .5}
        for n in range(13):
            nxt = {}
            for (a, b), w in states.items():
                if a == 6 and b == 6:
                    t = calib.tiebreak(point[0], point[1], target, (n % 2 == 0) == first_a)
                    out[(7, 6)] = out.get((7, 6), 0) + w * t
                    out[(6, 7)] = out.get((6, 7), 0) + w * (1 - t)
                    continue
                g = hold_a if (n % 2 == 0) == first_a else 1 - hold_b
                for key, pw in (((a + 1, b), g), ((a, b + 1), 1 - g)):
                    hi, lo = max(key), min(key)
                    if (hi == 6 and hi - lo >= 2) or hi == 7:
                        out[key] = out.get(key, 0) + w * pw
                    else:
                        nxt[key] = nxt.get(key, 0) + w * pw
            states = nxt
    return out


@lru_cache(None)
def dist(name, k, s, d, target):
    """Loi des scores d'un set pour le modèle nommé."""
    if name == "quatre_points":
        hold = hold_four_points
        point = (min(.95, calib.table(k * d) + s), max(.05, calib.table(k * d) - s))
    else:
        hold = hold_two_draws
        point = (calib.table(k * d), calib.table(k * d))
    return set_scores(hold(k, s, d), hold(k, s, -d), point, target)


def score(data, name, k, s):
    """Log-vraisemblance des scores de sets, perte et taux de bons vainqueurs, part de tie-breaks prévue."""
    ll = loss = good = tb = 0.0
    for m in data:
        usual = dist(name, k, s, m["d"], 7)
        last = dist(name, k, s, m["d"], 10) if m["need"] == 3 else usual
        for i, sc in enumerate(m["sets"]):
            ll += math.log(max((last if i == 4 else usual)[sc], 1e-12))
        p_set = sum(v for (a, b), v in usual.items() if a > b)
        p_dec = sum(v for (a, b), v in last.items() if a > b)
        p = min(1 - 1e-9, max(1e-9, calib.match_win(p_set, p_dec, m["need"])))
        loss -= m["win"] * math.log(p) + (1 - m["win"]) * math.log(1 - p)
        good += (p > .5) == bool(m["win"]) if m["d"] else .5
        tb += usual.get((7, 6), 0) + usual.get((6, 7), 0)
    n = len(data)
    return ll, loss / n, good / n, tb / n


def main():
    """Affiche la comparaison et le meilleur calage de chaque modèle."""
    data = calib.read_matches(load(sys.argv[1]))
    sets = sum(len(m["sets"]) for m in data)
    tb = sum(1 for m in data for x in m["sets"] if set(x) == {6, 7})
    out = sys.stdout.write
    out(f"matchs {len(data)}, sets {sets}, part de tie-breaks observee {tb / sets:.3f}\n")

    def show(label, name, k, s):
        ll, loss, good, ptb = score(data, name, k, s)
        out(f"{label:44s} k={k:<5} s={s:<5} LL scores {ll:8.1f}  perte vainqueur {loss:.4f}  bons {good:.3f}  tie-breaks prevus {ptb:.3f}\n")

    show("deux tirages, table telle quelle", "deux", 1.0, 0.0)
    show("quatre points, table telle quelle", "quatre_points", 1.0, 0.0)
    show("quatre points cale (0,4 et +0,06)", "quatre_points", .4, .06)
    for name, label in (("deux", "deux tirages, meilleur calage"), ("quatre_points", "quatre points, meilleur calage")):
        ks = [round(.05 * i, 2) for i in range(4, 41)]
        ss = [round(.01 * i, 2) for i in range(-6, 13)]
        best = max(((k, s) for k in ks for s in ss), key=lambda x: score(data, name, *x)[0])
        show(label, name, *best)
        top = score(data, name, *best)[0]
        ck = [k for k in ks if max(score(data, name, k, s)[0] for s in ss) >= top - 1.92]
        cs = [s for s in ss if max(score(data, name, k, s)[0] for k in ks) >= top - 1.92]
        out(f"    intervalle k [{min(ck)} ; {max(ck)}], s [{min(cs)} ; {max(cs)}]\n")


if __name__ == "__main__":
    main()

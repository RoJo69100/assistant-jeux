"""Fit gap scale k and serve edge s on set scores, using only levels and scores."""
import math, re, sys
from functools import lru_cache
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from load import load, last

def table(d):
    if d < 0:
        return 1 - table(-d)
    pts = [(0, .50), (25, .54), (50, .565), (100, .59), (200, .615), (300, .64)]
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        if d <= x1:
            return y0 + (y1 - y0) * (d - x0) / (x1 - x0)
    return min(.95, .64 + .025 * (d - 300) / 100)

def game(p):
    q = 1 - p
    return p**4 * (1 + 4*q + 10*q*q) + 20 * p**3 * q**3 * p*p / (p*p + q*q)

def tiebreak(ps, pr, target, first_a):
    deuce = ps * pr / (ps * pr + (1 - ps) * (1 - pr))
    @lru_cache(None)
    def f(a, b):
        if a >= target and a - b >= 2: return 1.0
        if b >= target and b - a >= 2: return 0.0
        if a == b and a >= target - 1: return deuce
        n = a + b
        a_serves = (((n + 1) // 2) % 2 == 0) == first_a
        p = ps if a_serves else pr
        return p * f(a + 1, b) + (1 - p) * f(a, b + 1)
    return f(0, 0)

def set_dist(ps, pr, target=7):
    out = {}
    hold, brk = game(ps), game(pr)
    for first_a in (True, False):
        states = {(0, 0): .5}
        for n in range(13):
            nxt = {}
            for (a, b), w in states.items():
                a_serves = (n % 2 == 0) == first_a
                if a == 6 and b == 6:
                    t = tiebreak(ps, pr, target, a_serves)
                    out[(7, 6)] = out.get((7, 6), 0) + w * t
                    out[(6, 7)] = out.get((6, 7), 0) + w * (1 - t)
                    continue
                g = hold if a_serves else brk
                for key, pw in (((a + 1, b), g), ((a, b + 1), 1 - g)):
                    hi, lo = max(key), min(key)
                    if (hi == 6 and hi - lo >= 2) or hi == 7:
                        out[key] = out.get(key, 0) + w * pw
                    else:
                        nxt[key] = nxt.get(key, 0) + w * pw
            states = nxt
    return out

def match_win(p_set, p_dec, need):
    @lru_cache(None)
    def f(a, b):
        if a == need: return 1.0
        if b == need: return 0.0
        p = p_dec if (need == 3 and a == 2 and b == 2) else p_set
        return p * f(a + 1, b) + (1 - p) * f(a, b + 1)
    return f(0, 0)

def read_matches(rows):
    data = []
    for tid, need in ((684, 3), (685, 2)):
        b = last(rows, rf"^/api/tournois/{tid}$")[1]
        lv = {j["nom"]: j["niveau"] for j in b["joueurs"]}
        hum = {j["nom"]: j["est_reel"] for j in b["joueurs"]}
        for m in b["matchs"]:
            if "Abandon" in m["score"]:
                continue
            sets = [tuple(map(int, re.match(r"\s*(\d+)-(\d+)", x).groups())) for x in m["score"].split(",")]
            a, c = m["joueur1_nom"], m["joueur2_nom"]
            data.append({"need": need, "d": lv[a] - lv[c], "sets": sets, "win": int(m["vainqueur_nom"] == a),
                         "humans": hum[a] + hum[c], "round": m["numero_tour"]})
    return data

@lru_cache(None)
def dists(d, k, s):
    base = table(k * d)
    ps, pr = min(.95, max(.05, base + s)), min(.95, max(.05, base - s))
    a, b = set_dist(ps, pr, 7), None
    return a, ps, pr

@lru_cache(None)
def dist10(d, k, s):
    _, ps, pr = dists(d, k, s)
    return set_dist(ps, pr, 10)

def loglik(m, k, s):
    d7 = dists(m["d"], k, s)[0]
    ll = 0.0
    for i, sc in enumerate(m["sets"]):
        dist = dist10(m["d"], k, s) if (m["need"] == 3 and i == 4) else d7
        ll += math.log(max(dist[sc], 1e-12))
    return ll

def p_match(m, k, s):
    d7 = dists(m["d"], k, s)[0]
    ps_set = sum(v for (a, b), v in d7.items() if a > b)
    p_dec = sum(v for (a, b), v in dist10(m["d"], k, s).items() if a > b) if m["need"] == 3 else ps_set
    return match_win(ps_set, p_dec, m["need"])

KS = [round(.025 * i, 3) for i in range(1, 45)]
SS = [round(.01 * i, 2) for i in range(0, 23)]

def fit(data):
    g = {(k, s): sum(loglik(m, k, s) for m in data) for k in KS for s in SS}
    best = max(g, key=g.get)
    ci_k = [k for k in KS if max(g[k, s] for s in SS) >= g[best] - 1.92]
    ci_s = [s for s in SS if max(g[k, s] for k in KS) >= g[best] - 1.92]
    return best, g[best], (min(ci_k), max(ci_k)), (min(ci_s), max(ci_s)), g

def score(data, prob):
    ll = br = 0.0
    for m in data:
        p = min(1 - 1e-9, max(1e-9, prob(m)))
        ll -= m["win"] * math.log(p) + (1 - m["win"]) * math.log(1 - p)
        br += (p - m["win"]) ** 2
    return round(ll / len(data), 4), round(br / len(data), 4)

if __name__ == "__main__":
    data = read_matches(load(sys.argv[1]))
    print("matches", len(data), "men", sum(m["need"] == 3 for m in data), "women", sum(m["need"] == 2 for m in data))
    nsets = sum(len(m["sets"]) for m in data)
    tb = sum(1 for m in data for x in m["sets"] if set(x) == {6, 7})
    games = sum(sum(x) for m in data for x in m["sets"])
    print("sets", nsets, "tie-break share", round(tb / nsets, 3), "games per set", round(games / nsets, 2))
    ab = [abs(m["d"]) for m in data]
    ab.sort()
    print("abs gap quartiles", ab[len(ab)//4], ab[len(ab)//2], ab[3*len(ab)//4], "max", ab[-1])
    higher = [m for m in data if m["d"]]
    print("higher level wins", round(sum((m["d"] > 0) == bool(m["win"]) for m in higher) / len(higher), 3), "on", len(higher))
    for lo, hi in ((0, 25), (25, 50), (50, 100), (100, 150), (150, 999)):
        sub = [m for m in data if lo < abs(m["d"]) <= hi]
        if sub:
            print(f"  gap {lo}-{hi}: n={len(sub)} higher wins {sum((m['d'] > 0) == bool(m['win']) for m in sub)/len(sub):.3f}")
    for label, sub in (("all", data), ("men", [m for m in data if m["need"] == 3]), ("women", [m for m in data if m["need"] == 2])):
        best, ll, ck, cs, g = fit(sub)
        print(f"FIT {label}: k={best[0]} [{ck[0]};{ck[1]}] s={best[1]} [{cs[0]};{cs[1]}] LL={ll:.1f}")
        if label == "all":
            K, S, G = best[0], best[1], g
    for k, s in ((1.0, 0.0), (1.0, S), (0.4, 0.06), (K, S)):
        g = G.get((k, s))
        print(f"set-score LL k={k} s={s}: {g:.1f}" if g is not None else f"k={k} s={s}: {sum(loglik(m,k,s) for m in data):.1f}")
    ptb = sum(dists(m["d"], K, S)[0][(7, 6)] + dists(m["d"], K, S)[0][(6, 7)] for m in data) / len(data)
    print("predicted tie-break share at best fit", round(ptb, 3))
    print("--- match winner (log-loss, brier); lower is better; coin =", round(math.log(2), 4))
    print("fitted per point      ", score(data, lambda m: p_match(m, K, S)))
    print("report 0.4 + 0.06     ", score(data, lambda m: p_match(m, 0.4, 0.06)))
    print("literal per point k=1 ", score(data, lambda m: p_match(m, 1.0, S)))
    print("table = match chance  ", score(data, lambda m: table(m["d"])))
    k2 = min(KS + [1.2, 1.4, 1.6, 2, 2.5, 3, 3.5, 4, 5], key=lambda k: score(data, lambda m: table(k * m["d"]))[0])
    print("table(k*gap) = match, best k", k2, score(data, lambda m: table(k2 * m["d"])))
    D = min(range(20, 601, 5), key=lambda D: score(data, lambda m: 1 / (1 + 10 ** (-m["d"] / D)))[0])
    print("logistic best D", D, score(data, lambda m: 1 / (1 + 10 ** (-m["d"] / D))))
    print("report logistic D=75  ", score(data, lambda m: 1 / (1 + 10 ** (-m["d"] / 75))))
    print("--- calibration by predicted favourite probability (fitted model)")
    bins = {}
    for m in data:
        p = p_match(m, K, S)
        fav = p if p >= .5 else 1 - p
        w = m["win"] if p >= .5 else 1 - m["win"]
        b = min(int(fav * 10), 9)
        bins.setdefault(b, []).append((fav, w))
    for b in sorted(bins):
        v = bins[b]
        print(f"  {b*10}-{b*10+10}% n={len(v)} predicted {sum(x for x, _ in v)/len(v):.3f} observed {sum(y for _, y in v)/len(v):.3f}")

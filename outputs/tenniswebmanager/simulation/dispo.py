"""Which dispositions raise the chance of winning a 7-round Slam the most (opponents = Wimbledon field)."""
import sys
from functools import lru_cache
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from load import load, last
import calib as c

BONUS = [0, 5, 10, 15, 20, 25, 29, 33, 36, 38, 40]
ROUNDS = ["64e de finale", "32e de finale", "16e de finale", "8e de finale", "1/4 finale", "1/2 finale", "Finale"]
rows = load(sys.argv[1])

def field(tid):
    b = last(rows, rf"^/api/tournois/{tid}$")[1]
    info = {j["nom"]: (j["niveau"], bool(j["tete_de_serie"])) for j in b["joueurs"]}
    out = []
    for i, r in enumerate(ROUNDS):
        names = [n for m in b["matchs"] if m["numero_tour"] == r for n in (m["joueur1_nom"], m["joueur2_nom"])]
        if not names and r == "Finale":
            names = [m["vainqueur_nom"] for m in b["matchs"] if m["numero_tour"] == "1/2 finale"]
        out.append([info[n] for n in names])
    return out, sorted((v[0] for v in info.values()), reverse=True)

@lru_cache(None)
def pset(d, target):
    d7, ps, pr = c.dists(d, .4, .07)
    dist = d7 if target == 7 else c.dist10(d, .4, .07)
    return sum(v for (a, b), v in dist.items() if a > b)

@lru_cache(None)
def pmatch(d, sf, need):
    p, pdec = pset(d, 7), pset(d + sf, 10 if need == 3 else 7)
    @lru_cache(None)
    def f(a, b):
        if a == need: return 1.0
        if b == need: return 0.0
        q = pdec if (a == need - 1 and b == need - 1) else p
        return q * f(a + 1, b) + (1 - q) * f(a, b + 1)
    return f(0, 0)

def title(fld, level, seeded, need, ranks):
    dc, sf, pt, ct = (BONUS[ranks[k]] for k in ("Dernier carre", "Sang froid", "Premiers tours", "Coupeur de tetes"))
    total = 1.0
    for i, opp in enumerate(fld):
        pool = [o for o in opp if not (seeded and i < 2 and o[1])]
        acc = 0.0
        for lv, is_seed in pool:
            d = level - lv + (pt if i < 3 else 0) + (dc if i >= 5 else 0) + (ct if (not seeded and is_seed) else 0)
            acc += pmatch(d, sf, need)
        total *= acc / len(pool)
    return total

START = {"Rami": {"Dernier carre": 6, "Sang froid": 7, "Premiers tours": 3, "Coupeur de tetes": 2},
         "Ragnheidur": {"Dernier carre": 6, "Sang froid": 6, "Premiers tours": 3, "Coupeur de tetes": 3}}
for who, tid, need in (("Rami", 684, 3), ("Ragnheidur", 685, 2)):
    fld, levels = field(tid)
    for seeded in (True, False):
        for place in (1, 8, 20):
            level = levels[place - 1]
            ranks = dict(START[who])
            base = title(fld, level, seeded, need, ranks)
            gain3 = {}
            for k in ranks:
                r2 = dict(ranks); r2[k] = min(10, r2[k] + 3)
                gain3[k] = round(100 * (title(fld, level, seeded, need, r2) - base), 1)
            order = []
            for _ in range(16):
                opts = []
                for k in ranks:
                    if ranks[k] < 10:
                        r2 = dict(ranks); r2[k] += 1
                        opts.append((title(fld, level, seeded, need, r2), k))
                _, k = max(opts)
                ranks[k] += 1
                order.append(k)
            print(who, "seed" if seeded else "non-seed", f"level=#{place} of field ({level})", "title now %.1f%% -> %.1f%%" % (100 * base, 100 * title(fld, level, seeded, need, ranks)))
            print("    +3 points gain (title %):", gain3)
            print("    after 16 points:", ranks)

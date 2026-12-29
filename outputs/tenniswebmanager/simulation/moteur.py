"""Moteur de match Tennis Web Manager, calcul exact (pas de tirage aléatoire), d'après les règles."""
import sys
from functools import lru_cache

TABLE = [(0, .50), (25, .54), (50, .565), (100, .59), (200, .615), (300, .64)]


def table(gap):
    """Chances du tableau des règles pour un écart de niveau (symétrique, plafond 95 %)."""
    if gap < 0:
        return 1 - table(-gap)
    if gap >= 300:
        return min(.95, .64 + (gap - 300) * .00025)
    for (x0, y0), (x1, y1) in zip(TABLE, TABLE[1:]):
        if x0 <= gap <= x1:
            return y0 + (y1 - y0) * (gap - x0) / (x1 - x0)


def game(p, pi, srv_sp, rcv_sp):
    """Jeu vu du serveur : (P serveur gagne, points importants attendus). p normal, pi important."""
    @lru_cache(None)
    def g(a, b):
        if a >= 4 and a - b >= 2:
            return 1.0, 0.0
        if b >= 4 and b - a >= 2:
            return 0.0, 0.0
        if a == b == 3:
            imp_a = 1 if srv_sp else 0
            qa = pi if imp_a else p
            qb = pi
            den = 1 - p * (1 - qa) - (1 - p) * qb
            return p * qa / den, (p * imp_a + (1 - p)) / den
        recv_point = b >= 3 and b - a >= 1
        serv_point = a >= 3 and a - b >= 1
        imp = recv_point or (serv_point and srv_sp)
        q = pi if imp else p
        w1, e1 = g(a + 1, b)
        w0, e0 = g(a, b + 1)
        return q * w1 + (1 - q) * w0, imp + q * e1 + (1 - q) * e0
    return g(0, 0)


def tiebreak(pa, pb, target):
    """Jeu décisif vu de A (tous les points comptés importants). pa : A au service, pb : B au service."""
    @lru_cache(None)
    def t(a, b):
        if a >= target and a - b >= 2:
            return 1.0, 0.0
        if b >= target and b - a >= 2:
            return 0.0, 0.0
        if a == b and a >= target - 1:
            win, lose = pa * pb, (1 - pa) * (1 - pb)
            return win / (win + lose), 2 / (win + lose)
        n = a + b
        q = pa if ((n + 1) // 2) % 2 == 0 else pb
        w1, e1 = t(a + 1, b)
        w0, e0 = t(a, b + 1)
        return q * w1 + (1 - q) * w0, 1 + q * e1 + (1 - q) * e0
    return t(0, 0)


def set_(probs, target):
    """Set : (P A gagne, points importants, jeux, P tie-break). probs = (A sert, B sert, A sert imp., B sert imp.)."""
    pa, pb, pai, pbi = probs

    @lru_cache(None)
    def s(ga, gb, server):
        if ga >= 6 and ga - gb >= 2 or ga == 7:
            return 1.0, 0.0, 0.0, 0.0
        if gb >= 6 and gb - ga >= 2 or gb == 7:
            return 0.0, 0.0, 0.0, 0.0
        if ga == gb == 6:
            w, e = tiebreak(pai, pbi, target)
            return w, e, 1.0, 1.0
        a_set = ga + 1 >= 6 and ga + 1 - gb >= 2 or ga + 1 == 7
        b_set = gb + 1 >= 6 and gb + 1 - ga >= 2 or gb + 1 == 7
        if server == 0:
            w, e = game(pa, pai, a_set, b_set)
        else:
            hold, e = game(1 - pb, 1 - pbi, b_set, a_set)
            w = 1 - hold
        x = s(ga + 1, gb, 1 - server)
        y = s(ga, gb + 1, 1 - server)
        return (w * x[0] + (1 - w) * y[0], e + w * x[1] + (1 - w) * y[1],
                1 + w * x[2] + (1 - w) * y[2], w * x[3] + (1 - w) * y[3])
    one, two = s(0, 0, 0), s(0, 0, 1)
    return tuple((u + v) / 2 for u, v in zip(one, two))


def match(gap, sets_to_win=2, k=1.0, serve=0.0, style=None, imp_fn=None):
    """Match : (P A gagne, points importants, jeux). k : échelle de l'écart, serve : avantage serveur."""
    per_set = []
    for i in range(2 * sets_to_win - 1):
        g = gap + (style[i] if style else 0)
        base = table(k * g)
        imp = imp_fn(g) if imp_fn else base
        target = 10 if sets_to_win == 3 and i == 4 else 7
        per_set.append(set_((base + serve, base - serve, imp + serve, imp - serve), target))

    @lru_cache(None)
    def m(a, b):
        if a == sets_to_win:
            return 1.0, 0.0, 0.0
        if b == sets_to_win:
            return 0.0, 0.0, 0.0
        w, e, games, _ = per_set[a + b]
        x, y = m(a + 1, b), m(a, b + 1)
        return (w * x[0] + (1 - w) * y[0], e + w * x[1] + (1 - w) * y[1],
                games + w * x[2] + (1 - w) * y[2])
    return m(0, 0)


def main():
    """Lance les tests."""
    out = sys.stdout.write
    out("T1 victoire en 2 sets gagnants : lettre par point / tableau = match / rapport (0,4 + serveur 0,06)\n")
    for gap in (10, 25, 50, 100, 200):
        out(f"  ecart {gap:>3}: {match(gap)[0]:.0%} / {table(gap):.0%} / {match(gap, k=.4, serve=.06)[0]:.0%}"
            f"   approx 1/(1+10^(-d/75)) = {1 / (1 + 10 ** (-gap / 75)):.0%}\n")
    out("T2 sets finissant au tie-break a niveau egal\n")
    for serve in (0, .06, .12):
        out(f"  avantage serveur {serve}: {set_((.5 + serve, .5 - serve) * 2, 7)[3]:.1%}\n")
    out("T3 erosion : floor(0,04x) == x//25 sur 0..100 : "
        f"{all((4 * x) // 100 == x // 25 for x in range(101))}\n")
    out("T4 points importants par match a niveau egal (gain de mental max = 0,1 x)\n")
    for serve in (0, .06):
        for n in (2, 3):
            p, e, games = match(0, n, serve=serve)
            out(f"  serveur {serve}, {n} sets gagnants: {e:.1f} pts, {games:.1f} jeux, {e / games:.2f}/jeu\n")
    out("T5 victoire a technique egale avec un DEFICIT de mental (130 contre 130+d), 4 hypotheses\n")
    for n in (2, 3):
        for d in (10, 20, 40):
            hyps = {
                "mental = 1 point de niveau": lambda g, d=d: table(.4 * (g - d)),
                "technique puis mental": lambda g, d=d: (table(.4 * g) + table(-d)) / 2,
                "mental seul (tableau)": lambda g, d=d: table(-d),
                "mental seul (ratio)": lambda g, d=d: 130 / (260 + d),
            }
            res = " | ".join(f"{name}: {match(0, n, k=.4, serve=.06, imp_fn=f)[0]:.0%}" for name, f in hyps.items())
            out(f"  {n} sets, deficit {d}: {res}\n")
    styles = {"En avant": [20] * 5, "Sprinter": [20, 13, 6, -1, -8], "Marathonien": [0, 7, 14, 21, 28],
              "Aucun": [0] * 5, "Reperage": [-15] * 5, "Prudence": [-20] * 5}
    out("T6 styles a niveau egal (2 sets | 3 sets), modele rapport puis lettre\n")
    for name, st in styles.items():
        out(f"  {name:<12}" + " ".join(f"{match(0, n, k=k, serve=s, style=st)[0]:.0%}"
                                       for k, s in ((.4, .06), (1, 0)) for n in (2, 3)) + "\n")
    out("T7 moulinette a la lettre : " + ", ".join(f"{x}->{(x - 200) / 2.5 + 100:.0f}" for x in (120, 186, 198, 250, 447)) + "\n")


if __name__ == "__main__":
    main()

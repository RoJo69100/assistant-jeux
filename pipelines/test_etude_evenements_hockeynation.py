"""Test de pipelines/etude_evenements_hockeynation.py sur des matchs fabriqués (sans base).

Lancer : python -I pipelines/test_etude_evenements_hockeynation.py   (code 1 si un cas se trompe)
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import etude_evenements_hockeynation as et  # noqa: E402


def match(ev, h="H", a="A"):
    return {"quand": "2026-11-30", "h": h, "a": a, "ev": sorted(ev, key=lambda e: e[0])}


def but(t, eq, st="EVEN"):
    return (t, "Goal", eq, st, False, None)


def cas():
    # A mène 2-1, H retire son gardien à 3500 et encaisse ; un 2e match : H mené 1-0 retire et égalise
    m1 = match([but(100, "A"), but(200, "A"), but(300, "H"), (3500, "Pull", "H", None, False, None), but(3550, "A")])
    m2 = match([but(100, "A"), (3480, "Pull", "H", None, False, None), but(3590, "H")])
    r = et.retrait({"1": m1, "2": m2})
    yield "retrait : retard d'1 but compté au moment du retrait", r[1]["retraits"] == 2
    yield "retrait : but encaissé pendant le retrait", r[1]["encaisse"] == 1 and r[1]["marque"] == 1
    yield "retrait : égalisation à 180 s comptée avec retrait", r[1]["avec"]["n"] == 2 and r[1]["avec"]["egalise"] == 1
    # verdict : 20 retraits sans remontée, plus de buts encaissés qu'en l'absence de retrait
    zero = {"avec": {"n": 25, "egalise": 0, "bp": 0, "bc": 10}, "sans": {"n": 10, "egalise": 0, "bp": 0, "bc": 1}}
    yield "verdict : aucune remontée sur 25 retraits → jamais", et.verdict_retrait(zero)["valeur"] == 0
    un = {"avec": {"n": 27, "egalise": 1, "bp": 3, "bc": 11}, "sans": {"n": 12, "egalise": 0, "bp": 1, "bc": 1}}
    yield "verdict : une remontée sur 27 → aucun verdict", et.verdict_retrait(un)["valeur"] is None
    peu = {"avec": {"n": 5, "egalise": 0, "bp": 0, "bc": 3}, "sans": {"n": 5, "egalise": 0, "bp": 0, "bc": 0}}
    yield "verdict : moins de 20 retraits → aucun verdict", et.verdict_retrait(peu)["valeur"] is None
    # pénalité mineure suivie d'un but en supériorité dans les 120 s
    m3 = match([(1000, "Penalty", "H", None, False, 2), but(1060, "A", "PP"), (2000, "Penalty", "A", None, False, 2)])
    p = et.penalites({"3": m3})
    yield "pénalités : 2 mineures, 1 but en supériorité contre", p == {"mineures": 2, "buts_pp_contre": 1}
    m4 = match([(500, "Takeaway", "H", None, False, None), (505, "Shot", "H", None, False, None),
                (900, "Giveaway", "H", None, False, None), (904, "Shot", "A", None, False, None)])
    tr = et.transitions({"4": m4})
    yield "transitions : tir après récupération et après perte", tr["Takeaway"] == {"k": 1, "n": 1} and tr["Giveaway"] == {"k": 1, "n": 1}
    q = et.buts_par_tranche({"5": match([but(100, "H"), but(1190, "A"), but(1500, "H")])}, {"H"})
    yield "tranches : 0-5, 15-20 et 5-10 de la 2e période", q[1] == [1, 0] and q[4] == [0, 1] and q[2] == [1, 0]


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    jeux = list(cas())
    echecs = sum(not ok for _, ok in jeux)
    for n, ok in jeux:
        print("OK " if ok else "ECHEC ", n)
    print(f"{len(jeux) - echecs}/{len(jeux)}")
    sys.exit(1 if echecs else 0)

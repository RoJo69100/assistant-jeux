"""Tests de lignes_hockeynation (hors ligne, matchs inventés)."""
import importlib.util
from pathlib import Path

ICI = Path(__file__).resolve().parent


def _module(nom):
    s = importlib.util.spec_from_file_location(nom, ICI / f"{nom}.py")
    m = importlib.util.module_from_spec(s)
    s.loader.exec_module(m)
    return m


L = _module("lignes_hockeynation")
ME = _module("match_engine_etat")

LINEUP = {f"L{i}": {"LW": f"a{i}", "C": f"b{i}", "RW": f"c{i}", **({"LD": f"d{i}", "RD": f"e{i}"} if i < 4 else {})} for i in range(1, 5)}
NOS = [v for l in LINEUP.values() for v in l.values()]
RELEVES = [("2026-12-01 10:00:00+00", LINEUP), ("2026-12-09 10:00:00+00", LINEUP)]


def ev(n, t, genre, **k):
    return {"id": f"e{n}", "num": n, "time": t, "period": 1, "type": genre, **k}


def match(quand="2026-12-05 18:00:00+00", events=()):
    return {"quand": quand, "events": list(events), "joueurs": [{"id": i, "lastname": i.upper(), "skater": True} for i in NOS]}


EVENTS = [
    ev(1, 100, "Faceoff", winner="b1", loser="x"),
    ev(2, 108, "Shot", shooter="x", goalie="g"),                       # tir subi avec le trio 1
    ev(3, 110, "Hit", hitter="a1", victim="x"),
    ev(4, 400, "Takeaway", taker="b2"),
    ev(5, 406, "Goal", scorer="a2", assists=[{"id": "b2"}], strength="EVEN"),
    ev(6, 412, "Hit", hitter="c2", victim="x"),
    ev(7, 900, "Shot", shooter="x", goalie="g"),                       # personne des nôtres autour : non attribué
    ev(8, 1000, "Penalty", on="a3", penalty={"minutes": 2}),
    ev(9, 1050, "Shot", shooter="b3", goalie="x"),                     # en infériorité : hors 5 contre 5
]
a = L.analyser([match(events=EVENTS)], RELEVES, ME)
trios = {tuple(sorted(u["ids"])): u for u in a["sortes"]["Trio"]["unites"]}
t1, t2 = trios.get(("a1", "b1", "c1")), trios.get(("a2", "b2", "c2"))
joueurs = {j["id"]: j for j in a["sortes"]["Trio"]["joueurs"]}

CAS = [
    ("tir subi : attribué au trio vu juste autour", t1 is not None and (t1["tp"], t1["tc"]) == (0, 1)),
    ("but : tir et but pour le trio des buteurs", t2 is not None and (t2["tp"], t2["bp"], t2["bc"]) == (1, 1, 0)),
    ("tir sans personne autour : non attribué, compté dans la couverture", a["sortes"]["Trio"]["contre"] == (1, 2)),
    ("pénalité en cours : hors 5 contre 5", ("a3", "b3", "c3") not in trios),
    ("contrôle : le trio d un but retrouvé sans regarder le but", a["sortes"]["Trio"]["controle"] == (1, 1)),
    ("noms des joueurs de l unité", t1 is not None and t1["noms"] == "A1 · B1 · C1"),
    ("unité de la dernière lineup : en place", t1 is not None and t1["en_place"]),
    ("trop peu de tirs : aucun verdict", t1 is not None and t1["verdict"] == "trop peu"),
    ("joueur : tirs sur la glace", joueurs["a1"]["tc"] == 1 and joueurs["a2"]["tp"] == 1),
    ("lineup changée autour du match : aucune unité", L.analyser([match("2026-11-01 18:00:00+00", EVENTS)], RELEVES, ME)["matchs"] == 0),
    ("verdict : nettement sous l équipe", L.verdict(30, 70, 0.5) == "faible" and L.verdict(70, 30, 0.5) == "forte" and L.verdict(48, 52, 0.5) == "rien de net"),
]
CAS.append(("verdict net non confirmé par la seconde lecture : rien de net", L.confirme("forte", "rien de net") == "rien de net" and L.confirme("faible", "faible") == "faible"))
CAS.append(("joueur resté dans son unité : pas de ligne en double", L.melanges(a["sortes"]["Trio"]) == [] and "Joueur ayant changé" not in L.bloc({**a, "matchs": 6})))
page = L.bloc(a)
CAS += [
    ("page : moins de 5 matchs, pas de tableau", "pas assez" in page and "<table" not in page),
    ("page : assez de matchs, trios et contrôle dits", "A1 · B1 · C1" in L.bloc({**a, "matchs": 6}) and "1 sur 1" in L.bloc({**a, "matchs": 6})),
    ("page : aucune lineup, rien", L.bloc(None) == ""),
]

if __name__ == "__main__":
    for nom, ok in CAS:
        print(("OK  " if ok else "KO  ") + nom)
    print(f"{sum(ok for _, ok in CAS)}/{len(CAS)}")
    raise SystemExit(0 if all(ok for _, ok in CAS) else 1)

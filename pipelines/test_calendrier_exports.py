"""Test de pipelines/calendrier_exports.py (30/12/2026) : les exports de la semaine, déduits des vraies règles de chaque jeu. Sans base.
  python -I pipelines/test_calendrier_exports.py   (code 1 si un cas se trompe)"""
import copy
import datetime as dt
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import aujourdhui_hardwood as hw  # noqa: E402
import aujourdhui_sixzeroleague as sz  # noqa: E402
import aujourdhui_teamsoccer as ts  # noqa: E402
import calendrier_exports as ce  # noqa: E402
import debut_saison_hockeynation as ds  # noqa: E402
from jeu_essai import hardwood, sixzeroleague, teamsoccer  # noqa: E402

M = dt.datetime(2026, 12, 30, 9, 0, tzinfo=dt.timezone.utc)  # mercredi, 10:00 à Paris


def cas_tennis():
    import aujourdhui_tenniswebmanager as tw
    etat = {"releves": [{"tour": tw.tour_a_preparer(M) - 3, "date": "2026-12-20"}]}
    t = ce.tenniswebmanager(etat, M)
    yield "tennis : sept jours, les tours et l'export quand le relevé est périmé", len(rangs(t)) == 7 and "tour S" in t and "(CSV)" in t, t
    yield "tennis : l'état n'est pas modifié", etat["releves"][-1]["date"] == "2026-12-20", etat


def rangs(t) -> dict:
    """{« jeu 31/12 » : (matchs, exports)}"""
    return {c[0]: (c[1], c[2]) for l in t.splitlines() if l.startswith("| ") and "/" in l.split("|")[1] for c in [[x.strip() for x in l.strip("|").split("|")]]}


def cas():
    # le mécanisme, sur une règle inventée : une page tous les 3 jours, une autre chaque jour
    regle = lambda e, t: ["Chaque"] + (["Trois"] if (t - e["vu"]).days >= 2 else [])  # noqa: E731
    faire = lambda e, p, t: dict(e, vu=t) if "Trois" in p else e  # noqa: E731
    etat = {"vu": M - dt.timedelta(days=9)}
    j = ce.derouler(regle, faire, etat, M)
    yield "sept jours, à partir de demain, à l'heure de la liste de la nuit", [f"{t:%d/%m %H:%M}" for t, _ in j] == [f"{d:%d/%m} 00:30" for d in (dt.date(2026, 12, 31) + dt.timedelta(days=i) for i in range(7))], j
    yield "ce qui est demandé est supposé fait : redemandé quand la règle le redemande", ["Trois" in p for _, p in j] == [False, False, True, False, False, True, False], j
    yield "l'état du plan n'est pas touché", etat == {"vu": M - dt.timedelta(days=9)}
    t = ce.section(j, [(dt.datetime(2026, 12, 31, 19, tzinfo=dt.timezone.utc), "J3 Rival", "page du match Rival")])
    yield "la page chaque jour dite une fois, le match à son jour, sa page le lendemain", "Chaque jour : Chaque." in t and rangs(t)["jeu 31/12"] == ("20:00 J3 Rival", "rien d'autre") \
        and rangs(t)["ven 01/01"] == ("—", "page du match Rival") and rangs(t)["sam 02/01"] == ("—", "Trois"), t
    yield "aucune règle : aucun tableau", ce.section([], []) == ""

    d = sixzeroleague.vues(M)
    avant = copy.deepcopy(d)
    t = ce.sixzeroleague(d, M)
    r = rangs(t)
    yield "SixZero : Transferts chaque jour ; après un match, Players et sa page", "Chaque jour : Transferts." in t and "Équipe → Players" in r["ven 01/01"][1] and "page du match Alpha HB" in r["ven 01/01"][1], t
    yield "SixZero : les matchs de la semaine à leur heure", "13:00 J9 Alpha HB<br>21:00 J10 Bravo HC" == r["jeu 31/12"][0], t
    yield "SixZero : League jamais demandée en cours de saison", not any("League" in r[k][1] for k in ("jeu 31/12", "ven 01/01", "sam 02/01", "dim 03/01")), t
    yield "SixZero : le plan du jour n'est pas modifié", d == avant
    vieille = dict(sz.FRAIS_H)
    try:
        sz.FRAIS_H["transferts"] = 24 * 30  # la règle change : le calendrier change, sans rien d'autre à corriger
        yield "SixZero : une règle changée dans le jeu change le calendrier", "Transferts" not in ce.sixzeroleague(d, M)
    finally:
        sz.FRAIS_H.update(vieille)

    d = hardwood.vues(M)
    r, t = rangs(ce.hardwood(d, M)), ce.hardwood(d, M)
    yield "Hardwood : Recruiting chaque jour, Player Development après chaque coaching", "Chaque jour : Recruiting, News." in t and [k for k, v in r.items() if "Player Development" in v[1]] == ["ven 01/01", "lun 04/01"], t
    yield "Hardwood : Alerts puis la page du match, le lendemain", "Alerts, puis la page du match chez Coe" in r["ven 01/01"][1], t
    yield "Hardwood : Schedule au plus une fois", sum("Schedule" in v[1] for v in r.values()) <= 1, t
    yield "Hardwood : jamais une page que le jeu ne demande pas", all(p in ce.TYPES_HW for p in [x[2] for x in hw.exports(d, M)] if not p.startswith(("Alerts", "Roster", "la page", "Team"))), t

    d = teamsoccer.vues(M)
    r, t = rangs(ce.teamsoccer(d, M)), ce.teamsoccer(d, M)
    yield "Team Soccer : Transferts chaque jour, Gymnase le jeudi, le match avec son club", "Chaque jour : Transferts." in t and "Gymnase" in r["jeu 31/12"][1] and "08:50 Rival FC (ligue, Cows)" in r["jeu 31/12"][0], t
    yield "Team Soccer : une page des deux clubs dite une fois, d'un seul club avec son nom", "Effectif, Cows" in t and "Transferts, " not in t, t
    yield "Team Soccer : toutes les pages demandées par le jeu sont connues", {x[2] for x in ts.exports(d, M)} <= set(ce.TABLES_TS) | {"Page du match", "Pages de match", "Composition"}, t

    vu = dt.datetime(2026, 12, 30, 9, 0)
    releves = {r: vu for r in ds.ROUTES.values()}
    t = ce.hockeynation(releves, {"season_day": 3, "season_number": 28}, dt.datetime(2026, 12, 30, 10, 0), {"coachs": "4 refus : coachs libres à revoir", "reponses": None, "agents_libres": None},
                        [(dt.datetime(2026, 12, 30, 16, tzinfo=dt.timezone.utc), "Huaraz Lamas contre X", "page du match X")])
    yield "Hockey Nation : News du club chaque jour ; Coach Center une fois, pour choisir", "News du club" in t and t.count("Coach Center") <= 1, t
    yield "Hockey Nation : la page du match de ce soir demandée demain", "page du match X" in rangs(t)["jeu 31/12"][1], t
    yield "Hockey Nation : sans relevé, aucun tableau", ce.hockeynation({}, {"season_day": 3}, dt.datetime(2026, 12, 30, 10), None) == ""


def main() -> int:
    ko = 0
    for nom, ok, *detail in [*cas(), *cas_tennis()]:
        print(("OK   " if ok else "ECHEC"), nom, *([] if ok else detail))
        ko += not ok
    return 1 if ko else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())

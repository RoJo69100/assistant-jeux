"""Échange L3/L4 de Huaraz Lamas : rappel jusqu'à la saisie, puis jugement (hors ligne). python -I pipelines/test_essai_lignes_hockeynation.py"""
import contextlib
import datetime as dt
import json
import sys
import tempfile
from pathlib import Path

ICI = Path(__file__).resolve().parent
sys.path.insert(0, str(ICI))
import aujourdhui_hockeynation as hn  # noqa: E402
import essai_lignes_hockeynation as el  # noqa: E402
import match_engine_etat as me  # noqa: E402
import test_aujourdhui_hockeynation as th  # noqa: E402

# la décision du 29/12, recopiée : celle du dépôt changera au verdict
DECISION = {
    "date": "2026-12-29", "raison": "échange L3/L4 décidé le 29/12",
    "cases": {"L3 LW": "1ec5db9d-8e09-4eb5-bb44-b3c9641dcce6", "L3 C": "0da1bbea-06f0-473c-9f8f-ca8e5bff0315", "L3 RW": "1feb95d5-7555-4f09-bac5-5bae755f77f9",
              "L4 LW": "cbbb338e-642b-4632-9549-75c500058d2c", "L4 C": "6209c94f-6dcc-44df-885c-3e38edb5a3b1", "L4 RW": "3123d48f-c746-47ec-a057-5b22c1c3d905"},
    "noms": {"L3": "Stepanova - Peralta - Jansone", "L4": "Tillmann - Bazarbaev - Hammer"}, "a_juger": 5,
    "constat": {"matchs": 11, "L3": {"tirs": [38, 31], "buts": [5, 7]}, "L4": {"tirs": [40, 57], "buts": [7, 13]},
                "autres": [{"tirs": [86, 66], "buts": [9, 8]}, {"tirs": [67, 57], "buts": [9, 10]}]}}
CASES = DECISION["cases"]
LIEN = "[Lineup Huaraz Lamas](https://claude.ai/artifact/x)"


def lignes(applique=True):
    """Lineup A telle que le jeu l'exporte ; applique=False : trios d'avant l'échange."""
    l = {f"L{i}": {"LW": f"a{i}", "C": f"b{i}", "RW": f"c{i}"} for i in (1, 2)} | {"L3": {}, "L4": {}}
    for case, joueur in CASES.items():
        li, p = case.split(" ")
        l[li if applique else {"L3": "L4", "L4": "L3"}[li]][p] = joueur
    return l


def jeu(gid, quand, contre, res=None, detail=False, passe=False):
    """Ligne de la requête « jeux », comme public.sql_ro la rend (heure UTC)."""
    return {"game_id": gid, "equipe": "HUA", "game_type": "Tournament", "scheduled_at": quand, "my_result": res, "home": "Huaraz Lamas", "away": contre,
            "home_is_mine": True, "detail": detail, "status": "ended" if res else "upcoming", "passe": passe, "modifiable": not (res or passe)}


NUIT, MATIN = dt.datetime(2026, 12, 30, 0, 11), dt.datetime(2026, 12, 30, 9, 30)
MIAMI = jeu("g0", "2026-12-30T00:15:00+00:00", "Miami Lightning")
SUIVANT = jeu("g1", "2026-12-31T18:00:00+00:00", "Oslo Owls")
SAISIE = [("2026-12-30T10:00:00+00:00", lignes())]


def bloc(jeux, releves, maintenant, mesure=None):
    return "\n".join(el.bloc(DECISION, "Huaraz Lamas", jeux, releves, mesure, maintenant, LIEN))


def joue(n, jour1=31, **k):
    return [jeu(f"j{i}", f"2027-01-{i + 1:02d}T18:00:00+00:00", "Oslo Owls", "W", True) for i in range(n)]


def regles():
    yield "saisie lue case par case", el.appliquee(lignes(), CASES) and not el.appliquee(lignes(False), CASES) and not el.appliquee(None, CASES)
    yield "saisie vue : heure du relevé", el.saisie_le(SAISIE, CASES) == dt.datetime(2026, 12, 30, 11, 0)
    yield "saisie défaite ensuite : plus en place", el.saisie_le(SAISIE + [("2026-12-31T10:00:00+00:00", lignes(False))], CASES) is None

    t = bloc([MIAMI, SUIVANT], [], NUIT)
    yield "00:11 : pas encore saisi, les trios, le lien", "Échange L3/L4 décidé le 29/12, pas encore saisi" in t and "Stepanova - Peralta - Jansone en L3" in t and LIEN in t
    yield "00:11 : prochain match où le saisir", "avant le 31/12 18:00 (match contre Oslo Owls à 19:00)" in t
    yield "00:11 : jamais pendant le verrou", "contre Miami Lightning, 30/12 01:15 : verrouillé à 00:15, ne change rien ensuite avant la fin du match (−30 %)" in t
    yield "00:11 : la page à exporter après la saisie", "exporte la page Lineups de Huaraz Lamas" in t
    t = bloc([{**MIAMI, "passe": True, "modifiable": False}, SUIVANT], [], MATIN)
    yield "09:30 : toujours là, avec le match suivant, sans le match passé", "pas encore saisi" in t and "avant le 31/12 18:00" in t and "Miami" not in t
    t = bloc([MIAMI], [], NUIT)
    yield "aucun match suivant en base : saisir après celui-ci et exporter le programme", "dès la fin du match" in t and "exporte le programme de Huaraz Lamas" in t
    t = bloc([MIAMI, SUIVANT], None, NUIT)
    yield "Lineups non lu : la ligne reste et le dit", "pas encore saisi" in t and "Lineups non lu à ce passage" in t

    t = bloc([MIAMI, SUIVANT], SAISIE, MATIN)
    yield "saisi : plus de rappel, 0 match sur 5", "pas encore saisi" not in t and "saisi le 30/12 11:00" in t and "0 match sur 5" in t
    avec = el.matchs_avec(joue(2) + [jeu("avant", "2026-12-30T08:00:00+00:00", "X", "L", True)], SAISIE, CASES)
    yield "un match compte si la lineup était en base avant son verrou", [j["game_id"] for j in avec] == ["j0", "j1"]
    juste = el.matchs_avec([jeu("tard", "2026-12-30T10:30:00+00:00", "X", "L", True)], SAISIE, CASES)
    yield "saisie moins d'une heure avant : le match ne compte pas", juste == []

    yield "constat : le pire de 4 trios, 3 fois sur 100 par hasard aux tirs", 0.03 < el.chance_du_pire([(38, 31), (40, 57), (86, 66), (67, 57)]) < 0.034
    yield "constat : aux buts, c'est le hasard", el.chance_du_pire([(5, 7), (7, 13), (9, 8), (9, 10)]) > 0.5
    yield "constat : le plan le dit", "3 fois sur 100" in t and "59 fois sur 100" in t and "40-57" in t

    A = (78, 88)
    yield "avant 5 matchs : aucun verdict", el.juger(A, (30, 10), 4, 5) == ("", 1)
    yield "5 matchs nettement meilleurs : garder", el.juger(A, (45, 25), 5, 5)[0] == "garder"
    yield "5 matchs nettement pires : annuler", el.juger(A, (20, 45), 5, 5)[0] == "annuler"
    v, encore = el.juger(A, (36, 38), 5, 5)
    yield "écart trop petit : pas assez clair, encore N matchs", v == "pas assez clair" and 1 <= encore <= 5
    yield "à 10 matchs on tranche toujours", el.juger(A, (72, 76), 10, 5)[0] == "garder" and el.juger(A, (66, 80), 10, 5)[0] == "annuler"

    m = {"matchs": 2, "L3": {"tirs": (9, 7), "buts": (1, 0)}, "L4": {"tirs": (4, 6), "buts": (0, 1)}}
    t = bloc(joue(2) + [SUIVANT], SAISIE, dt.datetime(2027, 1, 3, 9), m)
    yield "2 matchs sur 5, avec les chiffres de chaque trio", "2 matchs sur 5" in t and "| Stepanova - Peralta - Jansone | L4 → L3 | 38-31 | 5-7 | 9-7 | 1-0 |" in t
    m = {"matchs": 5, "L3": {"tirs": (30, 14), "buts": (3, 1)}, "L4": {"tirs": (15, 11), "buts": (2, 1)}}
    t = bloc(joue(5), SAISIE, dt.datetime(2027, 1, 7, 9), m)
    yield "5 matchs : verdict chiffré", "**Verdict : garder**" in t and "45-25" in t and "78-88" in t
    m = {"matchs": 5, "L3": {"tirs": (10, 25), "buts": (1, 4)}, "L4": {"tirs": (10, 20), "buts": (0, 1)}}
    t = bloc(joue(5), SAISIE, dt.datetime(2027, 1, 7, 9), m)
    yield "5 matchs : annuler dit quoi remettre", "**Verdict : annuler**" in t and "remets Tillmann - Bazarbaev - Hammer en L3" in t
    t = bloc(joue(3), SAISIE, dt.datetime(2027, 1, 7, 9), None)
    yield "matchs joués mais tirs non lus : dit", "3 matchs sur 5" in t and "tirs non lus à ce passage" in t


def reconstitution():
    """Le compte des trios vient de lignes_hockeynation, y compris pour le dernier match (aucun export Lineups après)."""
    t3 = [CASES[f"L3 {p}"] for p in ("LW", "C", "RW")]
    ev = lambda n, t, genre, **k: {"id": f"e{n}", "num": n, "time": t, "period": 1, "type": genre, **k}  # noqa: E731
    evs = [ev(1, 100, "Shot", shooter=t3[0], goalie="g"), ev(2, 300, "Shot", shooter="x", goalie="g"), ev(3, 303, "Hit", hitter=t3[1], victim="x")]
    nos = [{"id": v, "lastname": v, "skater": True} for l in lignes().values() for v in l.values()]
    r = el.mesurer([{"quand": "2027-01-01T18:00:00+00:00", "events": evs, "joueurs": nos}], SAISIE, CASES, me)
    yield "tirs pour et contre du trio monté en L3", r == {"matchs": 1, "L3": {"tirs": (1, 1), "buts": (0, 0)}, "L4": {"tirs": (0, 0), "buts": (0, 0)}}


def apres_le_verdict():
    """Un verdict est gardé dans lineup-decidee.json : il ne change plus d'un jour à l'autre, et la fiche suit."""
    m = {"matchs": 5, "L3": {"tirs": (10, 25), "buts": (1, 4)}, "L4": {"tirs": (10, 20), "buts": (0, 1)}}
    yield "verdict net : annuler ; trop tôt ou pas clair : rien à garder", el.definitif(DECISION, m) == "annuler" and el.definitif(DECISION, {**m, "matchs": 4}) is None \
        and el.definitif(DECISION, None) is None and el.definitif(DECISION, {"matchs": 5, "L3": {"tirs": (20, 21), "buts": (0, 0)}, "L4": {"tirs": (15, 16), "buts": (0, 0)}}) is None
    with tempfile.TemporaryDirectory() as d:
        f = Path(d) / "lineup-decidee.json"
        f.write_text(json.dumps({"HUA": DECISION, "PRO": {"date": "x"}}), encoding="utf-8")
        el.garder_verdict(f, "HUA", "annuler", dt.date(2027, 1, 7))
        el.garder_verdict(f, "HUA", "garder", dt.date(2027, 1, 8))
        ecrit = json.loads(f.read_text(encoding="utf-8"))
    yield "le premier verdict reste, le reste du fichier aussi", (ecrit["HUA"]["verdict"], ecrit["HUA"]["juge_le"], ecrit["PRO"]) == ("annuler", "2027-01-07", {"date": "x"})
    juge = lambda v, jour: "\n".join(el.bloc({**DECISION, "verdict": v, "juge_le": "2027-01-07"}, "Huaraz Lamas", joue(6), SAISIE, m, dt.datetime(2027, 1, jour, 9), LIEN))  # noqa: E731
    yield "le lendemain : le même verdict, en une ligne", "Jugé le 07/01 : annuler" in juge("annuler", 8) and "|" not in juge("annuler", 8)
    t = "\n".join(el.bloc({**DECISION, "verdict": "annuler", "juge_le": "2027-01-07", "motif": "rien de prouvé"}, "Huaraz Lamas", joue(6), [], None, dt.datetime(2027, 1, 7, 9), LIEN))
    yield "annulé avant saisie : le jour même, rien à saisir et le motif", "Ne le saisis pas" in t and "rien de prouvé" in t and "🟧" not in t
    yield "trois jours après : le bloc disparaît", juge("garder", 10) == ""
    yield "annulé : la fiche ne force plus l'échange ; gardé : elle le garde", hn.ft.active({**DECISION, "verdict": "annuler"}) is None \
        and hn.ft.active({**DECISION, "verdict": "garder"}) and hn.ft.active(DECISION) and hn.ft.active(None) is None


@contextlib.contextmanager
def decision_du_29_12():
    """Le plan lit cette décision au lieu de celle du dépôt."""
    garde = hn.ft.DECISIONS
    with tempfile.TemporaryDirectory() as d:
        hn.ft.DECISIONS = Path(d) / "lineup-decidee.json"
        hn.ft.DECISIONS.write_text(json.dumps({"HUA": DECISION}), encoding="utf-8")
        try:
            yield
        finally:
            hn.ft.DECISIONS = garde


def plan_simule():
    """Le plan du 30/12 à 00:11 et à 09:30."""
    vraie = hn.ft.lire_decision("HUA")
    yield "la décision du dépôt se lit, avec les noms des trios", vraie is None or {"date", "raison", "cases", "noms"} <= set(vraie)
    for heure, passe in ((NUIT, False), (MATIN, True)):
        d = th.modifier(th.charger_frais(), "jeux", lambda l: l.extend([{**MIAMI, "passe": passe, "modifiable": not passe}, SUIVANT]))
        d["maintenant"], d["pages"] = heure, {"HUA": {"titre": "Lineup Huaraz Lamas", "url": "https://claude.ai/artifact/x"}}
        with decision_du_29_12():
            hn.complements(d, heure.date(), {"saisies": (["captured_at", "lignes"], [])}, None)
        q = hn.plan_du_jour(d, heure.date(), [], "", dt.date(2026, 12, 28))["que_faire"]
        yield f"plan du 30/12 {heure:%H:%M} : l'échange est là, avec le lien et le prochain match", \
            "Échange L3/L4 décidé le 29/12, pas encore saisi" in q and "avant le 31/12 18:00" in q and "https://" in q.split("pas encore saisi")[1].split("\n")[0]
        yield f"plan du 30/12 {heure:%H:%M} : bloc titré, format commun", "### Huaraz Lamas : échange L3/L4" in q and th.forme.fautes_de(q, "hockeynation") == []


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    cas = [x for g in (regles, reconstitution, apres_le_verdict, plan_simule) for x in g()]
    for nom, ok in cas:
        print(("OK  " if ok else "ECHEC ") + nom)
    print(f"{sum(ok for _, ok in cas)}/{len(cas)}")
    sys.exit(0 if all(ok for _, ok in cas) else 1)

"""Tests de pipelines/avancement.py (point A, 15/12/2026), sans base : python -I pipelines/test_avancement.py

Rendu déterministe sur un jeu de données figé ; portes C, P, J, G, matchengine et niveau-1 sur des données construites ;
jamais un pourcentage sans preuve.
"""
import datetime as dt
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

JOUR = dt.date(2026, 12, 15)

ATTENDU = """# Avancement par jeu

Généré le 15/12/2026 à 09:30 (Paris) par `python -I pipelines/avancement.py` ; règles des portes : `docs/attentes/avancement.yaml`.
✅ porte passée, ❌ non passée ; chaque porte donne sa preuve. Score = portes passées sur 6.

| Jeu | Score | % | C | B | R | P | J | G |
|---|---|---|---|---|---|---|---|---|
| basketvibe | 2/6 | 33 % | ✅ | ❌ | ✅ | ❌ | ❌ | ❌ |
| hockeynation | 0/6 | 0 % | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ |

## basketvibe — 2/6 (33 %)

| Porte | | Preuve |
|---|---|---|
| C collecte fraîche | ✅ | bronze.raw_pages : dernière capture il y a 2 h ; une capture chacun des 7 jours du 08/12 au 14/12 |
| B base | ❌ | contrat_core.py : 1 contrôle ❌ (staff fraîcheur 51 j) |
| R règles et fiche | ✅ | 9 skills, 40 références ; docs/fiches/basketvibe/resume.md |
| P plan quotidien | ❌ | outputs/basketvibe/ du 08/12 au 14/12 : 4/7 que-faire ; base-indisponible le 10/12, 12/12, 14/12 |
| J jugé | ❌ | docs/jugements/basketvibe.yaml : aucun jour jugé |
| G gain en jeu | ❌ | kpi_hebdo.py, lundi 14/12 contre 16/11 : rang 8 → 8, force 54,7 → 55,1 (+0,4) |

## hockeynation — 0/6 (0 %)

| Porte | | Preuve |
|---|---|---|
| C collecte fraîche | ❌ | bronze.raw_pages : dernière capture il y a 30 h ; jours sans capture : 09/12 |
| B base | ❌ | contrat_core.py non lancé (--sans-contrat) |
| R règles et fiche | ❌ | docs/fiches/hockeynation/resume.md absent |
| P plan quotidien | ❌ | outputs/hockeynation/ du 08/12 au 14/12 : 0/7 que-faire |
| J jugé | ❌ | docs/jugements/hockeynation.yaml : aucun jour jugé |
| G gain en jeu | ❌ | non mesurable |

## Jeux lite (pipelines/jeux_lite.py etat)

Pas de score sur 6. Niveau 1 = captures, pages de règles et fiche.

| Jeu | Captures (dernière) | Pages de règles | Fiche | Niveau 1 | Prochaine action |
|---|---|---|---|---|---|
| hattrick | 0 | 0 | non | ❌ | installe le userscript |
| sokker | 12 (2026-12-14) | 3 | oui | ✅ | montre ta compo |
"""


def donnees_figees():
    p = lambda l, n, ok, preuve: {"lettre": l, "nom": n, "ok": ok, "preuve": preuve}  # noqa: E731
    return {
        "genere": "15/12/2026 à 09:30",
        "jeux": [
            {"jeu": "basketvibe", "portes": [
                p("C", "collecte fraîche", True, "bronze.raw_pages : dernière capture il y a 2 h ; une capture chacun des 7 jours du 08/12 au 14/12"),
                p("B", "base", False, "contrat_core.py : 1 contrôle ❌ (staff fraîcheur 51 j)"),
                p("R", "règles et fiche", True, "9 skills, 40 références ; docs/fiches/basketvibe/resume.md"),
                p("P", "plan quotidien", False, "outputs/basketvibe/ du 08/12 au 14/12 : 4/7 que-faire ; base-indisponible le 10/12, 12/12, 14/12"),
                p("J", "jugé", False, "docs/jugements/basketvibe.yaml : aucun jour jugé"),
                p("G", "gain en jeu", False, "kpi_hebdo.py, lundi 14/12 contre 16/11 : rang 8 → 8, force 54,7 → 55,1 (+0,4)"),
            ]},
            {"jeu": "hockeynation", "portes": [
                p("C", "collecte fraîche", False, "bronze.raw_pages : dernière capture il y a 30 h ; jours sans capture : 09/12"),
                p("B", "base", False, "contrat_core.py non lancé (--sans-contrat)"),
                p("R", "règles et fiche", False, "docs/fiches/hockeynation/resume.md absent"),
                p("P", "plan quotidien", False, "outputs/hockeynation/ du 08/12 au 14/12 : 0/7 que-faire"),
                p("J", "jugé", False, "docs/jugements/hockeynation.yaml : aucun jour jugé"),
                p("G", "gain en jeu", False, "non mesurable"),
            ]},
        ],
        "lite": [
            {"slug": "hattrick", "captures": 0, "derniere": None, "regles": 0, "fiche": False, "action": "installe le userscript"},
            {"slug": "sokker", "captures": 12, "derniere": "2026-12-14", "regles": 3, "fiche": True, "action": "montre ta compo"},
        ],
    }


def cas_rendu(av):
    yield "rendu : déterministe sur un jeu de données figé (texte attendu exact)", av.rendre(donnees_figees()) == ATTENDU
    yield "rendu : deux appels, même texte", av.rendre(donnees_figees()) == av.rendre(donnees_figees())
    d = donnees_figees()
    d["jeux"][0]["portes"][1]["preuve"] = ""
    try:
        av.rendre(d)
        refuse = False
    except ValueError:
        refuse = True
    yield "rendu : jamais un pourcentage sans preuve (preuve vide → refus)", refuse


def cas_plan(av, racine: Path):
    base = racine / "outputs" / "basketvibe"
    base.mkdir(parents=True)
    for k in range(1, 8):
        (base / f"que-faire-{JOUR - dt.timedelta(days=k):%Y-%m-%d}.md").write_text("x", encoding="utf-8")
    ok, preuve = av.porte_plan(base, JOUR)
    yield "P : 7 que-faire du 08/12 au 14/12, aucun base-indisponible → passée", ok and "du 08/12 au 14/12 : 7/7" in preuve
    (base / "base-indisponible-2026-12-12.md").write_text("x", encoding="utf-8")
    ok, preuve = av.porte_plan(base, JOUR)
    yield "P : un base-indisponible dans les 7 jours → non passée, jour cité", not ok and "12/12" in preuve
    (base / "base-indisponible-2026-12-12.md").unlink()
    (base / "que-faire-2026-12-15.md").write_text("x", encoding="utf-8")
    ok, preuve = av.porte_plan(base, JOUR)
    yield "P : le que-faire du jour existe → fenêtre du 09/12 au 15/12", ok and "du 09/12 au 15/12" in preuve
    (base / "que-faire-2026-12-11.md").unlink()
    ok, preuve = av.porte_plan(base, JOUR)
    yield "P : un jour sans que-faire → non passée, jour cité", not ok and "11/12" in preuve


def cas_collecte(av):
    jours = {JOUR - dt.timedelta(days=k) for k in range(0, 8)}
    ok, preuve = av.porte_collecte({"age_h": 2.0, "jours": jours}, JOUR)
    yield "C : capture de 2 h et 7 jours pleins → passée", ok and "2 h" in preuve
    ok, preuve = av.porte_collecte({"age_h": 30.0, "jours": jours}, JOUR)
    yield "C : dernière capture de 30 h → non passée", not ok and "30 h" in preuve
    ok, preuve = av.porte_collecte({"age_h": 2.0, "jours": jours - {dt.date(2026, 12, 10)}}, JOUR)
    yield "C : un trou le 10/12 → non passée, jour cité", not ok and "10/12" in preuve
    ok, preuve = av.porte_collecte(None, JOUR)
    yield "C : aucune capture → non passée avec sa preuve", not ok and preuve
    ok, preuve = av.porte_collecte({"age_h": 2.0, "jours": jours}, JOUR, rythme="quotidien")
    yield "C quotidien : la preuve affiche le rythme", ok and "rythme quotidien" in preuve
    une = {JOUR - dt.timedelta(days=5)}
    ok, preuve = av.porte_collecte({"age_h": 120.0, "jours": une}, JOUR, rythme="hebdomadaire")
    yield "C hebdomadaire : une capture il y a 5 j, jours sans capture → passée, rythme affiché", \
        ok and "rythme hebdomadaire" in preuve and "5 j" in preuve
    ok, preuve = av.porte_collecte({"age_h": 170.0, "jours": set()}, JOUR, rythme="hebdomadaire")
    yield "C hebdomadaire : dernière capture il y a 7 j → non passée", not ok and "rythme hebdomadaire" in preuve
    ok, preuve = av.porte_collecte({"age_h": 120.0, "jours": une}, JOUR, rythme="quotidien")
    yield "C quotidien : la même capture de 5 j → non passée", not ok
    conf = av.charger_conf()
    r = conf["portes"]["C"]["rythme"]
    yield "C : rythme de avancement.yaml (quotidien BV/HN, hebdomadaire les 4 autres)", \
        r == {"basketvibe": "quotidien", "hockeynation": "quotidien", "hardwood": "hebdomadaire",
              "derbymanager": "hebdomadaire", "teamsoccer": "hebdomadaire", "sixzeroleague": "hebdomadaire"}


def cas_gain(av):
    # Valeurs réelles : 16/11 (outputs/basketvibe/kpi-hebdo.md) ; 07/12 et 14/12 (preuve G de docs/avancement.md du 15/12).
    def lignes_reelles():
        return [{"lundi": "2026-12-14", "rank": 6, "force_moy": 55.8, "n": 7, "solde": 1992400, "capacite_invest": 1000000},
                {"lundi": "2026-12-07", "rank": 7, "force_moy": 55.5, "n": 7, "solde": 2000373, "capacite_invest": 1000000},
                {"lundi": "2026-11-30", "rank": 8, "force_moy": 54.9, "n": 7, "solde": 1727359, "capacite_invest": 1304149},
                {"lundi": "2026-11-23", "rank": 8, "force_moy": 52.5, "n": 7, "solde": 1455968, "capacite_invest": 1039393},
                {"lundi": "2026-11-16", "rank": 8, "force_moy": 54.7, "n": 7, "solde": 1494431, "capacite_invest": 1039806}]
    lignes = lignes_reelles()
    ok, preuve = av.porte_gain("basketvibe", lignes)
    yield "G réel : 16/11 → 14/12, rang 8 → 6 malgré un solde en baisse sur la semaine → passée", \
        ok and "14/12 contre 16/11" in preuve and "8 → 6" in preuve
    lignes = lignes_reelles()
    lignes[0].update(rank=8, force_moy=55.2)
    ok, preuve = av.porte_gain("basketvibe", lignes)
    yield "G : rang et force stables sur 4 lundis (8 → 8, +0,5) → non passée", not ok and "8 → 8" in preuve
    lignes[0].update(force_moy=55.7)
    yield "G : rang stable, force +1,0 → passée", av.porte_gain("basketvibe", lignes)[0]
    lignes = lignes_reelles()
    lignes[0]["capacite_invest"] = -5000
    ok, preuve = av.porte_gain("basketvibe", lignes)
    yield "G : rang gagné mais capacité d'investissement négative → non passée", not ok and "négative" in preuve
    lignes = lignes_reelles()
    lignes[0].update(rank=8, n=5)
    yield "G : rang stable, force illisible → non passée", not av.porte_gain("basketvibe", lignes)[0]
    ok, preuve = av.porte_gain("basketvibe", lignes_reelles()[:2])
    yield "G : lundi de 4 semaines avant absent → non passée avec sa preuve", not ok and "16/11" in preuve
    yield "G : autre jeu → non mesurable", av.porte_gain("hockeynation", None) == (False, "non mesurable")


def cas_matchengine(av):
    ids = ["E1", "E5"]
    ok, preuve = av.porte_matchengine({}, ids, Path("."))
    yield "matchengine : aucun verdict → fermée, expériences citées", not ok and "E1" in preuve and "E5" in preuve
    v = {"E1": {"verdict": "aucun effet", "n": 4, "source": "pipelines/avancement.py"},
         "E5": {"verdict": "Middle", "n": 3, "source": "pipelines/avancement.py"}}
    racine = Path(__file__).resolve().parent.parent
    yield "matchengine : un verdict, un n et une source par expérience → ouverte", av.porte_matchengine(v, ids, racine)[0]
    v["E5"]["n"] = None
    yield "matchengine : un n manquant → fermée", not av.porte_matchengine(v, ids, racine)[0]


def cas_lite(av):
    yield "lite : captures, règles et fiche → niveau 1", av.niveau_1_lite({"captures": 3, "regles": 1, "fiche": True})
    yield "lite : sans fiche → pas niveau 1", not av.niveau_1_lite({"captures": 3, "regles": 1, "fiche": False})


def main():
    try:
        import avancement as av
    except ImportError as e:
        print(f"ECHEC  pipelines/avancement.py importable ({e})")
        print("0/1")
        return 1
    with tempfile.TemporaryDirectory() as d:
        jeux = list(cas_rendu(av)) + list(cas_plan(av, Path(d))) + list(cas_collecte(av)) + list(cas_gain(av)) \
            + list(cas_matchengine(av)) + list(cas_lite(av))
    echecs = 0
    for nom, ok in jeux:
        echecs += not ok
        print(("OK " if ok else "ECHEC "), nom)
    print(f"{len(jeux) - echecs}/{len(jeux)}")
    return 1 if echecs else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())

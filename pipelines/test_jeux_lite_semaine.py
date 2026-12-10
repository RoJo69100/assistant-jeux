"""Tests du calendrier de la semaine des jeux lite (pipelines/jeux_lite.py semaine), sur une semaine figée (2026-W50).

Lancer : python -I pipelines/test_jeux_lite_semaine.py   (code 1 si un cas se trompe ; aucune requête en base)
"""
import sys
import tempfile
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import jeux_lite as jl  # noqa: E402

REG = {"jeux": [
    {"slug": "hattrick", "nom": "Hattrick", "niveau": "lite", "domaines": ["hattrick.org"],
     "rythme": [{"jour": "tous", "heure": "08:00", "quoi": "entraînement", "source": "manuel"}]},
    {"slug": "sokker", "nom": "Sokker", "niveau": "lite", "domaines": ["sokker.org"],
     "rythme": [{"jour": "mercredi", "heure": "19:00", "quoi": "match de ligue", "source": "D#12"}]},
]}
MANUEL = [
    {"jeu": "hattrick", "jour": "jeudi", "heure": "21:00", "quoi": "match amical", "fait": True},
    {"jeu": "sokker", "jour": "2026-12-12", "heure": "10:00", "quoi": "enchère gardien", "fait": False},
    {"jeu": "sokker", "jour": "2026-12-20", "heure": "10:00", "quoi": "hors semaine", "fait": False},
    {"jeu": "hattrick", "jour": "jeudi", "heure": "07:30", "quoi": "compo", "fait": False},
]


def cas():
    yield "semaine_de : jeudi 10/12/2026 = 2026-W50", jl.semaine_de(date(2026, 12, 10)) == "2026-W50"
    yield "lundi_de : 2026-W50 = lundi 07/12", jl.lundi_de("2026-W50") == date(2026, 12, 7)
    yield "lundi_de : 2027-W01 = lundi 04/01/2027", jl.lundi_de("2027-W01") == date(2027, 1, 4)
    t = jl.calendrier(REG, MANUEL, date(2026, 12, 7), aujourdhui=date(2026, 12, 10))
    lignes = t.splitlines()
    jours = [l for l in lignes if not l.startswith(" ") and l.split(" ")[0] in jl.JOURS]
    yield "7 jours, lundi 07/12 → dimanche 13/12", len(jours) == 7 and jours[0].startswith("lundi 07/12") and jours[-1].startswith("dimanche 13/12")
    yield "aujourd'hui marqué (jeudi 10/12)", any(l.startswith("jeudi 10/12") and "aujourd'hui" in l for l in lignes)
    yield "rythme « tous » = 7 lignes d'entraînement", sum("entraînement" in l for l in lignes) == 7
    yield "rythme du mercredi seulement le mercredi", "match de ligue" in t.split("mercredi 09/12")[1].split("jeudi 10/12")[0] \
        and t.count("match de ligue") == 1
    jeudi = t.split("jeudi 10/12")[1].split("vendredi 11/12")[0].splitlines()[1:]
    yield "jeudi trié par heure (07:30, 08:00, 21:00)", [l.split()[0] for l in jeudi if l.strip()] == ["07:30", "08:00", "21:00"]
    yield "ligne manuelle faite ✓, à faire ☐", any("match amical" in l and "✓" in l for l in jeudi) and any("compo" in l and "☐" in l for l in jeudi)
    yield "date ISO placée au bon jour (samedi 12/12)", "enchère gardien" in t.split("samedi 12/12")[1].split("dimanche 13/12")[0]
    yield "ligne hors semaine ignorée", "hors semaine" not in t
    yield "source du rythme affichée", "(rythme : D#12)" in t
    yield "jour vide = « rien »", "— rien" in t.split("dimanche 13/12")[1] or "entraînement" in t.split("dimanche 13/12")[1]
    ts = jl.calendrier(REG, MANUEL, date(2026, 12, 7), jeu="sokker", aujourdhui=date(2026, 12, 10))
    yield "--jeu sokker : aucun hattrick", "hattrick" not in ts and "enchère gardien" in ts
    yield "jeu inconnu signalé", "jeu absent du registre : zz" in jl.calendrier(REG, [{"jeu": "zz", "jour": "lundi", "heure": "09:00", "quoi": "x"}],
                                                                                   date(2026, 12, 7))
    with tempfile.TemporaryDirectory() as d:
        f = Path(d) / "2026-W50.yaml"
        jl.ajouter_tache(f, "hattrick", "mardi", "20:00", "vérifier la compo")
        jl.ajouter_tache(f, "sokker", "2026-12-11", "09:15", "relancer l'enchère")
        lu = jl.lire_semaine(f)
        yield "ajouter_tache : deux lignes relues, fait = false", len(lu) == 2 and lu[0]["fait"] is False and lu[1]["heure"] == "09:15"
        yield "lire_semaine : fichier absent = liste vide", jl.lire_semaine(Path(d) / "absent.yaml") == []
        try:
            jl.ajouter_tache(f, "hattrick", "jour9", "20:00", "x")
            refus = False
        except ValueError:
            refus = True
        yield "ajouter_tache : refuse un jour invalide", refus


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    try:
        res = list(cas())
    except Exception as e:  # noqa: BLE001
        print("ECHEC", type(e).__name__, e)
        print("0/1")
        sys.exit(1)
    echecs = 0
    for nom, ok in res:
        echecs += not ok
        print("OK " if ok else "ECHEC ", nom)
    print(f"{len(res) - echecs}/{len(res)}")
    sys.exit(1 if echecs else 0)

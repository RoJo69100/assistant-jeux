"""Test de pipelines/kpi_hebdo.py sur données figées (sans réseau ni base). Lancer : python pipelines/test_kpi_hebdo.py"""
import importlib.util
import sys
from pathlib import Path

DOSSIER = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("kpi_hebdo", DOSSIER / "kpi_hebdo.py")
kpi = importlib.util.module_from_spec(spec)
spec.loader.exec_module(kpi)

COLS = ["lundi", "rank", "played", "rang_capture", "force_moy", "n", "force_capture", "dernier_match",
        "capacite_invest", "solde", "fin_capture"]
LIGNES = [
    ["2026-11-16", 8, 5, "2026-11-13", 54.7, 7, "2026-11-16", "2026-11-14", 585181, 1494431, "2026-11-13"],
    ["2026-11-09", 7, 3, "2026-11-08", 54.5, 7, "2026-11-09", "2026-11-07", 50931, 960181, "2026-11-08"],
    ["2026-11-02", 2, 0, "2026-11-01", 51.6, 7, "2026-11-02", "2026-10-26", -113768, 849006, "2026-11-01"],
]


def cas():
    s = kpi.calculer(COLS, LIGNES)
    yield "une ligne par lundi, le plus ancien sert de référence (2 lignes pour 3 lundis)", [x["lundi"] for x in s] == ["2026-11-16", "2026-11-09"]
    yield "rang : ▼1 place perdue (7 → 8)", s[0]["rang"] == "8 (▼1)"
    yield "rang : ▼5 places perdues (2 → 7)", s[1]["rang"] == "7 (▼5)"
    yield "force : +0,2 (54,7 contre 54,5)", s[0]["force"] == "54,7 (+0,2)"
    yield "force : +2,9 (54,5 contre 51,6)", s[1]["force"] == "54,5 (+2,9)"
    yield "trésorerie : capacité +534 250, solde +534 250", s[0]["capacite"] == "585 181 (+534 250)" and s[0]["solde"] == "1 494 431 (+534 250)"
    yield "capacité négative avec signe moins typographique", kpi.calculer(COLS, [LIGNES[2], LIGNES[1]]) and \
        kpi.calculer(COLS, [LIGNES[1], LIGNES[2]])[0]["capacite"] == "50 931 (+164 699)"
    yield "gain de places : ▲", kpi._cellule_rang(5, 7) == "5 (▲2)" and kpi._cellule_rang(7, 7) == "7 (=)"
    manque = [["2026-11-16", None, None, None, 54.7, 6, None, None, None, None, None], LIGNES[1]]
    m = kpi.calculer(COLS, manque)[0]
    yield "valeurs absentes ou moins de 7 joueurs : « illisible », rien de remplacé", \
        [m["rang"], m["force"], m["capacite"], m["solde"]] == ["illisible"] * 4
    r = kpi.rendre(s, "04/12/2026")
    yield "rendu : définition, en-tête et 2 lignes de données, 16/11 en premier", \
        "Force = PS moyen" in r and r.count("\n| ") == 3 and r.index("| 16/11") < r.index("| 09/11")
    yield "mêmes données, même rendu", r == kpi.rendre(kpi.calculer(COLS, LIGNES), "04/12/2026")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    echecs = 0
    jeux = list(cas())
    for nom, ok in jeux:
        echecs += not ok
        print(("OK " if ok else "ECHEC "), nom)
    print(f"{len(jeux) - echecs}/{len(jeux)}")
    sys.exit(1 if echecs else 0)

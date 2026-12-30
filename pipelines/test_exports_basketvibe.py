"""30/12 (utilisateur : « épuré et simple à lire ») : les demandes d'export des moteurs, dites en une page et une raison.

  python -I pipelines/test_exports_basketvibe.py   (sans base ; code 1 si un cas se trompe)
"""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import exports_basketvibe as eb  # noqa: E402

NUIT = [("🟥", "le Marché (toutes les pages) : export de 23 h (capture du 29/12 10:27), seuil 6 h"),
        ("🟧", "la page du match : l'amical contre Bologna Ravens (30/12 08:00), après le match"),
        ("🟧", "les 9 derniers matchs de ligue de Itatttt pas encore en base, notre adversaire du 02/01 : onglet Details de chaque match"),
        ("🟩", "la page Personnel — export de 169 h"),
        ("🟩", "l'historique global des transferts : export de 30 h")]


def cas():
    l = eb.liste(NUIT)
    yield "la liste de la nuit : trois pages, le Marché en dernier, le reste quand il a le temps", \
        [x[0] for x in l] == ["Amical contre Bologna Ravens, quand il est fini", "Les 9 derniers matchs de ligue de Itatttt, onglet Details",
                              "Marché, toutes les pages", "Personnel", "Historique global des transferts"], l
    yield "la raison en quelques mots", l[0][1] == "il se joue ce matin à 08:00 : le résultat et le test" and l[1][1] == "notre adversaire du 2 janvier", l
    yield "jamais un âge en heures, un seuil ni un nom de porte", not any(re.search(r"seuil|export de|\d+ h\b|gold\.|capture du", " ".join(map(str, x))) for x in l), l
    deux = eb.liste([("🟧", "la page du match : le match de ligue contre Wrzos (30/12 20:00), tous les onglets, tactique comprise — résultat et analyse"),
                     ("🟧", "exporte la page du match de ligue contre Wrzos (30/12 20:00)")])
    yield "deux moteurs qui demandent la même page : une seule ligne", len(deux) == 1 and deux[0][0] == "Match de ligue contre Wrzos, tous les onglets", deux
    yield "déjà exporté : la date du dernier export, en clair", eb.clair("la page Finances : export de 30 h (capture du 29/12 09:12)")[:2] == ("Finances", "dernier export le 29 décembre à 09:12"), ""
    inconnue = eb.clair("exporte la page Trophées : pour voir les bonus")
    yield "une phrase jamais vue reste lisible, jamais perdue", inconnue[0] == "Page Trophées" and inconnue[1] == "pour voir les bonus", inconnue


def main() -> int:
    ko = n = 0
    for nom, ok, detail in cas():
        n, ko = n + 1, ko + (not ok)
        print("OK   " if ok else "ECHEC", nom, "" if ok else f": {str(detail)[:900]}")
    print(f"{n - ko}/{n}")
    return 1 if ko else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())

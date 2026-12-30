"""Fiche Six Zero League (Markdown) → page à publier, cases à changer en rouge (u 29/12 : « une fiche comme teamsoccer »).

  python -I pipelines/fiche_html_sixzeroleague.py --publiee <url>     note l'adresse de la page publiée

Même rendu et même règle de lien que fiche_html_teamsoccer.py. Test : pipelines/test_fiche_html_sixzeroleague.py.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fiche_html_teamsoccer as commun  # noqa: E402
import fiche_onglets  # noqa: E402

BASE = Path(__file__).resolve().parent.parent / "outputs" / "sixzeroleague"
DESCRIPTION = ("Fiche de saisie pour un jeu de gestion de handball : composition, tactique, entraînement, installations et "
               "marché en tableaux, cases à changer en rouge.")
publiee_commun = commun.publiee
# u 30/12 : les onglets en haut, comme Hockey Nation
MENU = (("À faire", "À faire"), ("Prochains matchs", "Matchs"), ("Tactique", "Tactique"), ("Les sept", "Équipe"),
        ("Entraînement", "Entraînement"), ("Transferts", "Transferts"), ("Infrastructure", "Infra"), ("Finances", "Finances"),
        ("Étude", "Étude"), ("Calendrier", "Calendrier"), ("Exports", "Exports"))


def page(texte: str) -> tuple:
    return fiche_onglets.page(texte, "Fiche Six Zero League", DESCRIPTION, MENU)


def ecrire(texte: str, base=BASE) -> tuple:
    return commun.ecrire(texte, base, page, "fiche_html_sixzeroleague.py")


def publiee(url: str, base=BASE) -> str:
    return publiee_commun(url, base)


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "--publiee":
        sys.stdout.reconfigure(encoding="utf-8")
        print(publiee(sys.argv[2]))
    else:
        sys.exit(__doc__)

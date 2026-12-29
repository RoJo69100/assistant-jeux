"""Fiche Tennis Web Manager (Markdown) → page à publier, cases du tour à saisir en rouge.

  python -I pipelines/fiche_html_tenniswebmanager.py --publiee <url>     note l'adresse de la page publiée

Même rendu et même règle de lien que fiche_html_teamsoccer.py. Test : pipelines/test_aujourdhui_tenniswebmanager.py.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fiche_html_teamsoccer as commun  # noqa: E402

BASE = Path(__file__).resolve().parent.parent / "outputs" / "tenniswebmanager"
DESCRIPTION = ("Programme semaine par semaine pour un jeu de gestion de tennis : entraînement, repos, tournois, style, mise, forme, "
               "mental et énergie prévus pour deux joueurs, en tableaux, cases à saisir en rouge.")


def page(texte: str) -> tuple:
    return commun.page(texte, "Programme Tennis Web Manager", DESCRIPTION)


def ecrire(texte: str, base=BASE) -> tuple:
    return commun.ecrire(texte, base, page, "fiche_html_tenniswebmanager.py")


def publiee(url: str, base=BASE) -> str:
    return commun.publiee(url, base)


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "--publiee":
        sys.stdout.reconfigure(encoding="utf-8")
        print(publiee(sys.argv[2]))
    else:
        sys.exit(__doc__)

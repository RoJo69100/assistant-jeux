"""Fiche Hardwood (Markdown) → page à publier, cases à changer en rouge (u 30/12 : « qu'elle fasse comme sixzero et apres des cases rouges
quand on change »).

  python -I pipelines/fiche_html_hardwood.py --publiee <url>     note l'adresse de la page publiée

Même rendu et même règle de lien que fiche_html_teamsoccer.py. Test : pipelines/test_fiche_html_hardwood.py.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fiche_html_teamsoccer as commun  # noqa: E402

BASE = Path(__file__).resolve().parent.parent / "outputs" / "hardwood"
DESCRIPTION = ("Fiche de saisie pour un jeu de gestion de basket universitaire : depth chart, tactique, mi-temps, entraînement et recrutement "
               "en tableaux, cases à changer en rouge.")


def page(texte: str) -> tuple:
    return commun.page(texte, "Fiche Hardwood", DESCRIPTION)


def ecrire(texte: str, base=BASE) -> tuple:
    return commun.ecrire(texte, base, page, "fiche_html_hardwood.py")


def publiee(url: str, base=BASE) -> str:
    return commun.publiee(url, base)


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "--publiee":
        sys.stdout.reconfigure(encoding="utf-8")
        print(publiee(sys.argv[2]))
    else:
        sys.exit(__doc__)

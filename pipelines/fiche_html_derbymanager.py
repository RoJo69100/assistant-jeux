"""Fiche Derby Manager (Markdown) → page à publier, cases à changer en rouge. Même rendu et même règle de lien que fiche_html_teamsoccer.py.

  python -I pipelines/fiche_html_derbymanager.py --publiee <url>     note l'adresse de la page publiée
Test : pipelines/test_fiche_html_derbymanager.py.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fiche_html_teamsoccer as commun  # noqa: E402

BASE = Path(__file__).resolve().parent.parent / "outputs" / "derbymanager"
DESCRIPTION = "Fiche de saisie Derby Manager : composition, remplaçants, coups de pied arrêtés, réglages et entraînement, cases à changer en rouge."


def page(texte: str) -> tuple:
    return commun.page(texte, titre="Fiche Derby Manager", description=DESCRIPTION)


def ecrire(texte: str, base=BASE) -> tuple:
    return commun.ecrire(texte, base, rendu=page, script="fiche_html_derbymanager.py")


def publiee(url: str, base=BASE) -> str:
    return commun.publiee(url, base)


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "--publiee":
        sys.stdout.reconfigure(encoding="utf-8")
        print(publiee(sys.argv[2]))
    else:
        sys.exit(__doc__)

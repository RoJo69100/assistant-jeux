"""Fiche Hardwood (Markdown) → page à publier, cases à changer en rouge (u 30/12 : « qu'elle fasse comme sixzero et apres des cases rouges
quand on change »).

  python -I pipelines/fiche_html_hardwood.py --publiee <url>     note l'adresse de la page publiée

Même rendu et même règle de lien que fiche_html_teamsoccer.py. Test : pipelines/test_fiche_html_hardwood.py.
"""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fiche_html_teamsoccer as commun  # noqa: E402

BASE = Path(__file__).resolve().parent.parent / "outputs" / "hardwood"
DESCRIPTION = ("Fiche de saisie pour un jeu de gestion de basket universitaire : depth chart, tactique, mi-temps, entraînement et recrutement "
               "en tableaux, cases à changer en rouge.")


# u 30/12 : « prends exemple sur hockeynation avec les onglets en hauts » : (début du titre de partie, onglet)
MENU = (("À faire", "À faire"), ("Depth Chart", "Composition"), ("Game Tactics", "Tactique"), ("Game Management", "Gestion"),
        ("Entraînement", "Entraînement"), ("Recrutement", "Recrutement"), ("Coachs", "Coachs"), ("Calendrier", "Calendrier"))
CSS = ("section{scroll-margin-top:8px}nav{display:flex;flex-wrap:wrap;gap:6px;margin:12px 0}"
       "nav a{padding:4px 10px;border:1px solid var(--line);border-radius:4px;background:var(--card);color:inherit;text-decoration:none}")


def page(texte: str) -> tuple:
    """(page HTML, nombre de cases en rouge) : le rendu commun, puis un menu en haut et une section par onglet. Une partie dont le titre
    n'ouvre pas d'onglet reste dans celui d'avant."""
    brut, n = commun.page(texte, "Fiche Hardwood", DESCRIPTION, css=CSS)
    corps, fin = brut.rsplit("</main>", 1)
    tete, *parties = re.split(r"(?=<h2[ >])", corps)
    groupes = []
    for partie in parties:
        titre = re.sub(r"<[^>]+>", "", partie.split("</h2>")[0])
        nom = next((onglet for debut, onglet in MENU if titre.startswith(debut)), None)
        if not groupes or (nom and nom != groupes[-1][0]):
            groupes.append((nom or MENU[0][1], []))
        groupes[-1][1].append(partie)
    nav = "<nav>" + "".join(f'<a href="#o{i}">{nom}</a>' for i, (nom, _) in enumerate(groupes)) + "</nav>\n"
    sections = "".join(f'<section id="o{i}">{"".join(p)}</section>\n' for i, (_, p) in enumerate(groupes))
    return f"{tete}{nav}{sections}</main>{fin}", n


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

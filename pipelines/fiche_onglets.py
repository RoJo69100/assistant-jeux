"""Onglets en haut d'une page de fiche, rendu commun (u 30/12 : « prends exemple sur hockeynation avec les onglets en haut […] et
rajoute-le au format global quand on rajoute un jeu »). Toute fiche d'un nouveau jeu passe par page() : pipelines/nouveau_jeu.py l'exige.

menu = ((début du titre « ## … », nom de l'onglet), …) ; une partie absente du menu reste sous la précédente. Sans menu : un onglet par
partie, nommé par le début de son titre. Test : pipelines/test_fiche_onglets.py.
"""
import html
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fiche_html_teamsoccer as commun  # noqa: E402

CSS = ("nav{display:flex;flex-wrap:wrap;gap:6px;margin:12px 0}nav a{padding:4px 10px;border:1px solid var(--line);border-radius:4px;"
       "background:var(--card);color:inherit;text-decoration:none}h2{scroll-margin-top:8px}")
FIN = "\n</main></body></html>\n"


def onglets(page_html: str, menu=None) -> str:
    """Une section par titre « h2 » et, au-dessus, le menu qui y mène."""
    tete, *parts = page_html.split("<h2")
    if not parts:
        return page_html
    parts[-1] = parts[-1].removesuffix(FIN)
    liens, sections = [], []
    for i, part in enumerate(parts):
        titre = html.unescape(re.sub(r"<[^>]+>", "", part.split(">", 1)[1].split("</h2>")[0]))
        nom = next((n for debut, n in menu if titre.startswith(debut)), None) if menu else re.split(r" [(:]| contre ", titre)[0]
        if nom and nom not in [n for _, n in liens]:
            liens.append((i, nom))
        sections.append(f'<section id="p{i}"><h2{part}</section>')
    nav = "<nav>" + "".join(f'<a href="#p{i}">{html.escape(n, quote=False)}</a>' for i, n in liens) + "</nav>\n"
    return tete + nav + "\n".join(sections) + FIN


def page(texte: str, titre: str, description: str, menu=None, css: str = "") -> tuple:
    """(page HTML à onglets, nombre de cases en rouge) : le rendu commun des fiches, puis le menu."""
    brut, n = commun.page(texte, titre, description, css=CSS + css)
    return onglets(brut, menu), n

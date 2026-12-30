"""Fiche Team Soccer (Markdown) → page à publier, cases à changer en rouge (u 28/12 : « une fiche avec tous les changements »).

  python -I pipelines/fiche_html_teamsoccer.py --publiee <url>     note l'adresse de la page publiée

La commande aujourdhui_teamsoccer.py écrit outputs/teamsoccer/pages/fiche.html ; la session la publie (outil Artifact, toujours
la même adresse) ; le lien n'est cité que si la page en ligne montre la fiche actuelle (empreinte).
Test : pipelines/test_fiche_html_teamsoccer.py.
"""
import hashlib
import html
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from fiche_html_hockeynation import CSS, inline  # noqa: E402

BASE = Path(__file__).resolve().parent.parent / "outputs" / "teamsoccer"
REGISTRE = "page.json"  # {url, empreinte}
CSS_CASES = CSS + "td.chg{background:var(--chg-bg);color:var(--chg-fg);font-weight:600}td.vide{background:#fff}" + "".join(
    # u 29/12 : « bleu pour la coupe, jaune pour les amicaux et vert pour la ligue » (titre et en-tête du tableau)
    f".{c} h2,h2.{c}{{border-left:10px solid {trait};padding-left:8px;background:{fond};color:#101418;border-radius:4px}}"
    f".{c} th{{background:{fond};color:#101418;border-color:{trait}}}"
    for c, trait, fond in (("ligue", "#2e7d32", "#c8e6c9"), ("coupe", "#1565c0", "#bbdefb"), ("consolation", "#6a1b9a", "#e1bee7"), ("amical", "#f9a825", "#fff3b0")))


def competition(titre: str) -> str | None:
    """Classe de couleur d'une section de match, d'après son titre."""
    if "– Amical" in titre or "(amical" in titre:
        return "amical"
    return next((c for c in ("consolation", "coupe", "ligue") if f"({c}," in titre), None)


DESCRIPTION = ("Fiche de saisie pour un jeu de gestion de football : compositions, consignes, banc et entraînement en "
               "tableaux, cases à changer en rouge.")


def page(texte: str, titre: str = "Fiche Team Soccer", description: str = DESCRIPTION, classe=competition, css: str = "") -> tuple:
    """(page HTML, nombre de cases en rouge). `classe` : titre « ## … » -> nom de couleur ou None (`css` ajoute les couleurs propres au jeu).
    Dans une case : 🔁 = à changer (rouge), ⬜ = pas encore connu (blanche)."""
    lignes, out, i, n, comp = texte.splitlines(), [], 0, 0, None
    while i < len(lignes):
        l = lignes[i]
        if l.startswith("|"):
            bloc = []
            while i < len(lignes) and lignes[i].startswith("|"):
                bloc.append([c.strip() for c in lignes[i].strip("|").split("|")])
                i += 1
            out.append(f'<div class="tw {comp or ""}"><table><thead><tr>' + "".join(f"<th>{inline(c)}</th>" for c in bloc[0]) + "</tr></thead><tbody>")
            for cases in bloc[2:]:
                tds = ""
                for c in cases:
                    rouge = "🔁" in c
                    n += rouge
                    cls = ' class="chg"' if rouge else ' class="vide"' if "⬜" in c else ""
                    tds += f"<td{cls}>{inline(re.sub('[🔁⬜]', '', c).strip()).replace('&lt;br&gt;', '<br>')}</td>"
                out.append(f"<tr>{tds}</tr>")
            out.append("</tbody></table></div>")
            continue
        if l.startswith("# "):
            out.append(f"<h1>{inline(l[2:])}</h1>")
        elif l.startswith("## "):
            comp = classe(l)
            out.append(f'<h2 class="{comp}">{inline(l[3:])}</h2>' if comp else f"<h2>{inline(l[3:])}</h2>")
        elif l.strip():
            out.append(f"<p>{inline(l.replace('(🔁 ici)', ''))}</p>")
        i += 1
    titre = html.escape(titre)
    legende = f"En rouge : {n} cases à changer" if n else "Rien à changer"
    return (f'<!DOCTYPE html>\n<html lang="fr"><head><meta charset="utf-8">\n<title>{titre}</title>\n'
            f'<meta name="claude:search" content="{html.escape(description)}">\n'
            f'<meta name="viewport" content="width=device-width,initial-scale=1"><style>{CSS_CASES}{css}</style></head>\n'
            f'<body><main><p class="legend">{legende}</p>\n' + "\n".join(out) + "\n</main></body></html>\n"), n


# u 30/12 « prends exemple sur hockeynation avec les onglets en haut pour les équipes infra entraînement etc » : (onglet, titres de ses parties)
ONGLETS = (("À faire", r"À faire"), ("Cows", r"Cows – "), ("Donkey", r"Donkey – "), ("Analyses", r"Analyse – "),
           ("Entraînement", r"Gymnase "), ("Infra", r"Club – "),
           ("Jeunes", r"Jeunes – "), ("Marché", r"Recrutement "), ("Moteur", r"Test du moteur|Comment les consignes"), ("Exports", r"Exports "))
CSS_ONGLETS = ("nav{display:flex;flex-wrap:wrap;gap:6px;margin:12px 0}nav a{padding:4px 10px;border:1px solid var(--line);border-radius:4px;"
               "background:var(--card);color:inherit;text-decoration:none}h2{scroll-margin-top:8px}")


def page_onglets(texte: str) -> tuple:
    """Page Team Soccer : le rendu commun, les parties rangées par onglet (Cows avant Donkey dans chacun) et un menu en haut."""
    brut, n = page(texte, css=CSS_ONGLETS)
    fin = "\n</main></body></html>\n"
    tete, *parts = brut.removesuffix(fin).split("<h2")

    def rang(part):
        titre = html.unescape(re.sub(r"<[^>]+>", "", part.split(">", 1)[1].split("</h2>")[0]))
        return next((i for i, (_, motif) in enumerate(ONGLETS) if re.match(motif, titre)), len(ONGLETS))

    menu, sections = {}, []
    for i, part in enumerate(sorted(parts, key=rang)):   # tri stable
        if rang(part) < len(ONGLETS):
            menu.setdefault(ONGLETS[rang(part)][0], f"p{i}")
        sections.append(f'<section id="p{i}"><h2{part}</section>')
    nav = "<nav>" + "".join(f'<a href="#{ancre}">{nom}</a>' for nom, ancre in menu.items()) + "</nav>\n"
    return tete + nav + "\n".join(sections) + fin, n


def empreinte(texte: str) -> str:
    """Empreinte des tableaux et des titres de match (pas de l'heure de génération)."""
    utiles = "\n".join(l for l in texte.splitlines() if l.startswith(("|", "## ")))
    return hashlib.sha256(utiles.encode("utf-8")).hexdigest()[:16]


def _registre(base) -> dict:
    f = Path(base) / REGISTRE
    return json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}


def ecrire(texte: str, base=BASE, rendu=None, script: str = "fiche_html_teamsoccer.py") -> tuple:
    """Écrit la page ; (lien à citer, ou None tant qu'elle n'a pas d'adresse ; consigne de publication, ou None si la page publiée est à jour).
    30/12 « très très long » : l'adresse ne change jamais, elle est citée tout de suite ; la session publie avant de répondre, sans relancer."""
    sortie = Path(base) / "pages" / "fiche.html"
    sortie.parent.mkdir(parents=True, exist_ok=True)
    sortie.write_text((rendu or page_onglets)(texte)[0], encoding="utf-8")
    r = _registre(base)
    if r.get("url") and r.get("empreinte") == empreinte(texte):
        return f"[page à cases rouges]({r['url']})", None
    if r.get("url"):
        return f"[page à cases rouges]({r['url']})", (f"Page à publier avant de répondre : {sortie} → même adresse {r['url']} (outil Artifact), puis "
                                                      f"python -I pipelines/{script} --publiee {r['url']} ; ne relance pas la commande.")
    return None, f"Page à publier : {sortie} → nouvelle page (outil Artifact), puis python -I pipelines/{script} --publiee <url>, et relance la commande."


def publiee(url: str, base=BASE) -> str:
    """Note l'adresse de la page publiée (elle montre la dernière fiche écrite) ; rend le lien à citer."""
    if not re.fullmatch(r"https://claude\.ai/\S*artifact\S*/[\w-]+", url):
        raise ValueError(f"adresse d'artifact attendue : {url[:80]}")
    fiche = max(Path(base).glob("fiche-*.md"))
    (Path(base) / REGISTRE).write_text(json.dumps({"url": url, "empreinte": empreinte(fiche.read_text(encoding="utf-8"))}) + "\n",
                                       encoding="utf-8")
    return f"[page à cases rouges]({url})"


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "--publiee":
        sys.stdout.reconfigure(encoding="utf-8")
        print(publiee(sys.argv[2]))
    else:
        sys.exit(__doc__)

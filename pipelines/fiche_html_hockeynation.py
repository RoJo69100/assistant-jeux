"""Fiche tactique Hockey Nation (Markdown) → page HTML à publier en artifact, cases 🔁 en rouge (consigne du 01/12).

Usage : python -I pipelines/fiche_html_hockeynation.py outputs/hockeynation/briefs/AAAA-MM-JJ-tactique-pro.md <sortie.html>
Imprime le nombre de cases à changer. Les cases 🔁 de l'annexe « HYPOTHÈSE » ne sont pas mises en rouge.
Puis publier la page (outil Artifact, même fichier = même lien) et donner le lien dans la réponse.
"""
import html
import re
import sys

def inline(t):
    t = html.escape(t)
    t = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", t)
    t = re.sub(r"`(.+?)`", r"<code>\1</code>", t)
    return t

CSS = """
:root{--bg:#f6f7f9;--fg:#15202b;--mut:#5b6672;--line:#d5dbe2;--grp:#e7ebf0;--chg-bg:#fde2e1;--chg-fg:#a4161a;--card:#fff;
--f:'Inter',system-ui,sans-serif;--h:'Space Grotesk','Inter',system-ui,sans-serif}
@media (prefers-color-scheme:dark){:root:not([data-theme="light"]){--bg:#10161d;--fg:#e6ebf0;--mut:#9aa6b2;--line:#2b3642;--grp:#1c2530;--chg-bg:#4a1517;--chg-fg:#ffb3b0;--card:#151d26;color-scheme:dark}}
:root[data-theme="dark"]{--bg:#10161d;--fg:#e6ebf0;--mut:#9aa6b2;--line:#2b3642;--grp:#1c2530;--chg-bg:#4a1517;--chg-fg:#ffb3b0;--card:#151d26;color-scheme:dark}
body{background:var(--bg);color:var(--fg);font-family:var(--f);line-height:1.5;padding-left:max(16px,env(safe-area-inset-left,0px));padding-right:max(16px,env(safe-area-inset-right,0px));padding-block:24px}
main{max-width:1100px;margin:0 auto}
h1,h2{font-family:var(--h);text-wrap:balance}h1{font-size:1.5rem}h2{font-size:1.15rem;margin-top:2rem}
p{max-width:75ch}
.legend{display:inline-block;background:var(--chg-bg);color:var(--chg-fg);font-weight:600;padding:4px 10px;border-radius:4px}
.tw{overflow-x:auto;margin:12px 0}
table{border-collapse:collapse;background:var(--card);font-size:13px;font-variant-numeric:tabular-nums;min-width:100%}
th,td{border:1px solid var(--line);padding:6px 8px;text-align:left;vertical-align:top}
th{background:var(--grp);font-weight:600}
tr.grp td{background:var(--grp);font-weight:600}
tr.chg td{background:var(--chg-bg);color:var(--chg-fg);font-weight:600}
code{font-size:12px}
"""


def titre(lines):
    """« Lineup PRO 03/01 » : équipe de la fiche et date du match visé (28/12 : le titre restait « 30/11 »)."""
    eq = re.search(r"fiche tactique (.+?)(?: \(| du \d)", lines[0])
    quand = next((m for l in lines if (m := re.search(r"Prochain match : \*\*(\d{2}/\d{2})/", l))), None)
    nom = re.sub(r"^équipe nationale d'", "", eq.group(1)) if eq else "Hockey Nation"
    return f"Lineup {nom}" + (f" {quand.group(1)}" if quand else "")


def page(texte):
    """(page HTML complète, nombre de cases en rouge) d'une fiche Markdown."""
    lines = texte.splitlines()
    out, i, nchg, hyp = [], 0, 0, False
    while i < len(lines):
        l = lines[i]
        if l.startswith("|"):
            rows = []
            while i < len(lines) and lines[i].startswith("|"):
                rows.append(lines[i]); i += 1
            head = [c.strip() for c in rows[0].strip("|").split("|")]
            body = [r for r in rows[2:]]
            out.append('<div class="tw"><table><thead><tr>' + "".join(f"<th>{inline(c)}</th>" for c in head) + "</tr></thead><tbody>")
            for r in body:
                cells = [c.strip() for c in r.strip("|").split("|")]
                cls = ""
                if "🔁" in r and not hyp:
                    cls = ' class="chg"'; nchg += 1
                elif cells and cells[0].startswith("**") and all(not c for c in cells[1:]):
                    out.append(f'<tr class="grp"><td colspan="{len(head)}">{inline(cells[0])}</td></tr>'); continue
                out.append(f"<tr{cls}>" + "".join(f"<td>{inline(c.replace('🔁', '').strip())}</td>" for c in cells) + "</tr>")
            out.append("</tbody></table></div>")
            continue
        if l.startswith("# "):
            out.append(f"<h1>{inline(l[2:])}</h1>")
        elif l.startswith("## "):
            hyp = hyp or "HYPOTH" in l
            out.append(f"<h2>{inline(l[3:])}</h2>")
        elif l.strip():
            out.append(f"<p>{inline(l)}</p>")
        i += 1
    t = titre(lines)
    legende = f"En rouge : {nchg} cases à changer" if nchg else "Rien à changer"
    return f"""<!DOCTYPE html>
<html lang="fr"><head><meta charset="utf-8">
<title>{t}</title>
<meta name="claude:search" content="Fiche de lineup de hockey à recopier dans le jeu : lignes, unités spéciales et réglages, avec les cases à changer en rouge et la raison de chaque changement.">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<meta name="claude:viewport-fit-sides" content="cover">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Inter:wght@400;600&family=Space+Grotesk:wght@600&display=swap">
<style>{CSS}</style></head><body>
<main><p class="legend">{legende}</p>
{chr(10).join(out)}
</main></body></html>""", nchg


if __name__ == "__main__":
    html_, n = page(open(sys.argv[1], encoding="utf-8").read())
    open(sys.argv[2], "w", encoding="utf-8").write(html_)
    print(n)

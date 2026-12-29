"""Fiche tactique BasketVibe (Markdown) → page à publier, cases à changer en rouge (28/12, utilisateur : « j'aime bien ce format pour les changes »).

  python -I pipelines/fiche_html_basketvibe.py <fiche.md>                    écrit outputs/basketvibe/pages/<fiche>.html
  python -I pipelines/fiche_html_basketvibe.py --publiee <fiche.md> <url>    note l'adresse de la page publiée (pages-fiches.json) et pousse

Rouge = la case diffère de la dernière page du match exportée, sauvegardée ou non (vues gold.bv_saisie_*) ; même règle pour la ligue, la coupe
et l'amical. Après la saisie et un nouvel export, zéro case rouge = saisie conforme. Aucun export du match : aucun rouge, la page le dit.
La publication est faite par la session (outil Artifact) ; le lien n'est cité que si la page en ligne montre la fiche actuelle (empreinte).
Conception : docs/superpowers/specs/2026-12-28-page-cases-rouges-basketvibe-design.md. Test : pipelines/test_fiche_html_basketvibe.py.
"""
import datetime as dt
import hashlib
import html
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import horizon_saisie  # noqa: E402
import validateur as va  # noqa: E402

RACINE = Path(__file__).resolve().parent.parent
BASE = RACINE / "outputs" / "basketvibe"
REGISTRE = "pages-fiches.json"  # {match: {url, titre, empreinte (fiche), rendu (page)}}
ECRANS = {"e1": "Écran 1", "e2": "Écran 2", "e3": "Écran 3"}
REGLAGES = {"Off. focus": "off_focus", "Rôle": "role", "Tir": "tir", "Agress.": "agress"}
QUARTS = {"Q1": "q1", "Q2": "q2", "Q3": "q3", "Q4": "q4", "Prol.": "prol"}
FOCUS = "Focus défensif (1-5)"


# ---- Fiche ---------------------------------------------------------------------------------------------------------------

def identite(texte: str) -> tuple:
    """(genre, « JJ/MM », adversaire) de la première ligne de la fiche."""
    t = texte.splitlines()[0].strip()
    m = re.match(r"(?:(Amical)|(Coupe)|J\d+)(?: contre| :|[^:]*:)\s*(.+) \((\d\d/\d\d)\)$", t)
    if not m:
        raise ValueError(f"titre de fiche illisible : {t[:80]}")
    return "amical" if m.group(1) else "coupe" if m.group(2) else "ligue", m.group(4), m.group(3)


def date_match(jjmm: str, jour: dt.date) -> dt.date:
    """Date complète la plus proche de `jour`."""
    j, m = map(int, jjmm.split("/"))
    return min((dt.date(a, m, j) for a in (jour.year - 1, jour.year, jour.year + 1)), key=lambda d: abs(d - jour))


def titre(texte: str) -> str:
    _, quand, adv = identite(texte)
    return f"Fiche {adv} {quand}"


def _cle(texte: str) -> str:
    return " · ".join(identite(texte))


def empreinte(texte: str) -> str:
    """Empreinte du match et des tableaux à saisir (ni l'heure de génération, ni l'annexe)."""
    lignes = texte.split("## Annexe")[0].splitlines()
    return _hash("\n".join(lignes[:1] + [l for l in lignes if l.startswith("|")]))


def _hash(t: str) -> str:
    return hashlib.sha256(t.encode("utf-8")).hexdigest()[:16]


# ---- Base (seule lecture) --------------------------------------------------------------------------------------------------

def lire_saisie(texte: str, jour: dt.date, executer=None):
    """Dernière page exportée du match de la fiche : {export, sauvegarde, joueurs, adversaires} ; None si le match n'a aucun export."""
    if executer is None:
        import sql
        executer = sql.executer
    genre, jjmm, adv = identite(texte)
    ou = f"where kind = '{genre}' and match_day = '{date_match(jjmm, jour).isoformat()}'"

    def lignes(q):
        cols, rows = executer(q)
        r = [dict(zip(cols, x)) for x in rows]
        noms = {x["opponent"] for x in r}
        return [x for x in r if x["opponent"] == adv] if len(noms) > 1 else r  # deux matchs du même genre le même jour

    js = lignes("select opponent, joueur, " + ", ".join([*QUARTS.values(), *REGLAGES.values()])
                + f", sauvegarde_match, export_paris from gold.bv_saisie_joueurs {ou} order by ordre")
    if not js:
        return None
    ads = lignes(f"select opponent, adversaire, focus, zone from gold.bv_saisie_adversaires {ou} order by ordre")
    return {"export": str(js[0]["export_paris"])[:16].replace("T", " "), "sauvegarde": bool(js[0]["sauvegarde_match"]),
            "joueurs": {x["joueur"]: {**{k: x[v] for k, v in QUARTS.items()}, **{k: x[v] for k, v in REGLAGES.items()}} for x in js},
            "adversaires": {x["adversaire"]: (x["focus"], x["zone"]) for x in ads}}


# ---- Page (pure) ---------------------------------------------------------------------------------------------------------

def _differe(ecran, ligne, col, s) -> bool:
    """La case (écran, ligne, colonne) diffère-t-elle de la saisie exportée ? Joueur ou adversaire absent de l'export : non."""
    voulu, nom = ligne[col], next(iter(ligne.values()))
    if ecran == "e1":
        joue = next((n for n, j in s["joueurs"].items() if j.get(nom) == col), None)  # nom = le quart, col = le poste
        return col in ("PG", "SG", "SF", "PF", "C") and joue != voulu
    if ecran == "e2":
        j = s["joueurs"].get(nom)
        return bool(j) and col in j and str(j[col]) != voulu
    a = s["adversaires"].get(nom)
    return bool(a) and {FOCUS: str(a[0]), "Zone": a[1]}.get(col, voulu) != voulu


def page(texte: str, saisie) -> tuple:
    """(page HTML, nombre de cases à changer ; None sans export du match)."""
    e, f = html.escape, va.lire_fiche(texte, ECRANS)
    n, corps = 0, []
    for k, nom in (("e1", "Écran 1 : composition"), ("e2", "Écran 2 : consignes"), ("e3", "Écran 3 : adversaires")):
        if not f[k]:
            raise ValueError(f"{ECRANS[k]} absent de la fiche")
        t = "<tr>" + "".join(f"<th>{e(c)}</th>" for c in f[k][0]) + "</tr></thead><tbody>"
        for l in f[k]:
            t += "<tr>"
            for i, (c, v) in enumerate(l.items()):
                rouge = bool(saisie) and i > 0 and _differe(k, l, c, saisie)
                n += rouge and c not in QUARTS  # les quarts de l'Écran 2 répètent l'Écran 1
                cl = " ".join(["name"] * (i == 0) + ["r"] * rouge)
                t += f'<td class="{cl}">{e(v)}</td>' if cl else f"<td>{e(v)}</td>"
            t += "</tr>"
        corps.append(f"<h2>{nom}</h2>\n<div class=scroll><table><thead>{t}</tbody></table></div>")
    if saisie:
        x = saisie["export"]
        quand = f"{x[8:10]}/{x[5:7]} {x[11:16]}"
        etat = "match sauvegardé" if saisie["sauvegarde"] else "match pas encore sauvegardé"
        cases = "cases" if n > 1 else "case"
        dit = (f'<span class=r>&nbsp;{n} {cases} à changer&nbsp;</span>, en rouge' if n else "Rien à changer : saisie conforme à la fiche")
        dit += f". Comparé à ta page du match exportée le {quand} ({etat})."
        absents = [l["Joueur"] for l in f["e2"] if l["Joueur"] not in saisie["joueurs"]] + \
                  [l["Adversaire"] for l in f["e3"] if l["Adversaire"] not in saisie["adversaires"]]
        if absents:
            dit += f" Absents de l'export : {e(', '.join(absents))} ; vérifie leurs réglages à la main."
    else:
        dit = "Aucun export de la page de ce match : aucune case n'est marquée, vérifie tout ou exporte la page du match."
    _, quand_match, adv = identite(texte)
    v = re.search(r"^Verrou : \S+ (\d\d/\d\d) (\d\d:\d\d)", texte, re.M)
    tete = f"{adv} : à saisir avant {v.group(2)}" if v and v.group(1) == quand_match else f"{adv}, {quand_match}"
    return f"""<!DOCTYPE html>
<html lang="fr"><head><meta charset="utf-8"><title>{e(titre(texte))}</title>
<meta name="claude:search" content="Fiche tactique d'un match de basket en ligne : composition par quart-temps, consignes par joueur et réglages défensifs par adversaire. Les cases à changer dans le jeu sont en rouge.">
<meta name="viewport" content="width=device-width, initial-scale=1">
<style>
:root{{color-scheme:light dark;--bg:light-dark(#fff,#16191c);--ink:light-dark(#14181b,#eef1f3);--line:light-dark(#cdd4d9,#3a4248);--red:light-dark(#c8102e,#d92b45)}}
:root[data-theme=light]{{color-scheme:light}}:root[data-theme=dark]{{color-scheme:dark}}
*{{box-sizing:border-box;min-width:0}}
body{{margin:0 auto;max-width:900px;padding:24px 16px 48px;background:var(--bg);color:var(--ink);font:16px/1.5 system-ui,sans-serif}}
h1{{font-size:34px;line-height:1.05;margin:0 0 8px}}h2{{font-size:22px;margin:32px 0 8px}}p{{margin:0 0 8px}}
.scroll{{overflow-x:auto}}table{{border-collapse:collapse;width:100%;font-size:15px}}
th,td{{border-bottom:1px solid var(--line);padding:8px 7px;text-align:left;white-space:nowrap}}
.name{{font-weight:700;position:sticky;left:0;background:var(--bg)}}.r{{background:var(--red);color:#fff;font-weight:700}}
</style></head><body>
<h1>{e(tete)}</h1>
<p>{dit}</p>
{chr(10).join(corps)}
</body></html>
""", (n if saisie else None)


# ---- Fichiers et publication -----------------------------------------------------------------------------------------------

def _registre(base) -> dict:
    f = Path(base) / REGISTRE
    return json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}


def chemin_page(fiche, base=BASE) -> Path:
    return Path(base) / "pages" / f"{Path(fiche).stem}.html"


def ecrire(fiche, base=BASE, lire=lire_saisie, jour=None) -> tuple:
    """(chemin de la page écrite, nombre de cases à changer)."""
    if jour is None:
        from heure_paris import paris
        jour = paris().date()
    texte = Path(fiche).read_text(encoding="utf-8")
    contenu, n = page(texte, lire(texte, jour))
    sortie = chemin_page(fiche, base)
    sortie.parent.mkdir(parents=True, exist_ok=True)
    sortie.write_text(contenu, encoding="utf-8")
    return sortie, n


def apres_fiche(fiche, base=BASE, lire=lire_saisie) -> str:
    """Appel des générateurs : écrit la page, rend une ligne à imprimer ; jamais d'exception. Fiche hors de briefs/ : pas de page."""
    if Path(fiche).resolve().parent != (Path(base) / "briefs").resolve():
        return ""
    try:
        sortie, n = ecrire(fiche, base, lire)
        return f"page : {_rel(sortie)} ({'aucun export du match' if n is None else f'{n} à changer'})"
    except (Exception, SystemExit) as x:  # noqa: BLE001 — la fiche est déjà écrite
        return f"page à cases rouges non générée ({type(x).__name__} : {str(x)[:120]})"


def _rel(p) -> str:
    p = Path(p)
    return p.relative_to(RACINE).as_posix() if p.is_relative_to(RACINE) else str(p)


def cases_a_changer(fiche, jour: dt.date, executer=None, base=BASE):
    """29/12 : nombre de cases de la fiche qui diffèrent de la dernière page exportée du match ; None sans export, fiche ou réponse de la base."""
    try:
        texte = (Path(base) / fiche).read_text(encoding="utf-8")
        s = lire_saisie(texte, jour, executer)
        return page(texte, s)[1] if s and s["sauvegarde"] else None
    except (Exception, SystemExit):  # noqa: BLE001 - une information en plus, jamais un plan en moins
        return None


def lien_page(fiche, base=BASE):
    """Lien markdown de la page publiée si elle montre la fiche actuelle, sinon None. `fiche` relative à outputs/basketvibe."""
    try:
        texte = (Path(base) / fiche).read_text(encoding="utf-8")
        p = _registre(base).get(_cle(texte)) or {}
        return f"[{p['titre']}, cases rouges]({p['url']})" if p.get("empreinte") == empreinte(texte) else None
    except (OSError, ValueError, KeyError, IndexError):
        return None


def publiee(fiche, url: str, base=BASE) -> str:
    """Note l'adresse de la page publiée ; rend le lien à citer."""
    if not re.fullmatch(r"https://claude\.ai/\S*artifact\S*/[\w-]+", url):
        raise ValueError(f"adresse d'artifact attendue : {url[:80]}")
    texte, reg = Path(fiche).read_text(encoding="utf-8"), _registre(base)
    reg[_cle(texte)] = {"url": url, "titre": titre(texte), "empreinte": empreinte(texte),
                        "rendu": _hash(chemin_page(fiche, base).read_text(encoding="utf-8"))}
    (Path(base) / REGISTRE).write_text(json.dumps(reg, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return f"[{titre(texte)}, cases rouges]({url})"


def pages_du_passage(etats, maintenant, base=BASE, lire=lire_saisie) -> list:
    """Refait la page de chaque fiche à saisir aujourd'hui (un export a pu arriver depuis) ; rend les consignes de publication pour la
    session, une ligne par page nouvelle ou changée. Une page jamais publiée et déjà conforme n'est pas à publier. Jamais d'exception."""
    out, vus = [], set()
    for x in etats or []:
        f = x.get("fiche")
        try:
            if x.get("type") != "match" or not f or f in vus or not horizon_saisie.a_saisir_aujourdhui(x.get("echeance"), maintenant):
                continue
            vus.add(f)
            fiche = Path(base) / f
            if not fiche.is_file():
                continue
            sortie, n = ecrire(fiche, base, lire, maintenant.date())
            p = _registre(base).get(_cle(fiche.read_text(encoding="utf-8"))) or {}
            if p.get("rendu") == _hash(sortie.read_text(encoding="utf-8")) or (not p and n == 0):
                continue
            out.append(f"Page à publier : {_rel(sortie)} → {'même adresse ' + p['url'] if p else 'nouvelle page'} (outil Artifact), puis "
                       f"python -I pipelines/fiche_html_basketvibe.py --publiee {_rel(fiche)} <url>")
        except (Exception, SystemExit) as e:  # noqa: BLE001 — le passage ne tombe jamais sur une page
            out.append(f"🟥 Page à cases rouges non générée pour {f} ({type(e).__name__} : {str(e)[:120]})")
    return out


def main(argv) -> int:
    if len(argv) == 3 and argv[0] == "--publiee":
        lien = publiee(argv[1], argv[2])
        import passage_quotidien as pq
        from heure_paris import paris
        ok, msg = pq.commit_push([_rel(BASE / REGISTRE), _rel(chemin_page(argv[1]))], paris().date())
        print(f"Ajoute cette ligne à la fin de la réponse : {lien}\ngit : {msg}")
        return 0 if ok else 1
    if len(argv) != 1 or argv[0].startswith("-"):
        print(__doc__)
        return 2
    sortie, n = ecrire(argv[0])
    print(f"{_rel(sortie)} : " + ("aucun export du match, aucune case marquée" if n is None else f"{n} case(s) à changer"))
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main(sys.argv[1:]))

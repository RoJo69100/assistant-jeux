"""Commande unique de fin de saison Hockey Nation : tests, compositions, draft, rôles, contrôles et page lisible.

Usage : python -I pipelines/fin_saison_hockeynation.py [saison suivante]
Décisions : outputs/hockeynation/intersaison-s<saison>.json (créé vide s'il manque). Code 1 = règle violée ou décision à écrire.
Écrit les briefs du jour et outputs/hockeynation/fin-saison-s<saison>.html (à publier sur la même page). Lecture seule en base.
"""
import datetime as dt
import importlib.util
import json
import re
import subprocess
import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
PIPE = RACINE / "pipelines"
HN = RACINE / "outputs" / "hockeynation"
BRIEFS = HN / "briefs"
SQUELETTE = {"partent": [], "monte_pro": [], "monte_plus_tard": [], "a_verifier": [], "vers_u21": [], "farm": [],
             "liberes": [], "signes": [], "import": "", "draft": {}}


def _module(nom):
    spec = importlib.util.spec_from_file_location(nom, PIPE / f"{nom}.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def section(texte, titre):
    """Section « ## titre… » d'un brief, ou chaîne vide."""
    m = re.search(rf"(?ms)^## {re.escape(titre)}.*?(?=^## |\Z)", texte)
    return m.group(0).strip() if m else ""


def assembler(saison, brief, compos, draft, import_, roles):
    """Markdown de la page : chaque section vient d'un fichier ; une source absente ne donne pas de section."""
    legende = _module("intersaison_hockeynation").LEGENDE
    md = [f"# Hockey Nation : fin de saison (saison suivante {saison})", section(brief, "Actions, dans l'ordre"),
          f"## Compositions (20 par équipe)\n\nVIDE = place à combler. {legende}",
          compos[compos.index("## PRO"):].replace("## ", "## Équipe ").split("\nImport :")[0].strip() if "## PRO" in compos else ""]
    if draft:
        lignes = "\n".join(f"| n° {n} | " + " | ".join(c + [""] * (3 - len(c))) + " |"
                           for n, c in sorted(draft.items(), key=lambda x: int(x[0])))
        md.append("## Draft : pré-instructions\n\n(rang) = rang actuel dans la classe.\n\n"
                  "| Notre choix | Cible 1 | Cible 2 | Cible 3 |\n|---|---|---|---|\n" + lignes)
    if import_:
        md.append(f"## Import Draft\n\n{import_}")
    md.append(section(brief, "Contrats PRO qui finissent"))
    if "|" in roles:
        md.append("## Rôles et endurance du PRO\n\nProfils de ligne : hypothèses.\n\n"
                  + "\n".join(l for l in roles.splitlines() if l.startswith("|")))
    return "\n\n".join(x for x in md if x) + "\n"


def dernier(motif):
    f = sorted(BRIEFS.glob(motif))
    return f[-1].read_text(encoding="utf-8") if f else ""


def lancer(*args):
    r = subprocess.run([sys.executable, "-I", str(PIPE / args[0]), *args[1:]], capture_output=True, text=True)
    print(f"== {args[0]} : code {r.returncode}")
    return r


def page(md, sortie):
    source = sortie.with_suffix(".md")
    source.write_text(md, encoding="utf-8")
    r = lancer("fiche_html_hockeynation.py", str(source), str(sortie))
    assert r.returncode == 0, r.stderr[-500:]
    source.unlink()
    h = sortie.read_text(encoding="utf-8")
    h = re.sub(r"<title>.*?</title>", "<title>Fin de saison Chomelix</title>", h)
    h = re.sub(r'<p class="legend">.*?</p>', "", h)
    sortie.write_text('<!DOCTYPE html>\n<meta charset="utf-8">\n<meta name="viewport" content="width=device-width, initial-scale=1">\n' + h,
                      encoding="utf-8")


def main():
    if len(sys.argv) > 1:
        saison = int(sys.argv[1])
    else:
        s = _module("sql")
        saison = int(s.executer("select * from (select max(season) from silver.hn_draft_class) t")[1][0][0]) + 1
    fichier = HN / f"intersaison-s{saison}.json"
    if not fichier.exists():
        fichier.write_text(json.dumps(SQUELETTE, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        print(f"Décisions à écrire : {fichier.relative_to(RACINE)} (squelette créé), puis relancer.")
        return 1
    d = {**SQUELETTE, **json.loads(fichier.read_text(encoding="utf-8"))}
    inter = _module("intersaison_hockeynation")
    joueurs = inter.lire()
    effectif = inter.proposer(joueurs, d["signes"])
    if not any(d[k] for k in effectif):
        d.update(effectif)
        fichier.write_text(json.dumps(d, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        print("Effectif proposé par le code, écrit dans", fichier.name)
    for k, v in effectif.items():
        if sorted(v) != sorted(d[k]):
            print(f"écart avec le code pour {k} : retenu {d[k]}, proposé {v}")
    ko = []
    jour = dt.date.today().isoformat()
    draft_mod = _module("draft_score_hockeynation")
    trou_g = inter.composer(joueurs, d)["U21"]["vides"]["G"] > 0
    donnees = draft_mod.lire()
    propose, imp = draft_mod.proposer(donnees, trou_g), draft_mod.proposer_import(donnees)
    if not d.get("draft") or not d.get("import"):
        d["draft"], d["import"] = d.get("draft") or propose, d.get("import") or imp
        fichier.write_text(json.dumps(d, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        print("Draft et import écrits par le code dans", fichier.name)
    for n in sorted(set(propose) | set(d["draft"]), key=int):
        if propose.get(n) != d["draft"].get(n):
            print(f"écart avec le code au n° {n} : retenu {d['draft'].get(n)}, proposé {propose.get(n)}")
    if imp != d["import"]:
        print(f"écart avec le code pour l'import : retenu {d['import']}, proposé {imp}")
    r = lancer("draft_score_hockeynation.py")
    if r.returncode:
        ko.append(f"draft : {r.stderr.strip()[-300:]}")
    else:
        (BRIEFS / f"{jour}-draft-propositions.md").write_text(
            f"# Hockey Nation : propositions de draft ({jour})\n\n```\n{r.stdout}```\n", encoding="utf-8")
    if (BRIEFS / f"{jour}-tactique-pro.md").exists():
        r = lancer("roles_hockeynation.py")
        if r.returncode:
            ko.append(f"rôles : {r.stderr.strip()[-300:]}")
    else:
        print("== rôles : pas de fiche PRO du jour, dernière grille reprise")
    draft = d.get("draft") or {}
    ko += _module("draft_score_hockeynation").verifier(draft) if draft else ["liste de draft à retenir (clé draft)"]
    r = lancer("intersaison_hockeynation.py", str(saison))
    if r.returncode:
        ko += [l for l in r.stdout.splitlines() if l.startswith("RÈGLE VIOLÉE")] or [r.stderr.strip()[-300:]]
    # après les écritures : les tests lisent les décisions du jour
    for test in ("test_intersaison_hockeynation.py", "test_draft_score_hockeynation.py", "test_roles_hockeynation.py",
                 "test_fin_saison_hockeynation.py"):
        r = lancer(test)
        if r.returncode:
            ko.append(f"{test} : {r.stdout.strip()[-300:]}")
    sortie = HN / f"fin-saison-s{saison}.html"
    page(assembler(saison, dernier("*-intersaison.md"), dernier(f"*-compos-s{saison}.md"), draft, d.get("import", ""),
                   dernier("*-roles.md")), sortie)
    print(f"Page : {sortie.relative_to(RACINE)}")
    for k in ko:
        print("À CORRIGER :", k)
    return 1 if ko else 0


if __name__ == "__main__":
    raise SystemExit(main())

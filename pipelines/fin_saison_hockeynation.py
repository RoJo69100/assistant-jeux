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
             "liberes": [], "signes": [], "import": "", "draft": {},
             "saisi": {}, "echeance_draft": ""}


def _module(nom):
    spec = importlib.util.spec_from_file_location(nom, PIPE / f"{nom}.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def millions(v):
    return f"{int(v) / 1e6:.2f}".replace(".", ",") + " M"


def meme(nom_complet, nom):
    return nom_complet == nom or nom_complet.endswith(" " + nom)


def actions(d, fins):
    """Tableau des actions : ce qui est retenu et pas encore déclaré saisi (clé « saisi »)."""
    saisi, lignes = d.get("saisi") or {}, []
    ajout = lambda cat, texte: lignes.append(f"| 🟧 IMPORTANT | {cat} | {texte} |")
    deja = saisi.get("draft") or {}
    picks = [n for n in sorted(d["draft"], key=int) if d["draft"][n] != deja.get(n)]
    if picks:
        detail = ", ".join(f"n° {n} ({', '.join(c.rsplit(' ', 2)[0] for c in d['draft'][n])})" for n in picks)
        avant = f" avant le {d['echeance_draft']}" if d.get("echeance_draft") else ""
        ajout("Académie/Draft", f"{'Modifie' if deja else 'Saisis'} les pré-instructions : {detail}{avant}")
    if d.get("import") and d["import"] != saisi.get("import"):
        ajout("Académie/Draft", f"Sélectionne {d['import']} à l'Import Draft")
    reste = lambda cle: [n for n in d[cle] if n not in (saisi.get(cle) or [])]
    for cle, verbe in (("farm", "Signe en Farm"), ("liberes", "Libère ou ne prolonge pas"), ("partent", "Ne prolonge pas")):
        if reste(cle):
            ajout("Finances", f"{verbe} : {', '.join(reste(cle))}")
    for nom, _, _, _, suivant, _ in fins:
        if not suivant and not any(meme(nom, n) for n in d["partent"]):
            ajout("Finances", f"Décide de la prolongation de {nom}")
    md = ["## Actions, dans l'ordre", ""]
    md += ["| Priorité | Catégorie | Action |", "|---|---|---|", *lignes] if lignes else ["Rien à saisir."]
    plus_tard = [*d["monte_pro"], *d["monte_plus_tard"]]
    notes = ([f"monte en PRO {', '.join(plus_tard)}"] if plus_tard else []) + \
        ([f"vérifie {', '.join(d['a_verifier'])}"] if d["a_verifier"] else [])
    if notes:
        md += ["", f"Au début de la saison prochaine : {' ; '.join(notes)}."]
    return "\n".join(md)


def contrats(fins, d, cap, saison):
    """Contrats PRO qui finissent et masse salariale de la saison suivante."""
    saisi = (d.get("saisi") or {}).get("partent") or []
    md = ["## Contrats PRO qui finissent", "", "| Joueur | Âge | Note | Salaire | Décision |", "|---|---|---|---|---|"]
    for nom, age, note, salaire, suivant, _ in fins:
        parti = [n for n in d["partent"] if meme(nom, n)]
        decision = f"déjà prolongé à {millions(suivant)}" if suivant else \
            ("laisser partir (fait)" if parti[0] in saisi else "laisser partir") if parti else "à décider"
        md.append(f"| {nom} | {age} | {note} | {millions(salaire or 0)} | {decision} |")
    if cap:
        plafond, engage, nb, rachats, marge = cap
        md += ["", f"Saison {saison} : {millions(engage)} engagés ({nb} contrats, rachats {millions(rachats or 0)})"
               + (f", plafond projeté {millions(plafond)}, marge {millions(marge)}." if plafond else
                  ", plafond inconnu.")]
    return "\n".join(md)


def lire_contrats(saison):
    s = _module("sql")
    q = """select name, age, rating, salary, next_salary, next_contract_to from (select distinct on (player_id) * from
    silver.hn_players where player_id::text not in (select player_id::text from silver.hn_players_gone)
    order by player_id, as_of desc) q where team_level='PRO' and expiring order by name"""
    fins = [(n, int(a), int(r or 0), sal and int(sal), suiv and int(suiv), fin) for n, a, r, sal, suiv, fin in
            s.executer(f"select * from ({q}) t")[1]]
    cap = s.executer("select * from (select cap_projected, committed, contracts, buyouts, cap_space from gold.hn_cap_outlook "
                     f"where season={int(saison)}) t")[1]
    return fins, (cap[0] if cap else None)


def assembler(saison, a_faire, les_contrats, compos, draft, import_, roles):
    """Markdown de la page : une source absente ne donne pas de section."""
    legende = _module("intersaison_hockeynation").LEGENDE
    md = [f"# Hockey Nation : fin de saison (saison suivante {saison})", a_faire,
          f"## Compositions (20 par équipe)\n\nVIDE = place à combler. {legende}",
          compos[compos.index("## PRO"):].replace("## ", "## Équipe ").split("\nImport :")[0].strip() if "## PRO" in compos else ""]
    if draft:
        lignes = "\n".join(f"| n° {n} | " + " | ".join(c + [""] * (3 - len(c))) + " |"
                           for n, c in sorted(draft.items(), key=lambda x: int(x[0])))
        md.append("## Draft : pré-instructions\n\n(rang) = rang actuel dans la classe.\n\n"
                  "| Notre choix | Cible 1 | Cible 2 | Cible 3 |\n|---|---|---|---|\n" + lignes)
    if import_:
        md.append(f"## Import Draft\n\n{import_}")
    md.append(les_contrats)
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
    fins, cap = lire_contrats(saison)
    a_faire = actions(d, fins)
    print(a_faire)
    page(assembler(saison, a_faire, contrats(fins, d, cap, saison), dernier(f"*-compos-s{saison}.md"), draft, d.get("import", ""),
                   dernier("*-roles.md")), sortie)
    print(f"Page : {sortie.relative_to(RACINE)}")
    for k in ko:
        print("À CORRIGER :", k)
    return 1 if ko else 0


if __name__ == "__main__":
    raise SystemExit(main())

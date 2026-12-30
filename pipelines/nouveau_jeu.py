"""Processus d'un nouveau jeu, étapes mesurées (u 30/12 : « code ca comme processus pour un nouveau jeu »).

  python -I pipelines/nouveau_jeu.py <slug>     étapes faites, prochaine action, exports reçus par domaine

Rien n'est déclaré : chaque étape se lit dans le registre, les fichiers ou la base. Test : pipelines/test_nouveau_jeu.py.
"""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import jeux_lite  # noqa: E402

RACINE = Path(__file__).resolve().parent.parent
DOMAINES = (("Composition et tactique", r"lineup|compo|tactic"), ("Effectif", r"players?|roster|squad"),
            ("Jeunes", r"academy|youth|u1\d|u2\d"), ("Entraînement", r"training"),
            ("Stade et finances", r"stadium|econom|finance|structures|supporters|sponsor"), ("Transferts", r"transfer|market"),
            ("Calendrier et matchs", r"fixtures|match|friendl|calendar"), ("Staff et scouts", r"staff|scout"),
            ("Règles du jeu", r"rules|guide|manual|help|faq"))


def a_onglets(racine: Path, slug: str) -> bool:
    """La fiche du jeu passe par le rendu à onglets (ou porte son propre menu) : u 30/12, « au format global »."""
    fiches = (racine / "pipelines" / f"{n}_{slug}.py" for n in ("fiche", "fiche_html"))
    return any(re.search(r"fiche_onglets|<nav>", f.read_text(encoding="utf-8")) for f in fiches if f.is_file())


def etapes(j: dict, pages: list, racine: Path = RACINE) -> list:
    """[(étape, faite, quoi faire)] dans l'ordre ; pages = [(page_type, nombre, dernière date)]."""
    s = j.get("slug", "")
    existe = lambda *f: any((racine / x).is_file() for x in f)  # noqa: E731
    return [
        ("Conditions du jeu lues (scripts autorisés ?)", bool(j.get("cgu")),
         "lire les conditions d'utilisation et noter `cgu:` au registre (KickOffBoss les interdit : pas de script)"),
        ("Jeu inscrit et userscript prêt", existe(f"userscripts/{s}.user.js"),
         f"python -I pipelines/jeux_lite.py nouveau {s} … puis installer le userscript"),
        ("Premiers exports reçus", bool(pages), "ouvrir les pages du jeu, userscript actif"),
        ("Fiche de règles sourcée", existe(f"docs/fiches/{s}/resume.md"), f"ouvrir le manuel, puis « fiche {s} »"),
        ("Équipes nommées", bool(j.get("equipes")), "dire combien d'équipes et leurs noms (`equipes:` au registre)"),
        ("Calendrier", bool(j.get("rythme")), "ouvrir l'agenda de chaque équipe (`rythme:` au registre)"),
        ("Tous les domaines exportés", all(n for _, n, _ in exports(pages)), "ouvrir les pages des domaines à 0 (tableau dessous)"),
        ("Fiche à cases rouges, avec onglets", a_onglets(racine, s),
         "coder la fiche des changements, avec son test ; page rendue par pipelines/fiche_onglets.py (onglets en haut)"),
        ("Que faire du jour", existe(f"pipelines/aujourdhui_{s}.py"), "coder le plan du jour, avec son test"),
    ]


def prochaine(liste: list) -> str:
    return next((quoi for _, ok, quoi in liste if not ok), "rien : le jeu est complet")


def exports(pages: list) -> list:
    """[(domaine, captures, dernière date)]."""
    out = []
    for nom, motif in DOMAINES:
        vues = [(n, d) for t, n, d in pages if re.search(motif, t)]
        out.append((nom, sum(n for n, _ in vues), max((d for _, d in vues), default="—")))
    return out


def lire_pages(slug: str) -> list:
    import sql  # noqa: PLC0415
    _, lignes = sql.executer("select page_type, count(*)::text as n, max(captured_at)::date::text as d "
                             f"from bronze.raw_pages where {jeux_lite._jeu_sql(slug)} group by 1")
    return [(t, int(n), d) for t, n, d in lignes]


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    slug = sys.argv[1]
    reg = jeux_lite.charger(jeux_lite.REGISTRE)
    j = next((x for x in reg["jeux"] if x["slug"] == slug), {"slug": slug})
    pages = lire_pages(slug)
    liste = etapes(j, pages)
    print(f"## {j.get('nom', slug)} : {sum(ok for _, ok, _ in liste)}/{len(liste)} étapes\n")
    print("| Étape | État |\n|---|---|")
    for nom, ok, _ in liste:
        print(f"| {nom} | {'✅' if ok else '⬜'} |")
    print(f"\n**Ensuite** : {prochaine(liste)}\n\n| Domaine | Captures | Dernière |\n|---|---|---|")
    for nom, n, d in exports(pages):
        print(f"| {nom} | {n} | {d} |")


if __name__ == "__main__":
    main()

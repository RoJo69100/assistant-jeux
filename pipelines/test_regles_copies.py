"""Copies des règles BasketVibe (socle de règles, étape 1, 16/12/2026) : python -I pipelines/test_regles_copies.py

Échoue si :
- une valeur de docs/regles.yaml n'est plus celle que le code applique (pipelines/regles_extraire.py), ou si un fichier « lu_par »
  ne lit plus la règle ;
- un fichier ACTIF écrit pour une règle une valeur différente de docs/regles.yaml (motifs `copies`), sauf divergence listée dans
  `divergences` (fichier + extrait de la ligne).
Fichiers actifs : CLAUDE.md, docs/regles-utilisateur.md hors lignes de tableau (historique), docs/attentes/** (fichiers des autres
jeux exclus), .claude/agents/*.md, .claude/skills/basketvibe-*/**. Une mention historique (« remplacé », « annulé », « ancien »
à moins de 60 caractères) n'est pas une copie. Sans base.
"""
import datetime as dt
import re
import sys
from pathlib import Path

ICI = Path(__file__).resolve().parent
RACINE = ICI.parent
sys.path.insert(0, str(ICI))
import regles_extraire  # noqa: E402

AUTRES_JEUX = ("hockeynation", "hardwood", "sixzeroleague", "teamsoccer", "derbymanager", "_modele")
HISTORIQUE = re.compile(r"remplac|annul|ancien|supprim|N31", re.I)
SUFFIXES = {".md", ".yaml", ".yml"}


def regles(racine=RACINE) -> list:
    import yaml
    return yaml.safe_load((Path(racine) / "docs" / "regles.yaml").read_text(encoding="utf-8"))["regles"]


def fichiers_actifs(racine=RACINE) -> list:
    r = Path(racine)
    fs = [r / "CLAUDE.md", r / "docs" / "regles-utilisateur.md"]
    fs += [p for p in sorted((r / "docs" / "attentes").rglob("*")) if p.is_file() and p.suffix in SUFFIXES
           and not any(j in p.as_posix().lower() for j in AUTRES_JEUX)]
    fs += sorted((r / ".claude" / "agents").glob("*.md"))
    fs += [p for d in sorted((r / ".claude" / "skills").glob("basketvibe-*")) for p in sorted(d.rglob("*")) if p.is_file() and p.suffix in SUFFIXES]
    return [p for p in fs if p.is_file()]


def lignes_actives(p: Path, racine=RACINE):
    """(numéro, texte) ; docs/regles-utilisateur.md : lignes de tableau exclues (historique daté)."""
    rel = p.relative_to(racine).as_posix()
    for i, l in enumerate(p.read_text(encoding="utf-8").splitlines(), 1):
        if rel == "docs/regles-utilisateur.md" and l.lstrip().startswith("|"):
            continue
        yield i, l


def norm(v) -> str:
    s = re.sub(r"[\s\u00a0\u202f_]", "", str(v)).replace(",", ".").lower()
    s = re.sub(r"^(\d{1,2})h(\d{2})", r"\1:\2", s)
    try:
        return f"{float(s):g}"
    except ValueError:
        return s


def valeur_lue(m: re.Match, copie: dict) -> str:
    n = copie.get("normaliser")
    if n == "negation":
        return "aucun" if m.group("v") else "oui"
    if n == "ecart":
        h = [dt.datetime.strptime(m.group(k), "%H:%M") for k in ("ce", "v")]
        return str(int((h[0] - h[1]).total_seconds() // 60))
    return m.group("v")


def ecarts(racine=RACINE) -> list:
    """[(id, fichier, ligne, lu, attendu, texte)] des copies actives divergentes non listées."""
    res = []
    fichiers = fichiers_actifs(racine)
    for rg in regles(racine):
        exclus = set(rg.get("exclure") or [])
        connues = rg.get("divergences") or []
        for p in fichiers:
            rel = p.relative_to(racine).as_posix()
            if rel in exclus:
                continue
            for i, l in lignes_actives(p, racine):
                for c in rg.get("copies") or []:
                    for m in re.finditer(c["motif"], l):
                        if HISTORIQUE.search(l[max(0, m.start() - 60):m.end() + 60]):
                            continue
                        lu = valeur_lue(m, c)
                        if norm(lu) == norm(c["attendu"]):
                            continue
                        if any(d["fichier"] == rel and d["extrait"] in l for d in connues):
                            continue
                        res.append((rg["id"], rel, i, lu, c["attendu"], l.strip()[:160]))
    return res


def divergences_disparues(racine=RACINE) -> list:
    """Divergences listées dont l'extrait n'est plus dans le fichier (à retirer de regles.yaml) : avertissement seulement."""
    res = []
    for rg in regles(racine):
        for d in rg.get("divergences") or []:
            f = Path(racine) / d["fichier"]
            if not f.is_file() or d["extrait"] not in f.read_text(encoding="utf-8"):
                res.append((rg["id"], d["fichier"], d["extrait"]))
    return res


# ---- Cas ----------------------------------------------------------------------------------------------------------------------

def cas_valeurs_du_code():
    code = regles_extraire.extraire()
    yml = {r["id"]: r for r in regles()}
    assert set(code) == set(yml), f"ids : code seul {set(code) - set(yml)}, yaml seul {set(yml) - set(code)}"
    faux = [(k, yml[k]["valeur"], code[k]["valeur"]) for k in code if norm(yml[k]["valeur"]) != norm(code[k]["valeur"])
            and yml[k]["valeur"] != code[k]["valeur"]]
    assert not faux, f"valeur de regles.yaml ≠ code : {faux}"
    fich = [(k, sorted({x.split(':')[0] for x in yml[k]["lu_par"]} ^ {x.split(':')[0] for x in code[k]["lu_par"]})) for k in code
            if {x.split(":")[0] for x in yml[k]["lu_par"]} != {x.split(":")[0] for x in code[k]["lu_par"]}]
    assert not fich, f"fichiers lu_par différents : {fich}"


def cas_entrees_completes():
    champs = ("id", "famille", "valeur", "depuis", "remplace", "source", "lu_par", "copies", "divergences")
    manque = [(r.get("id"), c) for r in regles() for c in champs if c not in r]
    assert not manque, manque
    sources = [(r["id"], r["source"]) for r in regles() if r["source"] not in ("utilisateur", "doc", "code")]
    assert not sources, sources
    for r in regles():
        for c in r["copies"]:
            re.compile(c["motif"])


def cas_copies_actives():
    e = ecarts()
    assert not e, "copies divergentes :\n" + "\n".join(f"  {k} : {f}:{i} écrit {lu}, attendu {a} — {t}" for k, f, i, lu, a, t in e)


def cas_detecte_une_copie_fausse():
    """Le contrôle voit une copie divergente (fichier actif temporaire, retiré après)."""
    import tempfile
    import shutil
    with tempfile.TemporaryDirectory() as d:
        d = Path(d)
        (d / "docs" / "attentes").mkdir(parents=True)
        shutil.copy(RACINE / "docs" / "regles.yaml", d / "docs" / "regles.yaml")
        (d / "docs" / "attentes" / "faux.md").write_text("Le Marché est périmé après 24 h.\nTaxe de 10 % sur les ventes.\n"
                                                        "Remplace l'ancien « Marché de moins de 24 h ».\n", encoding="utf-8")
        (d / "docs" / "regles-utilisateur.md").write_text("| 2026-12-01 | Marché périmé après 24 h |\n", encoding="utf-8")
        e = ecarts(d)
        assert sorted((k, i) for k, f, i, *_ in e) == [("marche_fraicheur_h", 1), ("taxe_vente", 2)], e


if __name__ == "__main__":
    n = ok = 0
    for nom, f in list(globals().items()):
        if nom.startswith("cas_") and callable(f):
            n += 1
            try:
                f()
                ok += 1
                print("OK ", nom)
            except AssertionError as x:
                print("ÉCHEC", nom, ":", str(x)[:3000])
    for k, f, x in divergences_disparues():
        print(f"avertissement : divergence listée absente ({k}, {f}, « {x} ») : à retirer de docs/regles.yaml")
    print(f"{ok}/{n}")
    sys.exit(0 if ok == n else 1)

"""Tests de docs/ligne.yaml, le seul plan du projet (point B, 15/12/2026) : python -I pipelines/test_ligne.py

- exactement une étape en_cours ; champs id, but, porte, statut (fait | en_cours | attend), jeux, utilisateur ;
- chaque porte est une commande qui existe (script de pipelines/ présent, chaque option et valeur de --porte connues du script) ;
- un nouveau fichier docs/**/plan*, refonte* ou conception* hors de la liste figée ci-dessous fait échouer le test :
  « ajoute une étape à docs/ligne.yaml ».
"""
import fnmatch
import shlex
import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
LIGNE = RACINE / "docs" / "ligne.yaml"
STATUTS = {"fait", "en_cours", "attend"}
IDS = ["passage-fiable", "bv-juge", "hn-routine", "hn-juge", "niveau-1-tous", "matchengine"]
MOTIFS = ("plan*", "refonte*", "conception*")
# Plans existants le 15/12/2026, figés : tout autre fichier de ce nom est un plan parallèle.
FIGES = {
    "docs/conception-a-faire.md",
    "docs/conceptions-a-faire.md",
    "docs/plan-basketvibe-100.md",
    "docs/plan-conception-iso-basketvibe.md",
    "docs/refonte-v2/plan-reprise.md",
    "docs/refonte-v2/plan.md",
    "docs/refonte-v3/conception-5n-que-faire.md",
    "docs/refonte-v3/plan-5n-que-faire.md",
    "docs/refonte-v3/plan.md",
}


def charger(chemin=LIGNE) -> list:
    import yaml
    if not Path(chemin).is_file():
        return []
    return (yaml.safe_load(Path(chemin).read_text(encoding="utf-8")) or {}).get("etapes") or []


def porte_existe(porte: str, racine=RACINE) -> tuple[bool, str]:
    """(vrai, '') si la porte est « python -I pipelines/<script>.py … » avec un script présent qui connaît chaque option
    et chaque valeur de --porte ; sinon (faux, raison)."""
    try:
        mots = shlex.split(porte or "")
    except ValueError as e:
        return False, f"porte illisible : {e}"
    scripts = [m for m in mots if m.endswith(".py")]
    if mots[:2] != ["python", "-I"] or len(scripts) != 1:
        return False, "attendu : python -I pipelines/<script>.py …"
    f = Path(racine) / scripts[0]
    if not f.is_file():
        return False, f"{scripts[0]} absent"
    src = f.read_text(encoding="utf-8")
    for i, m in enumerate(mots):
        if m.startswith("--") and f'"{m}"' not in src:
            return False, f"option {m} inconnue de {scripts[0]}"
        if i and mots[i - 1] == "--porte" and f'"{m}"' not in src:
            return False, f"porte {m} inconnue de {scripts[0]}"
    return True, ""


def plans_hors_ligne(racine=RACINE) -> list:
    docs = Path(racine) / "docs"
    fs = (p.relative_to(racine).as_posix() for p in docs.rglob("*") if p.is_file())
    return sorted(f for f in fs if any(fnmatch.fnmatch(Path(f).name.lower(), m) for m in MOTIFS) and f not in FIGES)


def cas():
    etapes = charger()
    yield "ligne : docs/ligne.yaml présent avec des étapes", bool(etapes)
    yield "ligne : les 6 étapes dans l'ordre (passage-fiable, bv-juge, hn-routine, hn-juge, niveau-1-tous, matchengine)", \
        [e.get("id") for e in etapes] == IDS
    yield "ligne : chaque étape a id, but, porte, statut, jeux, utilisateur", bool(etapes) and all(
        {"id", "but", "porte", "statut", "jeux", "utilisateur"} <= set(e) and e["but"] and e["utilisateur"]
        and isinstance(e["jeux"], list) and e["jeux"] for e in etapes)
    yield "ligne : statut parmi fait, en_cours, attend", bool(etapes) and all(e.get("statut") in STATUTS for e in etapes)
    yield "ligne : exactement une étape en_cours", sum(e.get("statut") == "en_cours" for e in etapes) == 1
    yield "ligne : passage-fiable en cours au départ, porte avancement.py --porte passage-7j", any(
        e.get("id") == "passage-fiable" and e.get("statut") in ("en_cours", "fait")
        and e.get("porte") == "python -I pipelines/avancement.py --porte passage-7j" for e in etapes)
    yield "ligne : bv-juge a pour porte jugement.py basketvibe --serie 3", any(
        e.get("id") == "bv-juge" and e.get("porte") == "python -I pipelines/jugement.py basketvibe --serie 3" for e in etapes)
    for e in etapes:
        ok, raison = porte_existe(e.get("porte", ""))
        yield f"porte de {e.get('id')} : commande qui existe" + ("" if ok else f" — {raison}"), ok
    hors = plans_hors_ligne()
    yield "plans : aucun nouveau docs/**/plan*, refonte*, conception*" + \
        ("" if not hors else f" — ajoute une étape à docs/ligne.yaml ({', '.join(hors)})"), not hors


def cas_garde(racine_tmp):
    """La garde des plans et la vérification des portes, sur un dépôt temporaire."""
    (racine_tmp / "docs" / "x").mkdir(parents=True)
    (racine_tmp / "pipelines").mkdir()
    (racine_tmp / "pipelines" / "outil.py").write_text('p.add_argument("--porte")\nPORTES = {"a-b": 1}\n', encoding="utf-8")
    yield "garde : aucun plan → rien", plans_hors_ligne(racine_tmp) == []
    (racine_tmp / "docs" / "x" / "Plan-nouveau.md").write_text("x", encoding="utf-8")
    yield "garde : docs/x/Plan-nouveau.md détecté", plans_hors_ligne(racine_tmp) == ["docs/x/Plan-nouveau.md"]
    yield "porte : script et valeur connus → existe", porte_existe("python -I pipelines/outil.py --porte a-b", racine_tmp)[0]
    yield "porte : valeur inconnue → refusée", not porte_existe("python -I pipelines/outil.py --porte z", racine_tmp)[0]
    yield "porte : option inconnue → refusée", not porte_existe("python -I pipelines/outil.py --serie 3", racine_tmp)[0]
    yield "porte : script absent → refusée", not porte_existe("python -I pipelines/absent.py", racine_tmp)[0]
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from fin_etape import etape_en_cours
    (racine_tmp / "pipelines" / "ferme.py").write_text("print('3 jours sur 7')\nraise SystemExit(1)\n", encoding="utf-8")
    (racine_tmp / "docs" / "ligne.yaml").write_text(
        "etapes:\n  - {id: e1, but: but un, porte: python -I pipelines/ferme.py, statut: en_cours}\n"
        "  - {id: e2, but: but deux, porte: python -I pipelines/ferme.py, statut: attend}\n", encoding="utf-8")
    lignes = etape_en_cours(racine_tmp)
    yield "fin_etape : étape en cours et porte fermée avec sa dernière ligne", \
        lignes == ["étape en cours : e1 — but un", "porte : python -I pipelines/ferme.py → fermée (code 1) : 3 jours sur 7"]
    (racine_tmp / "docs" / "ligne.yaml").write_text("etapes: []\n", encoding="utf-8")
    yield "fin_etape : aucune étape en cours → dit le nombre", "0 étapes en_cours" in etape_en_cours(racine_tmp)[0]


if __name__ == "__main__":
    import tempfile
    sys.stdout.reconfigure(encoding="utf-8")
    with tempfile.TemporaryDirectory() as d:
        jeux = list(cas()) + list(cas_garde(Path(d)))
    echecs = 0
    for nom, ok in jeux:
        echecs += not ok
        print(("OK " if ok else "ECHEC "), nom)
    print(f"{len(jeux) - echecs}/{len(jeux)}")
    sys.exit(1 if echecs else 0)

"""État de fin d'étape, lecture seule : python -I pipelines/fin_etape.py

Conçu le 2026-11-09 (critère T4, journal-aujourdhui.md « Garde-fous mécaniques »).
Imprime : branche, HEAD, origin/main, commits d'avance sur origin/main, `git status --short`,
dernière ligne de sortie de chaque pipelines/test_*.py, puis l'étape en cours de docs/ligne.yaml et l'état de sa porte (15/12).
Aucun fetch, aucune écriture git. Code retour 1 si HEAD n'est pas contenu dans origin/main ou si un test est rouge (18/11) ;
l'état de la porte n'y entre pas.
Tests : test_fin_etape.py ; etape_en_cours : test_ligne.py.
"""

import re
import shlex
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path


def git(cwd, *args) -> subprocess.CompletedProcess:
    return subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True, encoding="utf-8")


def derniere_ligne(cwd, fichier: Path) -> str:
    try:
        r = subprocess.run([sys.executable, "-I", str(fichier)], cwd=cwd, capture_output=True,
                           text=True, encoding="utf-8", errors="replace", timeout=300)
    except subprocess.TimeoutExpired:
        return "(délai dépassé)"
    forme = [l.strip() for l in r.stdout.splitlines() if re.fullmatch(r"\s*\d+/\d+\s*", l)]  # 17/11 : « N/N » de stdout d'abord
    lignes = [l for l in (r.stdout + "\n" + r.stderr).splitlines() if l.strip()]
    fin = forme[-1] if forme else lignes[-1].strip() if lignes else "(aucune sortie)"
    return fin if r.returncode == 0 else f"{fin} [code {r.returncode}]"


def lignes_tests(racine, fichiers: list) -> list:
    """31/12 : quatre tests à la fois (un par un : plus de 3 minutes), résultats rendus dans l'ordre des fichiers."""
    with ThreadPoolExecutor(4) as ex:
        return list(ex.map(lambda f: derniere_ligne(racine, f), fichiers))


def rapport(cwd=None) -> int:
    racine = Path(git(cwd, "rev-parse", "--show-toplevel").stdout.strip() or ".")
    head = git(cwd, "rev-parse", "HEAD").stdout.strip()
    om = git(cwd, "rev-parse", "--verify", "--quiet", "refs/remotes/origin/main").stdout.strip()
    print(f"branche : {git(cwd, 'rev-parse', '--abbrev-ref', 'HEAD').stdout.strip()}")
    print(f"HEAD : {head[:12] or '?'}")
    print(f"origin/main : {om[:12] or '?'}")
    avance = git(cwd, "log", "--oneline", f"{om}..HEAD").stdout.strip() if om else ""
    print(f"commits d'avance sur origin/main : {len(avance.splitlines())}")
    if avance:
        print(avance)
    statut = git(cwd, "status", "--short").stdout.rstrip()
    print("git status --short :" + ("\n" + statut if statut else " (propre)"))
    print("tests :")
    rouges = []
    fichiers = sorted((racine / "pipelines").glob("test_*.py"))
    for fichier, fin in zip(fichiers, lignes_tests(racine, fichiers)):
        print(f"  {fichier.name} : {fin}")
        if rouge(fin):
            rouges.append(fichier.name)
    print(f"tests rouges : {len(rouges)}" + (f" ({', '.join(rouges)})" if rouges else ""))
    for ligne in etape_en_cours(racine):
        print(ligne)
    contenu = bool(om) and git(cwd, "merge-base", "--is-ancestor", "HEAD", om).returncode == 0
    print("HEAD dans origin/main : " + ("oui" if contenu else "NON"))
    return 0 if contenu and not rouges else 1


def etape_en_cours(racine) -> list:
    """15/12 (point B) : « étape en cours : … » et « porte : … → ouverte | fermée » d'après docs/ligne.yaml (lecture seule).
    La porte est lancée telle quelle, python remplacé par l'interpréteur courant."""
    f = Path(racine) / "docs" / "ligne.yaml"
    if not f.is_file():
        return ["étape en cours : (docs/ligne.yaml absent)"]
    import yaml
    etapes = (yaml.safe_load(f.read_text(encoding="utf-8")) or {}).get("etapes") or []
    en_cours = [e for e in etapes if e.get("statut") == "en_cours"]
    if len(en_cours) != 1:
        return [f"étape en cours : {len(en_cours)} étapes en_cours dans docs/ligne.yaml (une seule attendue)"]
    e = en_cours[0]
    mots = shlex.split(e.get("porte") or "")
    if mots and mots[0] == "python":
        mots[0] = sys.executable
    try:
        r = subprocess.run(mots, cwd=racine, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=300)
        lignes = [l.strip() for l in (r.stdout + "\n" + r.stderr).splitlines() if l.strip()]
        etat = ("ouverte" if r.returncode == 0 else f"fermée (code {r.returncode})") + (f" : {lignes[-1]}" if lignes else "")
    except (OSError, subprocess.TimeoutExpired) as x:
        etat = f"illisible ({type(x).__name__})"
    return [f"étape en cours : {e.get('id')} — {e.get('but')}", f"porte : {e.get('porte')} → {etat}"]


def rouge(fin: str) -> bool:
    """18/11 : test rouge = code retour non nul, délai dépassé, ou dernière ligne N/M avec N < M."""
    m = re.fullmatch(r"(\d+)/(\d+)", fin)
    return "[code " in fin or fin == "(délai dépassé)" or (m is not None and int(m.group(1)) < int(m.group(2)))


if __name__ == "__main__":
    sys.exit(rapport())

"""Étape « Fusionner dans main » de fusion-claude.yml, jouée sur un dépôt jetable.

Cas du 23/12 : main déjà poussé par la session, branche supprimée par le nettoyage → pas d'échec.
"""
import os
import subprocess
import sys
import tempfile
import textwrap
from pathlib import Path

YML = Path(__file__).resolve().parent.parent / ".github/workflows/fusion-claude.yml"


def script():
    bloc = YML.read_text(encoding="utf-8").split("- name: Fusionner dans main")[1].split("run: |\n", 1)[1]
    return textwrap.dedent(bloc)


def git(d, *a):
    return subprocess.run(["git", "-C", str(d), *a], check=True, capture_output=True, text=True).stdout.strip()


def jouer(fusionnee, supprimee):
    with tempfile.TemporaryDirectory() as t:
        t = Path(t)
        os.environ.update(GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@t", GIT_COMMITTER_NAME="t",
                          GIT_COMMITTER_EMAIL="t@t", GIT_CONFIG_GLOBAL=os.devnull)
        subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(t / "o")], check=True)
        subprocess.run(["git", "clone", "-q", str(t / "o"), str(t / "c")], check=True, capture_output=True)
        c = t / "c"
        git(c, "commit", "-q", "--allow-empty", "-m", "base")
        git(c, "push", "-q", "origin", "HEAD:main")
        git(c, "commit", "-q", "--allow-empty", "-m", "travail")
        sha = git(c, "rev-parse", "HEAD")
        git(c, "push", "-q", "origin", "HEAD:claude/x")
        if fusionnee:
            git(c, "push", "-q", "origin", "HEAD:main")
        if supprimee:
            git(c, "push", "-q", "origin", ":claude/x")
        r = subprocess.run(["bash", "-e", "-c", script()], cwd=c, capture_output=True, text=True,
                           env={**os.environ, "GITHUB_REF_NAME": "claude/x", "GITHUB_SHA": sha,
                                "GITHUB_STEP_SUMMARY": str(t / "s")})
        dans_main = subprocess.run(["git", "-C", str(t / "o"), "merge-base", "--is-ancestor", sha, "main"]).returncode == 0
        return r.returncode == 0, dans_main


CAS = [
    ("déjà dans main, branche supprimée", jouer(True, True), (True, True)),
    ("branche à fusionner", jouer(False, False), (True, True)),
    ("branche supprimée sans fusion : échec signalé", jouer(False, True), (False, False)),
]

if __name__ == "__main__":
    echecs = 0
    for nom, obtenu, attendu in CAS:
        ok = obtenu == attendu
        echecs += not ok
        print("OK " if ok else "ECHEC", nom, "" if ok else f"→ {obtenu}")
    print(f"{len(CAS) - echecs}/{len(CAS)}")
    sys.exit(1 if echecs else 0)

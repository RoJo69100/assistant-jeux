"""Hook SessionStart : en session cloud (CLAUDE_CODE_REMOTE=true), installe requirements.txt si psycopg ou yaml (PyYAML) manque,
et place la session sur main (28/12, utilisateur : aucune branche ; la plateforme en crée une locale à chaque démarrage).

Sur les PC locaux : ne fait rien. N'échoue jamais (code 0) pour ne pas bloquer le démarrage.
"""

import importlib.util
import os
import subprocess
import sys
import time
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent


MODULES = ("psycopg", "yaml")  # yaml : PyYAML, lu par le plan du jour (expériences, config du jeu)


def sur_main(cwd=RACINE, attente=time.sleep) -> str | None:
    """Quitte la branche claude/… du démarrage pour main ; rien si elle porte des commits ou des modifications à elle."""
    git = lambda *a: subprocess.run(["git", *a], cwd=cwd, capture_output=True, text=True)  # noqa: E731
    branche = git("rev-parse", "--abbrev-ref", "HEAD").stdout.strip()
    if not branche.startswith("claude/"):
        return None
    for essai in range(3):  # le `git pull` du démarrage tourne en même temps : verrou possible
        git("fetch", "origin", "main")
        if git("status", "--porcelain", "--untracked-files=no").stdout.strip() or git("merge-base", "--is-ancestor", "HEAD", "origin/main").returncode:
            return f"BRANCHE : {branche} a un travail absent de main — python -I pipelines/fusion_main.py, puis git checkout main."
        if git("checkout", "-B", "main", "origin/main").returncode == 0:
            return "BRANCHE : session sur main ; tout se pousse sur main (python -I pipelines/fusion_main.py), aucune branche."
        attente(2)
    return f"BRANCHE : toujours sur {branche} — git checkout -B main origin/main avant tout commit."


def main() -> int:
    if os.environ.get("CLAUDE_CODE_REMOTE") != "true":
        return 0
    # 26/12 : une branche fusionnée puis supprimée reste connue en local → fausse alerte « commits non poussés »
    subprocess.run(["git", "config", "fetch.prune", "true"], cwd=RACINE, capture_output=True, text=True)
    if message := sur_main():
        print(message)
    if all(importlib.util.find_spec(m) for m in MODULES):
        return 0
    r = subprocess.run([sys.executable, "-m", "pip", "install", "-q", "-r", str(RACINE / "requirements.txt")],
                       capture_output=True, text=True)
    print("DÉPENDANCES : installées (cloud)." if r.returncode == 0
          else f"DÉPENDANCES : échec de pip install — {r.stderr.strip()[-200:]}")
    if not os.environ.get("SUPABASE_DB_URL_RO") and not (RACINE / ".env").exists():
        print("SUPABASE_DB_URL_RO absente : sql.py et la recette ne liront pas la base ; connecteur Supabase en repli.")
    return 0


if __name__ == "__main__":
    sys.exit(main())

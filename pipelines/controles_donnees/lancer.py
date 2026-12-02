"""Contrôles de données sur la base réelle, lancés à part (jamais par fin_etape) : python -I pipelines/controles_donnees/lancer.py

Un test unitaire (pipelines/test_*.py) ne dépend pas de l'état de la base ; tout ce qui lit la base en direct est ici (02/12).
Code retour 1 si un contrôle est rouge.
"""
import subprocess
import sys
from pathlib import Path

ICI = Path(__file__).resolve().parent

if __name__ == "__main__":
    rouges = []
    for f in sorted(ICI.glob("test_*.py")):
        r = subprocess.run([sys.executable, "-I", str(f)], capture_output=True, text=True, encoding="utf-8", errors="replace")
        fin = ([l for l in (r.stdout + r.stderr).splitlines() if l.strip()] or ["(aucune sortie)"])[-1]
        print(f"{f.name} : {fin}" + (f" [code {r.returncode}]" if r.returncode else ""))
        if r.returncode:
            rouges.append(f.name)
    print(f"contrôles rouges : {len(rouges)}")
    sys.exit(1 if rouges else 0)

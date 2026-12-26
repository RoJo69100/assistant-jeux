"""Tests de pipelines/deps_cloud.py (26/12) : sans réseau ni git réel. Lancer : python -I pipelines/test_deps_cloud.py"""
import os
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import deps_cloud as dc  # noqa: E402


def appels(distant: str) -> list:
    vus, run, env = [], dc.subprocess.run, os.environ.get("CLAUDE_CODE_REMOTE")
    dc.subprocess.run = lambda c, **k: vus.append(c) or subprocess.CompletedProcess(c, 0, "", "")
    os.environ["CLAUDE_CODE_REMOTE"] = distant
    try:
        dc.main()
    finally:
        dc.subprocess.run = run
        os.environ.pop("CLAUDE_CODE_REMOTE") if env is None else os.environ.__setitem__("CLAUDE_CODE_REMOTE", env)
    return vus


PRUNE = ["git", "config", "fetch.prune", "true"]
cas = [("cloud : les branches supprimées sont oubliées au fetch (fausse alerte « commits non poussés »)", PRUNE in appels("true")),
       ("PC local : aucune commande", appels("false") == [])]
for nom, ok in cas:
    print(("OK     " if ok else "ECHEC  ") + nom)
print(f"{sum(ok for _, ok in cas)}/{len(cas)}")
sys.exit(0 if all(ok for _, ok in cas) else 1)

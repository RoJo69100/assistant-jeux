"""Tests de pipelines/deps_cloud.py (26/12) : sans réseau ni git réel. Lancer : python -I pipelines/test_deps_cloud.py"""
import os
import subprocess
import sys
import tempfile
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


def demarrage(travail_en_cours: bool) -> tuple:
    """(branche après sur_main, message) d'une session démarrée sur claude/x."""
    with tempfile.TemporaryDirectory() as t:
        g = lambda d, *a: subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", "-c", "commit.gpgsign=false", *a],  # noqa: E731
                                         cwd=d, capture_output=True, text=True, check=True).stdout.strip()
        g(t, "init", "-q", "--bare", "-b", "main", "o.git")
        g(t, "clone", "-q", "o.git", "s")
        s = Path(t) / "s"
        g(s, "checkout", "-q", "-B", "main")
        g(s, "commit", "-q", "--allow-empty", "-m", "base")
        g(s, "push", "-q", "origin", "main")
        g(s, "checkout", "-q", "-b", "claude/x")
        if travail_en_cours:
            g(s, "commit", "-q", "--allow-empty", "-m", "travail")
        m = dc.sur_main(s, attente=lambda x: None)
        return g(s, "rev-parse", "--abbrev-ref", "HEAD"), m


PRUNE = ["git", "config", "fetch.prune", "true"]
cas = [("cloud : les branches supprimées sont oubliées au fetch (fausse alerte « commits non poussés »)", PRUNE in appels("true")),
       ("cloud : la session quitte claude/x pour main", demarrage(False)[0] == "main"),
       ("cloud : une branche avec un commit absent de main n'est pas quittée, et c'est dit",
        demarrage(True)[0] == "claude/x" and "absent de main" in demarrage(True)[1]),
       ("PC local : aucune commande", appels("false") == [])]
for nom, ok in cas:
    print(("OK     " if ok else "ECHEC  ") + nom)
print(f"{sum(ok for _, ok in cas)}/{len(cas)}")
sys.exit(0 if all(ok for _, ok in cas) else 1)

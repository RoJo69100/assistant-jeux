"""Test de pipelines/chemin_rapide.py : quels fichiers évitent les tests avant fusion.

Lancer : python pipelines/test_chemin_rapide.py   (code 1 si un cas se trompe)
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from chemin_rapide import hors_chemin  # noqa: E402

CAS = [
    ("outputs seuls", hors_chemin(["outputs/basketvibe/que-faire-2026-12-21.md", "outputs/basketvibe/briefs/a/b.md"]), []),
    ("avancement", hors_chemin(["docs/avancement.md"]), []),
    ("étude et résumé du lundi", hors_chemin(["docs/etudes/2026-12-21-match-engine.md", "docs/etudes/match-engine-etat.json",
                                             "docs/fiches/basketvibe/resume.md"]), []),
    ("journal des passages", hors_chemin(["docs/journal-aujourdhui.md", "outputs/hockeynation/que-faire-2026-12-26.md"]), []),
    ("liste vide", hors_chemin([]), []),
    ("code", hors_chemin(["outputs/a.md", "pipelines/aujourdhui.py"]), ["pipelines/aujourdhui.py"]),
    ("workflow", hors_chemin([".github/workflows/fusion-claude.yml"]), [".github/workflows/fusion-claude.yml"]),
    ("autre doc", hors_chemin(["docs/ligne.yaml", "docs/fiches/basketvibe/autre.md"]), ["docs/ligne.yaml", "docs/fiches/basketvibe/autre.md"]),
    ("faux ami : dossier voisin", hors_chemin(["outputs-copie/a.md", "xoutputs/a.md"]), ["outputs-copie/a.md", "xoutputs/a.md"]),
    ("test cassé", hors_chemin(["pipelines/test_essai_porte_casse.py"]), ["pipelines/test_essai_porte_casse.py"]),
]

if __name__ == "__main__":
    echecs = 0
    for nom, obtenu, attendu in CAS:
        ok = obtenu == attendu
        echecs += not ok
        print(("OK " if ok else "ECHEC "), nom, "" if ok else f"→ {obtenu!r} au lieu de {attendu!r}")
    print(f"{len(CAS) - echecs}/{len(CAS)}")
    sys.exit(1 if echecs else 0)

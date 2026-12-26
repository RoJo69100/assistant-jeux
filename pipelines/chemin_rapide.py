"""Chemin rapide de la fusion dans main : un push qui ne touche que ces fichiers ne passe pas par les tests.

  git diff --name-only <base> HEAD | python -I pipelines/chemin_rapide.py
Code 0 = tout est du chemin rapide (liste vide comprise) ; code 1 = un fichier au moins l'est pas, il est nommé sur stdout.
Chemins : outputs/** et docs/avancement.md (règle du 21/12) ; docs/etudes/** et docs/fiches/<jeu>/resume.md, que le passage
quotidien du lundi écrit aussi (commit bc8daa5 du 21/12 : mesuré sur les 7 derniers jours, c'est le seul écart).
26/12 : docs/journal-aujourdhui.md, journal de durée écrit par chaque passage Hockey Nation (un test rouge étranger le bloquait).
Tests : test_chemin_rapide.py.
"""

import fnmatch
import sys

MOTIFS = ("outputs/*", "docs/avancement.md", "docs/journal-aujourdhui.md", "docs/etudes/*", "docs/fiches/*/resume.md")


def hors_chemin(fichiers) -> list[str]:
    return [f for f in (x.strip() for x in fichiers) if f and not any(fnmatch.fnmatchcase(f, m) for m in MOTIFS)]


if __name__ == "__main__":
    autres = hors_chemin(sys.stdin.read().splitlines())
    for f in autres:
        print(f)
    sys.exit(1 if autres else 0)

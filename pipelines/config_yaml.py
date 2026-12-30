"""Lecture d'un YAML relu en boucle (configuration d'un jeu, conseils) : analysé une fois par contenu (30/12).

Sous `python -I` (la porte de tests), PyYAML n'a pas son chargeur C : relire le même fichier des milliers de fois faisait
dépasser le délai des tests. Le cache porte sur le contenu, donc un fichier modifié est relu ; chaque appel rend une copie.
"""
import copy
import functools
from pathlib import Path


@functools.lru_cache(maxsize=32)
def _analyse(texte: str):
    import yaml
    return yaml.safe_load(texte)


def lire(chemin):
    return copy.deepcopy(_analyse(Path(chemin).read_text(encoding="utf-8")))

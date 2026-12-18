"""Interrupteur amical_auto (18/12/2026, étape 2 du plan d'action : l'amical sort du chemin critique).

Clé `amical_auto` de docs/attentes/jeux/basketvibe.yaml, booléen, défaut FAUX. Faux : le passage ne génère aucune fiche d'amical, aucune
porte ni aucun export n'est demandé à cause d'un amical, l'étiquetage des expériences et l'étude Match Engine sont en pause ; la fiche
reste faisable à la demande (python -I pipelines/fiche_amical_basketvibe.py <jour> <clé>). Vrai : comportement d'avant le 18/12.

Un seul accesseur, `actif()` : les consommateurs l'appellent par `amical_auto.actif()` (jamais `from amical_auto import actif`).
Module sans autre import que yaml : importable depuis tout module sans cycle.
"""
import functools
from pathlib import Path

import yaml

CONFIG = Path(__file__).resolve().parent.parent / "docs" / "attentes" / "jeux" / "basketvibe.yaml"


@functools.cache
def actif() -> bool:
    """Vrai seulement si la clé amical_auto vaut vrai dans basketvibe.yaml ; absente ou autre valeur : faux."""
    conf = yaml.safe_load(CONFIG.read_text(encoding="utf-8")) or {}
    return conf.get("amical_auto") is True

"""Jauge après une signature (gold.bv_academy_gauge_projection) : le 09/12, le jeu affiche 61 % → 24 % pour la signature de
Malik Masson (capture de l'utilisateur). L'hypothèse « jauge ÷ 2 » du manuel [M§4.2] donnait 30,5. Facteur observé 24/61 :
UNE SEULE MESURE, à confirmer à la prochaine signature. Le test lit la dernière définition de la vue dans sql/gold (numéro le plus
haut) et calcule la jauge de départ « après une signature » pour 61.

  python -I pipelines/test_academie_signature.py
"""
import re
import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
VUE = "gold.bv_academy_gauge_projection"


def derniere_definition():
    fichiers = sorted(f for f in (RACINE / "sql" / "gold").glob("*.sql") if f"view {VUE}" in f.read_text(encoding="utf-8"))
    return fichiers[-1], fichiers[-1].read_text(encoding="utf-8")


def jauge_apres_signature(s):
    """Évalue l'expression SQL du scénario « après une signature » (forme `round(s <op> <nombre> ..., 1)`)."""
    _, sql = derniere_definition()
    m = re.search(r"'après une signature',\s*round\((.+?),\s*1\)\s*from", sql)
    assert m, "expression du scénario « après une signature » introuvable"
    expr = m.group(1)
    assert re.fullmatch(r"[s0-9.\s*/+\-()]+", expr), expr
    return round(eval(expr, {"__builtins__": {}}, {"s": s}), 1)  # noqa: S307 (expression vérifiée ci-dessus)


def cas():
    f, sql = derniere_definition()
    yield f"dernière définition lue : {f.name}", True
    yield "61 → 24 après signature (capture du 09/12, Malik Masson)", abs(jauge_apres_signature(61) - 24) <= 0.5
    yield "l'hypothèse ÷ 2 n'est plus appliquée", "s / 2.0" not in sql
    yield "la vue dit que c'est une seule mesure", "une seule mesure" in sql


if __name__ == "__main__":
    res = list(cas())
    for nom, ok in res:
        print(("OK  " if ok else "ECHEC  ") + nom)
    print(f"{sum(ok for _, ok in res)}/{len(res)}")
    sys.exit(0 if all(ok for _, ok in res) else 1)

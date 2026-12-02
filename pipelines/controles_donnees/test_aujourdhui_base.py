"""Contrôle sur la base réelle (sorti de test_aujourdhui.py, option --base, le 02/12) : gold.bv_couverture_pages.

Lancer : python -I pipelines/controles_donnees/test_aujourdhui_base.py   (code 1 si un contrôle échoue). Jamais par fin_etape.
"""
import importlib.util
import sys
from pathlib import Path

DOSSIER = Path(__file__).resolve().parent.parent


def cas_base():
    """R4, sur la base (option --base) : un type de page sans lecteur sort en alerte, un type lu n'en porte pas."""
    spec = importlib.util.spec_from_file_location("sqlmod", DOSSIER / "sql.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    cols, lignes = mod.executer("select type_page, lu_par_silver, alerte from gold.bv_couverture_pages")
    par = {l[0]: dict(zip(cols, l)) for l in lignes}
    yield "R4 base : /api/v1/teams/<id>/tactics reçu, aucun lecteur silver : « page reçue, non lue »", \
        par.get("/api/v1/teams/<id>/tactics", {}).get("alerte") == "page reçue, non lue"
    yield "R4 base : /api/v1/teams/<id>/academy lu par silver, sans alerte", \
        par.get("/api/v1/teams/<id>/academy", {}).get("lu_par_silver") == "oui" and par["/api/v1/teams/<id>/academy"]["alerte"] is None
    yield "R4 base : friendlies lue par gold seulement, signalée comme telle", \
        par.get("/api/v1/teams/<id>/friendlies", {}).get("alerte") == "lue par gold seulement"
    yield "R4 base : toute ligne sans lecteur porte une alerte", all(v["alerte"] for v in par.values() if v["lu_par_silver"] == "non")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    jeux = list(cas_base())
    echecs = sum(not ok for _, ok in jeux)
    for nom, ok in jeux:
        print(("OK " if ok else "ECHEC "), nom)
    print(f"{len(jeux) - echecs}/{len(jeux)}")
    sys.exit(1 if echecs else 0)

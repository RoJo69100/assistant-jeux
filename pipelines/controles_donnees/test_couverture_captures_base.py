"""Couverture des captures sur la base réelle (partie B sortie de test_couverture_captures.py le 02/12).

Lancer : python -I pipelines/controles_donnees/test_couverture_captures_base.py   (code 1 si un contrôle échoue). Jamais par fin_etape.
"""
import importlib.util
import sys
from pathlib import Path

DOSSIER = Path(__file__).resolve().parent.parent


def main() -> int:
    echecs = 0

    def controle(nom, ok, detail=""):
        nonlocal echecs
        echecs += 0 if ok else 1
        print(f"{'ok ' if ok else 'ÉCHEC'} {nom}{' : ' + detail if detail else ''}")

    # --- B. base réelle ---
    try:
        spec = importlib.util.spec_from_file_location("sqlmod", DOSSIER / "sql.py")
        sqlmod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(sqlmod)
        _, l = sqlmod.executer("select count(*) from gold.derniere_capture")
        vivant = True
    except BaseException as e:  # noqa: BLE001 - SystemExit de sql.py sans .env
        vivant = False
        print(f"IGNORÉ partie B (base non joignable depuis cette machine : {str(e)[:80]})")
    if vivant:
        def un(sql):
            return sqlmod.executer(sql)[1][0]
        n_jeux = un("select count(distinct game) from bronze.raw_pages")[0]
        controle("derniere_capture : une ligne par jeu", un("select count(*) from gold.derniere_capture")[0] == n_jeux, f"{n_jeux} jeux")
        controle("couverture_captures : une ligne par (jeu, page_type)",
                 un("select count(*) from gold.couverture_captures")[0] == un("select count(*) from (select distinct game, page_type from bronze.raw_pages) t")[0])
        controle("couverture_captures : total = bronze.raw_pages",
                 un("select sum(n_total) from gold.couverture_captures")[0] == un("select count(*) from bronze.raw_pages")[0])
        controle("derniere_capture : libellé", un("select bool_and(ligne ~ '^Dernière capture il y a (moins d''1|[0-9]+) h$') from gold.derniere_capture")[0] is True)
        controle("bv_captures_manquantes : clubs > 7 jours seulement",
                 un("select count(*) from gold.bv_captures_manquantes where kind = 'club' and age_j <= 7")[0] == 0)
        controle("bv_captures_manquantes : matchs des 14 derniers jours joués",
                 un("select count(*) from gold.bv_captures_manquantes m where kind = 'match' and (m.day < (now() at time zone 'Europe/Paris')::date - 14 "
                    "or m.manque = '')")[0] == 0)
    else:
        echecs += 1

    print(f"\n{'TOUT VERT' if not echecs else str(echecs) + ' ÉCHEC(S)'}")
    return 1 if echecs else 0


if __name__ == "__main__":
    sys.exit(main())

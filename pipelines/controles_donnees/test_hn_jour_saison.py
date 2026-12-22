"""Contrôle du jour 1 de la saison Hockey Nation sur la vraie base (bug du 22/12 : J33 affiché au lieu de J59).

Lancer : python -I pipelines/controles_donnees/test_hn_jour_saison.py   (code 1 si un contrôle échoue)
Référence indépendante : le jour de saison que le jeu met sur les matchs de ligue (silver.hn_games.season_day).
Requêtes simples exprès : une sous-requête imbriquée était refusée par le pare-feu (403 Cloudflare).
"""
import importlib.util
import sys
from datetime import date, timedelta
from pathlib import Path

spec = importlib.util.spec_from_file_location("sqlmod", Path(__file__).resolve().parent.parent / "sql.py")
sqlmod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(sqlmod)

DERNIER_MATCH = ("select (scheduled_at at time zone 'Europe/Paris')::date as d, season_day from silver.hn_games "
                 "where game_type = 'League' and team_level = 'PRO' order by scheduled_at desc limit 1")


def main() -> int:
    echecs = 0
    jour_match, rang = sqlmod.executer(DERNIER_MATCH)[1][0]
    attendu = date.fromisoformat(str(jour_match)) - timedelta(days=rang - 1)
    for vue in ("gold.hn_today", "adapt.hockeynation_season"):
        day1 = str(sqlmod.executer(f"select day1 from {vue}")[1][0][0])
        ok = day1 == attendu.isoformat()
        echecs += 0 if ok else 1
        print(f"{'ok ' if ok else 'ÉCHEC'} {vue} : day1 {day1}, matchs de ligue {attendu}")
    print(f"{2 - echecs}/2")
    return 1 if echecs else 0


if __name__ == "__main__":
    sys.exit(main())

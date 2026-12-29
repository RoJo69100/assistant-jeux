"""29/12 (utilisateur, « Corriger la lenteur ») : le plan tombait sur le délai de 8 s de sql_ro.

Cause mesurée : silver.bv_api filtrait sur payload->>'status', donc relisait le JSON entier de chaque page d'API
à chaque requête (bv_captures_manquantes 13 à 17 s, matchs_en_base 14 s). Hors ligne : contrôle des définitions.
Lancer : python -I pipelines/test_requetes_rapides.py
"""
import re
import sys
from pathlib import Path

DOSSIER = Path(__file__).resolve().parent
sys.path.insert(0, str(DOSSIER))
import test_aujourdhui as ta  # noqa: E402

MIGRATION = DOSSIER.parent / "sql" / "core" / "052_bv_api_rapide.sql"


def cas():
    sql = MIGRATION.read_text(encoding="utf-8") if MIGRATION.exists() else ""
    code = "\n".join(l for l in sql.splitlines() if not l.lstrip().startswith("--"))
    yield "052 : bv_api filtre sur la colonne http_status", "r.http_status = 200" in code
    yield "052 : plus aucune lecture de payload->>'status'", bool(code) and "payload ->> 'status'" not in code and "payload->>'status'" not in code
    yield "052 : le filtre JSON de bv_club_roster passe après le filtre sur le chemin (offset 0)", bool(re.search(r"offset 0\s*\)", code))
    q = ta.auj.REQUETES["matchs_en_base"]
    yield "matchs_en_base lit les pages de match dans silver.bv_fixture_api, plus dans bronze", "silver.bv_fixture_api" in q and "/fixtures/[0-9a-f-]{36}/(preview" not in q


    def executer(sql):
        if "base_taille" in sql:
            raise SystemExit("erreur SQL (https 500) : statement timeout")
        return (["x"], [])
    d, e, _ = ta.auj.lire_tout(executer, requetes={k: ta.auj.REQUETES[k] for k in ("gold.base_taille", "etat_match")})
    yield "taille de base illisible : le plan reste affiché, sans cette ligne", not e and ta.auj.lignes_de(d, "gold.base_taille") == []
    d, e, _ = ta.auj.lire_tout(lambda s: (_ for _ in ()).throw(SystemExit("timeout")), requetes={"etat_match": ta.auj.REQUETES["etat_match"]})
    yield "une requête de décision illisible reste signalée", "etat_match" in e


def main() -> int:
    res = list(cas())
    for nom, ok in res:
        print(f"{'ok ' if ok else 'ÉCHEC'} {nom}")
    print(f"{sum(ok for _, ok in res)}/{len(res)}")
    return 0 if all(ok for _, ok in res) else 1


if __name__ == "__main__":
    sys.exit(main())

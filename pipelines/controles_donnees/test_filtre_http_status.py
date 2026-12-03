"""Matérialisation #8 de docs/etudes/2026-12-03-couche-donnees.md : silver.bv_api, hn_api et sz_api filtrent sur
(payload->>'status')::int = 200 (hn : coalesce(…, 200)). Avant de passer au filtre http_status = 200, et après la migration,
les lignes rendues doivent être exactement les mêmes. Base réelle, lecture seule.
Mesuré le 03/12 (connecteur Supabase) : 0 écart sur 8 313 (bv), 3 907 (hn), 1 324 (sz) lignes api.

- AVANT la migration : pour chaque jeu, ensemble des id retenus par l'ancien filtre = ensemble retenu par http_status = 200.
- APRÈS la migration : ensemble des capture_id de la vue = ensemble retenu par l'ancien filtre (recalculé sur le bronze).
Lancer : python -I pipelines/controles_donnees/test_filtre_http_status.py   (code 1 si un cas se trompe)"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import sql as sqlmod  # noqa: E402

ANCIEN = {
    "basketvibe": ("silver.bv_api", "(payload->>'status')::int = 200"),
    "hockeynation": ("silver.hn_api", "coalesce((payload->>'status')::int, 200) = 200"),
    "sixzeroleague": ("silver.sz_api", "(payload->>'status')::int = 200"),
}


def requete_ecarts(jeu: str) -> str:
    """Nombre de lignes api du jeu où l'ancien filtre et http_status = 200 ne disent pas la même chose (0 attendu)."""
    _, filtre = ANCIEN[jeu]
    return (f"select count(*) as ecarts from bronze.raw_pages where game = '{jeu}' and source = 'api' "
            f"and ({filtre}) is distinct from (http_status = 200)")


def requete_vue(jeu: str) -> str:
    """Différence symétrique entre les capture_id de la vue et les id de l'ancien filtre (0 attendu, avant comme après)."""
    vue, filtre = ANCIEN[jeu]
    ref = f"select id from bronze.raw_pages where game = '{jeu}' and source = 'api' and {filtre}"
    return (f"select (select count(*) from (select capture_id from {vue} except {ref}) a) "
            f"+ (select count(*) from ({ref} except select capture_id from {vue}) b) as ecarts")


def cas_synthetiques():
    """Contrôle des requêtes sans base : chaque jeu a sa vue et son filtre ; hockeynation garde le coalesce."""
    yield "trois jeux couverts", set(ANCIEN) == {"basketvibe", "hockeynation", "sixzeroleague"}
    yield "hn : coalesce gardé dans la référence", "coalesce" in requete_ecarts("hockeynation")
    yield "écarts : comparaison à http_status = 200", all("http_status = 200" in requete_ecarts(j) for j in ANCIEN)
    yield "vue : différence dans les deux sens", all(requete_vue(j).count("except") == 2 for j in ANCIEN)


def cas_base():
    for jeu in ANCIEN:
        for nom, q in (("ancien filtre = http_status", requete_ecarts(jeu)), ("vue = ancien filtre", requete_vue(jeu))):
            try:
                _, lignes = sqlmod.executer(q)
                n = int(lignes[0][0])
            except (SystemExit, Exception) as e:  # noqa: BLE001
                yield f"{jeu} : {nom} lisible ({e})", False
                continue
            yield f"{jeu} : {nom}, {n} écart(s)", n == 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    jeux = list(cas_synthetiques()) + ([] if "--sans-base" in sys.argv else list(cas_base()))
    echecs = 0
    for nom, ok in jeux:
        echecs += not ok
        print(("OK " if ok else "ECHEC "), nom)
    print(f"{len(jeux) - echecs}/{len(jeux)}")
    sys.exit(1 if echecs else 0)

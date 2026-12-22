"""Quarts recalculés depuis le play-by-play (sql/silver/058) contre le vrai period-box, sur la base réelle (lecture seule).

  python -I pipelines/test_quarts_play_by_play.py            4 matchs (dont blessure, 6 fautes et prolongation)
  python -I pipelines/test_quarts_play_by_play.py --tous     tous les matchs de la liste
La requête testée est celle de la migration, lue dans le fichier : seule la date de début change (les matchs qui ont le vrai
period-box sont d'avant le 16/12). Tolérance : 0 sur chaque compteur, 0,1 sur les minutes (arrondi du jeu).
"""
import json
import re
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import sql as sqlmod  # noqa: E402

MIGRATION = Path(__file__).resolve().parents[1] / "sql" / "silver" / "058_bv_quarts_play_by_play.sql"
MATCHS = ["1a72521d-0b4f-4876-9e7d-c16245beddbc",   # blessures en cours de quart
          "437db42b-8f7d-4548-90ae-91d2363c4baf",   # 6 fautes et prolongation
          "5ac9f8fb-2636-4090-b624-960a553a61de",   # ligue du 16/12, dernier match avec period-box
          "6109c0e5-c0f0-44e3-9b48-bab0fe307502"]   # amical
AUTRES = ["52667473-a8a6-4d56-b9a2-ae43ddf47d2f", "7017bb21-3c28-44aa-a71d-567161ff12ab",
          "8a049ca9-525a-4af1-ae06-d30d9696d694", "09796e58-f092-4fd4-ba4c-6dc3c551a1fd",
          "15d65e12-07e2-499e-9036-64c22d6d6168", "19025650-3a41-45ab-b268-73d9a8f38c82",
          "bac8dd51-efc2-41f5-b416-7f9973eea453", "1b61ba6c-71eb-4d15-b993-db5568d6b7f8"]
# Bug du jeu, pas du calcul : au Q4 du 1a72521d, le vrai period-box donne 8 points en 0 minute à Koen Bernard et 109,8 minutes au lieu
# de 120 (blessure de Legrand à 10:15). Le recalcul donne 120 : ces trois écarts exacts sont attendus, tout autre écart est un échec.
BUG_DU_JEU = {("1a72521d-0b4f-4876-9e7d-c16245beddbc", 4, "265e5e5f-ec67-464c-a058-5493a4ba5495", "min"),
              ("1a72521d-0b4f-4876-9e7d-c16245beddbc", 4, "265e5e5f-ec67-464c-a058-5493a4ba5495", "eval"),
              ("1a72521d-0b4f-4876-9e7d-c16245beddbc", 4, "f57bf295-6ee6-4627-94cc-2e6804d4bc66", "min")}
CHAMPS = ["min", "pts", "fgm", "fga", "fg3m", "fg3a", "ftm", "fta", "oreb", "dreb", "ast", "stl", "blk", "tov", "pf",
          "fouls_drawn", "plus_minus", "eval"]


def requete(fid: str) -> str:
    texte = MIGRATION.read_text(encoding="utf-8")
    corps = re.search(r"create or replace view silver\.bv_quarts_pbp.*? as\n(.*?);\n", texte, re.S).group(1)
    corps = re.sub(r"--[^\n]*", "", corps)
    assert corps.count("f.captured_at >= '2026-12-16'::timestamptz") == 2
    return corps.replace("f.captured_at >= '2026-12-16'::timestamptz", f"f.fixture_id = '{fid}'")


def lignes(fid: str):
    champs = ", ".join(f"'{c}', joueur->'{c}'" for c in CHAMPS)
    _, calc = sqlmod.executer(f"select period, joueur->>'player_id' pid, jsonb_build_object({champs})::text j from ({requete(fid)}) v")
    champs = champs.replace("joueur->", "p->")
    _, vrai = sqlmod.executer(
        f"select substring(query from 'period=([0-9]+)')::int as period, p->>'player_id' pid, jsonb_build_object({champs})::text j "
        "from (select distinct on (query) query, body from silver.bv_fixture_api "
        f"where fixture_id = '{fid}' and part = 'period-box' order by query, captured_at desc) f, jsonb_array_elements(f.body->'players') p")
    return ({(int(r[0]), r[1]): json.loads(r[2]) for r in x} for x in (calc, vrai))


def compare(fid: str):
    calc, vrai = lignes(fid)
    ecarts, n = [], 0
    for cle, v in vrai.items():
        c = calc.get(cle)
        if c is None:
            ecarts.append((cle, "ligne absente", None, None))
            continue
        for k in CHAMPS:
            n += 1
            a, b = float(c[k] or 0), float(v[k] or 0)
            if abs(a - b) > (0.11 if k == "min" else 0) and (fid, *cle, k) not in BUG_DU_JEU:
                ecarts.append((cle, k, a, b))
    return n, ecarts


def somme_contre_match(fid: str):
    """Somme des quarts recalculés contre le box du match entier (aperçu, période 0) : contrôle possible sans period-box."""
    k = [c for c in CHAMPS if c not in ("plus_minus", "eval")]
    a = ", ".join(f"sum((joueur->>'{c}')::numeric) as {c}" for c in k)
    d = " or ".join(f"abs(c.{c} - (p->>'{c}')::numeric) > {0.25 if c == 'min' else 0}" for c in k)
    _, r = sqlmod.executer(
        f"with c as (select joueur->>'player_id' pid, {a} from ({requete(fid)}) v group by 1), m as (select body from silver.bv_fixture_api "
        f"where fixture_id = '{fid}' and part = 'preview' and body->>'kind' = 'finished' order by captured_at desc limit 1) "
        f"select count(*), count(*) filter (where {d}), string_agg((p->>'last_name') || ' ' || c.min || '/' || (p->>'min'), ', ') "
        f"filter (where {d}) from m, jsonb_array_elements(m.body->'players') p join c on c.pid = p->>'player_id'")
    return r[0]


def main() -> int:
    rate = 0
    try:
        sqlmod.executer("select 1 as un")
    except (Exception, SystemExit) as e:  # noqa: BLE001 - GitHub Actions n a pas la base
        print(f"SAUTÉ : base injoignable ({str(e)[:80]}), rien de contrôlé")
        return 0
    if "--somme" in sys.argv:
        for fid in sys.argv[sys.argv.index("--somme") + 1:]:
            print(fid, somme_contre_match(fid))
        return 0
    liste = MATCHS + (AUTRES if "--tous" in sys.argv else [])
    with ThreadPoolExecutor(3) as pool:   # 3 lectures à la fois : la base est petite
        resultats = list(pool.map(compare, liste))
    for fid, (n, ecarts) in zip(liste, resultats):
        ok = n > 0 and not ecarts
        rate += not ok
        print(f"{'ok  ' if ok else 'RATÉ'} {fid} : {n} valeurs comparées, {len(ecarts)} écart(s) {ecarts[:6] or ''}")
    print("réussi" if not rate else f"{rate} match(s) en écart")
    return 1 if rate else 0


if __name__ == "__main__":
    sys.exit(main())

"""Relance du 09/12/2026 de l'étude du Match Engine : mêmes méthodes que pipelines/etudes/match_engine_2026_12_02.py
(A, B1, B2, C ; graine 20261116, 2 000 tirages), base du 09/12. Lecture seule.

Seules différences, pour la discipline base du 09/12 (une requête à la fois, requêtes courtes) :
  - le nombre d'événements par match se lit dans silver.bv_fixture_api (longueur du tableau play-by-play, par paquets de matchs)
    au lieu de silver.bv_match_events (qui déplie tous les événements de tous les matchs : délai dépassé) ; même critère
    « événements > 0 » ;
  - matchs et box sont mis en cache (fichier pickle passé en argument) pour lancer A, B et C dans des processus séparés
    sans relire la base.
Usage : python -I pipelines/etudes/match_engine_2026_12_09.py perimetre|a|b|c <cache.pkl> [tirages] [graine]
"""
import pickle
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import pandas as pd  # noqa: E402

import match_engine_2026_12_02 as E  # noqa: E402  (remplace C.matchs et C.box par les versions découpées)
import premier_essai_communs as C  # noqa: E402

PAQUET_EV = 40


def matchs_09():
    if "M" in E._CACHE:
        return E._CACHE["M"]
    M = C.lire("select fixture_id, match_day, round_number, competition, left(league_id::text, 4) as ligue, my_side, "
               "my_result, overtime_periods, status from silver.bv_matches where status = 'finished'")
    ids = list(M.fixture_id.astype(str))
    bs, es = [], []
    for i in range(0, len(ids), E.PAQUET):
        lst = ",".join(f"'{x}'" for x in ids[i:i + E.PAQUET])
        bs.append(C.lire("select fixture_id, count(distinct period) filter (where period between 1 and 4) as nq, "
                         f"bool_or(period = 0) as p0 from silver.bv_match_player_stats where fixture_id in ({lst}) group by fixture_id"))
    for i in range(0, len(ids), PAQUET_EV):
        lst = ",".join(f"'{x}'" for x in ids[i:i + PAQUET_EV])
        es.append(C.lire("select fixture_id, max(jsonb_array_length(body -> 'play_by_play')) as nev from silver.bv_fixture_api "
                         f"where part = 'play-by-play' and fixture_id in ({lst}) group by fixture_id"))
    b, e = pd.concat(bs, ignore_index=True), pd.concat(es, ignore_index=True)
    for d in (M, b, e):
        d["fixture_id"] = d.fixture_id.astype(str)
    M = M.merge(b, on="fixture_id", how="left").merge(e, on="fixture_id", how="left")
    M["match_day"] = M.match_day.astype(str).str[:10]
    M["nq"] = pd.to_numeric(M.nq).fillna(0)
    M["nev"] = pd.to_numeric(M.nev).fillna(0)
    M["p0"] = E._bool(M.p0.fillna(False))
    M["is_mine"] = M.my_side.notna()
    M["groupe"] = [E.groupe(c, j) for c, j in zip(M.competition, M.match_day)]
    M["perimetre"] = M.p0 & (M.nq == 4) & (M.nev > 0) & (M.groupe == E.GROUPE_ETUDE)
    E._CACHE["M"] = M
    return M


E.matchs_decoupe = matchs_09
C.matchs = matchs_09


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    cmd, cache = sys.argv[1], Path(sys.argv[2])
    if cache.exists():
        E._CACHE.update(pickle.loads(cache.read_bytes()))
    if cmd == "perimetre":
        E.perimetre()
        E.box_decoupe()
        cache.write_bytes(pickle.dumps({k: E._CACHE[k] for k in ("M", "B")}))
        print(f"\nCache : {cache} ; requêtes : {C.NB_REQUETES[0]}")
        return
    sys.argv = [sys.argv[0], cmd] + sys.argv[3:]
    E.main()
    print(f"\nRequêtes : {C.NB_REQUETES[0]}")


if __name__ == "__main__":
    main()

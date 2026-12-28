"""Contrôles de la relance du 28/12/2026 (groupe « v5 ligue »). Lecture seule, aucun tirage aléatoire.

  1. pourquoi les lignes de focus Intense / Lock / Light de nos matchs v5 ligue sortent du calcul C (minutes, référence) ;
  2. matchs v5 ligue ajoutés depuis l'étude du 21/12 (jour > 2026-12-16, ou ligue absente alors) ;
  3. couverture des relevés de compétences par ligue.
Usage : python -I pipelines/etudes/match_engine_2026_12_28_controles.py
"""
import os
import sys
from pathlib import Path

os.environ["ME_GROUPE"] = "v5 ligue"
sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import match_engine_2026_12_02 as E  # noqa: E402


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    C = E.C
    M, B = E.matchs_decoupe(), E.box_decoupe()
    P = M[M.perimetre]
    print(f"Groupe {E.GROUPE_ETUDE} : {len(P)} matchs")
    print("\n1. Lignes de focus autres que Normal, nos matchs :")
    T = C.lire("select t.fixture_id, e->>'focus' as focus, e->>'opponent_player_id' as player_id "
               "from silver.bv_match_tactics t, jsonb_array_elements(t.defensive_focus) e")
    T = T.merge(P[["fixture_id", "match_day"]], on="fixture_id")
    T = T[T.focus != "normal"]
    b0 = B[B.period == 0]
    joues = b0[b0.minutes > 0].groupby("player_id").fixture_id.nunique().rename("matchs_v5")
    D = T.merge(b0[["fixture_id", "player_id", "name", "minutes", "pts", "fga"]], on=["fixture_id", "player_id"], how="left")
    D = D.merge(joues, left_on="player_id", right_index=True, how="left")

    def raison(r):
        if not r.minutes > 0:
            return "adversaire sans minute au box"
        return "retenue" if r.matchs_v5 - 1 >= E.MIN_AUTRES else f"référence de {int(r.matchs_v5 - 1)} autre(s) match(s) < {E.MIN_AUTRES}"
    D["raison"] = [raison(r) for r in D.itertuples()]
    print(D.sort_values(["focus", "match_day"])[["match_day", "focus", "name", "minutes", "pts", "fga", "matchs_v5", "raison"]].to_string(index=False))
    print(D.groupby(["focus", "raison"]).agg(lignes=("player_id", "size"), matchs=("fixture_id", "nunique")).to_string())
    print("\n2. Matchs v5 ligue par ligue et par jour :")
    print(P.groupby(["ligue", "match_day"]).agg(n=("fixture_id", "size"), a_nous=("is_mine", "sum")).to_string())
    print("\n3. Joueurs-matchs (minutes > 0) avec un relevé de compétences, par ligue :")
    ids = set(C.lire("select distinct player_id from silver.bv_club_roster where two_point_min is not null").player_id.astype(str))
    X = b0[b0.minutes > 0].merge(P[["fixture_id", "ligue"]], on="fixture_id")
    X["releve"] = X.player_id.astype(str).isin(ids)
    print(X.groupby("ligue").agg(joueurs_matchs=("player_id", "size"), avec_releve=("releve", "sum")).to_string())
    print(f"total : {int(X.releve.sum())} / {len(X)}")
    print(f"Requêtes : {C.NB_REQUETES[0]}")


if __name__ == "__main__":
    main()

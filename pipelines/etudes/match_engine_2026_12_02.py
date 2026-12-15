"""Relance du 02/12/2026 de l'étude du Match Engine (A, B1, B2, C, E1), base du 02/12. Lecture seule.

Reprend les méthodes de premier_essai_a_joueurs.py et premier_essai_b_minutes.py (inchangées) sur un périmètre
recalculé, avec des requêtes découpées (vues silver lentes, délai Supabase ~20 s) :
  - matchs : silver.bv_matches (status finished) + couverture box (périodes) + nombre d'événements, fusionnés en pandas ;
  - box : par paquets de PAQUET matchs (where fixture_id in (...)).
Le périmètre A/B est restreint au groupe « v4 ligue » (groupe(competition, jour)), nos matchs ET ceux des autres clubs.
Usage : python -I pipelines/etudes/match_engine_2026_12_02.py perimetre|a|b|c|e1 [tirages] [graine]
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

import premier_essai_communs as C  # noqa: E402
from etude_evenements_basketvibe import groupe  # noqa: E402

PAQUET = 40
# 15/12 : le groupe vient de groupe() (docs/attentes/moteur-versions.yaml) ; « v4 ligue » = 27/10 → 26/11 depuis que le v5 est
# actif en ligue (27/11). ME_GROUPE='v5 ligue' étudie la version en vigueur (consigne de pipelines/me_veille.py).
GROUPE_ETUDE = __import__("os").environ.get("ME_GROUPE", "v4 ligue")
NIVEAUX = {"off": "Lock", "intense": "Intense", "normal": "Normal", "give_up": "Give up", "light": "Light"}
MIN_AUTRES = 3
_CACHE = {}


def _bool(s):
    return s.astype(str).str.lower().isin(["true", "t", "1"])


def matchs_decoupe():
    """Même sortie que C.matchs() (colonnes utilisées par A et B), périmètre = v4 ligue complet."""
    if "M" in _CACHE:
        return _CACHE["M"]
    M = C.lire("select fixture_id, match_day, round_number, competition, left(league_id::text, 4) as ligue, my_side, "
               "my_result, overtime_periods, status from silver.bv_matches where status = 'finished'")
    b = C.lire("select fixture_id, count(distinct period) filter (where period between 1 and 4) as nq, "
               "bool_or(period = 0) as p0 from silver.bv_match_player_stats group by fixture_id")
    e = C.lire("select fixture_id, count(*) as nev from silver.bv_match_events group by fixture_id")
    M = M.merge(b, on="fixture_id", how="left").merge(e, on="fixture_id", how="left")
    M["match_day"] = M.match_day.astype(str).str[:10]
    M["nq"] = pd.to_numeric(M.nq).fillna(0)
    M["nev"] = pd.to_numeric(M.nev).fillna(0)
    M["p0"] = _bool(M.p0.fillna(False))
    M["is_mine"] = M.my_side.notna()
    M["groupe"] = [groupe(c, j) for c, j in zip(M.competition, M.match_day)]
    M["perimetre"] = M.p0 & (M.nq == 4) & (M.nev > 0) & (M.groupe == GROUPE_ETUDE)
    _CACHE["M"] = M
    return M


def box_decoupe():
    if "B" in _CACHE:
        return _CACHE["B"]
    M = matchs_decoupe()
    ids = list(M[M.perimetre].fixture_id.astype(str))
    parts = []
    for i in range(0, len(ids), PAQUET):
        lst = ",".join(f"'{x}'" for x in ids[i:i + PAQUET])
        parts.append(C.lire("select fixture_id, period, player_id, name, team_side, team_id, team, position, "
                            "\"min\" as minutes, pts, fga, fg3a, fta, reb, ast, eval, is_mine "
                            f"from silver.bv_match_player_stats where fixture_id in ({lst})"))
    B = pd.concat(parts, ignore_index=True)
    for c in ("period", "minutes", "pts", "fga", "fg3a", "fta", "reb", "ast", "eval"):
        B[c] = pd.to_numeric(B[c], errors="coerce")
    B["is_mine"] = _bool(B.is_mine)
    _CACHE["B"] = B
    return B


C.matchs = matchs_decoupe
C.box = box_decoupe


def perimetre():
    M = matchs_decoupe()
    print("Matchs terminés par groupe (silver.bv_matches) :")
    t = M.groupby(M.groupe.fillna("sans groupe")).agg(n=("fixture_id", "size"), a_nous=("is_mine", "sum"),
                                                     complets=("perimetre", "sum") if False else ("p0", "sum"),
                                                     du=("match_day", "min"), au=("match_day", "max"))
    print(t.to_string())
    full = M.p0 & (M.nq == 4) & (M.nev > 0)
    print("\nComplets (box 0 + Q1..Q4 + événements) par groupe, nous / autres :")
    print(M[full].groupby(["groupe", "is_mine"]).size().to_string())
    print("\nIncomplets à nous :")
    print(M[~full & M.is_mine][["match_day", "competition", "groupe", "nq", "p0", "nev"]].to_string())
    P = M[M.perimetre]
    print(f"\nPérimètre {GROUPE_ETUDE} : {len(P)} matchs ({int(P.is_mine.sum())} à nous), du {P.match_day.min()} au {P.match_day.max()}, "
          f"ligues {P.ligue.nunique()}, prolongations {int((pd.to_numeric(P.overtime_periods, errors='coerce').fillna(0) > 0).sum())}")
    print(P.groupby("ligue").size().to_string())
    print(f"Joués après le 16/11 (absents de l'étude du 18/11) : {int((P.match_day > '2026-11-16').sum())}")


def c_focus(nb, graine):
    """C : focus défensif que NOUS posons sur un joueur adverse (silver.bv_match_tactics), v4 ligue.
    Mesure : Δpart = part des tirs (FGA) de son équipe prise par le joueur dans ce match, moins sa part moyenne dans
    ses autres matchs v4 ligue du périmètre (>= MIN_AUTRES autres matchs). Même chose pour pts/36.
    Effet : moyenne Δ (niveau) - moyenne Δ (Normal), dans nos matchs ; IC bootstrap par grappes de nos matchs."""
    rng = np.random.default_rng(graine)
    print(f"graine = {graine} ; tirages = {nb} ; grappes = nos matchs ; référence >= {MIN_AUTRES} autres matchs v4 ligue")
    M = matchs_decoupe()
    T = C.lire("select t.fixture_id, e->>'focus' as focus, e->>'opponent_player_id' as player_id "
               "from silver.bv_match_tactics t, jsonb_array_elements(t.defensive_focus) e")
    T = T.merge(M[["fixture_id", "groupe", "perimetre", "match_day"]], on="fixture_id")
    print("Lignes de focus par groupe et niveau (toutes, avant filtre) :")
    print(T.groupby(["groupe", "focus"]).agg(n=("player_id", "size"), matchs=("fixture_id", "nunique")).to_string())
    T = T[(T.groupe == GROUPE_ETUDE) & T.perimetre].copy()
    T["niveau"] = T.focus.map(NIVEAUX)
    B = box_decoupe()
    b0 = B[(B.period == 0)].copy()
    fe = b0.groupby(["fixture_id", "team_side"]).fga.sum().rename("fga_eq")
    b0 = b0.merge(fe, left_on=["fixture_id", "team_side"], right_index=True)
    b0 = b0[b0.minutes > 0].copy()
    b0["part"] = 100 * b0.fga / b0.fga_eq
    b0["pts36"] = 36 * b0.pts / b0.minutes
    st = b0.groupby("player_id").agg(n=("fixture_id", "nunique"), s_part=("part", "sum"), s_pts36=("pts36", "sum"))
    D = T.merge(b0[["fixture_id", "player_id", "part", "pts36", "minutes"]], on=["fixture_id", "player_id"])
    print(f"\nLignes de focus v4 ligue (périmètre) : {len(T)} ; avec minutes > 0 au box : {len(D)}")
    D = D.merge(st, left_on="player_id", right_index=True)
    D["autres"] = D.n - 1
    D = D[D.autres >= MIN_AUTRES].copy()
    D["d_part"] = D.part - (D.s_part - D.part) / D.autres
    D["d_pts36"] = D.pts36 - (D.s_pts36 - D.pts36) / D.autres
    print(f"Avec référence (>= {MIN_AUTRES} autres matchs) : {len(D)} joueurs-matchs, {D.fixture_id.nunique()} matchs")
    print("| niveau | n joueurs-matchs | n matchs | part moy. (%) | Δpart moy. | Δpts/36 moy. |")
    print("|---|---|---|---|---|---|")
    for niv in ["Lock", "Intense", "Normal", "Light", "Give up"]:
        a = D[D.niveau == niv]
        if len(a):
            print(f"| {niv} | {len(a)} | {a.fixture_id.nunique()} | {a.part.mean():.2f} | {a.d_part.mean():+.2f} | {a.d_pts36.mean():+.2f} |")
    ids = D.fixture_id.unique()
    fi = D.fixture_id.map({f: i for i, f in enumerate(ids)}).to_numpy()
    print("\n| écart au Normal | mesure | n joueurs-matchs (niveau) | n matchs (niveau) | estimé | IC 95 % | verdict |")
    print("|---|---|---|---|---|---|---|")
    for niv in ["Lock", "Intense", "Light"]:
        a = D[D.niveau == niv]
        if a.empty:
            continue
        nm = a.fixture_id.nunique()
        for col in ("d_part", "d_pts36"):
            v = D[col].to_numpy(float)
            ml, mn = (D.niveau == niv).to_numpy(), (D.niveau == "Normal").to_numpy()
            e = v[ml].mean() - v[mn].mean()
            if nm < 8:
                print(f"| {niv} - Normal | {col} | {len(a)} | {nm} | {e:+.2f} | - | indéterminé : n trop petit (< 8 matchs) |")
                continue
            bts = []
            for _ in range(nb):
                w = rng.multinomial(len(ids), np.ones(len(ids)) / len(ids))[fi].astype(float)
                if w[ml].sum() > 0 and w[mn].sum() > 0:
                    bts.append((w[ml] * v[ml]).sum() / w[ml].sum() - (w[mn] * v[mn]).sum() / w[mn].sum())
            ic = C.intervalle(bts)
            vd = C.verdict(e, ic, nm)
            nr = C.n_requis(nm, e, ic) if vd != "association présente" else None
            print(f"| {niv} - Normal | {col} | {len(a)} | {nm} | {e:+.2f} | {C.fic(ic, 2)} | {vd}"
                  + (f" ; n matchs requis ≈ {nr}" if nr else "") + " |")
    print(f"\nRequêtes exécutées : {C.NB_REQUETES[0]}")


def e1():
    """E1 : amicaux vérifiés = ligne [expérience=E1:A|B] du registre (lue à part, passée en argument) ET réglage conforme."""
    jours = {"A": sys.argv[2].split(",") if len(sys.argv) > 2 else [], "B": sys.argv[3].split(",") if len(sys.argv) > 3 else []}
    R = C.lire("select fixture_id, match_day, opponent, agress_uniforme, agress_cran, zone from gold.bv_amical_reglage "
               "where match_day >= '2026-11-10'")
    R["match_day"] = R.match_day.astype(str).str[:10]
    R["groupe"] = [groupe("friendly", j) for j in R.match_day]
    attendu = {"A": 2, "B": 4}
    for niv, js in jours.items():
        a = R[R.match_day.isin(js)]
        ok = a[_bool(a.agress_uniforme) & (pd.to_numeric(a.agress_cran) == attendu[niv]) & (a.zone == "Perimeter")]
        print(f"E1:{niv} : registre {len(js)} jour(s) {js} ; réglage conforme (agressivité uniforme cran {attendu[niv]}, zone Perimeter) : "
              f"{len(ok)} ; groupes {ok.groupe.value_counts().to_dict()}")
    print(f"Requêtes exécutées : {C.NB_REQUETES[0]}")


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "perimetre":
        perimetre()
    elif cmd in ("a", "b"):
        import premier_essai_a_joueurs as A
        import premier_essai_b_minutes as Bm
        sys.argv = [sys.argv[0]] + sys.argv[2:]
        (A if cmd == "a" else Bm).main()
    elif cmd == "c":
        nb = int(sys.argv[2]) if len(sys.argv) > 2 else 2000
        graine = int(sys.argv[3]) if len(sys.argv) > 3 else 20261116
        c_focus(nb, graine)
    elif cmd == "e1":
        e1()
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main()

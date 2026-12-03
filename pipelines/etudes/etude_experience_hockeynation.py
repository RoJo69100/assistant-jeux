"""Hockey Nation : l'XP moyenne des joueurs alignés est-elle associée au résultat, à note moyenne égale ?

Étude lecture seule (03/12). Unité : un match terminé de nos équipes avec détail (silver.hn_game_detail.players = alignement).
A. Plan voulu : dXP = XP moyenne des alignés (nous) - XP moyenne des alignés (adversaire) ; contrôle dNote (même calcul sur rating).
B. Repli (adversaire non couvert) : XP moyenne de NOS alignés, centrée par niveau d'équipe (variation d'un match à l'autre
   au sein d'une même équipe), contrôlée par notre note moyenne centrée de même. La force adverse n'est pas contrôlée.
XP et note de chaque aligné : capture la plus proche de la date du match (silver.hn_player_snapshots pour nos joueurs,
silver.hn_league_players pour la ligue), à TOL jours au plus. Côté retenu si au moins COUV de ses alignés sont couverts.
Issue : victoire = my_result 'W' ; écart de buts (score orienté par is_mine) en mesure secondaire.
Modèle : moindres carrés ; IC 95 % par bootstrap sur les matchs (chaque ligne = un match), percentiles.
Version du moteur Hockey Nation : inconnue (aucune date de patch en base) ; groupes = type de compétition.

Usage : python -I pipelines/etudes/etude_experience_hockeynation.py [--tol 14] [--couv 0.8]
"""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))  # pipelines/
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import sql as sqlmod  # noqa: E402

GRAINE, TIRAGES = 20261203, 2000


def lire(q):
    cols, lignes = sqlmod.executer(f"select * from ({q}) t")
    return pd.DataFrame(lignes, columns=cols)


Q_MATCHS = """select g.game_id::text gid, g.game_type, g.team_level niveau, g.scheduled_at::date::text jour,
 g.home_is_mine hm, g.away_is_mine am, g.my_result, g.home_score hs, g.away_score aws
 from silver.hn_games g join silver.hn_game_detail d using (game_id) where g.status = 'ended'"""
Q_ALIGN = """select d.game_id::text gid, s.cote, p->>'id' pid
 from silver.hn_game_detail d cross join (values ('home'), ('away')) s(cote)
 cross join lateral jsonb_array_elements(d.players->s.cote) p"""
Q_CAPT = """select player_id::text pid, day::text jour, xp, rating, age, 'nous' src from silver.hn_player_snapshots
 union all select player_id::text, day::text, xp, rating, age, 'ligue' from silver.hn_league_players"""


def ols(y, X):
    b, *_ = np.linalg.lstsq(X, y, rcond=None)
    return b


def boot(df, y, cols, rng):
    X = np.column_stack([np.ones(len(df))] + [df[c].to_numpy(float) for c in cols])
    yv = df[y].to_numpy(float)
    est = ols(yv, X)
    n = len(df)
    tir = np.empty((TIRAGES, len(cols) + 1))
    for i in range(TIRAGES):
        idx = rng.integers(0, n, n)
        tir[i] = ols(yv[idx], X[idx])
    lo, hi = np.percentile(tir, [2.5, 97.5], axis=0)
    return est, lo, hi


def rapport(g, cols, rng, titre):
    print(f"\n== {titre} : n matchs = {len(g)}")
    if len(g) < 8:
        print("   moins de 8 matchs : indéterminé, n trop petit")
        return
    for y in ("win", "ecart"):
        est, lo, hi = boot(g, y, cols, rng)
        print(f"   {y} ~ {' + '.join(cols)} : {cols[0]} {est[1]:+.3f} [{lo[1]:+.3f} ; {hi[1]:+.3f}] ; "
              f"{cols[1]} {est[2]:+.3f} [{lo[2]:+.3f} ; {hi[2]:+.3f}]")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tol", type=int, default=14)
    ap.add_argument("--couv", type=float, default=0.8)
    a = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    print(f"graine {GRAINE}, {TIRAGES} tirages bootstrap (matchs), tolérance {a.tol} j, couverture minimale {a.couv:.0%}")

    m = lire(Q_MATCHS)
    al = lire(Q_ALIGN)
    cap = lire(Q_CAPT).dropna(subset=["xp"])
    cap["d"] = pd.to_datetime(cap["jour"])
    m["d"] = pd.to_datetime(m["jour"])
    print(f"matchs terminés avec détail : {len(m)} ; lignes d'alignement : {len(al)} ({al.pid.nunique()} joueurs distincts) ; "
          f"captures avec XP : {len(cap)} ({cap['pid'].nunique()} joueurs)")

    dern = cap.sort_values("d").groupby("pid").tail(1).dropna(subset=["rating", "age"])
    print(f"joueurs (dernière capture) : n={len(dern)} ; corr(XP, note)={dern.xp.corr(dern.rating):.2f} ; "
          f"corr(XP, âge)={dern.xp.corr(dern.age):.2f}")

    al = al.merge(m[["gid", "d", "hm", "am"]], on="gid")
    al["nous"] = np.where(al.cote == "home", al.hm.astype(bool), al.am.astype(bool))
    j = al.merge(cap[["pid", "d", "xp", "rating"]].rename(columns={"d": "dc"}), on="pid", how="left")
    j["ecart"] = (j["dc"] - j["d"]).abs().dt.days
    j = j[j["ecart"].isna() | (j["ecart"] <= a.tol)]
    j = j.sort_values("ecart").drop_duplicates(["gid", "cote", "pid"])
    tot = al.groupby(["gid", "cote"]).agg(n_al=("pid", "size"), nous=("nous", "first"))
    cov = j.dropna(subset=["xp", "rating"]).groupby(["gid", "cote"]).agg(n_cov=("xp", "size"), xp=("xp", "mean"), note=("rating", "mean"))
    cote = tot.join(cov).fillna({"n_cov": 0})
    cote["part"] = cote["n_cov"] / cote["n_al"]
    for lib, s in (("nos côtés", cote[cote.nous]), ("côtés adverses", cote[~cote.nous])):
        print(f"{lib} : {len(s)} ; couverture médiane {s.part.median():.0%} ; couverts ≥ {a.couv:.0%} : {(s.part >= a.couv).sum()}")

    ok = cote[cote.part >= a.couv]
    la, lb = [], []
    for _, r in m.iterrows():
        if r.my_result not in ("W", "L") or bool(r.hm) == bool(r.am):
            continue
        nous, eux = ("home", "away") if r.hm else ("away", "home")
        if (r.gid, nous) not in ok.index:
            continue
        x = ok.loc[(r.gid, nous)]
        base = {"gid": r.gid, "type": r.game_type, "niveau": r.niveau, "jour": r.jour,
                "win": 1.0 if r.my_result == "W" else 0.0, "ecart": float((r.hs - r.aws) * (1 if r.hm else -1)),
                "xp": x.xp, "note": x.note}
        lb.append(base)
        if (r.gid, eux) in ok.index:
            y = ok.loc[(r.gid, eux)]
            la.append({**base, "dxp": x.xp - y.xp, "dnote": x.note - y.note})

    rng = np.random.default_rng(GRAINE)
    print("\n### A. dXP contre l'adversaire, contrôlé par dNote")
    dfa = pd.DataFrame(la)
    print(f"matchs analysables : {len(dfa)}")
    for typ, g in (dfa.groupby("type") if len(dfa) else []):
        rapport(g, ["dxp", "dnote"], rng, f"A {typ}")

    print("\n### B. XP de nos alignés, centrée par niveau, contrôlée par notre note centrée (force adverse non contrôlée)")
    dfb = pd.DataFrame(lb)
    print(f"matchs analysables : {len(dfb)}")
    if dfb.empty:
        return 0
    dfb["xp_c"] = dfb.xp - dfb.groupby(["type", "niveau"]).xp.transform("mean")
    dfb["note_c"] = dfb.note - dfb.groupby(["type", "niveau"]).note.transform("mean")
    print(dfb.groupby(["type", "niveau"]).agg(n=("gid", "size"), du=("jour", "min"), au=("jour", "max"), xp_moy=("xp", "mean"),
                                               xp_c_ET=("xp_c", "std"), note_c_ET=("note_c", "std"), victoires=("win", "mean")).round(2).to_string())
    print(f"corr(xp_c, note_c) : {dfb.xp_c.corr(dfb.note_c):.2f}")
    for typ, g in dfb.groupby("type"):
        rapport(g, ["xp_c", "note_c"], rng, f"B {typ}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

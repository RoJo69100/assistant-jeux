"""Contrôle rétrospectif des prévisions (22/12/2026, lecture seule) : pour chaque match joué, prévoir avec les seuls matchs d'avant
(60 jours) et les réglages réellement joués, puis compter les valeurs dans l'intervalle à 80 % (pipelines/previsions_basketvibe.py).

  python -I pipelines/etudes/previsions_retro.py
"""
import datetime as dt
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import fiche_ligue_basketvibe as fl  # noqa: E402
import previsions_basketvibe as pv  # noqa: E402
import sql as sqlmod  # noqa: E402

P = fl.charger_config()["fiche"]["previsions"]


def main():
    c, l = sqlmod.executer(
        "select m.match_day::text jour, m.competition comp, p.name, p.min, p.fga, p.fg3a, (d.v ->> 'role_tier')::int + 1 as role, "
        "(d.v ->> 'offensive_focus_tier')::int + 1 as focus, (d.v ->> 'shot_tier')::int + 1 as tir from silver.bv_match_tactics t "
        "join silver.bv_my_team me on me.team_id = t.team_id join silver.bv_matches m on m.fixture_id = t.fixture_id "
        "cross join lateral jsonb_array_elements(t.player_directives) d(v) join silver.bv_match_player_stats p on p.fixture_id = t.fixture_id "
        "and p.period = 0 and p.player_id::text = d.v ->> 'player_id' where m.status = 'finished' and p.min >= 10")
    R = [dict(zip(c, x)) for x in l]
    for r in R:
        r.update({k: float(r[k]) for k in ("min", "fga", "fg3a")}, jour=dt.date.fromisoformat(r["jour"][:10]))
    print("mesure | matchs | prévisions | dans l'intervalle | largeur moyenne | erreur moyenne (réel − attendu)")
    for cle in pv.MESURES:
        for nom, comp in (("tous", None), ("ligue et coupe", ("league", "cup"))):
            n = ok = 0
            larg, err = [], []
            for r in R:
                if r["jour"] < dt.date(2026, 11, 15) or comp and r["comp"] not in comp or any(r[k] is None for k in ("role", "focus", "tir")):
                    continue
                h = [x for x in R if x["name"] == r["name"] and r["jour"] - dt.timedelta(days=60) <= x["jour"] < r["jour"]]
                x = pv._joueur({"nom": r["name"], "historique": h}, r, cle, P)
                if x is None:
                    continue
                v = 36 * r["fga" if cle == "tirs36" else "fg3a"] / r["min"]
                n, ok = n + 1, ok + (x["bas"] <= v <= x["haut"])
                larg.append(x["haut"] - x["bas"])
                err.append(v - x["attendu"])
            print(f"{pv.MESURES[cle][0]} | {nom} | {n} | {100 * ok / max(n, 1):.0f} % | {sum(larg) / max(n, 1):.1f} | {sum(err) / max(n, 1):+.1f}")


if __name__ == "__main__":
    main()

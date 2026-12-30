"""Mesure des 9 nouveautés BasketVibe (29/12) : vrai SQL dans un PostgreSQL jetable, puis phrases.
  python -I pipelines/test_nouveautes_basketvibe.py"""
import datetime as dt
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import nouveautes_basketvibe as n  # noqa: E402
import pg_jetable  # noqa: E402

M = dt.datetime(2026, 12, 30, 9, 0)
AMORCE = """
create table gold.bv_match_opp_focus (fixture_id int, player_id int, competition text, match_day date, min numeric, fga int, fg_pct numeric, shot_share numeric, our_focus text);
create table silver.bv_match_player_stats (fixture_id int, period int, player_id int, team_side text, min numeric, fga int, fgm int);
create table silver.bv_player_daily (day date, player_id int, form numeric);
-- 14 cibles en v6 (ligue) : 10 % des tirs et 30 % de réussite chez nous, 20 % et 50 % dans leurs 3 autres matchs ; 2 cibles en v5
insert into gold.bv_match_opp_focus select i, i, 'league', case when i <= 14 then date '2026-12-23' else date '2026-12-05' end, 30, 10 + i % 3, 30 + i % 4, 10 + i % 2,
  case when i % 2 = 0 then 'off' else 'intense' end from generate_series(1, 16) i;
insert into gold.bv_match_opp_focus values (1, 99, 'league', '2026-12-23', 30, 9, 40, 12, 'normal'), (2, 98, 'league', '2026-12-23', 5, 1, 0, 1, 'intense');
insert into silver.bv_match_player_stats select i * 100 + k, 0, i, 'home', 30, 20, 10 from generate_series(1, 16) i, generate_series(1, 3) k;
insert into silver.bv_match_player_stats select i * 100 + k, 0, 5000, 'home', 40, 80, 30 from generate_series(1, 16) i, generate_series(1, 3) k;
insert into silver.bv_match_player_stats select i, 0, i, 'away', 30, 10, 3 from generate_series(1, 16) i;
-- forme : 30 joueurs à 9 ; 24 baissent, 6 montent ; un saut de saison (9 -> 6) ne compte pas
insert into silver.bv_player_daily select date '2026-11-10', i, 9 from generate_series(1, 31) i;
insert into silver.bv_player_daily select date '2026-11-17', i, case when i <= 24 then 8 when i <= 30 then 10 else 6 end from generate_series(1, 31) i;
"""


def cas(cx, executer):
    lu = n.lire(executer)
    yield "focus : 16 cibles, ni le joueur en Normal ni celui de 5 min", len(lu["focus"]) == 16, len(lu["focus"])
    x = next(l for l in lu["focus"] if l["focus"] == "off")
    yield "comparée à ses 3 autres matchs, jamais au nôtre", x["autres"] == 3 and x["part_autres"] == 20 and x["adresse_autres"] == 50, x
    ph = n.focus(lu["focus"])
    yield "v6 : ce que perd la cible, avec l'intervalle", any("moteur v6, 14 cibles" in p and "part des tirs −9," in p and "réussite −1" in p and "pas sûr" not in p for p in ph), ph
    yield "v5 : 2 cibles, pas encore assez, jamais mélangé à v6", any("moteur v5 : 2 cibles sur 12" in p for p in ph), ph
    f = n.forme(lu["forme"])
    yield "forme à 8 ou plus : baisse plus souvent qu'elle ne monte ; le saut de saison ne compte pas", "30 semaines" in f[0] and "monte 20 %, baisse 80 %" in f[0], f
    with tempfile.TemporaryDirectory() as d:
        ph, q = n.phrases(executer, M, d)
        yield "la question du depth chart n'est plus posée (30/12), sa ligne reste dans l'étude", q is None and (Path(d) / "nouveautes.md").read_text(encoding="utf-8").count("\n| ") == 9, q
        (Path(d) / "fait-2026-12-30.md").write_text("- [09:10] Depth chart par preset : non — déclaré par l'utilisateur\n", encoding="utf-8")
        yield "répondue une fois : plus jamais posée", n.phrases(executer, M, d)[1] is None and "tu as répondu non" in (Path(d) / "nouveautes.md").read_text(encoding="utf-8"), n.repondu(d)

        def panne(sql):
            raise SystemExit("erreur SQL (https 500) : statement timeout")
        ph, q = n.phrases(panne, M, d)
        yield "base en panne : une phrase, pas d'erreur", ph == ["Focus défensif : lecture impossible aujourd'hui.", "Forme : lecture impossible aujourd'hui."], ph


def main():
    return pg_jetable.jouer([AMORCE], cas)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())

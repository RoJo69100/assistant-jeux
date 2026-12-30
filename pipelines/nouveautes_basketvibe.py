"""Les 9 nouveautés du jeu relevées le 18/12 (V-20261218-1 à -9), vérifiées sur nos données à chaque plan
(29/12, utilisateur : « les 9 nouveautés doivent être intégrées et testées »).

Deux se mesurent : le focus défensif (1 et 2) et la forme (6). Une se regarde dans le jeu : le depth chart par preset (4).
Les autres sont des règles du moteur ou des annonces : écrites dans les fiches du jeu, contrôlées par test_veille_basketvibe.py.

  python -I pipelines/nouveautes_basketvibe.py     écrit outputs/basketvibe/nouveautes.md et l'affiche
Appelé par aujourdhui.py : une lecture en échec donne une ligne, jamais un plan en moins. Test : test_nouveautes_basketvibe.py
"""
import datetime as dt
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import etude_evenements_basketvibe as ev  # noqa: E402  (moteur du match selon moteur-versions.yaml)

BASE = Path(__file__).resolve().parent.parent / "outputs" / "basketvibe"
MIN_CIBLES, MIN_SEMAINES = 12, 20  # choisis par Claude : en dessous, « pas encore assez »
QUESTION = ("Depth chart par preset : dans Tactics, change de preset et regarde si le depth chart change ; "
            "réponds « depth chart par preset : oui » ou « non » (une seule fois)")
QUESTION_POSEE = False  # 30/12 (« ta question, c'est pas le moment ») : plus jamais dans le plan ; il y répond quand il veut

# la cible (Intense ou Lock, écrit off) dans notre match, contre la moyenne de ses autres matchs en base
SQL_FOCUS = """with cible as (
  select fixture_id, player_id, competition, match_day, our_focus, shot_share, fg_pct, fga from gold.bv_match_opp_focus
  where our_focus in ('intense', 'off', 'lock') and min >= 12),
part as (
  select s.fixture_id, s.player_id, s.min, s.fga, s.fgm, 100.0 * s.fga / nullif(sum(s.fga) over (partition by s.fixture_id, s.team_side), 0) as part
  from silver.bv_match_player_stats s
  where s.period = 0 and s.fixture_id in (select a.fixture_id from silver.bv_match_player_stats a join cible c on c.player_id = a.player_id where a.period = 0))
select c.competition, c.match_day::text as jour, c.our_focus as focus, c.shot_share::float as part, c.fg_pct::float as adresse, c.fga::int as tirs,
       count(*)::int as autres, avg(p.part)::float as part_autres, (100.0 * sum(p.fgm) / nullif(sum(p.fga), 0))::float as adresse_autres
from cible c join part p on p.player_id = c.player_id and p.min >= 12 and not exists (select 1 from cible x where x.fixture_id = p.fixture_id)
group by c.fixture_id, c.player_id, c.competition, c.match_day, c.our_focus, c.shot_share, c.fg_pct, c.fga having count(*) >= 3"""

# forme de nos joueurs d'une semaine à la suivante (mise à jour le dimanche)
SQL_FORME = """with s as (
  select distinct on (player_id, date_trunc('week', day)) player_id, date_trunc('week', day)::date as semaine, form::int as forme
  from silver.bv_player_daily where form is not null order by player_id, date_trunc('week', day), day),
p as (select forme, lead(forme) over w as apres, lead(semaine) over w - semaine as ecart from s window w as (partition by player_id order by semaine))
select forme, count(*) filter (where apres > forme)::int as monte, count(*) filter (where apres < forme)::int as baisse, count(*)::int as n
from p where ecart = 7 and abs(apres - forme) <= 1 group by forme order by forme"""


def lire(executer) -> dict:
    """{nom: lignes ou None}."""
    res = {}
    for nom, sql in (("focus", SQL_FOCUS), ("forme", SQL_FORME)):
        try:
            cols, rows = executer(sql)
            res[nom] = [dict(zip(cols, r)) for r in rows]
        except (Exception, SystemExit):  # noqa: BLE001 - une mesure en plus, jamais un plan en moins
            res[nom] = None
    return res


def moyenne(xs) -> tuple:
    """(moyenne, demi-largeur de l'intervalle à 95 %)."""
    m = sum(xs) / len(xs)
    return m, 1.96 * math.sqrt(sum((x - m) ** 2 for x in xs) / (len(xs) - 1) / len(xs)) if len(xs) > 1 else math.inf


def fr(x) -> str:
    return f"{x:+.1f}".replace(".", ",").replace("-", "−")


def _verdict(m, d, unite) -> str:
    return f"{fr(m)} {unite} [{fr(m - d)} ; {fr(m + d)}]" + ("" if abs(m) > d else " (pas sûr)")


def focus(lignes) -> list:
    """Une phrase par moteur : ce que perdent nos cibles en part de tirs et en adresse."""
    if lignes is None:
        return ["Focus défensif : lecture impossible aujourd'hui."]
    par = {}
    for l in lignes:
        par.setdefault((ev.groupe(l["competition"], l["jour"]) or "moteur inconnu").split()[0], []).append(l)
    res = []
    for v, ls in sorted(par.items(), reverse=True):
        if len(ls) < MIN_CIBLES:
            res.append(f"Focus Intense ou Lock, moteur {v} : {len(ls)} cibles sur {MIN_CIBLES}, pas encore assez pour conclure.")
            continue
        part = moyenne([l["part"] - l["part_autres"] for l in ls])
        tirs = [l for l in ls if l["tirs"] and l["adresse_autres"] is not None]
        adresse = moyenne([l["adresse"] - l["adresse_autres"] for l in tirs])
        res.append(f"Focus Intense ou Lock, moteur {v}, {len(ls)} cibles contre leurs autres matchs : part des tirs {_verdict(*part, 'points')}, "
                   f"réussite {_verdict(*adresse, 'points')}.")
    return res or ["Focus défensif : aucune cible avec trois autres matchs en base."]


def forme(lignes) -> list:
    if lignes is None:
        return ["Forme : lecture impossible aujourd'hui."]
    haut = [l for l in lignes if l["forme"] >= 8]
    bas = [l for l in lignes if l["forme"] <= 4]
    res = []
    for nom, ls in (("à 8 ou plus", haut), ("à 4 ou moins", bas)):
        n, monte, baisse = (sum(l[k] for l in ls) for k in ("n", "monte", "baisse"))
        if n < MIN_SEMAINES:
            res.append(f"Forme {nom} : {n} semaines sur {MIN_SEMAINES}, pas encore assez.")
        else:
            res.append(f"Forme {nom}, {n} semaines de nos joueurs : monte {monte / n:.0%}, baisse {baisse / n:.0%}.".replace("%", " %"))
    return res


def repondu(base=BASE) -> str | None:
    """La réponse de l'utilisateur sur le depth chart, lue dans les registres fait-*.md."""
    for f in sorted(Path(base).glob("fait-*.md"), reverse=True):
        for l in f.read_text(encoding="utf-8").lower().splitlines():
            if "depth chart par preset" in l:
                return "oui" if "oui" in l.split("depth chart par preset", 1)[1] else "non"
    return None


def rapport(lu, maintenant, base=BASE) -> str:
    r = repondu(base)
    return "\n".join([
        f"# BasketVibe — les 9 nouveautés du 18/12, vérifiées le {maintenant:%d/%m/%Y %H:%M}", "",
        "| N° | Nouveauté | Où elle sert | Vérification |", "|---|---|---|---|",
        f"| 1 et 2 | Le focus compte les joueurs sur le terrain ; la cible perd surtout en réussite | focus défensif des fiches | {' '.join(focus(lu['focus']))} |",
        "| 3 | Au plus 2 blessures par équipe et par match | banc | règle du moteur, rien à mesurer chez nous |",
        f"| 4 | Un depth chart par preset | saisie des fiches | {'tu as répondu ' + r if r else 'à regarder dans le jeu quand il voudra'} |",
        "| 5 | Hasard réduit | lecture des résultats | règle du moteur, comprise dans l'étude du moteur de match |",
        f"| 6 | La forme revient vers le milieu | choix du cinq | {' '.join(forme(lu['forme']))} |",
        "| 7 | Potentiels décimaux, âge des juniors au hasard (pas décidé) | académie | annonce, aucune décision ne s'appuie dessus |",
        "| 8 | Équipes nationales | aucun effet pour nous | annonce |",
        "| 9 | Clubs inactifs : joueurs jamais mis en vente | marché | règle du jeu |"]) + "\n"


def phrases(executer, maintenant, base=BASE) -> tuple:
    """(phrases pour « Ce que j'apprends », question à poser ou None) ; écrit aussi le rapport."""
    lu = lire(executer)
    Path(base).mkdir(parents=True, exist_ok=True)
    (Path(base) / "nouveautes.md").write_text(rapport(lu, maintenant, base), encoding="utf-8")
    return focus(lu["focus"]) + forme(lu["forme"]), QUESTION if QUESTION_POSEE and not repondu(base) else None


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    import heure_paris
    import sql
    phrases(sql.executer, heure_paris.paris())
    print((BASE / "nouveautes.md").read_text(encoding="utf-8"), end="")
    return 0


if __name__ == "__main__":
    sys.exit(main())

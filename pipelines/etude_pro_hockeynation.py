"""Étude PRO Hockey Nation (01/01/2027, utilisateur : « il faut des analyses ») : réglages du plan de jeu, joueurs, périodes. Lecture seule.

Un réglage n'est compté sur un match que si le relevé Lineups d'avant et celui d'après le coup d'envoi donnent la même valeur.
Les joueurs : statistiques de la feuille de match (la glace présente à chaque tir n'est pas publiée par le jeu).
Usage : python -I pipelines/etude_pro_hockeynation.py  → docs/etudes/AAAA-MM-JJ-hockeynation-pro.md
"""
import json
import random
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import heure_paris  # noqa: E402
import sql as sqlmod  # noqa: E402

RACINE = Path(__file__).resolve().parent.parent
REGLAGES = ("tempo", "mentality", "aggression", "shiftLength", "puckPressure")
MIN_MINUTES = 200


def lire(requete):
    cols, rows = sqlmod.executer(f"select * from ({requete}) t")
    return [{c: json.loads(v) if isinstance(v, str) and v[:1] in "[{" else v for c, v in zip(cols, r)} for r in rows]


def prouve(releves, coup_envoi, cle):
    """Valeur du réglage si le dernier relevé d'avant et le premier d'après concordent ; None sinon."""
    avant = [g for q, g in releves if q <= coup_envoi]
    apres = [g for q, g in releves if q > coup_envoi]
    if not avant or not apres or avant[-1].get(cle) != apres[0].get(cle):
        return None
    return avant[-1].get(cle)


def intervalle(paires, graine=1, tirages=2000):
    """IC 95 % (rééchantillonnage des matchs) de 3600 × somme(valeur) / somme(secondes)."""
    r = random.Random(graine)
    res = sorted(3600 * sum(v for v, _ in e) / sum(s for _, s in e) for e in (r.choices(paires, k=len(paires)) for _ in range(tirages)))
    return res[int(0.025 * tirages)], res[int(0.975 * tirages)]


def moyenne(ms, f):
    return sum(map(f, ms)) / len(ms)


def bilan(ms):
    return (f"{len(ms)} | {sum(m['v'] for m in ms)}-{len(ms) - sum(m['v'] for m in ms)} | {moyenne(ms, lambda m: m['nous']['shots']):.1f} | "
            f"{moyenne(ms, lambda m: m['eux']['shots']):.1f} | {moyenne(ms, lambda m: m['nous']['xGoalsFor']):.2f} | "
            f"{moyenne(ms, lambda m: m['eux']['xGoalsFor']):.2f} | {moyenne(ms, lambda m: m['nous']['pim']):.1f}")


def main() -> int:
    jeux = lire("select g.game_id, g.scheduled_at, g.game_type, g.my_result, g.home_is_mine, d.teams, d.boxscore, d.events from silver.hn_games g "
                "join (select distinct on (game_id) game_id, teams, boxscore, events from silver.hn_game_detail where result is not null "
                "order by game_id, captured_at desc) d using (game_id) where g.team_level = 'PRO' and g.my_result is not null")
    equipe = {m["teams"]["home" if m["home_is_mine"] in (True, "true", "t") else "away"]["id"] for m in jeux}
    assert len(equipe) == 1, equipe
    nous_id = equipe.pop()
    noms = {r["id"]: r["nom"] for r in lire("select distinct on (p->>'id') p->>'id' as id, p->>'lastname' as nom from silver.hn_api a, "
                                             "jsonb_array_elements(a.body->'players') p where a.route = '/team/:id/roster' and a.body->>'own' = 'true'")}
    releves = []
    for r in lire(f"select captured_at, body from silver.hn_api where route = '/team/:id/lineups' and endpoint like '%{nous_id}%' order by captured_at"):
        plan = next((x.get("gameplan") for x in r["body"] if x.get("id") == "A"), None)
        if plan:
            releves.append((r["captured_at"][:19], plan))

    matchs = []
    for m in jeux:
        cote = "home" if m["home_is_mine"] in (True, "true", "t") else "away"
        autre = "away" if cote == "home" else "home"
        nous, eux = m["teams"][cote]["stats"], m["teams"][autre]["stats"]
        if any(k not in s for s in (nous, eux) for k in ("shots", "xGoalsFor", "pim")):
            continue
        matchs.append({"quand": m["scheduled_at"][:19], "type": m["game_type"], "v": m["my_result"] in ("W", "Victoire", "win", "V"),
                       "res": m["my_result"], "nous": nous, "eux": eux, "box": m["boxscore"] or {}, "ev": m["events"] or []})
    assert any(m["v"] for m in matchs), sorted({m["res"] for m in matchs})

    tete = "| matchs | V-D | tirs pour | tirs contre | xG pour | xG contre | min. de pénalité |"
    out = [f"# Hockey Nation — étude PRO ({heure_paris.paris():%Y-%m-%d})", "",
           f"{len(matchs)} matchs PRO avec feuille en base ({sum(m['type'] == 'League' for m in matchs)} de ligue), {len(releves)} relevés Lineups. "
           "Version du moteur inconnue. Comparaisons observées, sans variation décidée à l'avance : l'adversaire et la date jouent aussi.", "",
           "## 1. Notre plan de jeu (matchs dont le réglage est prouvé)", "", "| réglage | valeur " + tete, "|" + "---|" * 9]
    for cle in REGLAGES:
        groupes = defaultdict(list)
        for m in matchs:
            if (val := prouve(releves, m["quand"], cle)) is not None:
                groupes[val].append(m)
        for val, ms in sorted(groupes.items(), key=lambda x: str(x[0])):
            out.append(f"| {cle} | {val} | {bilan(ms)} |")
    out += ["", f"Réglages présents dans les relevés : {', '.join(sorted({k for _, g in releves for k in g}))}.", "",
            "## 2. Victoires contre défaites", "", "| issue " + tete, "|" + "---|" * 8]
    out += [f"| {titre} | {bilan(ms)} |" for titre, ms in (("victoires", [m for m in matchs if m["v"]]), ("défaites", [m for m in matchs if not m["v"]]))]

    joueurs = defaultdict(list)
    for m in matchs:
        for pid, s in m["box"].items():
            if pid in noms and s.get("toi") and "shots" in s:  # gardiens : autre feuille
                joueurs[pid].append(s)
    eq_tirs = 3600 * sum(s["shots"] for v in joueurs.values() for s in v) / sum(s["toi"] for v in joueurs.values() for s in v)
    out += ["", f"## 3. Joueurs (au moins {MIN_MINUTES} minutes), par 60 minutes", "",
            f"Moyenne de l'équipe : {eq_tirs:.1f} tirs par joueur et par 60 min. « diff » = buts pour moins buts contre quand il est sur la glace "
            "(champ `diff` du jeu). Entre crochets, IC 95 % ; un écart n'est net que si l'intervalle exclut la référence (0 pour diff). "
            "Avec autant de joueurs comparés, un écart net isolé peut venir du hasard.", "",
            "| joueur | matchs | min/match | tirs/60 [IC] | buts/60 | diff/60 [IC] | net |", "|" + "---|" * 7]
    lignes = []
    for pid, v in joueurs.items():
        sec = sum(s["toi"] for s in v)
        if sec < MIN_MINUTES * 60:
            continue
        t, d = intervalle([(s["shots"], s["toi"]) for s in v]), intervalle([(s["diff"], s["toi"]) for s in v])
        net = [x for x, ok in (("tire plus", t[0] > eq_tirs), ("tire moins", t[1] < eq_tirs), ("diff +", d[0] > 0), ("diff −", d[1] < 0)) if ok]
        diff = 3600 * sum(s["diff"] for s in v) / sec
        lignes.append((diff, f"| {noms[pid]} | {len(v)} | {sec / len(v) / 60:.1f} | {3600 * sum(s['shots'] for s in v) / sec:.1f} [{t[0]:.1f} ; {t[1]:.1f}] | "
                             f"{3600 * sum(s['goals'] for s in v) / sec:.2f} | {diff:+.2f} [{d[0]:+.2f} ; {d[1]:+.2f}] | {', '.join(net) or '—'} |"))
    out += [l for _, l in sorted(lignes, reverse=True)]

    out += ["", "## 4. Tirs cadrés et buts par période, par match", "", "| issue | période | tirs pour | tirs contre | buts pour | buts contre |", "|" + "---|" * 6]
    for titre, ms in (("victoires", [m for m in matchs if m["v"]]), ("défaites", [m for m in matchs if not m["v"]])):
        for p in (1, 2, 3):
            ev = [e for m in ms for e in m["ev"] if e.get("period") == p and e.get("type") in ("Shot", "Goal")]
            n = lambda nous, types: sum((e.get("teamId") == nous_id) == nous and e["type"] in types for e in ev) / len(ms)  # noqa: E731
            out.append(f"| {titre} | {p} | {n(True, ('Shot', 'Goal')):.1f} | {n(False, ('Shot', 'Goal')):.1f} | {n(True, ('Goal',)):.2f} | {n(False, ('Goal',)):.2f} |")

    chemin = RACINE / "docs" / "etudes" / f"{heure_paris.paris():%Y-%m-%d}-hockeynation-pro.md"
    chemin.write_text("\n".join(out) + "\n", encoding="utf-8")
    sys.stdout.reconfigure(encoding="utf-8")
    print("\n".join(out))
    return 0


if __name__ == "__main__":
    sys.exit(main())

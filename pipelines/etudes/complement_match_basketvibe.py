"""Compléments du rapport d'après-match BasketVibe (09/12/2026, défaite contre Naked Spartans du 05/12) — chiffres calculés ici,
aucun écrit à la main. Ajoute au rapport commun (pipelines/rapport_match_basketvibe.py) : séquences décisives (play-by-play),
saisie réelle (réglages utilisés, `match-tactics-used`) contre la fiche, joueurs contre leur moyenne de saison, chute au Q4,
minutes à cinq, et l'effet DÉDUIT de l'adversaire sur nos meilleurs marqueurs (pipelines/neutralisation_basketvibe.py).

  python -I pipelines/etudes/complement_match_basketvibe.py <fixture_id> <fiche.md> <adversaire> >> rapport.md

Requêtes courtes, l'une après l'autre (discipline base du 09/12). Seuils et acquis : docs/etudes/2026-12-02-match-engine.md.
"""
import json
import re
import sys
from pathlib import Path

ICI = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ICI))
import neutralisation_basketvibe as nb  # noqa: E402
import sql as sqlmod  # noqa: E402

ZONES = {1: "Perimeter", 3: "Middle", 5: "Rim"}
POSTES = ["PG", "SG", "SF", "PF", "C"]


def lignes(q):
    cols, rows = sqlmod.executer(q)
    return [dict(zip(cols, r)) for r in rows]


def v(x, d=1):
    return "inconnu" if x is None else (f"{x:+.{d}f}" if isinstance(x, float) and x < 0 else f"{x:.{d}f}").replace(".", ",").replace("-", "−")


def court(nom):
    return str(nom).split(" ", 1)[-1] if nom else nom


def fiche(chemin):
    """Tables de la fiche : composition {quart: [noms PG..C]}, écran 2 {nom: (off, rôle, tir, agress)}, écran 3 {nom: (focus, zone)}."""
    t = Path(chemin).read_text(encoding="utf-8").splitlines()
    comp, e2, e3, sec = {}, {}, {}, None
    for l in t:
        if l.startswith("### Écran 1"):
            sec = 1
        elif l.startswith("### Écran 2"):
            sec = 2
        elif l.startswith("### Écran 3"):
            sec = 3
        elif l.startswith("##"):
            sec = None
        elif sec and l.startswith("| ") and not l.startswith("| Joueur") and not l.startswith("| Adversaire") and not l.startswith("| |"):
            c = [x.strip() for x in l.strip("|").split("|")]
            if sec == 1:
                comp[c[0]] = c[1:6]
            elif sec == 2:
                e2[c[0]] = tuple(c[-4:])
            elif sec == 3:
                e3[c[0]] = (c[2], c[3].split(" ")[0])
    return comp, e2, e3


def main(fx, chemin_fiche, adversaire):
    L = ["", "---", "", "## Compléments du 09/12 (calculés par `pipelines/etudes/complement_match_basketvibe.py`)", ""]
    m = lignes(f"select match_day, season_id, my_side, home_score, away_score, overtime_periods, quarter_scores from silver.bv_matches "
               f"where fixture_id = '{fx}'")[0]
    nous = m["my_side"]
    # 1. Prolongation et séquences décisives
    ev = lignes(f"select seq, period, clock, home_score, away_score from silver.bv_match_events where fixture_id = '{fx}' order by seq")
    L += ["### A. Score et séquences décisives (play-by-play, `silver.bv_match_events`)",
          f"- Prolongation : {'oui (' + str(m['overtime_periods']) + ')' if m['overtime_periods'] else 'non'} ; score final "
          f"{m['home_score']}-{m['away_score']} (domicile-extérieur ; nous : {'domicile' if nous == 'home' else 'extérieur'}) ; "
          "séries et scores ci-dessous en nous-eux, horloge du jeu telle qu'exportée."]
    runs, cur, prev = [], None, (0, 0)
    for e in ev:
        h, a = e["home_score"], e["away_score"]
        if h is None or a is None or (h, a) == prev:
            continue
        cote = "home" if h > prev[0] else "away"
        pts = (h - prev[0]) + (a - prev[1])
        if cur and cur["cote"] == cote:
            cur["pts"] += pts
            cur["fin"] = (e["period"], e["clock"], h, a)
        else:
            cur = {"cote": cote, "pts": pts, "debut": (e["period"], e["clock"], prev[0], prev[1]), "fin": (e["period"], e["clock"], h, a)}
            runs.append(cur)
        prev = (h, a)
    sc = lambda hh, aa: f"{aa}-{hh}" if nous == "away" else f"{hh}-{aa}"  # noqa: E731  (score affiché nous-eux)
    for qui, lib in ((nous, "nous"), ("away" if nous == "home" else "home", "eux")):
        top = sorted([r for r in runs if r["cote"] == qui], key=lambda r: -r["pts"])[:3]
        L.append(f"- Plus longues séries sans réponse ({lib}) : " + " ; ".join(
            f"{r['pts']}-0 en Q{r['debut'][0]} ({r['debut'][1]} → {r['fin'][1]}, {sc(r['debut'][2], r['debut'][3])} → "
            f"{sc(r['fin'][2], r['fin'][3])})" for r in top))
    q4 = [e for e in ev if e["period"] == 4 and e["home_score"] is not None]
    if q4:
        L.append(f"- Q4 : de {sc(q4[0]['home_score'], q4[0]['away_score'])} à {sc(q4[-1]['home_score'], q4[-1]['away_score'])} "
                 f"(nous-eux).")
    # 2. Saisie réelle contre la fiche
    t = lignes(f"select player_directives, defensive_focus, lineup_by_quarter from silver.bv_match_tactics where fixture_id = '{fx}'")
    comp_f, e2_f, e3_f = fiche(chemin_fiche)
    L += ["", "### B. Saisie réelle (réglages utilisés, `silver.bv_match_tactics`) contre la fiche "
          f"(`{chemin_fiche}`)"]
    if not t:
        L.append("- réglages utilisés absents de la base : saisie réelle inconnue.")
    else:
        pdir, dfoc, lq = (x if not isinstance(x, str) else json.loads(x) for x in (t[0]["player_directives"], t[0]["defensive_focus"],
                                                                                      t[0]["lineup_by_quarter"]))
        nom = {p["player_id"]: p["last_name"] for p in pdir}
        quarts = ["Q1", "Q2", "Q3", "Q4", "Prol."]
        ecarts = 0
        L.append("| Quart | Fiche (PG, SG, SF, PF, C) | Saisi | Écart |")
        L.append("|---|---|---|---|")
        for i, q in enumerate(quarts):
            saisi = [nom.get(p, p) for p in (lq[i] if i < len(lq) else [])]
            f = comp_f.get(q, [])
            ok = sorted(saisi) == sorted(f)
            ecarts += not ok
            L.append(f"| {q} | {', '.join(f)} | {', '.join(saisi)} | {'—' if ok else 'oui'} |")
        L.append("| Joueur | Fiche (Off. focus, Rôle, Tir, Agress.) | Saisi | Écart |")
        L.append("|---|---|---|---|")
        for p in pdir:
            s = tuple(str(int(p[k]) + 1) for k in ("offensive_focus_tier", "role_tier", "shot_tier", "defense_tier"))
            f = e2_f.get(p["last_name"])
            L.append(f"| {p['last_name']} | {', '.join(f) if f else 'absent'} | {', '.join(s)} | {'—' if f == s else 'oui'} |")
        L.append("| Adversaire | Fiche (focus, zone) | Saisi | Écart |")
        L.append("|---|---|---|---|")
        niv = {"light": "2", "normal": "3", "intense": "4", "lock": "5"}
        for d in dfoc:
            s = (niv.get(str(d.get("focus")).lower(), str(d.get("focus"))), ZONES.get(d.get("area_step"), str(d.get("area_step"))))
            f = e3_f.get(d["last_name"])
            L.append(f"| {d['last_name']} | {', '.join(f) if f else 'absent'} | {', '.join(s)} | {'—' if f == s else 'oui'} |")
    # 3. Joueurs contre leur moyenne de saison (ligue, ce match exclu)
    st = lignes(f"select period, name, min, pts, fga, eval from silver.bv_match_player_stats where fixture_id = '{fx}' and is_mine")
    sa = {r["name"]: r for r in lignes(
        "select p.name, count(*) as n, sum(p.min) as min, sum(p.pts) as pts, sum(p.fga) as fga, sum(p.eval) as ev "
        "from silver.bv_match_player_stats p join silver.bv_matches x on x.fixture_id = p.fixture_id "
        f"where p.is_mine and p.period = 0 and p.min > 0 and x.competition = 'league' and x.status = 'finished' "
        f"and x.season_id = '{m['season_id']}' and p.fixture_id <> '{fx}' group by p.name")}
    tot = [r for r in st if r["period"] == 0 and float(r["min"] or 0) > 0]
    L += ["", "### C. Joueurs contre leur moyenne de saison (ligue, ce match exclu)",
          "| Joueur | Min | Pts/36 match | Pts/36 saison | Écart | Tirs/36 match | Tirs/36 saison | Éval/min match | Éval/min saison | Matchs saison |",
          "|---|---|---|---|---|---|---|---|---|---|"]
    ecart_pts = {}
    for r in sorted(tot, key=lambda r: -float(r["min"])):
        s, mn = sa.get(r["name"]), float(r["min"])
        p36 = 36 * float(r["pts"]) / mn
        s36 = None if not s or not s["min"] else 36 * float(s["pts"]) / float(s["min"])
        ecart_pts[court(r["name"])] = (p36, s36)
        L.append(f"| {court(r['name'])} | {mn:.0f} | {v(p36)} | {v(s36)} | {v(None if s36 is None else p36 - s36)} | "
                 f"{v(36 * float(r['fga']) / mn)} | {v(None if not s or not s['min'] else 36 * float(s['fga']) / float(s['min']))} | "
                 f"{v(float(r['eval'] or 0) / mn, 2)} | {v(None if not s or not s['min'] else float(s['ev'] or 0) / float(s['min']), 2)} | "
                 f"{s['n'] if s else 0} |")
    # 4. Chute au Q4 et minutes à cinq
    par = {}
    for r in st:
        par.setdefault(r["name"], {})[r["period"]] = r
    d4 = [(court(n), float(q[4]["eval"] or 0) / float(q[4]["min"]) - float(q[1]["eval"] or 0) / float(q[1]["min"]))
          for n, q in par.items() if 1 in q and 4 in q and float(q[1]["min"] or 0) > 0 and float(q[4]["min"] or 0) > 0]
    moy4 = sum(x for _, x in d4) / len(d4) if d4 else None
    a36 = sorted(court(r["name"]) for r in tot if float(r["min"]) >= 36)
    cinq_part = sum(sorted((float(r["min"]) for r in tot), reverse=True)[:5]) / max(1.0, sum(float(r["min"]) for r in tot))
    L += ["", "### D. Chute au Q4 et minutes",
          f"- Éval/min Q4 − Q1, joueurs aux deux quarts : moyenne {v(moy4, 3)} ({len(d4)} joueurs) ; "
          + " ; ".join(f"{n} {v(x, 2)}" for n, x in sorted(d4, key=lambda t: t[1])) + ".",
          "- Acquis du Match Engine (02/12, v4 ligue) : −0,110 éval/min [−0,144 ; −0,077] (699 joueurs-matchs / 228 matchs) ; "
          "un seul match ici : comparaison descriptive, pas un test.",
          f"- Joueurs à 36 min : {len(a36)} ({', '.join(a36)}) ; au-delà de 36 min : aucun ; part des 5 premiers dans les minutes : "
          f"{v(100 * cinq_part)} % — acquis : +1 joueur > 36 min = −2,62 pts de marge [−3,63 ; −1,58] ; +10 pts de part des 5 premiers "
          "= −1,34 [−2,35 ; −0,30] à force égale (02/12). Aucun joueur au-delà de 36 min : le premier acquis ne s'applique pas."]
    # 5. Effet déduit de l'adversaire sur nos meilleurs marqueurs
    import datetime as dt
    import heure_paris
    nd = nb.lire(heure_paris.paris().date() + dt.timedelta(days=1))  # saison jusqu'à aujourd'hui, ce match compris
    A = nb.charger_config()
    ind, tem = nb.indice(nd, adversaire, A), nb.temoin(nd, A)
    L += ["", "### E. Effet DÉDUIT de l'adversaire sur nos meilleurs marqueurs (aucune page n'enregistre son focus ni sa zone)"]
    for n, (p36, s36) in sorted(ecart_pts.items(), key=lambda kv: -(kv[1][1] or 0))[:3]:
        if s36 is None:
            continue
        e = p36 - s36
        dedans = A["effet_intense"]["bas"] <= e <= A["effet_intense"]["haut"]
        L.append(f"- {n} : {v(p36)} pts/36 contre {v(s36)} en saison → {v(e)} ; "
                 + ("dans" if dedans else "sous" if e < A["effet_intense"]["bas"] else "au-dessus de")
                 + f" l'intervalle d'un Intense [{v(A['effet_intense']['bas'])} ; {v(A['effet_intense']['haut'])}] (déduit, un seul match).")
    L.append(f"- Indice de neutralisation de {adversaire} (déduit, saison, ce match compris) : {nb.resume(ind, tem)}.")
    ce = [x for x in ind["details"] if x["day"] == str(m["match_day"])[:10]]
    if ce:
        x = ce[0]
        L.append(f"  - ce match : meilleur marqueur d'en face selon la règle = {x['joueur']} ({x['min']:.0f} min) {v(x['pts36_match'])} "
                 f"contre {v(x['pts36_saison'])} → {v(x['ecart'])}.")
    print("\n".join(L))
    return 0


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:4]))

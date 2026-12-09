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
    if isinstance(x, float) and round(x, d) == 0:
        x = 0.0  # jamais « −0,0 »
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


# ---- 09/12 (2e demande) : indice avec et sans le match ; fatigue au coup d'envoi ; fautes adverses par Agress. -----------------
# Fonctions pures (testées sur données figées : pipelines/test_complement_match_basketvibe.py) ; lectures à part (lire_*).

V4_LIGUE_DEBUT = "2026-10-27"  # groupe « v4 ligue » : ligue après le 26/10 (pipelines/etude_evenements_basketvibe.groupe)


def indice_avec_sans(nd: dict, adversaire: str, fx: str, A: dict) -> dict:
    """Indice de neutralisation de `adversaire` avec et sans le match `fx` (sans : le match est retiré de toutes les lignes, saison
    des joueurs comprise, comme s'il n'avait pas eu lieu)."""
    sans = {**nd, "lignes": [r for r in nd["lignes"] if str(r["fixture_id"]) != str(fx)]}
    return {"avec": (nb.indice(nd, adversaire, A), nb.temoin(nd, A)), "sans": (nb.indice(sans, adversaire, A), nb.temoin(sans, A))}


def fatigue_coup_envoi(releves: list, ko, autres_ko: list, F: dict):
    """Fatigue estimée au coup d'envoi `ko` (datetime Paris), même règle que la fiche (fiche_ligue_basketvibe.fatigue_estimee) :
    dernier relevé avant `ko`, − (recup_fixe + recup_taux × fatigue) par nuit ; None si aucun relevé ou si un autre match officiel
    a été joué entre le relevé et `ko` (sa fatigue n'est pas dans le relevé). releves = [(datetime, fatigue)]."""
    import datetime as dt
    avant = [(p, f) for p, f in releves if p < ko and f is not None]
    if not avant:
        return None
    p, f = max(avant, key=lambda x: x[0])
    if any(p < o + dt.timedelta(hours=1) <= ko for o in autres_ko if o != ko):
        return None
    e = float(f)
    for _ in range(max((ko.date() - p.date()).days, 0)):
        e = max(e - (F["recup_fixe"] + F["recup_taux"] * e), 0.0)
    return round(e, 1)


def ecarts_pts36(stats: list, min_match: float, min_saison: float) -> list:
    """Écart de pts/36 de chaque joueur-match (≥ min_match min) à sa moyenne de saison hors ce match (≥ min_saison min ailleurs).
    stats = [{fixture_id, season_id, player_id, name, min, pts}] de NOS joueurs."""
    tot = {}
    for r in stats:
        t = tot.setdefault((r["season_id"], r["player_id"]), [0.0, 0.0])
        t[0], t[1] = t[0] + float(r["pts"] or 0), t[1] + float(r["min"] or 0)
    out = []
    for r in stats:
        mn = float(r["min"] or 0)
        pts, (tp, tm) = float(r["pts"] or 0), tot[(r["season_id"], r["player_id"])]
        if mn >= min_match and tm - mn >= min_saison:
            base = 36 * (tp - pts) / (tm - mn)
            out.append({**r, "pts36": 36 * pts / mn, "base": base, "ecart": 36 * pts / mn - base})
    return out


def _boot(grappes: dict, stat, tirages: int, graine: int):
    """IC 95 % par bootstrap sur les grappes (matchs) ; stat(liste de valeurs) → nombre ou None."""
    import random
    cles = sorted(grappes)
    if len(cles) < 2:
        return None
    rnd, res = random.Random(graine), []
    for _ in range(tirages):
        x = stat([v for _ in cles for v in grappes[cles[rnd.randrange(len(cles))]]])
        if x is not None:
            res.append(x)
    res.sort()
    return (res[int(0.025 * len(res))], res[int(0.975 * len(res)) - 1]) if res else None


def _pente(pts):
    n = len(pts)
    if n < 3:
        return None
    mx, my = sum(x for x, _ in pts) / n, sum(y for _, y in pts) / n
    sxx = sum((x - mx) ** 2 for x, _ in pts)
    return None if not sxx else sum((x - mx) * (y - my) for x, y in pts) / sxx


def assoc_fatigue(points: list, seuils: tuple, tirages: int, graine: int) -> dict:
    """points = [{fixture_id, fatigue, ecart}] : pente de l'écart de pts/36 par 10 points de fatigue (IC bootstrap par match) et
    écart moyen par tranche de fatigue (≤ s1, s1–s2, > s2)."""
    pts = [p for p in points if p["fatigue"] is not None]
    g = {}
    for p in pts:
        g.setdefault(p["fixture_id"], []).append((p["fatigue"], p["ecart"]))
    pente = _pente([v for l in g.values() for v in l])
    ic = _boot(g, lambda l: None if _pente(l) is None else 10 * _pente(l), tirages, graine)
    s1, s2 = seuils
    tr = []
    for lib, f in ((f"≤ {s1}", lambda x: x <= s1), (f"{s1} à {s2}", lambda x: s1 < x <= s2), (f"> {s2}", lambda x: x > s2)):
        e = [p["ecart"] for p in pts if f(p["fatigue"])]
        gg = {k: [y for x, y in l if f(x)] for k, l in g.items()}
        gg = {k: l for k, l in gg.items() if l}
        tr.append({"tranche": lib, "n": len(e), "moyenne": sum(e) / len(e) if e else None,
                   "ic": _boot(gg, lambda l: sum(l) / len(l) if l else None, tirages, graine)})
    return {"n": len(pts), "n_matchs": len(g), "pente10": None if pente is None else 10 * pente, "ic": ic, "tranches": tr,
            "sans_fatigue": len(points) - len(pts)}


def agress_fautes(nous: list, eux: dict, reglages: dict, tirages: int, graine: int) -> dict:
    """(c) Associations, pas des effets : fautes de nos joueurs et lancers francs adverses selon l'Agress. saisie.
    nous = [{fixture_id, player_id, min, pf}] (nos joueurs, match entier) ; eux = {fixture_id: {fga, fta}} (adversaire) ;
    reglages = {fixture_id: {player_id: Agress. 1-5}} (réglages utilisés). Joueur : fautes/36 par Agress. ; match : FTA et FTA/FGA
    adverses selon la part de nos minutes à Agress. ≥ 4."""
    J, M = {}, {}
    for r in nous:
        a = (reglages.get(r["fixture_id"]) or {}).get(str(r["player_id"]))
        mn = float(r["min"] or 0)
        if a is None or mn <= 0:
            continue
        J.setdefault(a, {}).setdefault(r["fixture_id"], []).append((float(r["pf"] or 0), mn))
        m = M.setdefault(r["fixture_id"], [0.0, 0.0])
        m[0], m[1] = m[0] + (mn if a >= 4 else 0.0), m[1] + mn
    ratio = lambda l: 36 * sum(p for p, _ in l) / sum(m for _, m in l) if l and sum(m for _, m in l) else None  # noqa: E731
    joueurs = [{"agress": a, "n": sum(len(l) for l in g.values()), "n_matchs": len(g),
                "pf36": ratio([v for l in g.values() for v in l]), "ic": _boot(g, ratio, tirages, graine)} for a, g in sorted(J.items())]
    tr, matchs = ((0, 1 / 3, "moins d'un tiers"), (1 / 3, 2 / 3, "un tiers à deux tiers"), (2 / 3, 1.01, "deux tiers ou plus")), []
    for lo, hi, lib in tr:
        fx = [f for f, (a4, tot) in M.items() if tot and lo <= a4 / tot < hi and f in eux]
        fta = [float(eux[f]["fta"] or 0) for f in fx]
        rate = [float(eux[f]["fta"] or 0) / float(eux[f]["fga"]) for f in fx if float(eux[f]["fga"] or 0)]
        g = {f: [float(eux[f]["fta"] or 0)] for f in fx}
        matchs.append({"tranche": lib, "n": len(fx), "fta": sum(fta) / len(fta) if fta else None,
                       "ft_rate": 100 * sum(rate) / len(rate) if rate else None, "ic_fta": _boot(g, lambda l: sum(l) / len(l), tirages, graine)})
    return {"joueurs": joueurs, "matchs": matchs, "n_matchs": len(M)}


def lire_v4(executer) -> dict:
    """Lectures courtes, l'une après l'autre : nos matchs de ligue v4 (joueurs, totaux adverses), réglages utilisés, relevés de
    fatigue de notre équipe, nos matchs officiels (coups d'envoi)."""
    import datetime as dt

    def L(q):
        cols, rows = executer(q)
        return [dict(zip(cols, r)) for r in rows]
    ms = L("select fixture_id::text as fixture_id, season_id::text as season_id, match_day, kickoff_time, competition, my_side, "
           "home_team_id::text as home_id, away_team_id::text as away_id from silver.bv_matches where status = 'finished' "
           f"and my_side is not null and competition in ('league', 'cup') and match_day >= '{V4_LIGUE_DEBUT}'")
    lig = [m for m in ms if m["competition"] == "league"]
    ids = [m["fixture_id"] for m in lig]
    nous, eux, reg = [], {}, {}
    for i in range(0, len(ids), 20):
        lst = ",".join(f"'{x}'" for x in ids[i:i + 20])
        nous += L("select fixture_id::text as fixture_id, player_id::text as player_id, name, min, pts, fga, fta, pf "
                  f"from silver.bv_match_player_stats where period = 0 and is_mine and fixture_id in ({lst})")
        for r in L("select fixture_id::text as fixture_id, sum(fga) as fga, sum(fta) as fta from silver.bv_match_player_stats "
                   f"where period = 0 and not is_mine and fixture_id in ({lst}) group by fixture_id"):
            eux[r["fixture_id"]] = r
        for r in L(f"select fixture_id::text as fixture_id, player_directives from silver.bv_match_tactics where fixture_id in ({lst})"):
            d = r["player_directives"] if not isinstance(r["player_directives"], str) else json.loads(r["player_directives"])
            reg[r["fixture_id"]] = {str(p["player_id"]): int(p["defense_tier"]) + 1 for p in d or [] if p.get("defense_tier") is not None}
    equipe = {(m["home_id"] if m["my_side"] == "home" else m["away_id"]) for m in ms}
    deb = dt.date.fromisoformat(V4_LIGUE_DEBUT) - dt.timedelta(days=7)
    fin = max(dt.date.fromisoformat(str(m["match_day"])[:10]) for m in ms)
    rel, a = [], deb
    while a <= fin:
        b = min(a + dt.timedelta(days=6), fin)
        rel += L("select p.player_id::text as player_id, p.fatigue, (r.captured_at at time zone 'Europe/Paris')::text as paris "
                 "from silver.bv_player_daily p join bronze.raw_pages r on r.id = p.capture_id where p.team_id::text in ("
                 + ",".join(f"'{t}'" for t in equipe) + f") and p.day between '{a}' and '{b}'")
        a = b + dt.timedelta(days=1)
    return {"matchs": [{k: (str(v) if v is not None else None) for k, v in m.items()} for m in ms],
            "nous": [{k: (float(v) if k in ("min", "pts", "fga", "fta", "pf") and v is not None else v) for k, v in r.items()} for r in nous],
            "eux": {k: {"fga": float(v["fga"] or 0), "fta": float(v["fta"] or 0)} for k, v in eux.items()}, "reglages": reg,
            "releves": [{"player_id": r["player_id"], "fatigue": None if r["fatigue"] is None else float(r["fatigue"]),
                         "paris": str(r["paris"])[:19]} for r in rel]}


def coup_envoi(m: dict):
    """datetime Paris du coup d'envoi ; heure absente : 20:00 (etat_jour.matchs.ligue.coup_envoi_defaut)."""
    import datetime as dt
    k = m.get("kickoff_time")
    if k and len(str(k)) >= 16:
        x = dt.datetime.fromisoformat(str(k)[:19].replace(" ", "T"))
        return x if len(str(k)) <= 19 else x  # déjà en heure de Paris (colonne lue telle quelle)
    hm = str(k)[:5] if k else "20:00"
    return dt.datetime.fromisoformat(f"{str(m['match_day'])[:10]}T{hm}:00")


def sections_v4(d: dict, fx_analyse: str, F: dict, A: dict, tirages: int, graine: int) -> list:
    """Sections G et H du rapport (fatigue, Agress.) depuis les données de lire_v4 (figées ou lues)."""
    import datetime as dt
    ms = {m["fixture_id"]: m for m in d["matchs"]}
    lig = {k: m for k, m in ms.items() if m["competition"] == "league"}
    kos = {k: coup_envoi(m) for k, m in ms.items()}
    rel = {}
    for r in d["releves"]:
        rel.setdefault(r["player_id"], []).append((dt.datetime.fromisoformat(r["paris"]), r["fatigue"]))
    stats = [{**r, "season_id": lig[r["fixture_id"]]["season_id"]} for r in d["nous"] if r["fixture_id"] in lig]
    ec = ecarts_pts36(stats, A["min_match"], A["min_saison"])
    for e in ec:
        e["fatigue"] = fatigue_coup_envoi(rel.get(e["player_id"], []), kos[e["fixture_id"]], list(kos.values()), F)
    s = assoc_fatigue(ec, (15, F.get("seuil_remplacer", 22)), tirages, graine)
    v1 = lambda x: v(x) if x is None or x >= 0 else v(x)  # noqa: E731
    ic = lambda t: "" if not t else f" [{v(t[0])} ; {v(t[1])}]"  # noqa: E731
    L = ["", "### G. Fatigue au coup d'envoi, explication concurrente de l'Intense adverse (nos matchs de ligue v4, joueurs à "
         f"{A['min_match']} min ou plus, saison hors ce match ≥ {A['min_saison']} min)",
         f"- Échantillon : {s['n']} joueurs-matchs sur {s['n_matchs']} matchs ({s['sans_fatigue']} sans fatigue estimable : relevé absent "
         "ou match officiel entre le relevé et le coup d'envoi).",
         f"- Pente : {v1(s['pente10'])} pts/36 par 10 points de fatigue{ic(s['ic'])} (association, IC bootstrap par match, graine {graine}, "
         f"{tirages} tirages)."]
    L += [f"- Fatigue {t['tranche']} : écart moyen {v1(t['moyenne'])} pts/36{ic(t['ic'])} ({t['n']} joueurs-matchs)" for t in s["tranches"]]
    L += ["| Joueur (ce match) | Fatigue estimée au coup d'envoi | Pts/36 match | Pts/36 saison | Écart | Écart attendu par la fatigue seule |",
          "|---|---|---|---|---|---|"]
    moy = sum(e["ecart"] for e in ec if e["fatigue"] is not None) / max(1, s["n"])
    fm = sum(e["fatigue"] for e in ec if e["fatigue"] is not None) / max(1, s["n"])
    for e in sorted([e for e in ec if e["fixture_id"] == str(fx_analyse)], key=lambda e: -e["base"]):
        att = None if e["fatigue"] is None or s["pente10"] is None else moy + s["pente10"] / 10 * (e["fatigue"] - fm)
        L.append(f"| {court(e['name'])} | {v(e['fatigue'])} | {v(e['pts36'])} | {v(e['base'])} | {v1(e['ecart'])} | {v1(att)} |")
    a = agress_fautes([r for r in d["nous"] if r["fixture_id"] in lig], d["eux"], {k: x for k, x in d["reglages"].items() if k in lig},
                      tirages, graine)
    L += ["", f"### H. Fautes et lancers francs adverses selon notre Agress. (nos matchs de ligue v4 avec réglages utilisés : "
          f"{a['n_matchs']} matchs ; associations, pas des effets)",
          "| Agress. (écran) | Joueurs-matchs | Matchs | Fautes/36 de nos joueurs | IC 95 % |", "|---|---|---|---|---|"]
    L += [f"| {j['agress']} | {j['n']} | {j['n_matchs']} | {v(j['pf36'], 2)} | {ic(j['ic']).strip() or 'inconnu'} |" for j in a["joueurs"]]
    L += ["| Part de nos minutes à Agress. 4-5 | Matchs | LF tentés adverses (moyenne) | IC 95 % | FT rate adverse (FTA/FGA, %) |",
          "|---|---|---|---|---|"]
    L += [f"| {m['tranche']} | {m['n']} | {v(m['fta'])} | {ic(m['ic_fta']).strip() or 'inconnu'} | {v(m['ft_rate'])} |" for m in a["matchs"]]
    return L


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
    av = indice_avec_sans(nd, adversaire, fx, A)
    ind, tem = av["avec"]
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
    L.append(f"- Même indice SANS ce match (retiré de toutes les lignes) : {nb.resume(*av['sans'])}.")
    ce = [x for x in ind["details"] if x["day"] == str(m["match_day"])[:10]]
    if ce:
        x = ce[0]
        L.append(f"  - ce match : meilleur marqueur d'en face selon la règle = {x['joueur']} ({x['min']:.0f} min) {v(x['pts36_match'])} "
                 f"contre {v(x['pts36_saison'])} → {v(x['ecart'])}.")
    # 6. Fatigue au coup d'envoi (G) et fautes adverses par Agress. (H) : nos matchs de ligue v4 (lecture ou cache figé)
    cache = Path(sys.argv[4]) if len(sys.argv) > 4 else None
    if cache and cache.exists():
        d4 = json.loads(cache.read_text(encoding="utf-8"))
    else:
        d4 = lire_v4(sqlmod.executer)
        if cache:
            cache.write_text(json.dumps(d4, ensure_ascii=False), encoding="utf-8")
    import yaml
    Fy = yaml.safe_load((ICI.parent / "docs" / "attentes" / "jeux" / "basketvibe.yaml").read_text(encoding="utf-8"))["tactique"]["fatigue"]
    L += sections_v4(d4, fx, Fy, A, A["tirages"], A["graine"])
    print("\n".join(L))
    return 0


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:4]))

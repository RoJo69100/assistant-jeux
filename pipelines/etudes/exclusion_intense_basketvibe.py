"""Règle d'exclusion de l'Intense (L-043, consigne du 03/12) mesurée sur nos matchs de ligue (09/12/2026, demande de l'utilisateur).

Règle : un adversaire joué dans moins de 2 de ses 3 derniers matchs officiels (avec tirs) est écarté de l'Intense
(volume_tirs_basketvibe.indisponibles). Erreur : un joueur ainsi écarté qui, contre nous, a joué au moins 24 min ET pris au moins
15 % des tirs de son équipe (cas Cichy le 05/12 : 0 des 3 derniers, 36 min, 24,1 %). Taux d'erreur = erreurs / écartés, sur tous
les écartés et sur les écartés qui auraient eu une part de tirs connue (≥ 3 matchs avant le nôtre, seuil `matchs_faible_min`).
Proposer un ajustement seulement si le taux dépasse 25 % (consigne du 09/12).

  python -I pipelines/etudes/exclusion_intense_basketvibe.py [--figer f.json | --donnees f.json]

Lecture seule : nos matchs de ligue, puis les lignes joueur-match (ligue et coupe) de la saison, une semaine par requête.
"""
import datetime as dt
import json
import sys
from pathlib import Path

ICI = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ICI))
import volume_tirs_basketvibe as vt  # noqa: E402

MIN_ERREUR, PART_ERREUR, SEUIL_AJUSTER = 24.0, 15.0, 25.0


def lire(executer, debut="2026-10-27", pas_jours=7) -> dict:
    """Nos matchs de ligue terminés (v4 ligue) et les lignes joueur-match (ligue, coupe) de toutes les équipes sur la même période."""
    def L(q):
        cols, rows = executer(q)
        return [dict(zip(cols, r)) for r in rows]
    nous = L("select fixture_id::text as fixture_id, match_day::text as day, season_id::text as season_id, my_side, "
             "home_team_id::text as home_id, away_team_id::text as away_id, home_team, away_team from silver.bv_matches "
             f"where status = 'finished' and competition = 'league' and my_side is not null and match_day >= '{debut}' order by match_day")
    fin = max(dt.date.fromisoformat(m["day"][:10]) for m in nous)
    out, a = [], dt.date.fromisoformat(debut) - dt.timedelta(days=21)
    while a <= fin:
        b = min(a + dt.timedelta(days=pas_jours - 1), fin)
        out += L("select p.fixture_id::text as fixture_id, m.match_day::text as day, m.season_id::text as season_id, "
                 "p.team_id::text as team_id, p.name, p.min, p.fga from silver.bv_matches m join silver.bv_match_player_stats p "
                 "on p.fixture_id = m.fixture_id and p.period = 0 where m.status = 'finished' and m.competition in ('league', 'cup') "
                 f"and m.match_day between '{a}' and '{b}'")
        a = b + dt.timedelta(days=1)
    return {"nous": nous, "lignes": [{**r, "day": str(r["day"])[:10], "min": float(r["min"] or 0), "fga": float(r["fga"] or 0)} for r in out]}


def mesurer(d: dict, D: dict, faible_min: int = 3) -> dict:
    """Pure. Pour chacun de nos matchs : l'adversaire, ses matchs officiels d'avant (même saison, du plus récent), les joueurs vus
    dans ces matchs, ceux que la règle écarte, et ce qu'ils ont fait contre nous."""
    par_fx = {}
    for r in d["lignes"]:
        par_fx.setdefault(r["fixture_id"], []).append(r)
    cas, alt = [], []
    for m in d["nous"]:
        adv = m["away_id"] if m["my_side"] == "home" else m["home_id"]
        nom_adv = m["away_team"] if m["my_side"] == "home" else m["home_team"]
        avant = sorted({(l[0]["day"], fx) for fx, l in par_fx.items() if fx != m["fixture_id"] and l[0]["day"] < m["day"][:10]
                        and l[0]["season_id"] == m["season_id"] and any(r["team_id"] == adv for r in l)}, reverse=True)
        tirs = [{"fga": {r["name"]: r["fga"] for r in par_fx[fx] if r["team_id"] == adv and r["min"] > 0}} for _, fx in avant]
        ce = [r for r in par_fx.get(m["fixture_id"], []) if r["team_id"] == adv]
        # Effectif = lignes de l'adversaire dans NOTRE match (joueurs à 0 min compris), à la place de l'aperçu d'avant-match : un
        # joueur parti n'y est plus, un arrivant jamais entré en jeu (Cichy, 05/12) y est.
        vus = sorted({r["name"] for r in ce})
        ecartes = vt.indisponibles(tirs, vus, D)
        tot = sum(r["fga"] for r in ce)
        joues = {n: sum(1 for t in tirs if n in t["fga"]) for n in vus}
        recents = [t for t in tirs if sum(t["fga"].values()) > 0][:D["derniers"]]
        for n in vus:  # candidats (part de tirs connue) : pour comparer des seuils (joués dans au moins s des 3 derniers)
            if joues[n] >= faible_min and recents:
                r = next(x for x in ce if x["name"] == n)
                alt.append({"k": sum(n in t["fga"] for t in recents), "regardes": len(recents), "min": r["min"],
                            "significatif": r["min"] >= MIN_ERREUR and tot and 100 * r["fga"] / tot >= PART_ERREUR})
        for n, (k, regardes) in sorted(ecartes.items()):
            r = next((x for x in ce if x["name"] == n), None)
            mn, part = (r["min"], 100 * r["fga"] / tot) if r and tot else (0.0, 0.0)
            cas.append({"jour": m["day"][:10], "adversaire": nom_adv, "joueur": n, "joues": k, "regardes": regardes,
                        "matchs_avant": joues[n], "candidat": joues[n] >= faible_min, "min": mn, "part": round(part, 1),
                        "erreur": mn >= MIN_ERREUR and part >= PART_ERREUR})
    # Seuils comparés sur les candidats : écarté à tort = écarté puis ≥ 24 min et ≥ 15 % ; gardé à tort = gardé puis 0 min
    # (raison de L-043 : Molina 0 min en J12, Huisman 0 min en J13).
    seuils = []
    for s in (2, 1, 0):
        ec = [a for a in alt if a["k"] < min(s, a["regardes"])]
        ga = [a for a in alt if a not in ec]
        seuils.append({"seuil": s, "ecartes": len(ec), "ecartes_a_tort": sum(bool(a["significatif"]) for a in ec),
                       "gardes": len(ga), "gardes_a_tort": sum(a["min"] == 0 for a in ga)})
    res = {"matchs": len(d["nous"]), "cas": cas, "seuils": seuils, "candidats_total": len(alt)}
    for cle, filtre in (("tous", lambda c: True), ("candidats", lambda c: c["candidat"])):
        x = [c for c in cas if filtre(c)]
        e = sum(c["erreur"] for c in x)
        res[cle] = {"n": len(x), "erreurs": e, "taux": round(100 * e / len(x), 1) if x else None}
    return res


def lignes(res: dict) -> list:
    t = lambda k: (f"{res[k]['erreurs']} sur {res[k]['n']} ({str(res[k]['taux']).replace('.', ',')} %)"  # noqa: E731
                   if res[k]["n"] else "aucun écarté")
    L = [f"- Nos matchs de ligue v4 mesurés : {res['matchs']}.",
         f"- Écartés par la règle (joués dans moins de 2 des 3 derniers matchs) : {t('tous')} ont ensuite joué ≥ {MIN_ERREUR:.0f} min "
         f"et pris ≥ {PART_ERREUR:.0f} % des tirs de leur équipe contre nous.",
         f"- Parmi les écartés qui auraient eu une part de tirs connue (≥ 3 matchs avant le nôtre) : {t('candidats')}."]
    L += [f"  - {c['jour'][8:10]}/{c['jour'][5:7]} {c['adversaire']} : {c['joueur']} ({c['joues']} des {c['regardes']} derniers"
          + (", candidat" if c["candidat"] else "") + f") → {c['min']:.0f} min, {str(c['part']).replace('.', ',')} % des tirs"
          for c in res["cas"] if c["erreur"]]
    taux = res["candidats"]["taux"]
    depasse = taux is not None and taux > SEUIL_AJUSTER
    L.append(f"- Seuil d'ajustement : {SEUIL_AJUSTER:.0f} % (sur les candidats : la règle ne change la cible que pour eux) → "
             + ("dépassé." if depasse else "non dépassé : règle gardée."))
    if depasse:
        L.append(f"- Seuils comparés sur les {res['candidats_total']} candidats-matchs (écarté à tort : ≥ {MIN_ERREUR:.0f} min et "
                 f"≥ {PART_ERREUR:.0f} % ; gardé à tort : 0 min) :")
        L += [f"  - joué dans au moins {s['seuil']} des 3 derniers : {s['ecartes']} écartés dont {s['ecartes_a_tort']} à tort ; "
              f"{s['gardes']} gardés dont {s['gardes_a_tort']} à tort ; total {s['ecartes_a_tort'] + s['gardes_a_tort']}"
              for s in res["seuils"]]
        best = min(res["seuils"], key=lambda s: (s["ecartes_a_tort"] + s["gardes_a_tort"], -s["seuil"]))
        L.append(f"- Proposition (non appliquée, à valider) : seuil « au moins {best['seuil']} des 3 derniers » "
                 + ("(identique à la règle : aucun seuil ne fait moins d'erreurs)." if best["seuil"] == 2 else
                    "(moins d'erreurs au total sur cet échantillon, petit : à reconfirmer)."))
    return L


def main(argv) -> int:
    import yaml
    D = yaml.safe_load((ICI.parent / "docs" / "attentes" / "jeux" / "basketvibe.yaml").read_text(encoding="utf-8"))["fiche_ligue"]["intense"]["disponibilite"]
    if "--donnees" in argv:
        d = json.loads(Path(argv[argv.index("--donnees") + 1]).read_text(encoding="utf-8"))
    else:
        import sql as sqlmod
        d = lire(sqlmod.executer)
        if "--figer" in argv:
            Path(argv[argv.index("--figer") + 1]).write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")
    res = mesurer(d, D)
    print("\n".join(lignes(res)))
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main(sys.argv[1:]))

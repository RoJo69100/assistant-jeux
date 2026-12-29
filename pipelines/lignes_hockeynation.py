"""Trios et paires Hockey Nation : qui était sur la glace, reconstitué à partir des actions de match, en 5 contre 5.

29/12, utilisateur : « dominé aux tirs c'est très petit, tu peux retrouver qui était sur la glace ». Le jeu ne le donne pas, mais chaque
action (mise au jeu, tir, contact, perte, prise, contre, but) nomme un joueur et sa seconde. Le trio (ou la paire) sur la glace est celui
dont les joueurs sont nommés autour de l'action, parmi ceux de la lineup A identique dans l'export d'avant et celui d'après le match.
La justesse est recalculée à chaque fois sur les buts, dont le jeu donne les auteurs, sans regarder les actions des 4 secondes voisines.
Lecture seule, sans modèle. Utilisé par etat_equipes_hockeynation.py (page des équipes).
"""
import html
import json

FENETRE = 15          # secondes de part et d'autre où les noms comptent (essais du 29/12 : 84 % à 15 s, 73 % à 30 s)
ECART_CONTROLE = 4    # contrôle : les actions à 4 s ou moins du but sont ignorées, sinon la mise au jeu qui suit donne la réponse
MIN_TIRS = 40         # sous ce nombre de tirs (pour + contre), aucun verdict
MIN_MATCHS = 5        # matchs à lineup prouvée avant d'afficher un tableau
SORTES = {"Trio": ("attaque ", 4, 2), "Paire": ("paire D", 3, 1)}  # préfixe dans match_engine_etat, unités attendues, buteurs exigés

Q_LINEUPS = """select captured_at, body->0->'lines' from silver.hn_api where route = '/team/:id/lineups'
 and endpoint like '%/{id}/%' and body->0->>'id' = 'A' order by captured_at"""
Q_IDS = """select distinct on (game_id) game_id::text, scheduled_at from silver.hn_game_detail
 where '{id}' in (teams->'home'->>'id', teams->'away'->>'id') and events is not null order by game_id, captured_at desc"""
Q_DETAIL = """select distinct on (game_id) game_id::text, scheduled_at, events,
 players->(case when teams->'home'->>'id' = '{id}' then 'home' else 'away' end) from silver.hn_game_detail
 where game_id in ({lot}) order by game_id, captured_at desc"""


def _json(x):
    return json.loads(x) if isinstance(x, str) else x


def ids_de(e, nos):
    """Nos joueurs nommés dans une action, quel que soit le champ."""
    if isinstance(e, str):
        return {e} & nos
    if isinstance(e, dict):
        e = list(e.values())
    return set().union(*(ids_de(v, nos) for v in e)) if isinstance(e, list) else set()


def hors_5c5(events):
    """Intervalles de jeu en pénalité ou gardien sorti : écartés."""
    out = []
    for e in events:
        if e["type"] == "Penalty":
            out.append((e["time"], e["time"] + 60 * (e.get("penalty") or {}).get("minutes", 2)))
        elif e["type"] == "Pull":
            retour = [x["time"] for x in events if x["type"] == "Back On Ice" and x.get("teamId") == e.get("teamId") and x["time"] >= e["time"]]
            out.append((e["time"], min(retour) if retour else e["period"] * 1200))
    return out


def sur_glace(events, cible, cand, nos, ecart=None):
    """Unité la plus nommée autour de l'action `cible` (les plus proches comptent plus), ou None si personne ou ex æquo.
    ecart=None : la cible compte aussi. ecart=s : ni la cible ni les actions à s secondes ou moins (contrôle)."""
    score = {}
    for e in events:
        d = abs(e["time"] - cible["time"])
        if e["period"] != cible["period"] or d > FENETRE or (ecart is not None and (e is cible or d <= ecart)):
            continue
        vus = ids_de(e, nos)
        for nom, ids in cand.items():
            if vus & ids:
                score[nom] = score.get(nom, 0) + len(vus & ids) * (1 - d / (FENETRE + 1))
    top = sorted(score, key=score.get, reverse=True)
    return None if not top or (len(top) > 1 and abs(score[top[0]] - score[top[1]]) < 1e-9) else top[0]


def verdict(tp, tc, moyenne):
    """Part des tirs de l'unité contre celle de toutes les unités : « faible » ou « forte » seulement si l'intervalle à 95 % l'exclut."""
    n = tp + tc
    if n < MIN_TIRS:
        return "trop peu"
    p, z = tp / n, 1.96
    centre = (p + z * z / (2 * n)) / (1 + z * z / n)
    demi = z * ((p * (1 - p) + z * z / (4 * n)) / n) ** 0.5 / (1 + z * z / n)
    return "faible" if centre + demi < moyenne else "forte" if centre - demi > moyenne else "rien de net"


def confirme(v1, v2):
    """Un verdict net ne tient que si la seconde lecture (l action elle-même ignorée, tirs pour et contre traités pareil) le redit."""
    return v1 if v1 == v2 or v1 not in ("faible", "forte") else "rien de net"


def _compte(d, cle, pour, but, match):
    u = d.setdefault(cle, {"tp": 0, "tc": 0, "bp": 0, "bc": 0, "matchs": set()})
    u["tp" if pour else "tc"] += 1
    if but:
        u["bp" if pour else "bc"] += 1
    u["matchs"].add(match)


def analyser(matchs, releves, me):
    """matchs : [{"quand", "events", "joueurs"}] ; releves : [(date de l'export, lignes de la lineup A)] ; me : match_engine_etat."""
    u_releves = [(d, me.unites_de(l)) for d, l in releves]
    noms, pris = {}, set()
    brut = {s: {"unites": {}, "joueurs": {}, "controle": [0, 0], "contre": [0, 0], "sym": {}, "symj": {}} for s in SORTES}
    for i, m in enumerate(matchs):
        prouvees = me.unites_prouvees(m["quand"], u_releves)
        nos = {p["id"] for p in m["joueurs"] if p.get("skater", True)}
        noms.update({p["id"]: p.get("lastname") or p["id"] for p in m["joueurs"]})
        events = sorted(m["events"], key=lambda e: (e["time"], e["num"]))
        ecartes = hors_5c5(events)
        for sorte, (prefixe, attendu, buteurs) in SORTES.items():
            cand = {k: v for k, v in prouvees.items() if k.startswith(prefixe)}
            if len(cand) < attendu:  # une unité inconnue prendrait les actions d'une autre
                continue
            pris.add(i)
            b = brut[sorte]
            for e in events:
                if e["type"] not in ("Shot", "Goal") or e["period"] > 3 or any(d <= e["time"] <= f for d, f in ecartes):
                    continue
                if e["type"] == "Goal" and (e.get("strength") != "EVEN" or e.get("emptyNet")):
                    continue
                pour = (e.get("shooter") or e.get("scorer")) in nos
                nom = sur_glace(events, e, cand, nos)
                if not pour:
                    b["contre"][0] += bool(nom)
                    b["contre"][1] += 1
                if nom:
                    _compte(b["unites"], cand[nom], pour, e["type"] == "Goal", i)
                    for p in cand[nom]:
                        _compte(b["joueurs"], p, pour, e["type"] == "Goal", i)
                autour = sur_glace(events, e, cand, nos, -1)  # seconde lecture : l action elle-même ne compte pas
                if autour:
                    _compte(b["sym"], cand[autour], pour, False, i)
                    for p in cand[autour]:
                        _compte(b["symj"], p, pour, False, i)
                if pour and e["type"] == "Goal":
                    auteurs = {e["scorer"]} | {x["id"] for x in e.get("assists") or []}
                    n = {k: len(auteurs & v) for k, v in cand.items()}
                    vrai = [k for k in n if n[k] == max(n.values()) and n[k] >= buteurs]
                    devine = sur_glace(events, e, cand, nos, ECART_CONTROLE)
                    if len(vrai) == 1 and devine:
                        b["controle"][0] += devine == vrai[0]
                        b["controle"][1] += 1
    derniere = [frozenset(v) for v in me.unites_de(releves[-1][1]).values()] if releves else []
    sortes = {}
    for sorte, b in brut.items():
        tp, tc = sum(u["tp"] for u in b["unites"].values()), sum(u["tc"] for u in b["unites"].values())
        moyenne = tp / (tp + tc) if tp + tc else 0.5

        ts, cs = sum(u["tp"] for u in b["sym"].values()), sum(u["tc"] for u in b["sym"].values())
        moyenne_s = ts / (ts + cs) if ts + cs else 0.5

        def ligne(u, s):
            n = u["tp"] + u["tc"]
            return {"m": len(u["matchs"]), **{k: u[k] for k in ("tp", "tc", "bp", "bc")}, "ecart": round(100 * (u["tp"] / n - moyenne)),
                    "verdict": confirme(verdict(u["tp"], u["tc"], moyenne), verdict(s.get("tp", 0), s.get("tc", 0), moyenne_s))}

        unites = [{"ids": ids, "noms": " · ".join(sorted(noms.get(p, p) for p in ids)), "en_place": ids in derniere, **ligne(u, b["sym"].get(ids, {}))}
                  for ids, u in b["unites"].items()]
        joueurs = [{"id": p, "nom": noms.get(p, p), "en_place": any(p in d for d in derniere), **ligne(u, b["symj"].get(p, {}))} for p, u in b["joueurs"].items()]
        sortes[sorte] = {"unites": sorted(unites, key=lambda u: (not u["en_place"], -u["ecart"], u["noms"])),
                         "joueurs": sorted(joueurs, key=lambda j: (-j["ecart"], j["nom"])),
                         "controle": tuple(b["controle"]), "contre": tuple(b["contre"])}
    return {"matchs": len(pris), "sortes": sortes}


def _table(tete, lignes):
    return ('<div class="scroll"><table><thead><tr>' + "".join(f"<th>{t}</th>" for t in tete) + "</tr></thead><tbody>" +
            "".join(lignes) + "</tbody></table></div>")


def _ligne(nom, x, extra):
    classe = {"faible": "sell"}.get(x["verdict"], "")
    v = f'<td class="v">forte</td>' if x["verdict"] == "forte" else f"<td>{x['verdict']}</td>"
    return (f'<tr class="{classe}"><td>{html.escape(str(nom))}</td><td>{extra}</td><td class="c">{x["m"]}</td>'
            f'<td class="c">{x["tp"]}-{x["tc"]}</td><td class="c">{x["ecart"]:+d}</td><td class="c">{x["bp"]}-{x["bc"]}</td>{v}</tr>')


def melanges(s):
    """Joueurs dont le total diffère de celui de leur unité (ils ont changé d unité) : les autres répéteraient le tableau."""
    cles = ("tp", "tc", "bp", "bc")
    return [j for j in s["joueurs"] if not any(j["id"] in u["ids"] and all(u[k] == j[k] for k in cles) for u in s["unites"])]


def bloc(a):
    """Partie « trios et paires » d'une équipe sur la page ; a=None : aucune lineup exportée."""
    if a is None:
        return ""
    tete = "<h3>Trios et paires en 5 contre 5</h3>"
    if a["matchs"] < MIN_MATCHS:
        return tete + (f"<p>{a['matchs']} match(s) avec une lineup exportée identique avant et après : pas assez. "
                       "Exporte les Lineups avant et après les matchs.</p>")
    res = [tete]
    colonnes = ["Lineup actuelle", "Matchs", "Tirs pour-contre", "Écart de part (points)", "Buts", "Verdict"]
    for sorte, s in a["sortes"].items():
        if not s["unites"]:
            continue
        juste, sur = s["controle"]
        vus, tous = s["contre"]
        res.append(f"<p><b>{sorte}s</b> : retrouvé juste sur {juste} sur {sur} buts contrôlés ; {vus} sur {tous} tirs subis attribués.</p>")
        res.append(_table([sorte, *colonnes], [_ligne(u["noms"], u, "oui" if u["en_place"] else "non")
                                                for u in s["unites"] if u["tp"] + u["tc"] >= MIN_TIRS or u["en_place"]]))
        autres = [j for j in melanges(s) if j["tp"] + j["tc"] >= MIN_TIRS]
        if autres:
            res.append(_table([f"Joueur ayant changé ({sorte.lower()})", *colonnes], [_ligne(j["nom"], j, "oui" if j["en_place"] else "non") for j in autres]))
    res.append("<p>Écart : part des tirs avec l'unité sur la glace, moins la part de toutes les unités. Verdict seulement quand "
               f"l'écart dépasse le hasard (95 %, {MIN_TIRS} tirs au moins). Présence reconstituée, non donnée par le jeu : "
               "une unité qui agit peu se voit moins. Un verdict doit tenir aussi quand l’action elle-même est ignorée.</p>")
    return "".join(res)


def resume(a):
    """Lignes de sortie : les verdicts nets parmi les unités de la lineup actuelle."""
    if not a or a["matchs"] < MIN_MATCHS:
        return f"pas assez de matchs à lineup prouvée ({a['matchs'] if a else 0})"
    out = []
    for sorte, s in a["sortes"].items():
        juste, sur = s["controle"]
        nets = [f"{u['noms']} {u['verdict']} ({u['tp']}-{u['tc']}, {u['ecart']:+d})" for u in s["unites"]
                if u["en_place"] and u["verdict"] in ("faible", "forte")]
        jn = [f"{j['nom']} {j['verdict']} ({j['ecart']:+d})" for j in melanges(s) if j["en_place"] and j["verdict"] in ("faible", "forte")]
        out.append(f"{sorte}s (juste {juste}/{sur}) : {'; '.join(nets) or 'aucune unité nette'}" + (f" ; joueurs ayant changé : {', '.join(jn)}" if jn else ""))
    return f"{a['matchs']} matchs. " + " | ".join(out)


def lire(s, equipes_id, me):
    """{équipe: analyse} pour les équipes dont une lineup A a été exportée ; equipes_id : {id: code}."""
    res = {}
    for i, eq in equipes_id.items():
        releves = [(str(c), _json(l)) for c, l in s.executer(Q_LINEUPS.format(id=i))[1]]
        if not releves:
            continue
        u = [(d, me.unites_de(l)) for d, l in releves]
        ids = [g for g, quand in s.executer(Q_IDS.format(id=i))[1] if me.unites_prouvees(str(quand), u)]
        matchs = []
        for k in range(0, len(ids), 12):
            lot = ",".join(f"'{g}'" for g in ids[k:k + 12])
            matchs += [{"quand": str(quand), "events": _json(ev), "joueurs": _json(pl) or []}
                       for _, quand, ev, pl in s.executer(Q_DETAIL.format(id=i, lot=lot))[1]]
        res[eq] = analyser(matchs, releves, me)
    return res

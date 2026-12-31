"""Ligne « Décisions » du plan Hockey Nation : agents libres et coachs libres comparés à nos titulaires (28/12, utilisateur).

Une décision = un nom, un gain, un coût, la date du relevé. Lecture seule : aucune offre n'est faite, aucun échange n'est proposé.
Relevé plus vieux que hockeynation.yaml `decisions` : « non regardé », sans nom.
- Agent libre : il entre dans la lineup PRO recalculée avec lui (fiche_tactique_hockeynation.composer) ; gain = sa note − celle du joueur
  qui sort ; coût = salaire demandé contre la marge sous le plafond (offre permise de 90 à 200 %, skill contrats-finances, 05-agents-libres).
- Coachs (skill coachs-entrainement, 02-choix-des-coachs) : PRO et FRM = somme des 5 compétences de match ; U21 = note d'entraînement,
  coach de 69 au plus ; U17 = 45 ans au plus, expérience 3 au plus, au moins 2 compétences de match à 7. Une seule offre de head coach par
  jour (07) : elle va au PRO. Coach qui prend sa retraite dans la saison (64 ans et plus, retraite à 65) : écarté.
"""
import datetime as dt
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fiche_tactique_hockeynation as ft  # noqa: E402
import fraicheur  # noqa: E402
import sql as sqlmod  # noqa: E402

DERNIER_JOUR = 35  # fermeture de la fenêtre I : agents libres et embauches (skill match-calendrier, 03-calendrier)
MATCH = ("ofp", "dfp", "bat", "pp", "pk")
AGE_RETRAITE = 65
TALENTS_MATCH = ("Offensive Play", "Defensive Play", "Puck Battling", "Power Play", "Penalty Kill")
SANS_LIMITE = 24 * 365  # heures : la page n'est plus demandée, son dernier relevé reste le bon

Q_AGENTS = """select name, age, rating, positions, fa_salary, skills from silver.hn_market_players m where source = 'free_agent'
 and day = (select max(day) from silver.hn_market_players where source = 'free_agent') order by rating desc, name"""
Q_RELEVES = """select route, max(captured_at) at time zone 'Europe/Paris' from silver.hn_api
 where route in ('/free-agent-center/search', '/coach-center/search', '/club/:id/coaching-staff') group by route"""
Q_LIBRES = """select name, age, xp, rating, training_rating, ofp, dfp, bat, pp, pk, talents, skills from silver.hn_free_coaches
 where rating >= 38 order by ofp + dfp + bat + pp + pk desc, training_rating desc, name limit 200"""
Q_LIBRES_JEUNES = """select name, age, xp, rating, training_rating, ofp, dfp, bat, pp, pk, talents, skills from silver.hn_free_coaches
 where age <= 45 and xp <= 3 order by ofp + dfp + bat + pp + pk desc, name limit 300"""
Q_LIBRES_U21 = """select name, age, xp, rating, training_rating, ofp, dfp, bat, pp, pk, talents, skills from silver.hn_free_coaches
 where rating <= 69 and xp <= 7 order by training_rating desc, ofp + dfp + bat + pp + pk desc, name limit 40"""
Q_STAFF = """select team_level, name, head_coach, training_rating, ofp, dfp, bat, pp, pk from silver.hn_club_staff
 where own and day = (select max(day) from silver.hn_club_staff where own)"""

Q_NEGOS = """select x.releve, e->>'lastname' as nom, e->'contractTalk'->>'status' as statut, (e->'contractTalk'->>'salary')::bigint as salaire,
 (e->'contractTalk'->>'years')::int as ans from (select body, captured_at at time zone 'Europe/Paris' as releve from silver.hn_api
 where route = '/club/:id/expiring-players' order by captured_at desc limit 1) x, jsonb_array_elements(x.body) e order by (e->>'rating')::int desc, nom"""


# droits d'équipe (note, expérience 0-10 au plus) : ceux de gold.hn_coach_candidats ; 29/12 : Wimmer (xp 10) proposé en U21, refusé par le jeu
# 31/12 (utilisateur) : un coach pris cette saison ne se remplace pas ; un titulaire très faible se remplace même si le remplaçant plafonne un peu plus bas
Q_PRIS_SAISON = """select name from silver.hn_coaches where day = (select max(day) from silver.hn_coaches)
 and at_club_since_season >= (select regexp_replace(season::text, '[^0-9]', '', 'g')::int from gold.hn_today limit 1)"""
GAIN_FRANC = 8  # seuil fixé par Claude, à valider
DROITS = {"U17": (54, 4), "U21": (69, 7)}
ORDRE = ("U17", "U21", "FRM", "PRO")  # un coach monte, il ne descend jamais (skill coachs-entrainement, 01-coachs)
Q_ETAT_STAFF = """select k.key as eq, c->>'lastname' as nom, (c->>'age')::int as age, (c->>'rating')::int as note, (c->>'xp')::int as xp,
 coalesce((c->>'retiring')::boolean, false) as retraite, coalesce((c->>'interim')::boolean, false) as interim, c->'job'->>'id' as poste,
 c->'talents' as talents, c->'skills' as skills from (select body from silver.hn_api where route = '/club/:id/coaching-staff' order by captured_at desc limit 1) a,
 jsonb_each(a.body->'staff') k, jsonb_array_elements(k.value) c"""
Q_OFFRES_COACHS = """select e->'coach'->>'lastname' as nom, e->'job'->>'id' as poste from (select body from silver.hn_api
 where route = '/coach-center/offers' and captured_at > now() - interval '24 hours' order by captured_at desc limit 1) a,
 jsonb_array_elements(a.body) e"""


def potentiel(x) -> int:
    """Potentiel en match lu aux talents du coach : forts dans une compétence de match, moins le faible s'il en est une ; talents non lus : 0."""
    t = x.get("talents") or {}
    t = json.loads(t) if isinstance(t, str) else t
    return sum(n in TALENTS_MATCH for n in t.get("strongest") or ()) - (t.get("weakest") in TALENTS_MATCH)


def deux_forces(x) -> bool:
    """Ses deux talents forts sont des compétences de match (30/12, U17)."""
    t = x.get("talents") or {}
    t = json.loads(t) if isinstance(t, str) else t
    return sum(n in TALENTS_MATCH for n in t.get("strongest") or ()) == 2


def plafond(x, interim=False) -> int:
    """Somme de match la plus haute que le coach peut atteindre (règle des joueurs, skill potentiel-joueurs, comme gold.hn_coach_pot) : plafonnée =
    définitive ; forte = 10 ; les autres jusqu'au plus bas des deux talents forts ; faible sous toutes les autres. Intérimaire : 5 au plus.
    Compétences pas lues : la somme d'aujourd'hui. Théorique : une compétence pas encore plafonnée peut s'arrêter avant."""
    ks = x.get("skills") or []
    ks = json.loads(ks) if isinstance(ks, str) else ks
    if not ks:
        return somme(x)
    c = min([k["lvl"] if k.get("max") else 10 for k in ks if k.get("strongest")] or [10])
    haut = {k["id"]: k["lvl"] if k.get("max") else 10 if k.get("strongest") else max(k["lvl"], c) for k in ks}
    bas = min([haut[k["id"]] for k in ks if not k.get("weakest")] or [10])
    for k in ks:
        if k.get("weakest") and not k.get("max"):
            haut[k["id"]] = max(k["lvl"], bas - 1)
        if interim:
            haut[k["id"]] = min(haut[k["id"]], max(k["lvl"], 5))
    return sum(haut.get(n, 0) for n in ("OFP", "DFP", "BAT", "PP", "PK"))


def eligible(x, eq):
    note, xp = DROITS.get(eq, (999, 99))
    return (x.get("rating") or 0) <= note and (x.get("xp") or 0) <= xp


def _lire(requete):
    cols, rows = sqlmod.executer(requete)
    return [dict(zip(cols, r)) for r in rows]


def lire(roster, en_route=(), refus=()):
    """Données des décisions, lues en base ; roster : corps du dernier roster PRO."""
    releves = {r: q for r, q in sqlmod.executer(Q_RELEVES)[1]}
    libres = {c["name"]: c for q in (Q_LIBRES, Q_LIBRES_JEUNES, Q_LIBRES_U21) for c in _lire(q)}
    return {"pris_saison": [x["name"] for x in _lire(Q_PRIS_SAISON)], "refuses": [x["nom"] for x in refus if x["role"] != "Joueur"], "roster": roster, "en_route": list(en_route), "etat": _lire(Q_ETAT_STAFF), "offres_coachs": _lire(Q_OFFRES_COACHS), "agents": _lire(Q_AGENTS), "coachs": list(libres.values()), "staff": _lire(Q_STAFF), "negos": _lire(Q_NEGOS),
            "releve_agents": releves.get("/free-agent-center/search"), "releve_coachs": releves.get("/coach-center/search")}


def _dt(x):
    if x is None or isinstance(x, dt.datetime):
        return x.replace(tzinfo=None) if x else None
    return dt.datetime.fromisoformat(str(x)[:19].replace(" ", "T"))


def argent(n):
    return f"{int(n):,}".replace(",", " ") + " $"


def signe(n):
    return f"{n:+d}".replace("-", "−")


def non_regarde(quoi, page, releve, maintenant, max_h):
    """Ligne « non regardé » si le relevé manque ou dépasse max_h ; None s'il est bon."""
    r = _dt(releve)
    if r is None:
        return f"{quoi} : non regardé, jamais relevé (page {page})"
    if maintenant - r > dt.timedelta(hours=max_h):
        return f"{quoi} : non regardé, relevé du {r:%d/%m %H:%M} trop vieux (plus de {max_h} h ; page {page})"
    return None


def joueur(a):
    """Un agent libre à la forme de fiche_tactique_hockeynation.joueurs_de."""
    postes = ft._json(a["positions"]) or []
    return {"id": f"libre {a['name']}", "nom": a["name"], "postes": postes, "note": a["rating"], "amateur": False, "goalie": "G" in postes,
            "comp": {s["id"]: s.get("lvl") for s in ft._json(a["skills"]) or []}, "fatigue": None, "fatigue_bloque": False, "speciales": [], "xp": None}


def alignes(joueurs):
    """{nom: (joueur, case)} des 18 joueurs de ligne et du gardien titulaire."""
    res = {j["nom"]: (j, f"{li} {p}") for (li, p), j in ft.placer([j for j in joueurs if not j["goalie"]], {}).items()}
    gardiens = [j for j in joueurs if j["goalie"] and j["note"] is not None]
    if gardiens:
        g = max(gardiens, key=lambda j: j["note"])
        res[g["nom"]] = (g, "gardien titulaire")
    return res


def agents(d, marge):
    """[(gain, agent, sortant, case)] des agents libres qui entrent dans la lineup et y gagnent, meilleur gain puis plus jeune d'abord."""
    nos = [j for j in ft.joueurs_de(d["roster"]) if j["id"] not in d.get("en_route", ())]
    base, res = alignes(nos), []
    for a in d["agents"]:
        if a["rating"] is None or a["fa_salary"] is None:
            continue
        avec = alignes(nos + [joueur(a)])
        sortis = [n for n in base if n not in avec]
        if a["name"] in avec and sortis:
            gain = a["rating"] - (base[sortis[0]][0]["note"] or 0)
            if gain > 0:
                res.append((gain, a, base[sortis[0]][0], avec[a["name"]][1]))
    return sorted(res, key=lambda x: (-x[0], x[1]["age"], x[1]["fa_salary"]))


def lignes_agents(d, marge, maintenant, max_h, declare):
    vieux = non_regarde("Agents libres", "Free Agent Center", d["releve_agents"], maintenant, max_h)
    if vieux:
        return [vieux]
    quand = f"relevé du {_dt(d['releve_agents']):%d/%m %H:%M}"
    if marge is None:
        return ["Agents libres : non regardé, marge sous le plafond absente de la base"]
    tous = agents(d, marge)
    dit = lambda x: (f"{x[1]['name']} ({'/'.join(ft._json(x[1]['positions']))}, {x[1]['age']} ans, note {x[1]['rating']}) en {x[3]}, "  # noqa: E731
                     f"{x[2]['nom']} ({x[2]['note']}) sort : gain {signe(x[0])}, demande {argent(x[1]['fa_salary'])}")
    dedans = [x for x in tous if x[1]["fa_salary"] <= marge]
    dehors = [x for x in tous if x[1]["fa_salary"] > marge]
    res = []
    if dedans:
        x = dedans[0]
        res.append(f"Agent libre à ta portée : {dit(x)}, marge restante {argent(marge - x[1]['fa_salary'])} ({quand})" + declare(x[1]["name"]))
    else:
        res.append(f"Agents libres : aucun renfort sous la marge de {argent(marge)}, {len(d['agents'])} joueurs comparés ({quand})")
    if dehors:
        x = dehors[0]
        res.append(f"Agent libre hors budget : {dit(x)}, soit {argent(x[1]['fa_salary'] - marge)} de trop ({quand})")
    return res


def somme(co):
    return sum(co.get(k) or 0 for k in MATCH)


def refus_de_coachs(refus, releve):
    """Coachs qui ont refusé depuis le dernier relevé de Coach Center ; date pas lue : compté."""
    return [r["nom"] for r in refus or () if r["role"] != "Joueur" and not (releve and r.get("quand") and _dt(r["quand"]) <= releve)]


def coachs_a_revoir(d, maintenant, refus=(), jour1=None):
    """Pourquoi exporter Coach Center, ou None. 30/12 (utilisateur : « la réponse, tu l'as lue dans les offres ? ») : la réponse d'un coach est dans
    les News ; la page ne sert qu'à CHOISIR de nouveaux coachs : après un refus, jamais relevée cette saison, ou une fois par semaine tant qu'un
    intérimaire tient un poste ou qu'un coach libre y gagne, sauf si nos offres attendent encore leur réponse."""
    vu = _dt(d.get("releve_coachs"))
    if vu is None or (jour1 and vu.date() < jour1):
        return "coachs libres à choisir"
    if partis := refus_de_coachs(refus, vu):
        return f"{len(partis)} refus : coachs libres à revoir"
    if d.get("offres_coachs") or not d.get("staff") or (maintenant.date() - vu.date()).days < fraicheur.config("hockeynation")["agents_libres_tous_les_j"]:
        return None
    mieux = any(e.get("interim") for e in d.get("etat") or []) or any(" à la place de " in x for x in lignes_coachs(d, maintenant, SANS_LIMITE, lambda nom: ""))
    return "coachs libres à choisir, la liste a plus d'une semaine" if mieux else None


def lignes_coachs(d, maintenant, max_h, declare):
    vieux = non_regarde("Coachs", "Coach Center", d["releve_coachs"], maintenant, max_h)
    if vieux:
        return [vieux]
    quand = f"relevé du {_dt(d['releve_coachs']):%d/%m %H:%M}"
    partis = {n.split()[-1] for n in d.get("refuses") or ()}  # 30/12 : un coach qui a refusé n'est ni reproposé ni « offre faite »
    libres = [x for x in d["coachs"] if (x["age"] or 0) < AGE_RETRAITE - 1 and x["name"].split()[-1] not in partis]
    entrain = lambda x: x.get("training_rating") or 0  # noqa: E731
    etat = {(e["eq"], e["nom"]): e for e in d.get("etat") or []}
    famille = lambda nom: nom.split()[-1]  # noqa: E731
    info = lambda s: etat.get((s["team_level"], famille(s["name"]))) or {}  # noqa: E731
    offres = {o["nom"]: o["poste"] for o in d.get("offres_coachs") or [] if o["nom"] not in partis}
    titulaire = {e["poste"]: e["nom"] for e in etat.values()}
    jeune = lambda x: x["age"] <= 45 and (x["xp"] or 0) <= 3  # noqa: E731 — le potentiel se lit aux talents (30/12)
    bon = lambda x: any((x.get(k) or 0) >= 7 for k in MATCH) and all((x.get(k) or 0) > 0 for k in MATCH)  # noqa: E731 — au moins un 7, aucun 0
    res, pris, rien = [], set(), []
    verrouilles = {famille(n) for n in d.get("pris_saison") or ()}
    postes = [("Head coach PRO", "PRO", True, lambda x: True),
              ("Assistant U21", "U21", False, bon),  # avant le PRO et l'U17 : un coach choisit l'équipe la plus haute
              ("Assistant PRO", "PRO", False, lambda x: True),
              ("Head coach FRM", "FRM", True, bon),
              ("Assistant FRM", "FRM", False, bon),
              ("Head coach U21", "U21", True, bon),
              ("Head coach U17", "U17", True, jeune),
              ("Assistant U17", "U17", False, jeune)]
    for titre, eq, head, filtre in postes:
        nos = [s for s in d["staff"] if s["team_level"] == eq and bool(s["head_coach"]) == head]
        dispo = lambda f: [x for x in libres if x["name"] not in pris and famille(x["name"]) not in offres and f(x) and eligible(x, eq)]  # noqa: E731
        haut = lambda x: plafond(x, bool(x.get("interim")))  # noqa: E731
        # 30/12 (utilisateur) : U17 = le potentiel seul ; ailleurs la somme d'aujourd'hui, sans jamais perdre en potentiel
        ordre = (lambda k: (haut(k), somme(k), -k["age"], k["name"])) if eq == "U17" else (lambda k: (somme(k), haut(k), entrain(k), -k["age"], k["name"]))  # noqa: E731
        dit = lambda x, s: (f"{titre} : {x['name']} ({x['age']} ans, note {x['rating']}, {somme(x)} en match) à la place de {s['name']} ({somme(s)}) : "  # noqa: E731
                            f"gain {signe(somme(x) - somme(s))}" + (", compte double" if head else "")
                            + f", potentiel {haut(x)} contre {plafond({**s, 'skills': info(s).get('skills')}, info(s).get('interim'))}, retraite dans {AGE_RETRAITE - x['age']} saisons"
                            + (", part à la retraite" if info(s).get("retraite") else ""))
        propose = 0
        for s in sorted(nos, key=lambda s: (somme(s), not info(s).get("retraite"), s["name"])):
            if famille(s["name"]) in verrouilles:  # pris cette saison : le jeu ne permet pas de le remplacer
                continue
            # une offre faite ne se remplace pas (29/12, utilisateur) : le poste garde le coach offert, sur le titulaire visé
            fait = next((n for n, p in offres.items() if titulaire.get(p) == famille(s["name"])), None)
            if fait:
                x = next((k for k in d["coachs"] if famille(k["name"]) == fait), None)
                if x is None:
                    rien.append(f"{titre.lower()} (offre faite à {fait})")
                else:
                    pris.add(x["name"])
                    res.append(dit(x, s) + f", hors plafond, salaire non affiché ({quand})" + _etat_offre(x["name"], s["name"], offres, titulaire, declare))
                propose += 1
                continue
            cand = list(dispo(filtre))
            if info(s).get("interim"):  # promotion : d'une équipe plus basse, vers un poste tenu par un intérimaire
                for autre in d["staff"]:
                    e = info(autre)
                    if ORDRE.index(autre["team_level"]) < ORDRE.index(eq) and e and not e["retraite"] and not e["interim"]:
                        p = {**autre, "name": f"{autre['name']}, promu de {autre['team_level']}", "age": e["age"], "rating": e["note"], "xp": e["xp"],
                             "talents": e.get("talents"), "skills": e.get("skills")}
                        if p["name"] not in pris and eligible(p, eq):
                            cand.append(p)
            sortant = {**s, "skills": info(s).get("skills")}
            seuil, part = plafond(sortant, info(s).get("interim")), info(s).get("retraite")
            if eq == "U17":  # deux talents forts en match, et un potentiel plus haut que le titulaire
                cand = [x for x in cand if (deux_forces(x) or "promu de" in x["name"]) and (part or haut(x) > seuil)]
            else:  # jamais un coach à gain nul ou négatif, ni qui plafonne sous le titulaire (un partant n'a plus d'avenir)
                cand = [x for x in cand if somme(x) > somme(s) and (part or haut(x) >= seuil or somme(x) - somme(s) >= GAIN_FRANC) and (filtre is not bon or entrain(x) >= entrain(s))]
            if not cand:
                continue
            x, *suite = sorted(cand, key=ordre, reverse=True)
            pris.add(x["name"])
            propose += 1
            repli = next((k for k in suite if k["name"] not in pris), None) if eq != "PRO" else None  # 30/12 : il prend le poste le plus haut offert
            res.append(dit(x, s) + (f", repli : {repli['name']} ({repli['age']} ans)" if repli else "")
                       + f", hors plafond, salaire non affiché ({quand})" + _etat_offre(x["name"], s["name"], offres, titulaire, declare))
        if not propose and not any(r.startswith(titre.lower()) for r in rien):
            rien.append(titre.lower() + ("" if nos else " (staff non lu)"))
    if rien:
        res.append("Coachs, aucun meilleur : " + ", ".join(rien) + f" ({quand})")
    return res


def _etat_offre(nom, sortant, offres, titulaire, declare):
    """Offre lue en base (/coach-center/offers), sinon déclarée. Une offre faite ne se déplace pas (29/12, utilisateur)."""
    return " — offre déjà déclarée faite" if offres.get(nom.split()[-1]) else declare(nom)


def lignes_negos(d, maintenant):
    """30/12 (utilisateur : « ça fait la 10e fois », « tu n'as pas besoin de me donner les chiffres ») : rien à demander chaque jour ; les noms, seulement
    si la page est du jour. L'accord ou le refus d'une contre-offre vient de debut_saison_hockeynation.contre_offres."""
    ls = d["negos"]
    releve = _dt(ls[0]["releve"]) if ls else None
    if releve is None or releve.date() != maintenant.date():
        return []
    groupes = (("à toi de répondre", "waiting_for_gm"), ("l'agent réfléchit", "waiting_for_agent"))
    return [f"Négociations, {titre} : {', '.join(v)} (relevé du {releve:%d/%m %H:%M})" for titre, statut in groupes if (v := [x["nom"] for x in ls if x["statut"] == statut])]


def lignes(d, marge, maintenant, jour_saison, fait=(), fin=None, jour1=None):
    """Lignes de « Décisions » ; jamais vide : un sujet sans décision dit pourquoi. fin : (fermeture des offres, fin) de la Frenzy."""
    if not d:
        return ["Agents libres et coachs : non regardé, base illisible à ce passage"]
    if isinstance(jour_saison, int) and jour_saison > DERNIER_JOUR:
        return [f"Agents libres et coachs : fenêtre fermée depuis le jour {DERNIER_JOUR} (jour {jour_saison})"]
    seuils = fraicheur._yaml("hockeynation")["decisions"]

    def declare(nom):
        ligne = next((x for x in fait if "offre" in x.lower() and nom.split()[-1].lower() in x.lower()), None)
        return " — offre déjà déclarée faite" if ligne else ""
    negos = lignes_negos(d, maintenant) if "negos" in d else []
    coachs = lignes_coachs(d, maintenant, seuils["coachs_max_h"] if d.get("revoir_coachs") else SANS_LIMITE, declare)
    vu, max_h = _dt(d["releve_agents"]), seuils["agents_libres_max_h"]
    if fin and maintenant >= fin[1]:  # 30/12 : la Frenzy a vidé la liste d'avant ; ensuite la page se relève une fois par semaine
        if vu and vu < fin[1]:
            return negos + coachs + [f"Agents libres : non regardé, relevé du {vu:%d/%m %H:%M} d'avant la fin de la Frenzy (page Free Agent Center)"]
        max_h += 24 * fraicheur.config("hockeynation")["agents_libres_tous_les_j"]
    return negos + coachs + lignes_agents(d, marge, maintenant, max_h, declare)

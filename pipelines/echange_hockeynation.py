"""Joueur visé par un échange Hockey Nation : quel choix de draft on peut donner sans y perdre (29/12, cas Þórsson).

Ne juge que les joueurs que l'utilisateur demande : outputs/hockeynation/cibles-echange.json, une entrée par joueur (nom, tour_demande par
l'autre club, fiche relevée à la main ; "statut": "clos" quand c'est fini). Aucun échange n'est envoyé. Lecture seule.

  python -I pipelines/echange_hockeynation.py     le détail, choix par choix (lit la base)

Simulation, la même pour le joueur visé et pour les joueurs de la classe de draft, TIRAGES fois avec une graine fixe :
- où il s'arrête : entre son potentiel min et max (gold.hn_potential), à la place mesurée sur nos joueurs (hockeynation.yaml, plafond_reel) ;
- combien il gagne par saison : tiré parmi les gains de nos joueurs du même âge (gains), ramenés à la moyenne de la fiche de saison (croissance).
Joueur qu'un choix rapporte : un des 3 meilleurs dans 3 saisons parmi les joueurs entièrement repérés, du numéro du choix à 30 rangs après
(sans limite après le n° 28), comme les 3 cibles de draft_score_hockeynation. La classe de la saison compte seule dès que 3 joueurs y sont
connus à ce rang ; sinon les classes passées complètent, et c'est dit.
On donne un choix quand le joueur visé a au moins SEUIL chances d'être meilleur dans 3 saisons, et autant de finir plus haut ; on propose
d'abord le choix suivant, moins cher. SEUIL fixé par Claude, à valider : au-dessus d'une chance sur deux, la mesure n'étant pas exacte.
« Entre en PRO » : sa note dans 3 saisons atteint celle de notre dernier joueur PRO au même poste (projection_hockeynation).
"""
import datetime as dt
import json
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import projection_hockeynation as ph  # noqa: E402

CIBLES = Path(__file__).resolve().parent.parent / "outputs" / "hockeynation" / "cibles-echange.json"
TIRAGES = 3000
SAISONS = 3
CONNUS_MIN = 3
SEUIL = 0.55
VUES_MIN = 7   # compétences lisibles : 8 ou 9 pour un patineur, 7 pour un gardien ; moins = rapports incomplets, potentiel faux
COMPETENCES = {"SKA": "patinage", "END": "endurance", "PWR": "puissance", "SHO": "tir", "PAS": "passe", "DEF": "défense", "CHK": "mise en échec",
               "DSC": "discipline", "FOF": "mises au jeu", "REF": "réflexes", "POS": "placement", "PAD": "jambières", "BLO": "bloqueur", "GLO": "mitaine", "STK": "crosse"}

Q_CIBLES = """with x as (select body as p, captured_at from silver.hn_api where route = '/player/:id' and captured_at > now() - interval '30 days'
 and body->>'lastname' in ({noms})
 union all select e, a.captured_at from silver.hn_api a, jsonb_array_elements(case when jsonb_typeof(a.body) = 'array' then a.body else '[]'::jsonb end) e
 where a.route = '/trade-center/search' and a.captured_at > now() - interval '7 days' and e->>'lastname' in ({noms})
 union all select e, a.captured_at from silver.hn_api a, jsonb_array_elements(case when jsonb_typeof(a.body->'players') = 'array' then a.body->'players' else '[]'::jsonb end) e
 where a.route = '/team/:id/roster' and a.captured_at > now() - interval '7 days' and e->>'lastname' in ({noms}))
select distinct on (x.p->>'id') x.p->>'id' as id, x.p->>'lastname' as nom, x.p->>'firstname' as prenom, (x.p->>'age')::int as age, (x.p->>'rating')::int as note,
 x.p->'positions' as postes, x.p->'skills' as skills, q.pot_min, q.pot_max, to_char(x.captured_at at time zone 'Europe/Paris', 'YYYY-MM-DD') as jour
 from x left join lateral gold.hn_potential(case when jsonb_typeof(x.p->'skills') = 'array' then x.p->'skills' end, x.p->'talents', (x.p->>'rating')::int) q
 on jsonb_typeof(x.p->'skills') = 'array' order by x.p->>'id', x.captured_at desc"""


def lire_cibles():
    """Joueurs visés encore ouverts."""
    return [c for c in json.loads(CIBLES.read_text(encoding="utf-8")) if c.get("statut") != "clos"] if CIBLES.exists() else []


def requete(cibles):
    return Q_CIBLES.format(noms=", ".join("'" + c["nom"].replace("'", "''") + "'" for c in cibles))


def _json(x):
    return json.loads(x) if isinstance(x, str) else x


def fiche(cible, lus):
    """Fiche du joueur : le dernier relevé en base (même nom, même poste, âge à un an près), sinon celle du fichier."""
    f = cible["fiche"]
    bons = [x for x in lus or [] if x["nom"] == cible["nom"] and f["poste"] in (_json(x["postes"]) or []) and x["note"] is not None
            and x["age"] is not None and abs(x["age"] - f["age"]) <= 1]
    if not bons:
        return dict(f)
    x = max(bons, key=lambda b: str(b["jour"]))
    comp = {s["id"]: s for s in _json(x["skills"]) or [] if s.get("lvl") is not None}
    res = {**f, "age": x["age"], "note": x["note"], "jour": str(x["jour"])}
    if comp:
        res.update(comp={**f.get("comp", {}), **{k: s["lvl"] for k, s in comp.items()}}, plafonnees=sum(bool(s.get("max")) for s in comp.values()))
    if x["pot_max"] is not None:
        res.update(pot_min=x["pot_min"], pot_max=x["pot_max"])
    return res


def simuler(j, R, cache=None):
    """[(note dans SAISONS saisons, note à laquelle il s'arrête)] ; mêmes entrées, mêmes tirages. j : {age, note, pot_min, pot_max}."""
    cle = (j.get("nom"), j["age"], j["note"], j["pot_min"], j["pot_max"])
    if cache is not None and cle in cache:
        return cache[cle]
    r = random.Random(repr(cle))
    m, s = R["plafond_reel"]["moyenne"], R["plafond_reel"]["ecart"]
    k = m * (1 - m) / s ** 2 - 1
    gains = []
    for n in range(SAISONS):
        age = j["age"] + n
        serie = next((g for a, g in R["gains"] if age <= a), [0])
        moyenne = sum(serie) / len(serie)
        gains.append([x * ph.croissance(age, R) / moyenne if moyenne else 0.0 for x in serie])
    res = []
    for _ in range(TIRAGES):
        arret = max(j["note"], j["pot_min"] + (j["pot_max"] - j["pot_min"]) * r.betavariate(m * k, (1 - m) * k))
        res.append((min(arret, j["note"] + sum(r.choice(g) for g in gains)), arret))
    if cache is not None:
        cache[cle] = res
    return res


def _moy(v):
    return sum(v) / len(v)


def au_rang(classe, rang, R, cache):
    """(les 3 joueurs qu'on viserait avec ce choix, classe de la saison seule ?)."""
    dans = [x for x in classe if x["pot_max"] is not None and x["note"] is not None and x["rang"] is not None and (x["vues"] or 0) >= VUES_MIN
            and rang <= x["rang"] <= (rang + 30 if rang <= 28 else 999)]
    ici = [x for x in dans if x["actuelle"]]
    seule = len(ici) >= CONNUS_MIN
    connus = ici if seule else dans
    if len(connus) < CONNUS_MIN:
        return [], seule
    return sorted(connus, key=lambda x: (-_moy([n for n, _ in simuler(x, R, cache)]), x["rang"], x["nom"]))[:3], seule


def note_pour_entrer(poste, annees, R):
    """Note de notre dernier joueur PRO à ce poste dans 3 saisons ; place vide : celle d'un remplaçant."""
    v = [j["note"] for j in annees[-1]["PRO"][poste] if j["note"] is not None]
    return min(v[-1], R["niveau_pro"]["fond"]) if len(v) >= ph.QUOTA[poste] else R["niveau_pro"]["fond"]


def etudier(cible, lus, classe, choix, joueurs, annees, R, cache=None):
    """Tout ce qu'il faut pour répondre à l'autre club."""
    cache = {} if cache is None else cache
    f = fiche(cible, lus)
    lui = simuler({**f, "nom": cible["nom"]}, R, cache)
    entre = lambda tirages, poste: _moy([n >= note_pour_entrer(poste, annees, R) for n, _ in tirages])  # noqa: E731
    lignes = []
    for c in sorted((c for c in choix if c.get("rang")), key=lambda c: c["rang"]):
        cibles, seule = au_rang(classe, c["rang"], R, cache)
        if not cibles:
            continue
        t = [simuler(x, R, cache) for x in cibles]
        lignes.append({"tour": c["tour"], "rang": c["rang"], "noms": [f"{x['nom']} {x['poste']} (n° {x['rang']})" for x in cibles], "actuelle": seule,
                       "note": _moy([n for s in t for n, _ in s]), "chance": _moy([a[0] > b[0] for s in t for a, b in zip(lui, s)]),
                       "plafond": _moy([a[1] > b[1] for s in t for a, b in zip(lui, s)]), "entre_pro": _moy([entre(s, x["poste"]) for s, x in zip(t, cibles)])})
        lignes[-1]["donner"] = min(lignes[-1]["chance"], lignes[-1]["plafond"]) >= SEUIL
    bons = [x for x in lignes if x["donner"]]
    au_plus = bons[0] if bons else None
    rivaux = [j for j in joueurs if j["equipe"] == "U21" and f["poste"] in j["postes"] and j["note"] is not None]
    besoin = [p for p, v in ph.besoins(annees, R) if v[-1]]
    return {"nom": cible["nom"], "fiche": f, "note": _moy([n for n, _ in lui]), "arret": _moy([a for _, a in lui]), "entre_pro": entre(lui, f["poste"]), "choix": lignes,
            "au_plus": au_plus, "proposer": bons[1] if len(bons) > 1 else au_plus,
            "demande": next((c for c in choix if c["tour"] == cible.get("tour_demande") and c.get("rang")), None),
            # note d'un joueur de 17 ans qui, dans 3 saisons, le vaut en moyenne
            "note_egale": _moy([n for n, _ in lui]) - sum(ph.croissance(17 + k, R) for k in range(SAISONS)),
            "rival": max((j["note"] for j in rivaux), default=None), "rang_besoin": besoin.index(f["poste"]) + 1 if f["poste"] in besoin else None}


def _tour(x):
    return f"{'1er' if x['tour'] == 1 else str(x['tour']) + 'e'} tour (n° {x['rang']})"


def _pct(x):
    return f"{round(100 * x)} %"


def decision(e):
    """Réponse à la demande de l'autre club."""
    if not e["au_plus"]:
        return "refuse, aucun de nos choix"
    d = e["demande"] and next((x for x in e["choix"] if x["rang"] == e["demande"]["rang"]), None)
    return "accepte" if d and d["donner"] else "refuse, contre-propose"


def arguments(e, R):
    """(pour lui, contre lui), chiffrés."""
    f, comp = e["fiche"], e["fiche"].get("comp") or {}
    pour = []
    if e["rival"] is not None and f["age"] <= ph.AGE_MAX["U21"]:
        pour.append(f"meilleur {f['poste']} de l'U21 ({f['note']} contre {e['rival']:.0f})" if f["note"] > e["rival"] else f"derrière notre meilleur {f['poste']} U21 ({e['rival']:.0f})")
    if e["rang_besoin"] and e["rang_besoin"] <= 3:
        pour.append(f"{'1er' if e['rang_besoin'] == 1 else str(e['rang_besoin']) + 'e'} poste à renforcer ({f['poste']})")
    pour += [f"{COMPETENCES.get(k, k)} {v}" for k, v in sorted(comp.items(), key=lambda x: -x[1]) if v >= 8]
    pour.append(f"note {e['note']:.0f} dans 3 saisons, {_pct(e['entre_pro'])} de chances d'entrer en PRO")
    contre = [f"{COMPETENCES.get(k, k)} {v}" for k, v in sorted(comp.items(), key=lambda x: x[1]) if v <= 2]
    if f.get("plafonnees"):
        contre.append(f"{f['plafonnees']} compétences déjà au plafond")
    if e["arret"] < R["niveau_pro"]["titulaire"]:
        contre.append(f"il s'arrête vers {e['arret']:.0f}, sous un titulaire PRO ({R['niveau_pro']['titulaire']})")
    return pour, contre


def bloc(cibles, lus, classe, choix, joueurs, annees, R, jour):
    """Lignes du plan : une ligne par joueur visé, puis pourquoi en deux phrases. lus ou classe None : base non lue."""
    cibles = [c for c in cibles if c.get("statut") != "clos"]
    if not cibles:
        return []
    out = ["### Échanges demandés", ""]
    if classe is None or annees is None:
        return out + [f"{', '.join(c['nom'] for c in cibles)} : classe de draft ou effectifs, base non lue à ce passage, aucune réponse à donner aujourd'hui.", ""]
    cache, tableau, suite = {}, [], []
    for c in cibles:
        e = etudier(c, lus, classe, choix, joueurs, annees, R, cache)
        if not e["choix"]:
            suite.append(f"{c['nom']} : pas assez de joueurs repérés pour comparer : exporte Draft class.")
            continue
        f, p = e["fiche"], e["proposer"]
        demande = _tour(e["demande"]) if e["demande"] else f"{c.get('tour_demande')}e tour, plus à nous" if c.get("tour_demande") else "rien de dit"
        tableau.append(f"| {c['nom']} ({f['poste']}, {f['age']} ans, {f['note']}, potentiel {f['pot_min']}-{f['pot_max']}) | {demande} | {decision(e)} | "
                       f"{_tour(p) if p else '—'} | {_tour(e['au_plus']) if e['au_plus'] else '—'} | {_pct(e['au_plus']['chance']) if e['au_plus'] else '—'} |")
        pour, contre = arguments(e, R)
        suite.append(f"{c['nom']}, pour : {', '.join(pour)}. Contre : {', '.join(contre) or 'rien de net'} (fiche du {dt.date.fromisoformat(f['jour'][:10]):%d/%m}).")
        seuil = int(-(-e["note_egale"] // 1))
        if e["au_plus"]:
            mieux = [x for x in e["choix"] if x["rang"] < e["au_plus"]["rang"]]
            suite.append(f"Change d'avis si un joueur de la classe noté {seuil} ou plus reste à prendre au n° {e['au_plus']['rang']} : garde ce choix"
                         + (f" ; ou si personne n'est noté {seuil} au n° {mieux[-1]['rang']} : ce choix se donne aussi." if mieux else "."))
        else:
            suite.append(f"Change d'avis si personne n'est noté {seuil} dans la classe au rang d'un de nos choix.")
        if not all(x["actuelle"] for x in e["choix"]):
            suite.append("Comparé en partie à la classe de la saison passée, celle-ci n'étant pas encore assez vue : refait à chaque export Draft class.")
    if tableau:
        out += ["| Joueur | L'autre club demande | Réponse | Propose d'abord | Au plus | Chances qu'il soit meilleur que le joueur de ce choix |", "|---|---|---|---|---|---|"] + tableau + [""]
    return out + [y for x in dict.fromkeys(suite) for y in (x, "")]


def detail(e):
    """Tableau complet, un choix par ligne."""
    return [f"{e['nom']} : note {e['note']:.1f} dans {SAISONS} saisons, s'arrête vers {e['arret']:.1f}, entre en PRO {_pct(e['entre_pro'])}.", "",
            "| Choix | Joueurs visés à ce rang | Leur note dans 3 saisons | Il est meilleur | Il finit plus haut | Eux en PRO |", "|---|---|---|---|---|---|"] + [
        f"| n° {x['rang']} (tour {x['tour']}) | {', '.join(x['noms'])} | {x['note']:.1f} | {_pct(x['chance'])} | {_pct(x['plafond'])} | {_pct(x['entre_pro'])} |" for x in e["choix"]]


def main():
    import recruteurs_hockeynation as rc
    import sql as sqlmod
    sys.stdout.reconfigure(encoding="utf-8")
    cibles = lire_cibles()
    if not cibles:
        print("Aucun joueur visé dans outputs/hockeynation/cibles-echange.json")
        return 0
    R, joueurs = ph.reglages(), ph.effectif_base()
    annees = [ph.annee(joueurs, n, R) for n in range(R["saisons"] + 1)]
    jour1 = str(sqlmod.executer("select day1 from gold.hn_today")[1][0][0])[:10]
    e = rc.entrees(sqlmod.executer(rc.Q_RECRUTEURS), sqlmod.executer(rc.Q_CLASSE.format(jour1=jour1)))
    cols, rows = sqlmod.executer(requete(cibles))
    for c in cibles:
        print("\n".join(detail(etudier(c, [dict(zip(cols, x)) for x in rows], e["classe"], e["choix"], joueurs, annees, R))) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())

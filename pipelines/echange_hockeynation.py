"""Joueur visé par un échange Hockey Nation : ce qu'on peut donner sans y perdre, un choix de draft (29/12, cas Þórsson) ou un de nos joueurs
(30/12, cas Sveinbjörnsson).

Ne juge que les joueurs que l'utilisateur demande : outputs/hockeynation/cibles-echange.json, une entrée par joueur, affichée chaque jour jusqu'à
"statut": "clos". Aucun échange n'est envoyé : l'utilisateur décide. Lecture seule. Clés d'une entrée :
- nom ; club (ville de l'autre club, pour écarter un homonyme) ; fiche (relevée à la main, ou null : lue en base puis gardée ici) ;
- ce que l'autre club demande : tour_demande (choix de draft) ou demande {"postes": ["LW", "RW"], "equipe": "U21"} (un de nos joueurs) ;
- statut « repéré » (30/12) : vu au Trade Center, rien de demandé : une ligne avec le choix à donner au plus, précédée des postes à renforcer ;
- statut (30/12, utilisateur) : « on attend » (il l'intéresse, rien à proposer pour l'instant) ; « réponse attendue » (il a demandé quel joueur l'autre
  club veut), puis joueur_voulu quand il donne le nom : le plan répond oui ou non, avec la contre-proposition. Une seule ligne au plan, le reste au détail.

  python -I pipelines/echange_hockeynation.py     le détail, choix par choix (lit la base)

Simulation, la même pour le joueur visé et pour les joueurs de la classe de draft, TIRAGES fois avec une graine fixe :
- où il s'arrête : entre son potentiel min et max (gold.hn_potential), à la place mesurée sur nos joueurs (hockeynation.yaml, plafond_reel) ;
- combien il gagne par saison : tiré parmi les gains de nos joueurs du même âge (gains), ramenés à la moyenne de la fiche de saison (croissance).
Joueur qu'un choix rapporte : un des 3 meilleurs dans 3 saisons parmi les joueurs entièrement repérés, du numéro du choix à 30 rangs après
(sans limite après le n° 28), comme les 3 cibles de draft_score_hockeynation. La classe de la saison compte seule dès que 3 joueurs y sont
connus à ce rang ; sinon les classes passées complètent, et c'est dit.
On donne un choix quand le joueur visé a au moins SEUIL chances d'être meilleur dans 3 saisons, et autant de finir plus haut ; on propose
d'abord le choix suivant, moins cher. SEUIL fixé par Claude, à valider : au-dessus d'une chance sur deux, la mesure n'étant pas exacte.
Un de nos joueurs demandé : même simulation, même SEUIL ; on propose d'abord celui qui vaudra le moins dans 3 saisons. Ne se donnent jamais :
celui contre qui le joueur visé n'atteint pas SEUIL, et celui dont le départ laisse moins de joueurs que de places au poste.
« Entre en PRO » : sa note dans 3 saisons atteint celle de notre dernier joueur PRO au même poste (projection_hockeynation).
"""
import datetime as dt
import functools
import json
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import projection_hockeynation as ph  # noqa: E402
import suivi_hockeynation as sv  # noqa: E402

CIBLES = Path(__file__).resolve().parent.parent / "outputs" / "hockeynation" / "cibles-echange.json"
TIRAGES = 3000
SAISONS = 3
CONNUS_MIN = 3
EQUIPES = 20   # clubs de la ligue : choix par tour (skill hockeynation-draft-scouting) ; ordre de draft = inverse du classement final
MATCHS_CLASSEMENT = 10   # 30/12 : avant 10 matchs de ligue joués, le rang du jour ne dit pas où l'on finira
ATTENTES = ("on attend", "réponse attendue")
SEUIL = 0.55
VUES_MIN = 7   # compétences lisibles : 8 ou 9 pour un patineur, 7 pour un gardien ; moins = rapports incomplets, potentiel faux
COMPETENCES = {"SKA": "patinage", "END": "endurance", "PWR": "puissance", "SHO": "tir", "PAS": "passe", "DEF": "défense", "CHK": "mise en échec",
               "DSC": "discipline", "FOF": "mises au jeu", "REF": "réflexes", "POS": "placement", "PAD": "jambières", "BLO": "bloqueur", "GLO": "mitaine", "STK": "crosse"}

Q_CIBLES = """with x as (select body as p, body->'team' as club, captured_at from silver.hn_api where route = '/player/:id' and captured_at > now() - interval '30 days'
 and body->>'lastname' in ({noms})
 union all select e, e->'team', a.captured_at from silver.hn_api a, jsonb_array_elements(case when jsonb_typeof(a.body) = 'array' then a.body else '[]'::jsonb end) e
 where a.route = '/trade-center/search' and a.captured_at > now() - interval '7 days' and e->>'lastname' in ({noms})
 union all select e, a.body - 'players', a.captured_at from silver.hn_api a, jsonb_array_elements(case when jsonb_typeof(a.body->'players') = 'array' then a.body->'players' else '[]'::jsonb end) e
 where a.route = '/team/:id/roster' and a.captured_at > now() - interval '7 days' and e->>'lastname' in ({noms})
 union all select b->'player', b->'player'->'team', a.captured_at from silver.hn_api a, jsonb_array_elements(case when jsonb_typeof(a.body) = 'array' then a.body else '[]'::jsonb end) o,
 jsonb_each(case when jsonb_typeof(o->'assets') = 'object' then o->'assets' else '{{}}'::jsonb end) s, jsonb_array_elements(case when jsonb_typeof(s.value) = 'array' then s.value else '[]'::jsonb end) b
 where a.route = '/trade-center/trade-offers' and a.captured_at > now() - interval '7 days' and b->'player'->>'lastname' in ({noms})),
 ou as (select p->>'id' as id, string_agg(distinct concat_ws(' ', club->>'city', club->>'nickname', club->>'level'), ', ') as clubs from x group by 1)
select distinct on (x.p->>'id') x.p->>'id' as id, x.p->>'lastname' as nom, x.p->>'firstname' as prenom, (x.p->>'age')::int as age, (x.p->>'rating')::int as note,
 x.p->'positions' as postes, x.p->'skills' as skills, q.pot_min, q.pot_max, to_char(x.captured_at at time zone 'Europe/Paris', 'YYYY-MM-DD') as jour, ou.clubs
 from x join ou on ou.id = x.p->>'id' left join lateral gold.hn_potential(case when jsonb_typeof(x.p->'skills') = 'array' then x.p->'skills' end, x.p->'talents', (x.p->>'rating')::int) q
 on jsonb_typeof(x.p->'skills') = 'array' order by x.p->>'id', (jsonb_typeof(x.p->'skills') = 'array') desc nulls last, x.captured_at desc"""
Q_NOS = """select distinct on (s.player_id) s.name as nom, s.tradable as echangeable, q.pot_min from silver.hn_player_snapshots s
 left join lateral gold.hn_potential(s.skills, s.talents, s.rating) q on true
 where s.team_level in ({equipes}) and s.day >= current_date - 14 order by s.player_id, s.day desc, s.captured_at desc"""


def lire_cibles():
    """Joueurs visés encore ouverts."""
    return [c for c in json.loads(CIBLES.read_text(encoding="utf-8")) if c.get("statut") != "clos"] if CIBLES.exists() else []


def requete(cibles):
    return Q_CIBLES.format(noms=", ".join("'" + c["nom"].replace("'", "''") + "'" for c in cibles))


def equipes_demandees(cibles):
    """Nos équipes où l'autre club demande un joueur."""
    return sorted({c["demande"]["equipe"] for c in cibles if c.get("demande")})


def requete_nos(equipes):
    return Q_NOS.format(equipes=", ".join("'" + e.replace("'", "''") + "'" for e in equipes))


def _json(x):
    return json.loads(x) if isinstance(x, str) else x


def fiche(cible, lus):
    """Fiche du joueur : le dernier relevé en base (même nom, même club s'il est dit, même poste et âge à un an près si la fiche du fichier les
    donne), sinon celle du fichier. Ni l'un ni l'autre : None ; vu sans ses compétences : pot_max absent."""
    f, club = cible.get("fiche") or {}, (cible.get("club") or "").lower()
    bons = [x for x in lus or [] if x["nom"] == cible["nom"] and x["note"] is not None and x["age"] is not None and _json(x["postes"])
            and club in (x.get("clubs") or "").lower() and (not f or f["poste"] in _json(x["postes"]) and abs(x["age"] - f["age"]) <= 1)]
    if not bons:
        return dict(f) or None
    x = max(bons, key=lambda b: str(b["jour"]))
    comp = {s["id"]: s for s in _json(x["skills"]) or [] if s.get("lvl") is not None}
    f = f or {"poste": _json(x["postes"])[0], "prenom": x.get("prenom")}
    res = {**f, "age": x["age"], "note": x["note"], "jour": str(x["jour"])}
    if comp:
        res.update(comp={**f.get("comp", {}), **{k: s["lvl"] for k, s in comp.items()}}, plafonnees=sum(bool(s.get("max")) for s in comp.values()))
    if x["pot_max"] is not None:
        res.update(pot_min=x["pot_min"], pot_max=x["pot_max"])
    return res


def fiches_nouvelles(cibles, lus):
    """{nom: fiche} des joueurs visés sans fiche au fichier et vus en base avec leurs compétences."""
    return {c["nom"]: f for c in cibles if not c.get("fiche") and (f := fiche(c, lus)) and f.get("pot_max") is not None}


def garder_fiches(nouvelles, fichier=None):
    """Écrit ces fiches dans cibles-echange.json : la base n'est relue que sur quelques jours, la demande dure plus longtemps."""
    chemin = Path(fichier or CIBLES)
    tout = json.loads(chemin.read_text(encoding="utf-8"))
    for c in tout:
        if not c.get("fiche") and c["nom"] in nouvelles:
            c["fiche"] = nouvelles[c["nom"]]
    chemin.write_text("[\n" + ",\n".join(" " + json.dumps(c, ensure_ascii=False) for c in tout) + "\n]\n", encoding="utf-8", newline="\n")


def a_exporter(cibles, lus):
    """Pages à exporter pour pouvoir répondre ; base pas lue : rien, on ne sait pas."""
    return [f"page de joueur de {c['nom']}" + (f" ({c['club']})" if c.get("club") else "") for c in cibles
            if lus is not None and (c.get("statut") not in ATTENTES or c.get("joueur_voulu")) and (fiche(c, lus) or {}).get("pot_max") is None]


@functools.lru_cache(maxsize=4096)
def _tirer(graine, note, pot_min, pot_max, m, k, gains, tirages):
    """Les tirages d'un joueur : mêmes entrées, même résultat, calculé une fois par processus (30/12 : le plan les refaisait à chaque appel)."""
    r, res = random.Random(graine), []
    for _ in range(tirages):
        arret = max(note, pot_min + (pot_max - pot_min) * r.betavariate(m * k, (1 - m) * k))
        res.append((min(arret, note + sum(r.choice(g) for g in gains)), arret))
    return tuple(res)


def simuler(j, R, cache=None):
    """[(note dans SAISONS saisons, note à laquelle il s'arrête)] ; mêmes entrées, mêmes tirages. j : {age, note, pot_min, pot_max}."""
    cle = (j.get("nom"), j["age"], j["note"], j["pot_min"], j["pot_max"])
    if cache is not None and cle in cache:
        return cache[cle]
    m, s = R["plafond_reel"]["moyenne"], R["plafond_reel"]["ecart"]
    k = m * (1 - m) / s ** 2 - 1
    gains = []
    for n in range(SAISONS):
        age = j["age"] + n
        serie = next((g for a, g in R["gains"] if age <= a), [0])
        moyenne = sum(serie) / len(serie)
        gains.append([x * ph.croissance(age, R) / moyenne if moyenne else 0.0 for x in serie])
    res = list(_tirer(repr(cle), j["note"], j["pot_min"], j["pot_max"], m, k, tuple(map(tuple, gains)), TIRAGES))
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


def _le_vise(cible, lus, joueurs, annees, R, cache):
    """(ce qu'on sait du joueur visé, ses tirages)."""
    f = fiche(cible, lus)
    lui = simuler({**f, "nom": cible["nom"]}, R, cache)
    rivaux = [j for j in joueurs if j["equipe"] == "U21" and f["poste"] in j["postes"] and j["note"] is not None]
    besoin = [p for p, v in ph.besoins(annees, R) if v[-1]]
    return {"nom": cible["nom"], "fiche": f, "note": _moy([n for n, _ in lui]), "arret": _moy([a for _, a in lui]), "entre_pro": _entre(lui, f["poste"], annees, R),
            "rival": max((j["note"] for j in rivaux), default=None), "rang_besoin": besoin.index(f["poste"]) + 1 if f["poste"] in besoin else None}, lui


def _entre(tirages, poste, annees, R):
    seuil = note_pour_entrer(poste, annees, R)
    return _moy([n >= seuil for n, _ in tirages])


def etudier_joueurs(cible, lus, nos, joueurs, annees, R, cache=None):
    """L'autre club demande un de nos joueurs : chacun comparé au joueur visé, du moins cher au plus cher. nos : lignes de Q_NOS."""
    cache = {} if cache is None else cache
    e, lui = _le_vise(cible, lus, joueurs, annees, R, cache)
    equipe, postes = cible["demande"]["equipe"], cible["demande"]["postes"]
    ici = [j for j in joueurs if j["equipe"] == equipe]
    plus = {x["nom"]: x for x in nos or []}
    besoin = {p: v[-1] for p, v in ph.besoins(annees, R)}
    lignes, inconnus = [], []
    for j in ici:
        pris = [p for p in postes if p in j["postes"]]
        if not pris:
            continue
        if j["note"] is None or j["pot_max"] is None:
            inconnus.append(j["nom"])
            continue
        x, poste = plus.get(j["nom"], {}), j["poste"]
        t = simuler({**j, "pot_min": min(x["pot_min"] if x.get("pot_min") is not None else j["note"], j["pot_max"])}, R, cache)
        reste = sum(k["poste"] == poste for k in ici) - 1
        lignes.append({"nom": j["nom"], "poste": poste, "age": j["age"], "avant": j["note"], "pot_max": j["pot_max"], "note": _moy([n for n, _ in t]),
                       "arret": _moy([a for _, a in t]), "chance": _moy([a[0] > b[0] for a, b in zip(lui, t)]), "plafond": _moy([a[1] > b[1] for a, b in zip(lui, t)]),
                       "entre_pro": _entre(t, poste, annees, R), "reste": reste, "besoin": besoin.get(poste, 0),
                       "refus": "pas échangeable" if x.get("echangeable") is False else "trop peu au poste" if reste < ph.QUOTA[poste]
                       else "" if min(_moy([a[0] > b[0] for a, b in zip(lui, t)]), _moy([a[1] > b[1] for a, b in zip(lui, t)])) >= SEUIL else "vaut trop"})
    lignes.sort(key=lambda x: (x["note"], x["arret"], x["nom"]))
    bons = [x for x in lignes if not x["refus"]]
    return {**e, "joueurs": lignes, "inconnus": inconnus, "proposer": bons[0] if bons else None, "au_plus": bons[-1] if bons else None, "demande": cible["demande"]}


def etudier(cible, lus, classe, choix, joueurs, annees, R, cache=None):
    """Tout ce qu'il faut pour répondre à l'autre club."""
    cache = {} if cache is None else cache
    vise, lui = _le_vise(cible, lus, joueurs, annees, R, cache)
    entre = lambda tirages, poste: _entre(tirages, poste, annees, R)  # noqa: E731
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
    return {**vise, "choix": lignes, "au_plus": au_plus, "proposer": bons[1] if len(bons) > 1 else au_plus,
            "demande": next((c for c in choix if c["tour"] == cible.get("tour_demande") and c.get("rang")), None),
            # note d'un joueur de 17 ans qui, dans 3 saisons, le vaut en moyenne
            "note_egale": vise["note"] - sum(ph.croissance(17 + k, R) for k in range(SAISONS))}


def rangs_probables(choix, rangs):
    """30/12 (utilisateur : « je suis numéro 2, mais je ne pense pas que je serai dernier ») : nos choix au meilleur rang de l'hypothèse (le choix y vaut
    le plus). rangs : [meilleur, moins bon] rang de draft du 1er tour, ou None (saison avancée : le rang du jour compte). Un choix venu d'un autre
    club, à une autre place dans son tour, garde son rang."""
    if not rangs or not any(c.get("rang") for c in choix or ()):
        return choix
    places = [(c["rang"] - 1) % EQUIPES + 1 for c in choix if c.get("rang")]
    nous = max(set(places), key=lambda x: (places.count(x), -x))
    return [{**c, "rang": c["rang"] - nous + rangs[0]} if c.get("rang") and (c["rang"] - 1) % EQUIPES + 1 == nous else c for c in choix]


def premier_rang(cible, lus, classe, joueurs, annees, R, cache):
    """Le plus petit rang du 1er tour à partir duquel on donnerait ce choix, et tous les suivants ; None : aucun."""
    lignes = etudier(cible, lus, classe, [{"tour": 1, "rang": n} for n in range(1, EQUIPES + 1)], joueurs, annees, R, cache)["choix"]
    bon = None
    for x in reversed(lignes):
        if not x["donner"]:
            break
        bon = x["rang"]
    return bon


def _ordre(n):
    return "1er" if n == 1 else f"{n}e"


def on_attend(cible, lus, classe, choix, joueurs, annees, R, cache, rangs):
    """« on attend » : à partir de quel rang on donnerait le 1er tour, avec l'hypothèse dite en une phrase."""
    seuil, moi = premier_rang(cible, lus, classe, joueurs, annees, R, cache), next((c["rang"] for c in choix if c["tour"] == 1 and c.get("rang")), None)
    dit = f"{cible['nom']} : on attend, il t'intéresse"
    hypothese = (f" Tu es n° {moi} aujourd'hui, la saison n'a pas commencé : je compte entre n° {rangs[0]} et n° {rangs[1]}." if rangs and moi else f" Tu es n° {moi}." if moi else "")
    if seuil == 1:
        return f"{dit}. Ton 1er tour se donne pour lui à n'importe quel rang."
    if seuil:
        return f"{dit}. Je donnerais ton 1er tour s'il tombe au n° {seuil} ou plus loin.{hypothese}"
    plus = etudier(cible, lus, classe, rangs_probables(choix, rangs), joueurs, annees, R, cache)["au_plus"]
    return f"{dit}. Je ne donnerais ton 1er tour à aucun rang" + (f", au plus ton {_ordre(plus['tour'])} tour.{hypothese}" if plus else ".")


def reponse_attendue(cible, lus, nos, joueurs, annees, R, cache):
    """« réponse attendue » : rien à faire ; puis oui ou non au joueur qu'ils ont nommé, avec la contre-proposition."""
    nom, voulu = cible["nom"], cible.get("joueur_voulu")
    if not voulu:
        return f"{nom} : tu as demandé quel joueur ils veulent. Écris-moi le nom, je te réponds oui ou non."
    if annees is None or not joueurs or (fiche(cible, lus) or {}).get("pot_max") is None:
        return f"{nom} contre {voulu} : effectif ou fiche pas lus à ce passage, pas de réponse sûre."
    e = etudier_joueurs({**cible, "demande": cible.get("demande") or {"postes": list(ph.QUOTA), "equipe": "U21"}}, lus, nos, joueurs, annees, R, cache)
    x = next((x for x in e["joueurs"] if sv.meme(x["nom"], voulu)), None)
    if x is None:
        qui = next((j for j in joueurs if sv.meme(j["nom"], voulu)), None)
        if qui is None:
            return f"{nom} contre {voulu} : ce joueur n'est pas dans nos effectifs, vérifie le nom."
        e = etudier_joueurs({**cible, "demande": {"postes": qui["postes"], "equipe": qui["equipe"]}}, lus, nos, joueurs, annees, R, cache)
        x = next((x for x in e["joueurs"] if x["nom"] == qui["nom"]), None)
        if x is None:
            return f"{nom} contre {voulu} : potentiel de {voulu} pas lu, exporte sa page de joueur."
    if not x["refus"]:
        return f"{nom} contre {x['nom']} : oui, accepte ({nom} vaudra {e['note']:.0f} dans 3 saisons, {x['nom']} {x['note']:.0f})."
    pourquoi = {"pas échangeable": "il n'est pas échangeable", "trop peu au poste": f"il ne resterait que {x['reste']} {x['poste']}"}.get(
        x["refus"], f"il vaudra {x['note']:.0f} dans 3 saisons et finira vers {x['arret']:.0f}, {nom} {e['note']:.0f} puis {e['arret']:.0f}")
    contre = "" if not e["proposer"] else f" Contre-propose {e['proposer']['nom']}" + (f", au plus {e['au_plus']['nom']}" if e["au_plus"] is not e["proposer"] else "") + "."
    return f"{nom} contre {x['nom']} : non, {pourquoi}.{contre}"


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
        contre.append(f"{f['plafonnees']} compétence{'s' if f['plafonnees'] > 1 else ''} déjà au plafond")
    if e["arret"] < R["niveau_pro"]["titulaire"]:
        contre.append(f"il s'arrête vers {e['arret']:.0f}, sous un titulaire PRO ({R['niveau_pro']['titulaire']})")
    return pour, contre


def _notre(x):
    return f"{x['nom']} ({x['poste']}, {x['age']} ans, {x['avant']:.0f}, max {x['pot_max']})"


def _lignes_joueur(e, R):
    """(ligne du tableau, phrases) quand l'autre club demande un de nos joueurs."""
    f, p, haut, d = e["fiche"], e["proposer"], e["au_plus"], e["demande"]
    quoi = " ou ".join(d["postes"])
    ligne = (f"| {e['nom']} ({f['poste']}, {f['age']} ans, {f['note']}, potentiel {f['pot_min']}-{f['pot_max']}) | un {quoi} de ton {d['equipe']} | "
             f"{'possible à ces prix' if p else 'refuse, aucun à donner'} | {_notre(p) if p else '—'} | {_notre(haut) if haut else '—'} | {_pct(haut['chance']) if haut else '—'} |")
    pour, contre = arguments(e, R)
    suite = [f"{e['nom']}, pour : {', '.join(pour)}. Contre : {', '.join(contre) or 'rien de net'} (fiche du {dt.date.fromisoformat(f['jour'][:10]):%d/%m})."]
    if p:
        bons = [x for x in e["joueurs"] if not x["refus"]]
        futurs = [f"{x['nom']} {_pct(x['entre_pro'])}" for x in bons if x["entre_pro"] >= 0.1]
        suite.append(f"À donner pour {e['nom']}, du moins cher au plus cher, avec leur note dans 3 saisons ({e['note']:.0f} pour lui) : "
                     + ", ".join(f"{x['nom']} {x['note']:.0f}" for x in bons) + ". Chances d'entrer en PRO : " + (", ".join(futurs) or "moins de 10 % pour chacun") + ".")
        suite.append("Après l'échange, en U21 : " + " ; ".join(f"il reste {n} {q} pour {ph.QUOTA[q]} places" + (f" (en PRO, {b} {q} à trouver d'ici 3 saisons)" if b else "")
                                                               for q, n, b in sorted({(x["poste"], x["reste"], x["besoin"]) for x in bons})) + ".")
    jamais = [x["nom"] for x in reversed(e["joueurs"]) if x["refus"] in ("vaut trop", "trop peu au poste")]
    bloques = [x["nom"] for x in e["joueurs"] if x["refus"] == "pas échangeable"]
    if jamais:
        suite.append(f"À ne jamais donner pour {e['nom']} : {', '.join(jamais)}.")
    if bloques or e["inconnus"]:
        suite.append(" ; ".join(([f"Pas échangeable : {', '.join(bloques)}"] if bloques else []) + ([f"Pas comparé, potentiel inconnu : {', '.join(e['inconnus'])}"] if e["inconnus"] else [])) + ".")
    return ligne, suite


def _pas_vu(c, lus):
    """Joueur visé sans fiche complète : la page exacte à exporter."""
    f, quoi = fiche(c, lus), f"{c['nom']}" + (f" ({c['club']})" if c.get("club") else "")
    demande = f"l'autre club demande un {' ou '.join(c['demande']['postes'])} de ton {c['demande']['equipe']}" if c.get("demande") else "demande de l'autre club en attente"
    if lus is None:
        return f"{quoi}, {demande} : base non lue à ce passage, aucune réponse à donner aujourd'hui."
    autres = [x for x in lus if x["nom"] == c["nom"]] if not f else []
    vu = f"vu à {f['note']}, compétences pas lues" if f else "pas encore vu en base" + (
        f" ({', '.join(str(x['prenom']) for x in autres)} {c['nom']} : pas de {c.get('club')})" if autres else "")
    return f"{quoi}, {demande} : {vu}. Exporte sa page de joueur (clique sur son nom dans l'échange), je te dis qui donner."


def dossier(c, lus, classe, choix, joueurs, annees, R, cache, nos=None):
    """(ligne du tableau, phrases, réponse en une ligne) d'un joueur visé dont on connaît la fiche ; (None, [phrase], phrase) sinon."""
    if (fiche(c, lus) or {}).get("pot_max") is None:
        return None, [], _pas_vu(c, lus)
    if c.get("demande"):
        e = etudier_joueurs(c, lus, nos, joueurs, annees, R, cache)
        ligne, phrases = _lignes_joueur(e, R)
        p, haut = e["proposer"], e["au_plus"]
        court = f"propose {p['nom']}" + (f", au plus {haut['nom']}" if haut is not p else "") if p else "refuse, aucun de nos joueurs à donner"
        return ligne, phrases, f"{c['nom']}, ils demandent un {' ou '.join(c['demande']['postes'])} de ton {c['demande']['equipe']} : {court}."
    e = etudier(c, lus, classe, choix, joueurs, annees, R, cache)
    if not e["choix"]:
        return None, [], f"{c['nom']} : pas assez de joueurs repérés pour comparer : exporte Draft class."
    f, p = e["fiche"], e["proposer"]
    demande = _tour(e["demande"]) if e["demande"] else f"{c.get('tour_demande')}e tour, plus à nous" if c.get("tour_demande") else "rien de dit"
    ligne = (f"| {c['nom']} ({f['poste']}, {f['age']} ans, {f['note']}, potentiel {f['pot_min']}-{f['pot_max']}) | {demande} | {decision(e)} | "
             f"{_tour(p) if p else '—'} | {_tour(e['au_plus']) if e['au_plus'] else '—'} | {_pct(e['au_plus']['chance']) if e['au_plus'] else '—'} |")
    pour, contre = arguments(e, R)
    suite = [f"{c['nom']}, pour : {', '.join(pour)}. Contre : {', '.join(contre) or 'rien de net'} (fiche du {dt.date.fromisoformat(f['jour'][:10]):%d/%m})."]
    seuil = int(-(-e["note_egale"] // 1))
    voulu = e["demande"] and next((x for x in e["choix"] if x["rang"] == e["demande"]["rang"]), None)
    if voulu and not voulu["donner"]:  # 30/12 (utilisateur : « j'hésite vraiment pour le 1 ») : ce qui ferait basculer, en une phrase
        suite.append(f"Pour donner ton {_tour(voulu)} contre {c['nom']}, il faudrait que plus personne de la classe noté {seuil} ou plus ne soit à prendre à ce rang "
                     f"(aujourd'hui {c['nom']} y est meilleur {round(100 * min(voulu['chance'], voulu['plafond']))} fois sur 100, il en faut {round(100 * SEUIL)}).")
    if e["au_plus"]:
        mieux = [x for x in e["choix"] if x["rang"] < e["au_plus"]["rang"] and x is not voulu]
        suite.append(f"Change d'avis si un joueur de la classe noté {seuil} ou plus reste à prendre au n° {e['au_plus']['rang']} : garde ce choix"
                     + (f" ; ou si personne n'est noté {seuil} au n° {mieux[-1]['rang']} : ce choix se donne aussi." if mieux else "."))
    else:
        suite.append(f"Change d'avis si personne n'est noté {seuil} dans la classe au rang d'un de nos choix.")
    if not all(x["actuelle"] for x in e["choix"]):
        suite.append("Comparé en partie à la classe de la saison passée, celle-ci n'étant pas encore assez vue : refait à chaque export Draft class.")
    court = "accepte" if decision(e) == "accepte" else f"refuse, propose ton {_ordre(p['tour'])} tour" + (
        f", au plus ton {_ordre(e['au_plus']['tour'])}" if e["au_plus"] is not p else "") if p else "refuse, aucun de nos choix"
    return ligne, suite, f"{c['nom']}, ils demandent ton {demande} : {court}."


def postes_a_renforcer(annees, R):
    """Places PRO sous le niveau visé, cette saison puis dans SAISONS saisons, le besoin le plus fort d'abord."""
    dits = [f"{p} {v[0]} sur {ph.QUOTA[p]} aujourd'hui, {v[-1]} dans {SAISONS} saisons" for p, v in ph.besoins(annees, R) if v[-1]]
    return "Postes à renforcer (places PRO sous le niveau) : " + (" ; ".join(dits) or "aucun") + "."


TOUR_GARDE = 1  # 31/12 : le 1er tour reste pour la draft ; jamais proposé pour un joueur seulement repéré


def repere(c, lus, classe, choix, joueurs, annees, R, cache):
    """« repéré » : vu au Trade Center, rien de demandé : ce qu'on donnerait au plus."""
    f = fiche(c, lus) or {}
    if f.get("pot_max") is None:
        return f"{c['nom']} : repéré, ouvre sa page de joueur et je le juge."
    e = etudier(c, lus, classe, choix, joueurs, annees, R, cache)
    qui = f"{c['nom']} ({f['poste']}, {f['age']} ans, {f['note']}, potentiel {f['pot_min']}-{f['pot_max']})"
    bons = [x for x in e["choix"] if x["donner"] and x["tour"] > TOUR_GARDE]
    if not bons:
        return f"{qui} : ne donne aucun de tes choix pour lui (ton 1er tour reste pour la draft)."
    haut = bons[0]
    debut = f", commence par le {_ordre(bons[1]['tour'])}" if len(bons) > 1 else ""
    return f"{qui} : au plus ton {_ordre(haut['tour'])} tour (n° {haut['rang']}){debut}."


def bloc(cibles, lus, classe, choix, joueurs, annees, R, jour, nos=None, rangs=None):
    """Lignes du plan. 30/12 : une ligne « - » par joueur visé ; tableau et pourquoi seulement pour ceux qui n'attendent rien (statut absent), mis au
    détail par la forme. lus ou classe None : base non lue. nos : lignes de Q_NOS ; rangs : hypothèse de fin de saison (rangs_probables)."""
    cibles = [c for c in cibles if c.get("statut") != "clos"]
    if not cibles:
        return []
    cache, courtes, tableau, suite = {}, [], [], []
    if annees and any(c.get("statut") == "repéré" for c in cibles):
        courtes.append(postes_a_renforcer(annees, R))
    for c in cibles:
        statut = c.get("statut")
        if statut == "réponse attendue":
            courtes.append(reponse_attendue(c, lus, nos, joueurs, annees, R, cache))
        elif annees is None or classe is None and not c.get("demande"):
            courtes.append(f"{c['nom']} : on attend, il t'intéresse." if statut == "on attend" else
                           f"{c['nom']} : classe de draft ou effectifs, base non lue à ce passage, aucune réponse à donner aujourd'hui.")
        elif statut == "repéré":
            courtes.append(repere(c, lus, classe, rangs_probables(choix, rangs), joueurs, annees, R, cache))
        elif statut == "on attend":
            courtes.append(on_attend(c, lus, classe, choix, joueurs, annees, R, cache, rangs) if (fiche(c, lus) or {}).get("pot_max") is not None else f"{c['nom']} : on attend, il t'intéresse.")
        else:
            ligne, phrases, court = dossier(c, lus, classe, rangs_probables(choix, rangs), joueurs, annees, R, cache, nos)
            courtes.append(court)
            tableau += [ligne] if ligne else []
            suite += phrases
    out = ["### Échanges demandés", ""] + [f"- {x}" for x in courtes] + [""]
    if tableau:
        out += ["| Joueur | L'autre club demande | Conseil | Propose d'abord | Au plus | Chances qu'il soit meilleur que ce « au plus » |", "|---|---|---|---|---|---|"] + tableau + [""]
        suite.append("Rien n'est envoyé : c'est toi qui décides.")
    return out + [y for x in dict.fromkeys(suite) for y in (x, "")]


def detail(e):
    """Tableau complet, un choix par ligne."""
    return [f"{e['nom']} : note {e['note']:.1f} dans {SAISONS} saisons, s'arrête vers {e['arret']:.1f}, entre en PRO {_pct(e['entre_pro'])}.", "",
            "| Choix | Joueurs visés à ce rang | Leur note dans 3 saisons | Il est meilleur | Il finit plus haut | Eux en PRO |", "|---|---|---|---|---|---|"] + [
        f"| n° {x['rang']} (tour {x['tour']}) | {', '.join(x['noms'])} | {x['note']:.1f} | {_pct(x['chance'])} | {_pct(x['plafond'])} | {_pct(x['entre_pro'])} |" for x in e["choix"]]


def detail_joueurs(e):
    """Tableau complet, un de nos joueurs par ligne."""
    return [f"{e['nom']} : note {e['note']:.1f} dans {SAISONS} saisons, s'arrête vers {e['arret']:.1f}, entre en PRO {_pct(e['entre_pro'])}.", "",
            "| Notre joueur | Poste | Note | Dans 3 saisons | S'arrête vers | Entre en PRO | Le joueur visé est meilleur | Il finit plus haut | Reste au poste | À donner |",
            "|---|---|---|---|---|---|---|---|---|---|"] + [
        f"| {x['nom']} | {x['poste']} | {x['avant']:.0f} | {x['note']:.1f} | {x['arret']:.1f} | {_pct(x['entre_pro'])} | {_pct(x['chance'])} | {_pct(x['plafond'])} | {x['reste']} | "
        f"{'non, ' + x['refus'] if x['refus'] else 'oui'} |" for x in e["joueurs"]]


def details(cibles, lus, classe, choix, joueurs, annees, R, nos=None, rangs=None):
    """Comparaison complète de chaque joueur visé dont on sait assez ; pour et contre compris (30/12 : ceux qui attendent n'ont qu'une ligne au plan)."""
    out, cache, choix = [], {}, rangs_probables(choix, rangs)
    for c in cibles:
        if not annees or (fiche(c, lus) or {}).get("pot_max") is None or not (c.get("demande") or classe):
            continue
        out += ["Joueur visé par un échange", ""]
        out += detail_joueurs(etudier_joueurs(c, lus, nos, joueurs, annees, R, cache)) if c.get("demande") else detail(etudier(c, lus, classe, choix, joueurs, annees, R, cache))
        out += [""] + [y for x in dossier(c, lus, classe, choix, joueurs, annees, R, cache, nos)[1] for y in (x, "")]
    return out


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
    dicts = lambda lu: [dict(zip(lu[0], x)) for x in lu[1]]  # noqa: E731
    lus, equipes = dicts(sqlmod.executer(requete(cibles))), equipes_demandees(cibles)
    print("\n".join(details(cibles, lus, e["classe"], e["choix"], joueurs, annees, R, dicts(sqlmod.executer(requete_nos(equipes))) if equipes else None)))
    print("\n".join(_pas_vu(c, lus) for c in cibles if (fiche(c, lus) or {}).get("pot_max") is None))
    return 0


if __name__ == "__main__":
    sys.exit(main())

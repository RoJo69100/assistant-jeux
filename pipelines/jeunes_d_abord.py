"""Règle « jeunes d'abord » (04/12/2026, utilisateur : « Je préfère mettre l'argent sur des jeunes que sur les 5 meilleurs joueurs. »).

Fonctions pures, lues par etat_jour.offres_du_jour ; seuils dans docs/attentes/jeux/basketvibe.yaml (offres.jeunes, offres.amelioration).
- Priorité des achats : jeune > revente > amélioration (amélioration : part de la capacité max et nombre par jour plafonnés).
- Jeune du marché : test seulement dans les `marche_heures` dernières heures avant la fin ET si prix courant ≤ `marche_part_plafond`
  × plafond d'enchère ; aucune enchère avant fin − `enchere_min_avant_fin` minutes.
- Tests du jour (marché et académie, même limite) : triés par TSP max décroissant puis besoin de poste.
"""
import datetime as dt
import re

PRIORITE = {"jeune": 0, "revente": 1, "amélioration": 2}


SOURCE_P75 = "p75 des ventes"
SOURCE_MEDIANE = "médiane de référence"


def plafond_et_source(r, o, cases, capacite, cases_ref=None):
    """09/12 (utilisateur, « un seul calcul du prix d'achat ») : le calcul vit dans etat_jour.plafond_jeune ; nom gardé pour les appelants."""
    import etat_jour as ej
    return ej.plafond_jeune(r, o, cases, capacite, cases_ref)


def plafond_jeune(r, o, cases, capacite, cases_ref=None):
    return plafond_et_source(r, o, cases, capacite, cases_ref)[0]


def finit_sous_24h(fin, maintenant):
    """Le jeune du marché finit dans moins de 24 h (et pas encore terminé) : seul cas où il a une ligne."""
    return fin is not None and maintenant is not None and 0 < (fin - maintenant).total_seconds() <= 24 * 3600


def _eur(x):
    return "inconnu" if x is None else f"{float(x):,.0f}".replace(",", " ")


def _plaf(x, cle="plafond"):
    """« plafond 345 000 (médiane de référence) » ; « plafond inconnu » sans référence."""
    v = x.get(cle)
    return f"plafond {_eur(v)}" + (f" ({x['source_plafond']})" if v is not None and x.get("source_plafond") else "")


def fenetre_jeune(o, fin, prix, plafond, maintenant):
    """(verdict, raison de 10 mots au plus) pour un jeune du marché non testé : « tester » ou « ignorer »."""
    j = o["jeunes"]
    if fin is None or prix is None or maintenant is None:
        return "ignorer", "fin ou prix inconnu"
    reste = (fin - maintenant).total_seconds() / 3600
    if reste <= 0:
        return "ignorer", "enchère terminée"
    ouverture = fin - dt.timedelta(hours=float(j["marche_heures"]))
    if reste > float(j["marche_heures"]):
        # 09/12 (utilisateur) : une ouverture d'un autre jour est datée (« 07:10 le 10/12 »)
        return "ignorer", f"trop tôt, test à partir de {ouverture:%H:%M}" + ("" if ouverture.date() == maintenant.date() else f" le {ouverture:%d/%m}")
    if plafond is None:
        return "ignorer", "plafond d'enchère inconnu"
    part = float(j["marche_part_plafond"])
    if prix > part * float(plafond):
        return "ignorer", f"prix au-dessus de {part:.0%} du plafond"
    return "tester", f"moins de {float(j['marche_heures']):g} h, prix sous {part:.0%} du plafond"


def enchere_des(o, fin):
    """Heure avant laquelle aucune enchère n'est posée : fin − enchere_min_avant_fin minutes."""
    return None if fin is None else fin - dt.timedelta(minutes=int(o["jeunes"]["enchere_min_avant_fin"]))


def limiter_tests(candidats, o, capacite):
    """Tests du jour : tests_par_jour au plus, tests_budget au total, triés par TSP max décroissant puis besoin de poste
    décroissant puis prix. Chaque candidat : {tsp_max, besoin, prix, cout, ...}. Marché et académie passent par ici."""
    res, total = [], 0.0
    for t in sorted(candidats, key=lambda t: (-float(t.get("tsp_max") or 0), -float(t.get("besoin") or 0), float(t.get("prix") or 0))):
        if len(res) >= int(o["tests_par_jour"]) or total + t["cout"] > float(o["tests_budget"]) or total + t["cout"] > float(capacite):
            break
        total += t["cout"]
        res.append(t)
    return res


def candidats_academie(academie=None):
    """Prospects d'académie au verdict « tester » (aujourdhui.academie → ETAT["academie"]), au format de limiter_tests."""
    academie = ETAT["academie"] if academie is None else academie
    return [dict(p, source="académie", cout=COUT_TEST_ACADEMIE, prix=0.0) for p in academie if p["verdict"] == "tester"]


def choisir_tests(a_tester, o, capacite, maintenant, academie=()):
    """(tests retenus, lignes de jeunes ignorés) : fenêtre des 3 h / 70 % puis limite commune.
    10/12 (utilisateur, « une seule liste ») : la limite du jour compte aussi les prospects d'académie à tester (`academie`), comme
    lignes_du_jour ; un jeune du marché écarté par la limite est ignoré ici, donc partout (détail, plan court, routine)."""
    ok, ignores = [], []
    for t in a_tester:
        verdict, raison = fenetre_jeune(o, t.get("fin"), t.get("prix"), t.get("plafond"), maintenant) if maintenant is not None else ("tester", "")
        if verdict == "tester":
            ok.append(t)
        else:
            ignores.append({"nom": t["nom"], "age": t["age"], "verdict": "ignorer", "raison": raison, "plafond": t.get("plafond"),
                            "source_plafond": t.get("source_plafond")})
    retenus = limiter_tests([dict(t, source="marché") for t in ok] + candidats_academie(academie), o, capacite)
    pris = {t["nom"] for t in retenus if t["source"] == "marché"}
    for t in ok:
        if t["nom"] not in pris:
            ignores.append({"nom": t["nom"], "age": t["age"], "verdict": "ignorer", "raison": f"{len(retenus)} tests du jour déjà pris",
                            "plafond": t.get("plafond"), "source_plafond": t.get("source_plafond")})
    return [t for t in ok if t["nom"] in pris], ignores


def trier_offres(offres, o, capacite):
    """Jeune > revente > amélioration (tri stable : gain décroissant conservé dans chaque type) ; amélioration : `par_jour` au plus et
    plafond d'enchère ≤ `part_capacite` × capacité."""
    a = o.get("amelioration", {})
    reste, n = [], 0
    for x in sorted(offres, key=lambda x: PRIORITE.get(x["type"], 3)):
        if x["type"] == "amélioration":
            if n >= int(a.get("par_jour", 1)) or float(x.get("max") or 0) > float(a.get("part_capacite", 0.25)) * float(capacite):
                continue
            n += 1
        reste.append(x)
    return reste


# 10/12 (utilisateur, « une seule liste ») : lignes_jeunes (liste parallèle, lue par personne) supprimée ; la liste des jeunes du
# jour est lignes_du_jour, calculée une fois par aujourdhui.plan (res["jeunes"]).


# 04/12 : état du jour rempli par etat_jour.offres_du_jour (marché) et aujourdhui.academie (prospects), lu par plan_court.
ETAT = {"offres": [], "tests": [], "ignores": [], "academie": []}
DECLARE = re.compile(r"test académie : (.+?) = (high|solid|decent|low)")
COUT_TEST_ACADEMIE = 25000.0


def tests_declares(texte):
    """{nom en minuscules: potentiel} lus dans le registre fait-<jour>.md (ligne « test académie : <nom> = decent »)."""
    return {m.group(1).strip(): m.group(2) for m in DECLARE.finditer(str(texte).lower().replace("’", "'"))}


def _lignes_academie(p):
    return f"{p['nom']} ({p['poste']}, {p['age']} ans) : {p['verdict']} — {p['raison']}"


def lignes_du_jour(o, capacite):
    """Lignes du plan court : une par jeune de 16 à 18 ans (marché et académie), « tester / signer / ignorer » + raison.
    Tests du marché et de l'académie dans la même limite (limiter_tests) : TSP max décroissant, puis besoin de poste.
    TSP max inconnu sur le marché (gold.bv_market_candidates n'en porte pas) : repli sur la note, donc après l'académie."""
    E = ETAT
    a_tester = candidats_academie(E["academie"])
    cands = [dict(t, source="marché") for t in E["tests"]] + a_tester
    retenus = limiter_tests(cands, o, capacite if capacite is not None else 0)
    pris = {(t["source"], t["nom"]) for t in retenus}
    L = [f"{x['nom']} ({x['age']} ans) : signer — test {x.get('potentiel', 'high')}"
         + f", {_plaf(x, 'max')}" + (f", enchère dès {enchere_des(o, x['fin']):%H:%M}" if x.get("fin") else "") for x in E["offres"] if x["type"] == "jeune"]
    for t in retenus:
        if t["source"] == "académie":
            L.append(f"{t['nom']} ({t['poste']}, {t['age']} ans) : tester — TSP max {t['tsp_max']:g}, besoin de poste {t['besoin']:g}")
        else:
            j = o["jeunes"]  # 16/12 (point 2) : heures et part du plafond lues dans le yaml (règle de fenetre_jeune), plus en dur
            L.append(f"{t['nom']} ({t['age']} ans) : tester — dans les {float(j['marche_heures']):g} dernières heures, prix sous "
                     f"{float(j['marche_part_plafond']) * 100:g} % du plafond, {_plaf(t)}")
    for t in cands:
        if (t["source"], t["nom"]) not in pris:
            L.append(f"{t['nom']} ({t['age']} ans) : ignorer — {len(retenus)} tests du jour déjà pris, {_plaf(t)}")
    L += [f"{i['nom']} ({i['age']} ans) : ignorer — {i['raison']}, {_plaf(i)}" for i in E["ignores"]]
    L += [_lignes_academie(p) for p in E["academie"] if p["verdict"] != "tester"]
    return L

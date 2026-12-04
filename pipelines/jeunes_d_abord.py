"""Règle « jeunes d'abord » (04/12/2026, utilisateur : « Je préfère mettre l'argent sur des jeunes que sur les 5 meilleurs joueurs. »).

Fonctions pures, lues par etat_jour.offres_du_jour ; seuils dans docs/attentes/jeux/basketvibe.yaml (offres.jeunes, offres.amelioration).
- Priorité des achats : jeune > revente > amélioration (amélioration : part de la capacité max et nombre par jour plafonnés).
- Jeune du marché : test seulement dans les `marche_heures` dernières heures avant la fin ET si prix courant ≤ `marche_part_plafond`
  × plafond d'enchère ; aucune enchère avant fin − `enchere_min_avant_fin` minutes.
- Tests du jour (marché et académie, même limite) : triés par TSP max décroissant puis besoin de poste.
"""
import datetime as dt

PRIORITE = {"jeune": 0, "revente": 1, "amélioration": 2}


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
        return "ignorer", f"trop tôt, test à partir de {ouverture:%H:%M}"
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


def choisir_tests(a_tester, o, capacite, maintenant):
    """(tests retenus, lignes de jeunes ignorés) : fenêtre des 3 h / 70 % puis limite commune."""
    ok, ignores = [], []
    for t in a_tester:
        verdict, raison = fenetre_jeune(o, t.get("fin"), t.get("prix"), t.get("plafond"), maintenant) if maintenant is not None else ("tester", "")
        if verdict == "tester":
            ok.append(t)
        else:
            ignores.append({"nom": t["nom"], "age": t["age"], "verdict": "ignorer", "raison": raison})
    return limiter_tests(ok, o, capacite), ignores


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


def lignes_jeunes(offres, tests, ignores, academie=()):
    """Une ligne par jeune de 16 à 18 ans : « Nom (âge) : tester / signer / ignorer — raison » (10 mots au plus)."""
    lignes = []
    for x in offres:
        if x["type"] == "jeune":
            lignes.append(f"{x['nom']} ({x['age']} ans) : signer — test {x.get('potentiel', 'high')}, enchère après {x['fin'] - dt.timedelta(minutes=10):%H:%M}"
                          if x.get("fin") else f"{x['nom']} ({x['age']} ans) : signer — test {x.get('potentiel', 'high')}")
    lignes += [f"{t['nom']} ({t['age']} ans) : tester — dans les 3 dernières heures, prix sous 70 % du plafond" for t in tests]
    lignes += [f"{i['nom']} ({i['age']} ans) : ignorer — {i['raison']}" for i in ignores]
    lignes += [f"{p['nom']} (académie) : {p['verdict']} — {p.get('raison', 'potentiel ' + str(p.get('potentiel', '')))}" for p in academie]
    return lignes

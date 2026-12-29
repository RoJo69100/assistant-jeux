"""26/12 (utilisateur : « oui partir du preset ») : la fiche de ligue et de coupe recopie le preset « League Tactic » et ne le change que
pour un joueur à plus de 36 min (28/12, sauf coupe sans fatigue), un blessé ou un partant, un joueur fatigué (un quart de moins) et
l'adversaire (écran 3). Sans base.
  python -I pipelines/test_preset_ligue_basketvibe.py   (code 1 si un cas se trompe)
"""
import copy
import json
import re
import sys
from pathlib import Path

ICI = Path(__file__).resolve().parent
sys.path.insert(0, str(ICI))
import etat_jour as ej  # noqa: E402
import fiche_ligue_basketvibe as fl  # noqa: E402
import preset_ligue_basketvibe as pl  # noqa: E402
import que_faire_blocs as qfb  # noqa: E402
import valider_fiche_basketvibe as vf  # noqa: E402
from test_fiche_ligue_basketvibe import bloc, cinq_de, donnees_validateur  # noqa: E402

CFG, REGLES = fl.charger_config(), vf.charger_regles()
FIXTURE = ICI / "jeu_essai" / "fiche_ligue" / "bc-gelrode-09-12-2026-12-09-1113.json"
A, B = ["Richard", "Bonnet", "Gimenez", "Lefebvre", "Fournier"], ["Boyer", "Bonnet", "Gimenez", "Legrand", "Bernard"]
REG = {"Baron": (1, 1, 3, 3), "Bernard": (2, 2, 1, 3), "Bonnet": (5, 5, 5, 3), "Bourdon": (3, 3, 3, 3), "Boyer": (2, 2, 3, 3),
       "Fournier": (2, 2, 1, 3), "Gimenez": (3, 3, 3, 3), "Lefebvre": (4, 4, 1, 3), "Legrand": (3, 3, 1, 3), "Richard": (1, 1, 3, 3)}


def preset(**k):
    cinq = {q: dict(zip(fl.POSTES, c)) for q, c in zip(("Q1", "Q2", "Q3", "Q4", "Prol."), (A, B, A, B, A))}
    return {"nom": "League Tactic", "export": "2026-12-08T18:00", "cinq": cinq, "reglages": {n: list(v) for n, v in REG.items()}, **k}


def donnees(fatigues=None, blesses=(), partis=(), kind="ligue", **k):
    """Fixture réelle du 09/12, tous reposés sauf `fatigues`."""
    d = json.loads(FIXTURE.read_text(encoding="utf-8"))
    d["preset"] = preset(**k)
    d["match"]["kind"] = kind
    d["joueurs"] = [j for j in d["joueurs"] if j["nom"] not in partis]
    for j in d["joueurs"]:
        j["fatigue"], j["releve"] = (fatigues or {}).get(j["nom"], 5.0), d["maintenant"][:10] + "T09:00"
        j["blesse_jusqu_au"] = "2027-01-31" if j["nom"] in blesses else None
        j["academie"] = False
    return d


def sans_36(d):
    """Le preset seul, sans la limite de 36 min (coupe sans fatigue) : pour lire les autres règles isolément."""
    d["match"].update(kind="coupe", nom_coupe="FR Cup")
    return d


def minutes(c, nom):
    return 12 * sum(nom in c[q].values() for q in ("Q1", "Q2", "Q3", "Q4"))


def complet(c):
    return all(len(set(x.values())) == 5 and None not in x.values() for x in c.values())


def reglages(texte):
    return {l.split("|")[1].strip(): tuple(int(x) for x in l.split("|")[9:13]) for l in texte.splitlines()
            if l.startswith("| ") and l.count("|") == 13 and not l.startswith("| Joueur")}


def cas_jeunes():
    """28/12 (utilisateur : « Appliquer aux presets ») : la règle « jeunes en ligue » du 03/12 vaut aussi pour la fiche partie du preset."""
    def avec(ecart, kind="ligue"):
        d = donnees(kind=kind)
        if kind == "coupe":
            d["match"]["nom_coupe"] = "FR Cup"
        for j in d["joueurs"]:  # un seul jeune possible hors preset : Bourdon
            j["academie"] = j["nom"] in ("Bourdon", "Boyer", "Bernard")
            if j["nom"] == "Bourdon":
                j["age"] = 17
        g = d["fit"]["Gimenez"]["SF"]
        for s, f in d["fit"]["Bourdon"].items():
            f["fit_with_form"] = float(g["fit_with_form"]) - ecart if s == "SF" else 0
        d["fit"]["Bourdon"]["SF"]["height_eff"] = g["height_eff"]
        return d, pl.composer(d, CFG)
    d, (c, ch) = avec(2.0)
    q_ = lambda x: {n for q in ("Q1", "Q2", "Q3", "Q4") for n in x[q].values()}  # noqa: E731
    yield "jeunes : personne ne tombe à 0 minute à cause d'un jeune", q_(pl.composer(donnees(), CFG)[0]) <= q_(c), ch
    quarts = [q for q, x in c.items() if "Bourdon" in x.values()]
    yield "jeunes : Bourdon (perte 2,0) entre en Q2 ou Q3 seulement", quarts and set(quarts) <= {"Q2", "Q3"}, (quarts, ch)
    large = copy.deepcopy(CFG)
    large["tactique"]["minutes_max"]["valeur"] = 48  # la règle des jeunes seule, sans remplacement dû à la limite de 36 min
    seul = pl.composer(avec(2.0)[0], large)[1]
    yield "jeunes : changement dit avec la perte", any("Bourdon remplace" in x and "(jeune, fit perdu 2,0)" in x for x in seul), seul
    yield "jeunes : 2 au plus par quart, personne au-dessus de 36 min, cinq complets", complet(c) \
        and all(len({"Bourdon", "Boyer", "Bernard"} & set(c[q].values())) <= 2 for q in ("Q2", "Q3")) \
        and all(minutes(c, n) <= 36 for q in ("Q1", "Q2", "Q3", "Q4") for n in c[q].values())
    _, (c, _) = avec(7.9)
    yield "jeunes : perte 7,9 > 3,5 : Bourdon ne remplace pas", not any("Bourdon" in x.values() for x in c.values())
    _, (c, ch) = avec(2.0, kind="coupe")
    yield "jeunes : coupe hors règle", not any("jeune" in x for x in ch), ch


def cas():
    yield from cas_jeunes()
    d = donnees()
    ref = d["preset"]["cinq"]
    c, ch = pl.composer(sans_36(donnees()), CFG)
    yield "coupe sans fatigue, reposés : cinq du preset recopié, 48 min gardées, aucun changement", c == ref and ch == [] and minutes(c, "Bonnet") == 48
    # 28/12 (utilisateur : « j'espère que ça n'arrivera plus jamais, à part peut-être en coupe ou pas de fatigue »)
    c, ch = pl.composer(d, CFG)
    code, texte = fl.generer(d, CFG)
    tete36 = texte.split("## À saisir")[0]
    mins = {n: minutes(c, n) for n in {x for q in ("Q1", "Q2", "Q3", "Q4") for x in c[q].values()}}
    yield "36 min : personne au-dessus en ligue, cinq complets", max(mins.values()) == 36 and sum(mins.values()) == 240 and complet(c), mins
    yield "36 min : Bonnet et Gimenez passent de 48 à 36, un quart chacun, en Q2 ou Q3", (minutes(c, "Bonnet"), minutes(c, "Gimenez"), len(ch)) == (36, 36, 2) \
        and all(x.startswith(("Q2 ", "Q3 ")) for x in ch), ch
    m_ = [re.match(r"(Q\d) (\w+) : (\S+) remplace (\S+) \(36 min au plus\)$", x) for x in ch]
    yield "36 min : chaque changement dit en tête : quart, poste, remplaçant, raison", all(m_) and all(x in tete36 for x in ch) and "tel quel" not in tete36, tete36
    poste = {x["nom"]: x["poste"] for x in d["joueurs"]}
    ok_ = []
    for m in m_:  # calcul indépendant : le remplaçant est à son poste ou au poste voisin, et personne d'aussi proche ne fait mieux dans ce quart
        q, s, rep, sorti = m.groups()
        proche = lambda n: poste[n] == s or s in CFG["postes_voisins"][poste[n]]  # noqa: E731
        libres = [n for n in d["fit"] if n not in ref[q].values() and proche(n) and d["fit"][n][s]["height_eff"] >= 95 and minutes(ref, n) + 12 <= 36]
        ok_.append(sorti == ref[q][s] and rep in libres and d["fit"][rep][s]["fit_with_form"] >= max(d["fit"][n][s]["fit_with_form"] for n in libres
                                                                                                  if n == rep or minutes(c, n) + 12 <= 36))
    yield "36 min : remplaçant = meilleur fit au poste, poste naturel ou voisin (calcul indépendant)", all(ok_), ch
    yield "36 min : les autres places et la prolongation ne bougent pas", sum(c[q][s] != ref[q][s] for q in ref for s in ref[q]) == 2 and c["Prol."] == ref["Prol."]
    yield "36 min : écran 2 suit (Bonnet 36, réglages du preset)", code == 0 and re.search(r"^\| Bonnet \| SG \|.*\| 36 \| 5 \| 5 \| 5 \| 3 \|$", texte, re.M), texte[:200]
    yield "réglages du preset", all(v == REG.get(n, (3, 3, 3, 3)) for n, v in reglages(texte).items()) and len(reglages(texte)) == len(d["joueurs"])
    yield "36 min : aussi en coupe avec fatigue (BasketVibe Cup) et coupe de nom inconnu", all(
        max(minutes(x, n) for n in REG) == 36 for x in (pl.composer(donnees(kind="coupe"), CFG)[0],
                                                        pl.composer(dict(donnees(), match=dict(donnees()["match"], kind="coupe", nom_coupe="BasketVibe Cup")), CFG)[0]))
    yield "l'écran 3 suit l'adversaire", "- [ ] Intense (4) : Desmet (SF) seul ; Normal (3) pour les autres" in bloc(texte, "## Après sauvegarde, vérifie")
    yield "forme de fiche", qfb.controle_forme_fiche(texte) == [], qfb.controle_forme_fiche(texte)
    ecarts = vf.verifier(texte, donnees_validateur(d), REGLES)
    yield "validateur sans écart à 36 min", not ecarts, ecarts[:3]
    vieux = texte.replace(ch[0], "x")
    for q in ("Q2", "Q3"):  # la fiche du matin du 28/12 : Bonnet à 48 min en ligue
        vieux = re.sub(rf"^\| {q} \| (\S+) \| \S+ \|", rf"| {q} | \\1 | Bonnet |", vieux, flags=re.M)
    yield "36 min : une fiche de ligue à 48 min est refusée par le validateur, même partie du preset", \
        any(e["regle"] == "minutes_max" and "Bonnet" in e["case"] for e in vf.verifier(vieux, donnees_validateur(d), REGLES))
    s36 = sans_36(donnees())
    yield "coupe sans fatigue : fiche à 48 min acceptée", not vf.verifier(fl.generer(s36, CFG)[1], donnees_validateur(s36), REGLES)
    yield "pas de jeunes imposés dans le texte", "un jeune entre en" not in texte
    yield "déterministe, données intactes", fl.generer(copy.deepcopy(d), CFG) == (code, texte) and d["preset"]["cinq"] == preset()["cinq"]

    f = sans_36(donnees({"Bonnet": 26.0, "Lefebvre": 26.0}))
    c, ch = pl.composer(f, CFG)
    yield "fatigué (Q1 à Q4) : Q2 en moins, 36 min", minutes(c, "Bonnet") == 36 and "Bonnet" not in c["Q2"].values(), c
    yield "fatigué absent de Q2 : Q3 en moins, jamais 0", minutes(c, "Lefebvre") == 12 and "Lefebvre" not in c["Q3"].values(), c
    yield "cinq complets, deux changements avec leur raison", complet(c) and len(ch) == 2 and all("fatigue estimée 26,0 > 22" in x for x in ch), ch
    yield "les autres places ne bougent pas", all(c[q][s] == ref[q][s] for q in ref for s in ref[q]
                                                 if (q, s) not in (("Q2", "SG"), ("Q3", "PF")))
    code, texte = fl.generer(f, CFG)
    ecarts = vf.verifier(texte, donnees_validateur(f), REGLES)
    yield "validateur : un joueur fatigué qui joue est accepté", code == 0 and not ecarts, ecarts[:3]
    yield "changements en tête de fiche", all(x in texte.split("## À saisir")[0] for x in ch)
    yield "fatigue à 22 : pas de changement", pl.composer(sans_36(donnees({"Bonnet": 22.0})), CFG)[1] == []
    u = sans_36(donnees({"Bonnet": 26.0}))
    next(j for j in u["joueurs"] if j["nom"] == "Bonnet")["releve"] = None
    yield "fatigue inconnue : pas de changement", pl.composer(u, CFG)[1] == []
    seul = donnees({"Legrand": 30.0})
    seul["preset"]["cinq"]["Q4"]["PF"] = "Lefebvre"
    yield "un seul quart : gardé, jamais 0 minute", minutes(pl.composer(seul, CFG)[0], "Legrand") == 12
    tous = donnees({j["nom"]: 30.0 for j in d["joueurs"]})
    c, ch = pl.composer(tous, CFG)
    yield "personne de reposé : le preset reste, dit en tête", c == ref and ch and all("aucun remplaçant" in x for x in ch) \
        and "Bonnet reste à 48 min (aucun remplaçant pour passer à 36)" in ch, ch
    yield "personne de reposé : fiche acceptée par le validateur", not vf.verifier(fl.generer(tous, CFG)[1], donnees_validateur(tous), REGLES)

    for nom, x in (("blessé", donnees(blesses=["Bonnet"])), ("parti", donnees(partis=["Bonnet"]))):
        c, ch = pl.composer(x, CFG)
        code, texte = fl.generer(x, CFG)
        yield f"{nom} : remplacé dans tous ses quarts", minutes(c, "Bonnet") == 0 and "Bonnet" not in c["Prol."].values() and complet(c), c
        yield f"{nom} : raison écrite, fiche valide", nom in " ".join(ch) and code == 0 and not vf.verifier(texte, donnees_validateur(x), REGLES), ch
    inconnu = donnees()
    inconnu["preset"]["cinq"]["Q1"]["SG"] = None  # joueur du preset absent de l'effectif, nom inconnu
    c, ch = pl.composer(inconnu, CFG)
    yield "place vide du preset : comblée", complet(c) and c["Q1"]["SG"] not in (None, *A), (c["Q1"], ch)
    sans = donnees()
    del sans["preset"]["reglages"]["Boyer"]
    yield "joueur sans réglage dans le preset : 3 partout", reglages(fl.generer(sans, CFG)[1])["Boyer"] == (3, 3, 3, 3)

    x = donnees()
    x["preset"] = None
    code, texte = fl.generer(x, CFG)
    yield "preset introuvable : Étape 0, aucune fiche", code == fl.PORTE and texte.startswith("Étape 0") and "League Tactic" in texte, texte
    code, texte = fl.generer(sans_36(donnees()), CFG)
    yield "coupe : même preset, à choisir à l'écran", code == 0 and cinq_de(texte)["Q2"] == B and "choisis « League Tactic »" in texte.split("## À saisir")[0]
    yield "coupe : réglages du preset, pas d'agressivité 5", all(v[3] == 3 for v in reglages(texte).values())

    # 26/12 (utilisateur : « Remettre le focus ») : adversaire qui freine les marqueurs plus que la ligue → leurre et relais
    def freine(ic=(-12.4, -3.7), **k):
        d = donnees(**k)
        d["neutralisation"] = {"indice": {"equipe": "BC Gelrode", "n": 15, "moyenne": -7.8, "ic": ic, "exclus": 0, "details": []},
                               "temoin": {"n": 1048, "moyenne": -2.4, "ic": (-3.0, -1.8), "exclus": 0}}
        return d

    tete = lambda x: x.split("## À saisir")[0]  # noqa: E731
    code, texte = fl.generer(sans_36(freine()), CFG)
    r = reglages(texte)
    yield "freine : Bonnet leurre (3, 3), son tir et son agressivité gardés", r["Bonnet"] == (3, 3, 5, 3), r["Bonnet"]
    yield "freine : relais par quart, Lefebvre (Q1, Q3) et Legrand (Q2, Q4) à 5", r["Lefebvre"] == (5, 5, 1, 3) and r["Legrand"] == (5, 5, 1, 3), r
    yield "freine : les autres gardent le preset", all(r[n] == REG[n] for n in REG if n not in ("Bonnet", "Lefebvre", "Legrand"))
    yield "freine : cinq du preset gardé", cinq_de(texte)["Q1"] == A and cinq_de(texte)["Q2"] == B
    yield "freine : changement et raison en tête", ("tel quel" not in tete(texte) and "Bonnet 3 (leurre)" in tete(texte)
                                                  and "Lefebvre 5 (Q1, Q3)" in tete(texte) and "Legrand 5 (Q2, Q4)" in tete(texte)
                                                  and "−7,8" in tete(texte) and "−2,4" in tete(texte)), tete(texte)
    ecarts = vf.verifier(texte, donnees_validateur(sans_36(freine())), REGLES)
    yield "freine : fiche valide et conforme", code == 0 and not ecarts and qfb.controle_forme_fiche(texte) == [], ecarts[:3]
    texte = fl.generer(sans_36(freine(ic=(-9.0, -1.0))), CFG)[1]
    yield "indistinct de la ligue : preset gardé, risque écrit en tête", (reglages(texte)["Bonnet"] == (5, 5, 5, 3) and "tel quel" in tete(texte)
                                                                        and "Focus adverse" in tete(texte) and "Bonnet" in tete(texte)), tete(texte)
    x = donnees()
    x["neutralisation"] = {"indice": {"equipe": "X", "n": 0, "moyenne": None, "ic": None, "exclus": 0, "details": []},
                           "temoin": {"n": 1048, "moyenne": -2.4, "ic": (-3.0, -1.8), "exclus": 0}}
    texte = fl.generer(x, CFG)[1]
    yield "0 match : inconnu, preset gardé", reglages(texte)["Bonnet"] == (5, 5, 5, 3) and "inconnu" in tete(texte) \
        and "0 match en base, il en faut 5 : exporte ses derniers matchs de ligue" in tete(texte), tete(texte)
    x["neutralisation"] = None
    yield "indice absent : fiche générée quand même", fl.generer(x, CFG)[0] == 0
    x = sans_36(freine())
    x["preset"]["cinq"]["Q2"]["PF"] = x["preset"]["cinq"]["Q4"]["PF"] = "Lefebvre"
    x["preset"]["cinq"]["Q1"]["PF"], x["preset"]["cinq"]["Q1"]["SF"] = "Legrand", "Lefebvre"
    r = reglages(fl.generer(x, CFG)[1])
    yield "un seul relais s'il joue tous les quarts du leurre", r["Lefebvre"][:2] == (5, 5) and r["Legrand"] == REG["Legrand"], r

    # plan du jour : la fiche partie du preset n'est pas dite fautive à plus de 22 de fatigue ; 28/12 : à 48 min, oui en ligue, non en coupe
    joueurs = [{"nom": "Bonnet", "minutes": 48}]
    ev = {"type": "match", "genre": "ligue", "adversaire": "X", "coup_envoi": None, "jour": None,
          "fiche": {"adversaire": "X", "joueurs": joueurs}}
    cfg = {"matchs": {"ligue": {"controle_fatigue": True}}, "minutes_max": 36, "fatigue_signal": 22}
    reel = {"fatigue": {"Thibault Bonnet": 30.0}, "seuil_fatigue": 20}
    yield "plan : fiche d'avant toujours contrôlée", len(ej.appliquer_controles(ev, reel, cfg)["fiche"]["defauts"]) == 2
    ev["fiche"]["preset"] = True
    defauts = ej.appliquer_controles(ev, reel, cfg)["fiche"]["defauts"]
    yield "plan : fiche partie du preset à 48 min en ligue = un défaut (minutes), la fatigue n'en est pas un", len(defauts) == 1 and "48" in str(defauts), defauts
    coupe = {"matchs": {"coupe": cfg["matchs"]["ligue"]}, **{k: v for k, v in cfg.items() if k != "matchs"}}
    yield "plan : même fiche en coupe, aucun défaut", ej.appliquer_controles(dict(ev, genre="coupe"), reel, coupe)["fiche"]["defauts"] == []

    # lecture : cinq du dernier preset du bon nom, réglages de la dernière page non sauvegardée, identifiants traduits
    ids = {f"id-{n}": n for n in REG}
    inv = {n: i for i, n in ids.items()}

    def lignes(q):
        if "lineup_by_quarter" in q:
            return [{"cinq": json.dumps([[inv.get(n, n) for n in x] for x in (A, B, A, B, ["id-parti", *A[1:]])]), "export": "2026-12-08T18:00:00"}]
        return [{"reglages": [{"player_id": inv[n], "offensive_focus_tier": v[0] - 1, "role_tier": v[1] - 1, "shot_tier": v[2] - 1,
                               "defense_tier": v[3] - 1} for n, v in REG.items()]}]
    p = pl.lire(lignes, "'2026-12-09T11:13'", "League Tactic", ids)
    yield "lecture : cinq et réglages traduits", (list(p["cinq"]["Q2"].values()) == B and tuple(p["reglages"]["Bonnet"]) == (5, 5, 5, 3)
                                                  and p["cinq"]["Prol."]["PG"] is None), p
    vues = []
    pl.lire(lambda q: vues.append(q) or lignes(q), "'2026-12-09T11:13'", "League Tactic", ids)
    yield "lecture : copie permanente des matchs, pas le bronze (purgeable)", (
        len(vues) == 2 and all("silver.bv_fixture_api" in q and "raw_pages" not in q for q in vues)), vues
    yield "lecture : preset ou réglages absents → None", pl.lire(lambda q: [], "''", "League Tactic", ids) is None


def main():
    ok = ko = 0
    for nom, res, *detail in cas():
        ok, ko = ok + bool(res), ko + (not res)
        if not res:
            print("ÉCHEC", nom, *detail)
    print(f"{ok}/{ok + ko}")
    return 1 if ko else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())

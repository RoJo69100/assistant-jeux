"""26/12 (utilisateur : « oui partir du preset ») : la fiche de ligue et de coupe recopie le preset « League Tactic » et ne le change que
pour un blessé ou un partant, un joueur fatigué (un quart de moins) et l'adversaire (écran 3). Sans base.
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
    return d


def minutes(c, nom):
    return 12 * sum(nom in c[q].values() for q in ("Q1", "Q2", "Q3", "Q4"))


def complet(c):
    return all(len(set(x.values())) == 5 and None not in x.values() for x in c.values())


def reglages(texte):
    return {l.split("|")[1].strip(): tuple(int(x) for x in l.split("|")[9:13]) for l in texte.splitlines()
            if l.startswith("| ") and l.count("|") == 13 and not l.startswith("| Joueur")}


def cas():
    d = donnees()
    ref = d["preset"]["cinq"]
    c, ch = pl.composer(d, CFG)
    code, texte = fl.generer(d, CFG)
    yield "reposés : cinq du preset recopié, aucun changement", c == ref and ch == []
    yield "fiche générée, cinq du preset à l'écran 1", code == 0 and cinq_de(texte)["Q1"] == A and cinq_de(texte)["Q2"] == B, texte[:200]
    yield "48 min gardées", minutes(c, "Bonnet") == 48 and "| Bonnet | SG | SG | SG | SG | SG | SG | 48 | 5 | 5 | 5 | 3 |" in texte
    yield "réglages du preset", all(v == REG.get(n, (3, 3, 3, 3)) for n, v in reglages(texte).items()) and len(reglages(texte)) == len(d["joueurs"])
    yield "« preset tel quel » dit en tête", "tel quel" in texte.split("## À saisir")[0]
    # 28/12 (utilisateur) : le preset est gardé ; un joueur à plus de 36 min est dit en tête, avec le coût estimé et le meilleur remplaçant
    tete36 = texte.split("## À saisir")[0]
    l36 = next((l for l in tete36.splitlines() if "Plus de 36 min" in l), "")
    yield "36 min : dit en tête, avant la ligne du preset", l36 != "" and tete36.index(l36) < tete36.index("Preset « League Tactic »"), tete36
    yield "36 min : les deux joueurs à 48 min nommés, aucun autre", "Bonnet 48 min" in l36 and "Gimenez 48 min" in l36 and "Richard" not in l36, l36
    yield "36 min : coût estimé = −2,62 par joueur (IC −3,63 ; −1,58) × 2 = −5,24 [−7,26 ; −3,16], version du moteur de l'étude citée", \
        "−5,24" in l36 and "−7,26" in l36 and "−3,16" in l36 and "−2,62" in l36 and "v4 ligue" in l36 and "02/12" in l36, l36
    fit_ = d["fit"]
    l_rempl = next((l for l in tete36.splitlines() if l.startswith("Meilleur remplaçant")), "")
    yield "36 min : meilleur remplaçant de chaque joueur, avec son fit, le quart et la perte", \
        l_rempl.startswith("Meilleur remplaçant : Bonnet → ") and "Gimenez → " in l_rempl and "perte" in l_rempl and "fit" in l_rempl, l_rempl
    m_ = re.search(r"Bonnet → (\S+) \(SG, (Q\d) : fit ([\d,]+) au lieu de ([\d,]+), (perte|gain) ([\d,]+)\)", l_rempl)
    if m_:  # calcul indépendant : meilleur fit au SG parmi ceux qui ne sont pas dans le quart (grand assez, reposé, valide)
        rep, q = m_.group(1), m_.group(2)
        eligibles = [n for n in fit_ if n not in ref[q].values() and fit_[n]["SG"]["height_eff"] >= 95]
        meilleur = max(fit_[n]["SG"]["fit_with_form"] for n in eligibles)
        yield "36 min : remplaçant de Bonnet = meilleur fit au SG hors du quart (calcul indépendant)", \
            rep in eligibles and abs(fit_[rep]["SG"]["fit_with_form"] - meilleur) < 1e-9, (rep, q, meilleur)
        perte = round(fit_["Bonnet"]["SG"]["fit_with_form"] - meilleur, 1)
        yield "36 min : perte de fit = fit de Bonnet − fit du remplaçant (« gain » si le remplaçant fait mieux)", \
            (m_.group(5), m_.group(6)) == (("perte" if perte >= 0 else "gain"), str(abs(perte)).replace(".", ",")), (m_.group(5, 6), perte)
    else:
        yield "36 min : format « Bonnet → X (SG, Qn : fit a au lieu de b, perte c) »", False, l_rempl
    yield "36 min : minutes jamais changées sans accord (cinq du preset, 48 min gardées)", c == ref and minutes(c, "Bonnet") == 48 and minutes(c, "Gimenez") == 48
    yield "36 min : aucune ligne si personne ne dépasse 36 min", "Plus de 36 min" not in fl.generer(donnees({"Bonnet": 26.0, "Gimenez": 26.0}), CFG)[1], ""
    yield "l'écran 3 suit l'adversaire", "- [ ] Intense (4) : Desmet (SF) seul ; Normal (3) pour les autres" in bloc(texte, "## Après sauvegarde, vérifie")
    yield "forme de fiche", qfb.controle_forme_fiche(texte) == [], qfb.controle_forme_fiche(texte)
    ecarts = vf.verifier(texte, donnees_validateur(d), REGLES)
    yield "validateur sans écart à 48 min", not ecarts, ecarts[:3]
    yield "plus de limite à 36 min ni de jeunes imposés dans le texte", "à plus de 36 min" not in texte and "un jeune entre en" not in texte
    yield "déterministe, données intactes", fl.generer(copy.deepcopy(d), CFG) == (code, texte) and d["preset"]["cinq"] == preset()["cinq"]

    f = donnees({"Bonnet": 26.0, "Lefebvre": 26.0})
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
    yield "fatigue à 22 : pas de changement", pl.composer(donnees({"Bonnet": 22.0}), CFG)[1] == []
    u = donnees({"Bonnet": 26.0})
    next(j for j in u["joueurs"] if j["nom"] == "Bonnet")["releve"] = None
    yield "fatigue inconnue : pas de changement", pl.composer(u, CFG)[1] == []
    seul = donnees({"Legrand": 30.0})
    seul["preset"]["cinq"]["Q4"]["PF"] = "Lefebvre"
    yield "un seul quart : gardé, jamais 0 minute", minutes(pl.composer(seul, CFG)[0], "Legrand") == 12
    tous = donnees({j["nom"]: 30.0 for j in d["joueurs"]})
    c, ch = pl.composer(tous, CFG)
    yield "personne de reposé : le preset reste", c == ref and all("aucun remplaçant reposé" in x for x in ch) and ch, ch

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
    code, texte = fl.generer(donnees(kind="coupe"), CFG)
    yield "coupe : même preset, à choisir à l'écran", code == 0 and cinq_de(texte)["Q2"] == B and "choisis « League Tactic »" in texte.split("## À saisir")[0]
    yield "coupe : réglages du preset, pas d'agressivité 5", all(v[3] == 3 for v in reglages(texte).values())

    # 26/12 (utilisateur : « Remettre le focus ») : adversaire qui freine les marqueurs plus que la ligue → leurre et relais
    def freine(ic=(-12.4, -3.7), **k):
        d = donnees(**k)
        d["neutralisation"] = {"indice": {"equipe": "BC Gelrode", "n": 15, "moyenne": -7.8, "ic": ic, "exclus": 0, "details": []},
                               "temoin": {"n": 1048, "moyenne": -2.4, "ic": (-3.0, -1.8), "exclus": 0}}
        return d

    tete = lambda x: x.split("## À saisir")[0]  # noqa: E731
    code, texte = fl.generer(freine(), CFG)
    r = reglages(texte)
    yield "freine : Bonnet leurre (3, 3), son tir et son agressivité gardés", r["Bonnet"] == (3, 3, 5, 3), r["Bonnet"]
    yield "freine : relais par quart, Lefebvre (Q1, Q3) et Legrand (Q2, Q4) à 5", r["Lefebvre"] == (5, 5, 1, 3) and r["Legrand"] == (5, 5, 1, 3), r
    yield "freine : les autres gardent le preset", all(r[n] == REG[n] for n in REG if n not in ("Bonnet", "Lefebvre", "Legrand"))
    yield "freine : cinq du preset gardé", cinq_de(texte)["Q1"] == A and cinq_de(texte)["Q2"] == B
    yield "freine : changement et raison en tête", ("tel quel" not in tete(texte) and "Bonnet 3 (leurre)" in tete(texte)
                                                  and "Lefebvre 5 (Q1, Q3)" in tete(texte) and "Legrand 5 (Q2, Q4)" in tete(texte)
                                                  and "−7,8" in tete(texte) and "−2,4" in tete(texte)), tete(texte)
    ecarts = vf.verifier(texte, donnees_validateur(freine()), REGLES)
    yield "freine : fiche valide et conforme", code == 0 and not ecarts and qfb.controle_forme_fiche(texte) == [], ecarts[:3]
    texte = fl.generer(freine(ic=(-9.0, -1.0)), CFG)[1]
    yield "indistinct de la ligue : preset gardé, risque écrit en tête", (reglages(texte)["Bonnet"] == (5, 5, 5, 3) and "tel quel" in tete(texte)
                                                                        and "Focus adverse" in tete(texte) and "Bonnet" in tete(texte)), tete(texte)
    x = donnees()
    x["neutralisation"] = {"indice": {"equipe": "X", "n": 0, "moyenne": None, "ic": None, "exclus": 0, "details": []},
                           "temoin": {"n": 1048, "moyenne": -2.4, "ic": (-3.0, -1.8), "exclus": 0}}
    texte = fl.generer(x, CFG)[1]
    yield "0 match : inconnu, preset gardé", reglages(texte)["Bonnet"] == (5, 5, 5, 3) and "inconnu" in tete(texte), tete(texte)
    x["neutralisation"] = None
    yield "indice absent : fiche générée quand même", fl.generer(x, CFG)[0] == 0
    x = freine()
    x["preset"]["cinq"]["Q2"]["PF"] = x["preset"]["cinq"]["Q4"]["PF"] = "Lefebvre"
    x["preset"]["cinq"]["Q1"]["PF"], x["preset"]["cinq"]["Q1"]["SF"] = "Legrand", "Lefebvre"
    r = reglages(fl.generer(x, CFG)[1])
    yield "un seul relais s'il joue tous les quarts du leurre", r["Lefebvre"][:2] == (5, 5) and r["Legrand"] == REG["Legrand"], r

    # plan du jour : la fiche partie du preset n'est pas dite fautive à 48 min ni à plus de 22 de fatigue
    joueurs = [{"nom": "Bonnet", "minutes": 48}]
    ev = {"type": "match", "genre": "ligue", "adversaire": "X", "coup_envoi": None, "jour": None,
          "fiche": {"adversaire": "X", "joueurs": joueurs}}
    cfg = {"matchs": {"ligue": {"controle_fatigue": True}}, "minutes_max": 36, "fatigue_signal": 22}
    reel = {"fatigue": {"Thibault Bonnet": 30.0}, "seuil_fatigue": 20}
    yield "plan : fiche d'avant toujours contrôlée", len(ej.appliquer_controles(ev, reel, cfg)["fiche"]["defauts"]) == 2
    ev["fiche"]["preset"] = True
    yield "plan : fiche partie du preset, aucun défaut", ej.appliquer_controles(ev, reel, cfg)["fiche"]["defauts"] == []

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

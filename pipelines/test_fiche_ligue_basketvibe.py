"""Tests de pipelines/fiche_ligue_basketvibe.py (étape 1c) : rejeu des fixtures figées, contrôle de forme, validateur, contraintes.

  python -I pipelines/test_fiche_ligue_basketvibe.py
"""
import copy
import json
import sys
from pathlib import Path

ICI = Path(__file__).resolve().parent
sys.path.insert(0, str(ICI))
import fiche_ligue_basketvibe as fl  # noqa: E402
import que_faire_blocs as qfb  # noqa: E402
import valider_fiche_basketvibe as vf  # noqa: E402
import volume_tirs_basketvibe as vt  # noqa: E402

DOSSIER = ICI / "jeu_essai" / "fiche_ligue"
CFG = fl.charger_config()
REGLES = vf.charger_regles()
R = CFG["tactique"]
CAS = ["zirmunai-25-11-2026-11-25-1100", "chara-legends-28-11-2026-11-27-2000", "eindhoven-wizards-30-11-2026-11-30-1521",
       "povoa-riptide-02-12-2026-11-30-2131", "povoa-riptide-02-12-2026-12-01-1917", "bc-gelrode-09-12-2026-12-09-1113"]


def charger(cas):
    return json.loads((DOSSIER / f"{cas}.json").read_text(encoding="utf-8"))


def donnees_validateur(d):
    """Données du validateur construites depuis la fixture (sans base) : fatigue au relevé connu, taille, parts de tirs."""
    js = []
    for j in fl.fa.ordre_ecran(d["joueurs"]):
        connu = j.get("releve") and j["releve"] <= d["maintenant"] and j.get("fatigue") is not None
        js.append({"nom": j["nom"], "poste": j["poste"], "fatigue": j["fatigue"] if connu else None,
                   "jour_releve": j["releve"][:10] if connu else None, "blesse_jusqu_au": j.get("blesse_jusqu_au")})
    he = {n: {s: v["height_eff"] for s, v in f.items()} for n, f in d["fit"].items()}
    return {"genre": d["match"]["kind"], "date_match": d["match"]["day"][:10], "joueurs": js, "height_eff": he,
            "adversaires": [{"nom": a["nom"], "poste": a["poste"], "part_tirs": fl.parts_tirs(d, CFG)[a["nom"]]} for a in d["apercu"]],
            "test_attendu": None, "autres_fiches": []}


def cinq_de(texte):
    lignes = [l for l in texte.splitlines() if l.startswith("| Q") or l.startswith("| Prol.")]
    return {l.split("|")[1].strip(): [c.strip() for c in l.split("|")[2:7]] for l in lignes[:5]}


def cas_fixtures():
    for cas in CAS:
        d = charger(cas)
        code, texte = fl.generer(d, CFG)
        if cas == "povoa-riptide-02-12-2026-11-30-2131":
            yield f"{cas} : porte (2 jours avant le match)", code == fl.PORTE and texte.startswith("Étape 0 : reviens le 01/12")
            continue
        yield f"{cas} : fiche générée", code == 0
        yield f"{cas} : identique au rendu figé", texte == (DOSSIER / f"{cas}.md").read_text(encoding="utf-8")
        yield f"{cas} : forme R-10 (controle_forme_fiche)", qfb.controle_forme_fiche(texte) == []
        ecarts = vf.verifier(texte, donnees_validateur(d), REGLES)
        yield f"{cas} : validateur sans écart ({ecarts[:2]})", not ecarts
        yield f"{cas} : déterministe", fl.generer(copy.deepcopy(d), CFG) == (code, texte)
        c = cinq_de(texte)
        yield f"{cas} : 5 joueurs différents par quart", all(len(set(v)) == 5 for v in c.values())
        mins = {}
        for q in R["quarts"]:
            for n in c[q]:
                mins[n] = mins.get(n, 0) + R["minutes_par_quart"]
        yield f"{cas} : 36 min au plus, total 240", max(mins.values()) <= 36 and sum(mins.values()) == 240
        yield f"{cas} : height_eff ≥ 95 partout", all(d["fit"][n][s]["height_eff"] >= 95 for q, v in c.items()
                                                       for s, n in zip(fl.POSTES, v))


def cas_contraintes():
    d = charger("eindhoven-wizards-30-11-2026-11-30-1521")
    base = fl.composer(d, CFG)
    star = base["Q1"]["PG"]
    # Blessé : hors de la fiche.
    b = copy.deepcopy(d)
    next(j for j in b["joueurs"] if j["nom"] == star)["blesse_jusqu_au"] = "2026-12-31"
    yield "blessé hors du cinq", all(star not in q.values() for q in fl.composer(b, CFG).values())
    # Fatigue estimée > 22 : hors du cinq ; relevé postérieur à la génération : inconnue (pas d'exclusion).
    f = copy.deepcopy(d)
    j = next(j for j in f["joueurs"] if j["nom"] == star)
    j.update(fatigue=40.0, releve=f["maintenant"][:10] + "T08:00")
    yield "fatigue estimée > 22 hors du cinq", all(star not in q.values() for q in fl.composer(f, CFG).values())
    j["releve"] = f["match"]["day"][:10] + "T23:00"
    yield "relevé après la génération : fatigue inconnue", fl.fatigue_estimee(j, f, R["fatigue"]) is None
    j["releve"] = f["maintenant"][:10] + "T08:00"
    yield "estimation chiffrée", fl.fatigue_estimee(j, f, R["fatigue"]) == 40.0
    # Écran 3 : Intense sur le plus gros volume seul, aucun Light ; parts inconnues : Normal pour tous.
    foc = fl.focus_adverses(d, CFG)
    top = max((a for a in d["apercu"] if a.get("part_tirs") is not None), key=lambda a: a["part_tirs"], default=None)
    yield "Intense sur le plus gros volume seul", top is None or ([n for n, (v, _) in foc.items() if v == 4] == [top["nom"]])
    yield "aucun Light", all(v >= 3 for v, _ in foc.values())
    u = copy.deepcopy(d)
    u["tirs"] = []
    for a in u["apercu"]:
        a["part_tirs"] = None
    yield "parts inconnues : Normal pour tous", all(v == 3 for v, _ in fl.focus_adverses(u, CFG).values())
    # Porte : aperçu absent → Étape 0.
    p = copy.deepcopy(d)
    for o in p["officiels"]:
        if o["fixture_id"] == p["match"]["fixture_id"]:
            o["apercu"] = None
    code, texte = fl.generer(p, CFG)
    yield "aperçu absent : Étape 0", code == fl.PORTE and texte.startswith("Étape 0")
    r = copy.deepcopy(d)
    r["roster_capture"] = None
    yield "Roster absent : Étape 0", fl.generer(r, CFG)[0] == fl.PORTE


def cas_jeunes():
    """Règle des jeunes en ligue (décision de l'utilisateur du 03/12)."""
    J = CFG["fiche"]["jeunes_ligue"]
    for cas in ["chara-legends-28-11-2026-11-27-2000", "eindhoven-wizards-30-11-2026-11-30-1521", "povoa-riptide-02-12-2026-12-01-1917"]:
        d = charger(cas)
        cinq, ref, info = fl.plan(d, CFG)
        jn = {j["nom"] for j in d["joueurs"] if fl.est_jeune(j, CFG)}
        hors = [q for q in cinq if q not in J["quarts"]]
        yield f"{cas} : Q1, Q4, prolongation = meilleur fit", all(cinq[q] == ref[q] for q in hors)
        yield f"{cas} : {J['max_par_quart']} jeunes au plus en Q2/Q3", all(sum(n in jn for n in cinq[q].values()) <= J["max_par_quart"]
                                                                          for q in J["quarts"])
        yield f"{cas} : perte de fit ≤ {J['perte_fit_max']} par quart", all(
            fl.somme_fit(ref, d["fit"], [q]) - fl.somme_fit(cinq, d["fit"], [q]) <= J["perte_fit_max"] + 1e-9 for q in J["quarts"])
        yield f"{cas} : plus de minutes de jeunes qu'au meilleur fit", fl.minutes_jeunes(cinq, d, CFG) > fl.minutes_jeunes(ref, d, CFG)
        texte = fl.generer(d, CFG)[1]
        yield f"{cas} : annexe jeunes et fenêtre de tirs", all(x in texte for x in (
            "Minutes de jeunes (Q1-Q4)", "bonus attendu", "perdu", "matchs utilisés"))
    d = charger("eindhoven-wizards-30-11-2026-11-30-1521")
    c = copy.deepcopy(d)
    c["match"]["kind"] = "coupe"
    cinq, ref, _ = fl.plan(c, CFG)
    yield "coupe : meilleur fit, règle des jeunes non appliquée", cinq == ref
    a = copy.deepcopy(d)
    for j in a["joueurs"]:
        j["academie"] = False
    cinq, ref, _ = fl.plan(a, CFG)
    yield "academy_junior faux : pas de jeune", cinq == ref and fl.minutes_jeunes(cinq, a, CFG) == 0
    z = copy.deepcopy(CFG)
    z["fiche"]["jeunes_ligue"]["perte_fit_max"] = 0
    cinq, ref, _ = fl.plan(d, z)
    yield "seuil 0 : aucune perte de fit", fl.somme_fit(cinq, d["fit"], R["quarts"]) == fl.somme_fit(ref, d["fit"], R["quarts"])


def cas_tirs():
    """Cible de l'Intense : part de tirs moyenne sur la saison (consigne du 03/12)."""
    d = charger("eindhoven-wizards-30-11-2026-11-30-1521")
    a, b, c = [x["nom"] for x in d["apercu"][:3]]

    def avec(matchs):
        t = copy.deepcopy(d)
        t["tirs"] = [{"jour": f"2026-11-{29 - i:02d}", "contre": f"Club {i}", "fga": f} for i, f in enumerate(matchs)]
        return t

    # a domine le dernier match, b domine la saison : la saison l'emporte (≥ 5 matchs).
    serie = [{a: 30, b: 10, c: 10}] + [{a: 5, b: 30, c: 15}] * 5
    t = avec(serie)
    f = fl.fenetre_tirs(t, CFG)
    yield "≥ 5 matchs : fenêtre saison", f["mode"] == "saison" and len(f["matchs"]) == 6
    yield "≥ 5 matchs : Intense sur le plus gros volume moyen", [n for n, (v, _) in fl.focus_adverses(t, CFG).items() if v == 4] == [b]
    pb = round((20.0 + 5 * 60.0) / 6, 1)
    yield f"part moyenne de {b} = {pb}", f["parts"][b] == (pb, 6)
    texte = fl.generer(t, CFG)[1]
    yield "annexe : fenêtre, nombre de matchs, candidats", all(x in texte for x in (
        "fenêtre : derniers matchs officiels en base", "saison précédente comprise", "matchs utilisés : 6", f"{b} {str(pb).replace('.', ',')} % (6 matchs)", "Candidats"))
    yield "annexe : source étude 02/12", "étude du Match Engine du 02/12" in texte
    # Moyenne sur les matchs joués : absent d'un match = non compté.
    t = avec([{a: 10, b: 10}, {a: 10, c: 10}] + [{a: 10, b: 10, c: 10}] * 3)
    yield "moyenne sur les matchs joués", fl.fenetre_tirs(t, CFG)["parts"][b] == (round((50 + 3 * 100 / 3) / 4, 1), 4)
    # 3 ou 4 matchs : saison, annexe « effectif faible ».
    t = avec(serie[:4])
    f = fl.fenetre_tirs(t, CFG)
    yield "4 matchs : saison, annexe effectif faible", (f["mode"] == "saison" and len(f["matchs"]) == 4
                                                        and "(4 matchs, **effectif faible**)" in fl.generer(t, CFG)[1])
    yield "3 matchs : candidat, effectif faible", "(3 matchs, **effectif faible**)" in fl.generer(avec(serie[:3]), CFG)[1]
    # Joueur à moins de 3 matchs joués : écarté même avec la plus grosse part.
    t = avec([{a: 40, b: 5, c: 5}] + [{b: 30, c: 15}] * 5)
    yield "1 match joué : écarté de l'Intense", [n for n, (v, _) in fl.focus_adverses(t, CFG).items() if v == 4] == [b]
    yield "1 match joué : listé parmi les écartés de l'Intense", f"derniers matchs de leur équipe ; source : L-043" in fl.generer(t, CFG)[1] \
        and f"{a} (1 sur 3)" in fl.generer(t, CFG)[1]
    # Disponibilité (03/12, J13 Huisman) : 2 des 3 derniers matchs joués, sinon écarté même avec la plus grosse part de saison.
    t = avec([{b: 10, c: 10}, {b: 10, c: 10}] + [{a: 40, b: 5, c: 5}] * 5)
    yield "gros volume absent de 2 des 3 derniers : écarté, signalé", (
        [n for n, (v, _) in fl.focus_adverses(t, CFG).items() if v == 4] == [b] and f"{a} (1 sur 3)" in fl.generer(t, CFG)[1])
    t = avec([{b: 10, c: 10}, {a: 40, b: 5, c: 5}] + [{a: 40, b: 5, c: 5}] * 5)
    yield "2 des 3 derniers joués : candidat", [n for n, (v, _) in fl.focus_adverses(t, CFG).items() if v == 4] == [a]
    e = json.loads((ICI / "jeu_essai" / "fiche_ligue" / "eindhoven-wizards-30-11-2026-11-30-1521.json").read_text(encoding="utf-8"))
    yield "J13 : Huisman écarté (1 des 3 derniers matchs)", fl.indisponibles(e, CFG).get("Huisman") == (1, 3)
    z = json.loads((ICI / "jeu_essai" / "fiche_ligue" / "zirmunai-25-11-2026-11-25-1100.json").read_text(encoding="utf-8"))
    yield "J11 : Kavaliauskas écarté, Intense sur Aleksandravičius", (fl.indisponibles(z, CFG).get("Kavaliauskas") == (1, 3)
                                                                      and fl.focus_adverses(z, CFG)["Aleksandravičius"][0] == 4)
    # < 3 matchs : dernier match seul, signalé.
    t = avec(serie[:2])
    f = fl.fenetre_tirs(t, CFG)
    yield "2 matchs : dernier match seul", f["mode"] == "dernier" and len(f["matchs"]) == 1
    yield "2 matchs : Intense sur le volume du dernier", [n for n, (v, _) in fl.focus_adverses(t, CFG).items() if v == 4] == [a]
    yield "2 matchs : signalé", "dernier match seul" in fl.generer(t, CFG)[1]
    # Aucun match : Normal pour tous.
    t = avec([])
    yield "aucun match : Normal pour tous", all(v == 3 for v, _ in fl.focus_adverses(t, CFG).values())
    yield "aucun match : annexe inconnu", "parts inconnues" in fl.generer(t, CFG)[1]
    # Match sans tir enregistré (total 0) : ignoré.
    yield "match à 0 tir ignoré", fl.fenetre_tirs(avec([{a: 0, b: 0}] + serie[1:]), CFG)["n"] == 5


def cas_volume_commun():
    """Étape 1d-i : le validateur et le générateur donnent la même cible « plus gros volume de tirs » (même module, mêmes seuils)."""
    yield "seuils communs", vt.charger_fenetre() == CFG["fiche"]["intense"]["fenetre"]
    for cas in CAS:
        d = charger(cas)
        if "tirs" not in d:
            continue
        noms = [a["nom"] for a in d["apercu"]]
        gen = [n for n, (v, _) in fl.focus_adverses(d, CFG).items() if v == CFG["fiche"]["intense"]["niveau"]]
        val = vf.parts_adverses(d["tirs"], noms)
        yield f"{cas} : même cible", gen == ([vt.cible(val, fl.fa._cle_tri)] if vt.cible(val) else [])
        yield f"{cas} : mêmes parts", val == fl.parts_tirs(d, CFG)
        # Validateur : la règle « pas de Light sur les plus gros volumes » regarde les mêmes joueurs que l'Intense du générateur.
        top = sorted((n for n in noms if val[n] is not None), key=lambda n: (-val[n], fl.fa._cle_tri(n)))[:REGLES["light"]["plus_gros_volumes"]]
        yield f"{cas} : cible dans les gros volumes du validateur", not gen or gen[0] in top


def bloc(texte, titre):
    """Lignes d'un bloc « ## titre » jusqu'au titre suivant."""
    L = texte.splitlines()
    i = L.index(titre)
    return [l for l in L[i + 1:next(k for k in range(i + 1, len(L)) if L[k].startswith("#") or L[k] == "---")] if l]


def cas_verif_et_jeunes():
    """09/12 (utilisateur) : le bloc « Après sauvegarde, vérifie » donne le meneur de chaque quart, les zones autres que Middle et la
    cible de l'Intense ; le bloc jeunes ne montre plus « perdu -1,0 » : quand Q2 et Q3 s'échangent des joueurs, la perte par quart
    est signée (gagné / perdu) et la perte de Q2 + Q3 est donnée. Données réelles figées : BC Gelrode, 09/12 11:13."""
    d = charger("bc-gelrode-09-12-2026-12-09-1113")
    code, texte = fl.generer(d, CFG)
    v = bloc(texte, "## Après sauvegarde, vérifie")
    yield "Gelrode : 5 lignes de vérification au plus", code == 0 and 0 < len(v) <= 5 and all(l.startswith("- [ ] ") for l in v)
    yield "Gelrode : meneur de chaque quart", "- [ ] Meneur (PG) : Q1 Boyer, Q2 Richard, Q3 Richard, Q4 Boyer, Prol. Richard" in v
    yield "Gelrode : zones autres que Middle", "- [ ] Zones autres que Middle : Franqui Perimeter (1), Bernard Perimeter (1), Claessens Perimeter (1), Desmet Perimeter (1), DeWinter Perimeter (1), Leclercq Perimeter (1), Renard Perimeter (1) ; Middle (3) pour les autres" in v
    yield "Gelrode : cible de l'Intense", "- [ ] Intense (4) : Desmet (SF) seul ; Normal (3) pour les autres" in v
    j = bloc(texte, "### Jeunes de l'académie (21 ans ou moins, `silver.bv_players.academy_junior`)")
    # Preuve : réf. Q2 = Richard 57,8 + Bourdon 55,1 + Legrand 52,4 + Lefebvre 63,9 + Fournier 58,7 = 287,9 ;
    # retenu Q2 = Richard 57,8 + Bourdon 55,1 + Fournier (SF) 56,8 + Bernard (PF) 53,3 + Lefebvre (C) 63,9 = 286,9 ;
    # réf. Q3 = 286,9 (Fournier SF, Bernard C) ; retenu Q3 = 287,9 (Legrand SF, Fournier C) : Q2 et Q3 échangés, total 574,8 des deux côtés.
    yield "Gelrode : Q2 perdu 1,0", "- Q2 : Bernard, Bourdon — fit 286,9 contre 287,9 dans la référence, perdu 1,0." in j, j
    yield "Gelrode : Q3 gagné 1,0, jamais « perdu -1,0 »", ("- Q3 : Bourdon — fit 287,9 contre 286,9 dans la référence, gagné 1,0." in j
                                                         and "perdu -" not in texte), j
    yield "Gelrode : perte de Q2 + Q3", any(l.startswith("- Q2 + Q3 : fit 574,8 contre 574,8 dans la référence, perte 0,0") for l in j), j
    # Sans Intense ni zone hors Middle : lignes explicites.
    t = copy.deepcopy(d)
    t["tirs"], t["zones"] = [], {}
    v2 = bloc(fl.generer(t, CFG)[1], "## Après sauvegarde, vérifie")
    yield "sans Intense : « aucun »", "- [ ] Intense : aucun ; Normal (3) pour tous" in v2, v2
    yield "sans zone hors Middle : Middle pour tous", "- [ ] Zones : Middle (3) pour tous" in v2, v2


def cas_zone_pas_assez_de_tirs():
    """28/12 (utilisateur) : « pas assez de tirs » écrit quand Middle est mis par défaut (moins de fga_min tirs), jamais sinon.
    Données réelles figées : BC Gelrode, 09/12 11:13 ; un adversaire ramené à 5 tirs, un autre à 200 tirs dont 40 % à 3 points."""
    d = charger("bc-gelrode-09-12-2026-12-09-1113")
    fga_min = int(CFG["reglages"]["zone"]["fga_min"]) if "reglages" in CFG else 20
    a, b = d["apercu"][0]["nom"], d["apercu"][1]["nom"]
    t = copy.deepcopy(d)
    t["zones"][a] = [5, 2]
    t["zones"][b] = [200, 90]
    texte = fl.generer(t, CFG)[1]
    la = next(l for l in texte.splitlines() if l.startswith(f"- {a} : tirs à 3"))
    lb = next(l for l in texte.splitlines() if l.startswith(f"- {b} : tirs à 3"))
    yield "5 tirs (< fga_min) : « pas assez de tirs » → Middle", "pas assez de tirs" in la and la.endswith("→ Middle"), la
    yield "200 tirs : pas de « pas assez de tirs »", "pas assez de tirs" not in lb, lb
    t["zones"] = {}
    texte0 = fl.generer(t, CFG)[1]
    l0 = next(l for l in texte0.splitlines() if l.startswith(f"- {a} : tirs à 3"))
    yield f"aucun tir connu (0 < {fga_min}) : « pas assez de tirs »", "pas assez de tirs" in l0, l0


def cas_barre_adversaire():
    """18/12 (fiche NEC | Ascendant du 19/12 refusée) : barre « | » dans le nom de l'adversaire et d'un joueur adverse, en ligue
    et en coupe : échappée (\\|) dans les tableaux ; le validateur relit les noms entiers et accepte la fiche."""
    for kind in ("ligue", "coupe"):
        d = charger("eindhoven-wizards-30-11-2026-11-30-1521")
        d["match"]["kind"], d["match"]["opponent"] = kind, "NEC | Ascendant"
        d["apercu"][0]["nom"] = "Bez | Jak"
        code, texte = fl.generer(d, CFG)
        yield f"barre {kind} : fiche générée", code == 0, texte[:200]
        yield f"barre {kind} : nom échappé dans l'Écran 3", "| Bez \\| Jak | PG |" in texte
        e3 = vf.va.lire_fiche(texte, vf.ECRANS)["ecran3"]
        yield f"barre {kind} : Écran 3 relu", (e3[0]["Adversaire"], e3[0]["Poste"], vf._zone(e3[0]["Zone"])) == ("Bez | Jak", "PG", "Middle"), e3[:1]
        ecarts = vf.verifier(texte, donnees_validateur(d), REGLES)
        yield f"barre {kind} : validateur sans écart", not ecarts, ecarts[:3]
        yield f"barre {kind} : forme", qfb.controle_forme_fiche(texte) == []


def main():
    ok = ko = 0
    for gen in (cas_fixtures, cas_contraintes, cas_jeunes, cas_tirs, cas_volume_commun, cas_verif_et_jeunes, cas_zone_pas_assez_de_tirs, cas_barre_adversaire):
        for nom, res, *detail in gen():
            ok, ko = ok + bool(res), ko + (not res)
            if not res:
                print("ÉCHEC", nom, *detail)
    print(f"{ok}/{ok + ko}")
    return 1 if ko else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())

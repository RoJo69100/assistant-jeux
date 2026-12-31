"""Échange pour un joueur visé : simulation contre nos choix de draft (hors ligne). python -I pipelines/test_echange_hockeynation.py"""
import datetime as dt
import json
import re
import sys
import tempfile
import time
from pathlib import Path

ICI = Path(__file__).resolve().parent
sys.path.insert(0, str(ICI))
import echange_hockeynation as ec  # noqa: E402
import projection_hockeynation as ph  # noqa: E402

R = ph.reglages()
JOUR = dt.date(2026, 12, 30)
CHOIX = [{"tour": t, "rang": r, "ligue": "L"} for t, r in ((1, 2), (2, 22), (3, 42), (4, 62), (5, 82))]
CIBLE = {"nom": "Þórsson", "tour_demande": 1, "depuis": "2026-12-29",
         "fiche": {"poste": "LD", "age": 18, "note": 56, "pot_min": 59, "pot_max": 77, "comp": {"DEF": 10, "SKA": 2}, "plafonnees": 4, "jour": "2026-12-29"}}
essai = json.loads((ICI / "jeu_essai/hn_draft_s27.json").read_text(encoding="utf-8"))["entrees"]["classes"]["a40e48a8-43b5-47a4-8333-5c9218a3abec"]


def classe(actuelle=False, plus=0, garder=lambda rang: True):
    """Vraie classe de la saison 27 (22/12) : potentiels lus, note estimée à 5 points sous le potentiel min (écart moyen de nos moins de 19 ans)."""
    return [{"actuelle": actuelle, "rang": x[0], "nom": x[1], "poste": x[2], "age": 17, "note": x[4] - 5 + plus, "pot_min": x[4] + plus, "pot_max": min(x[5], 100) + plus,
             "vues": 9, "rapports": 3, "a_nous": False, "ligue": "L"} for x in essai if x[4] is not None and x[5] > x[4] and garder(x[0])]


def jr(nom, poste, age, note, pot, eq="PRO"):
    return {"nom": nom, "equipe": eq, "age": age, "poste": poste, "postes": [poste], "note": note, "pot_max": pot, "fin_de_contrat": False}


JOUEURS = [jr("Rudolf Koukal", "LD", 23, 63, 79), jr("Leo Busch", "LD", 26, 61, 61, "FRM"), jr("Rafael von Arx", "LD", 24, 58, 60, "FRM"),
           jr("Fabio Krenn", "LD", 20, 47, 53, "U21"), jr("Phil Garcia", "LD", 18, 42, 93, "U21")]
JOUEURS += [jr(f"{p}{i}", p, 23, 72, 80) for p, q in ph.QUOTA.items() if p != "LD" for i in range(q)]
ANNEES = [ph.annee(JOUEURS, n, R) for n in range(R["saisons"] + 1)]


def etude(cible=CIBLE, cl=None, choix=CHOIX, lus=None):
    return ec.etudier(cible, lus, classe() if cl is None else cl, choix, JOUEURS, ANNEES, R)


def simulation():
    e = etude()
    par = {x["rang"]: x for x in e["choix"]}
    yield "même données, même réponse", etude() == e
    yield "Þórsson dans 3 saisons : entre sa note et son potentiel max", 59 < e["note"] < 63
    yield "n° 2 : le joueur pris vaut autant ou mieux, on ne le donne pas", not par[2]["donner"] and par[2]["chance"] < 0.55
    yield "n° 22 et au-delà : Þórsson vaut mieux", all(par[r]["donner"] for r in (22, 42, 62, 82))
    yield "meilleur choix à donner : le 2e tour, ouverture au 3e", (e["au_plus"]["rang"], e["proposer"]["rang"]) == (22, 42)
    yield "postes manquants : il entre en PRO bien plus souvent que le joueur d'un 2e tour", e["entre_pro"] > par[22]["entre_pro"] + 0.2
    fort = etude(cl=classe(plus=12))
    yield "classe bien plus forte : on donne moins", fort["au_plus"] is None or fort["au_plus"]["rang"] > 22
    faible = etude({**CIBLE, "fiche": {**CIBLE["fiche"], "note": 40, "pot_min": 41, "pot_max": 45}})
    yield "joueur faible : aucun choix", faible["au_plus"] is None and faible["proposer"] is None
    star = etude({**CIBLE, "fiche": {**CIBLE["fiche"], "note": 74, "pot_min": 78, "pot_max": 95}})
    yield "joueur très fort : même le 1er tour", star["au_plus"]["rang"] == 2
    sans = etude(choix=CHOIX[1:])
    yield "le tour demandé n'est plus à nous : dit", sans["demande"] is None
    yield "trop peu de joueurs connus : pas de chiffre", etude(cl=classe()[:2])["choix"] == []
    moitie = etude(cl=classe() + [{**x, "nom": x["nom"] + " b", "note": 30, "pot_min": 31, "pot_max": 40} for x in classe(True, garder=lambda r: r <= 40)])
    yield "classe de la saison connue à ce rang : elle seule compte", next(x for x in moitie["choix"] if x["rang"] == 2)["actuelle"] and \
        not next(x for x in moitie["choix"] if x["rang"] == 82)["actuelle"] and next(x for x in moitie["choix"] if x["rang"] == 2)["chance"] == 1
    debut = time.monotonic()
    etude()
    yield f"moins de 5 s ({time.monotonic() - debut:.1f} s)", time.monotonic() - debut < 5


def fiches():
    base = {"id": "1", "nom": "Þórsson", "prenom": "Jón", "age": 18, "note": 57, "postes": '["LD"]', "pot_min": 60, "pot_max": 75, "jour": "2026-12-30",
            "skills": '[{"id":"DEF","lvl":10,"max":true},{"id":"SKA","lvl":2},{"id":"END","lvl":7}]'}
    f = ec.fiche(CIBLE, [base])
    yield "fiche lue en base : elle remplace celle du fichier", (f["note"], f["pot_max"], f["comp"]["END"], f["plafonnees"], f["jour"]) == (57, 75, 7, 1, "2026-12-30")
    yield "homonyme d'un autre poste ou d'un autre âge : ignoré", ec.fiche(CIBLE, [{**base, "postes": '["G"]'}, {**base, "age": 30}])["note"] == 56
    yield "potentiel absent de la page : celui du fichier est gardé", ec.fiche(CIBLE, [{**base, "pot_max": None, "pot_min": None}])["pot_max"] == 77


def rendu():
    b = ec.bloc([CIBLE], [], classe(), CHOIX, JOUEURS, ANNEES, R, JOUR)
    t = "\n".join(b)
    lignes = [x for x in b if x.startswith("| Þórsson")]
    yield "une ligne par joueur visé, décision comprise", len(lignes) == 1 and "refuse, contre-propose" in lignes[0] and "3e tour (n° 42)" in lignes[0] and "2e tour (n° 22)" in lignes[0]
    yield "la demande de l'autre club est dite", "1er tour (n° 2)" in lignes[0]
    yield "arguments pour lui, chiffrés", "meilleur LD de l'U21 (56 contre 47)" in t and "défense 10" in t and "1er poste à renforcer (LD)" in t
    yield "arguments contre lui", "patinage 2" in t and "sous un titulaire PRO (70)" in t
    yield "ce qui ferait changer d'avis, vérifiable", "Change d'avis si" in t and "noté" in t.split("Change d'avis si")[1]
    yield "classe de la saison pas encore vue : dit, avec la page à exporter", "classe de la saison passée" in t and "Draft class" in t
    yield "aucune donnée de classe : la page à exporter, pas d'avis", "exporte Draft class" in "\n".join(ec.bloc([CIBLE], [], [], CHOIX, JOUEURS, ANNEES, R, JOUR))
    yield "lecture en échec : dit, la demande reste rappelée", "non lue à ce passage" in "\n".join(ec.bloc([CIBLE], None, None, CHOIX, JOUEURS, ANNEES, R, JOUR))
    yield "aucune cible : rien", ec.bloc([], [], classe(), CHOIX, JOUEURS, ANNEES, R, JOUR) == []
    yield "cible close : rien", ec.bloc([{**CIBLE, "statut": "clos"}], [], classe(), CHOIX, JOUEURS, ANNEES, R, JOUR) == []
    # 30/12 : « qu'est-ce qu'on pourrait négocier, quels postes nous manquent ? repond dans le que faire »
    vu = {**CIBLE, "statut": "repéré", "tour_demande": None}
    lignes = [x for x in ec.bloc([vu], [], classe(), CHOIX, JOUEURS, ANNEES, R, JOUR) if x.startswith("- ")]
    yield "repéré : postes à renforcer en première ligne", lignes[0].startswith("- Postes à renforcer") and "LD" in lignes[0]
    yield "repéré : une ligne avec le choix au plus", len(lignes) == 2 and "au plus ton 2e tour (n° 22)" in lignes[1] and "potentiel 59-77" in lignes[1]
    faible = {**vu, "fiche": {**CIBLE["fiche"], "note": 40, "pot_min": 41, "pot_max": 45}}
    yield "repéré sans choix à donner : dit", "aucun de tes choix" in "\n".join(ec.bloc([faible], [], classe(), CHOIX, JOUEURS, ANNEES, R, JOUR))
    star = {**CIBLE, "fiche": {**CIBLE["fiche"], "note": 74, "pot_min": 78, "pot_max": 95}}
    yield "demande juste : accepter", "| accepte |" in "\n".join(ec.bloc([star], [], classe(), CHOIX, JOUEURS, ANNEES, R, JOUR))
    yield "le fichier des joueurs visés se lit : une demande et une fiche (ou null, lue en base)", all(
        c["nom"] and (c.get("statut") == "repéré" or c.get("tour_demande") or c.get("statut") == "réponse attendue" and "demande" not in c  # demande faite, rien de dit par l autre club
        or {"postes", "equipe"} <= set(c["demande"])) and (c.get("fiche") is None or {"poste", "age", "note", "pot_min", "pot_max", "jour"} <= set(c["fiche"]))
        for c in ec.lire_cibles())
    yield "30/12 : ce qui ferait donner le choix demandé, en une phrase chiffrée", sum(x.startswith("Pour donner ton 1er tour (n° 2) contre Þórsson, il faudrait que") for x in b) == 1 \
        and "il en faut 55" in t
    yield "rien n'est annoncé comme décidé", "Rien n'est envoyé : c'est toi qui décides." in b and not re.search(r"échange (accepté|envoyé|conclu)", t)
    d = "\n".join(ec.detail(etude()))
    yield "détail : un choix par ligne", sum(x.startswith("| n° ") for x in d.splitlines()) == 5


# 30/12 : l'autre club demande un LW ou un RW de l'U21. Nos ailiers tels que relevés le 29/12 ; la fiche de Sveinbjörnsson est inventée pour l'essai.
def ailier(nom, postes, age, note, bas, haut):
    return {**jr(nom, postes[0], age, note, haut, "U21"), "postes": postes}, {"nom": nom, "echangeable": nom != "Kaneda", "pot_min": bas}


AILIERS = [ailier(*x) for x in (("Berge", ["LW"], 20, 51, 54, 80), ("van Hoorn", ["LW", "RW"], 18, 50, 51, 56), ("Přikryl", ["LW"], 19, 48, 50, 83), ("Dellandrea", ["LW", "C"], 18, 46, 47, 90),
                                ("Barrett", ["LW"], 19, 42, 47, 68), ("Bashirian", ["LW"], 19, 41, 44, 61), ("Kaneda", ["RW", "LW"], 19, 56, 57, 65), ("Francis", ["RW", "C"], 21, 48, 52, 79),
                                ("Rosenbaum", ["RW"], 18, 45, 47, 99), ("Carbone", ["RW"], 19, 44, 48, 88), ("Hawkins", ["RW"], 20, 43, 48, 60))]
NOS = [x for _, x in AILIERS]
EQUIPE = JOUEURS + [x for x, _ in AILIERS]
ANS = [ph.annee(EQUIPE, n, R) for n in range(R["saisons"] + 1)]
SVE = {"nom": "Sveinbjörnsson", "club": "Louisville", "demande": {"postes": ["LW", "RW"], "equipe": "U21"}, "depuis": "2026-12-30", "fiche": None}
LU = {"id": "9", "nom": "Sveinbjörnsson", "prenom": "Karl", "age": 19, "note": 50, "postes": '["RD"]', "pot_min": 53, "pot_max": 78, "jour": "2026-12-29",
      "clubs": "Louisville Colonels U21", "skills": '[{"id":"DEF","lvl":8},{"id":"SKA","lvl":2,"max":true}]'}
ARNI = {**LU, "id": "7", "prenom": "Árni", "note": 43, "postes": '["LD"]', "clubs": "Iceland U21"}


def joueur_demande():
    e = ec.etudier_joueurs(SVE, [LU, ARNI], NOS, EQUIPE, ANS, R)
    par = {x["nom"]: x for x in e["joueurs"]}
    yield "homonyme d'Islande U21 écarté : le bon est celui de Louisville", (e["fiche"]["prenom"], e["fiche"]["note"]) == ("Karl", 50) and ec.fiche(SVE, [ARNI]) is None
    yield "nos LW et RW de l'U21 seulement, tous comparés", set(par) == {x["nom"] for x in NOS}
    yield "le moins cher d'abord, puis de plus en plus cher", [x["note"] for x in e["joueurs"]] == sorted(x["note"] for x in e["joueurs"]) and e["proposer"]["note"] <= e["au_plus"]["note"]
    yield "on ne donne que des joueurs que le joueur visé vaut, 55 fois sur 100 au moins", all(min(x["chance"], x["plafond"]) >= ec.SEUIL for x in e["joueurs"] if not x["refus"])
    yield "un joueur au potentiel bien plus haut n'est jamais donné", par["Rosenbaum"]["refus"] == "vaut trop"
    yield "pas échangeable : jamais proposé", par["Kaneda"]["refus"] == "pas échangeable"
    yield "même simulation que pour un choix : mêmes données, même réponse", ec.etudier_joueurs(SVE, [LU], NOS, EQUIPE, ANS, R) == e
    peu = [x for x in EQUIPE if x["nom"] not in ("Hawkins", "Carbone")]
    yield "départ qui laisse moins de joueurs que de places : refusé", {x["refus"] for x in ec.etudier_joueurs(SVE, [LU], NOS, peu, ANS, R)["joueurs"] if x["poste"] == "RW"} <= {"trop peu au poste", "pas échangeable"}
    b = ec.bloc([CIBLE, SVE], [LU, ARNI], classe(), CHOIX, EQUIPE, ANS, R, JOUR, NOS)
    t = "\n".join(b)
    ligne = next(x for x in b if x.startswith("| Sveinbjörnsson"))
    yield "les deux joueurs dans le même tableau", sum(x.startswith(("| Þórsson", "| Sveinbjörnsson")) for x in b) == 2 and "un LW ou RW de ton U21" in ligne
    yield "le moins cher et la limite sont nommés dans la ligne", e["proposer"]["nom"] in ligne and e["au_plus"]["nom"] in ligne
    yield "ceux à ne jamais donner sont nommés", "Rosenbaum" in next(x for x in b if x.startswith("À ne jamais donner pour Sveinbjörnsson")) and "Pas échangeable : Kaneda" in t
    yield "places qui restent au poste et besoin en PRO : dits", "il reste 5 LW pour 4 places" in t and "Chances d'entrer en PRO" in t
    fort = "\n".join(ec.bloc([SVE], [{**LU, "note": 30, "pot_min": 31, "pot_max": 35}], classe(), CHOIX, EQUIPE, ANS, R, JOUR, NOS))
    yield "joueur visé trop faible : personne à donner", "refuse, aucun à donner" in fort
    jamais_vu = "\n".join(ec.bloc([CIBLE, SVE], [ARNI], classe(), CHOIX, EQUIPE, ANS, R, JOUR, NOS))
    yield "joueur visé jamais vu : la page exacte à exporter, l'autre joueur reste traité", "Exporte sa page de joueur" in jamais_vu and "un LW ou RW de ton U21" in jamais_vu and "| Þórsson" in jamais_vu
    yield "la page manquante entre dans la liste des exports", ec.a_exporter([CIBLE, SVE], [ARNI]) == ["page de joueur de Sveinbjörnsson (Louisville)"] and ec.a_exporter([SVE], [LU]) == []
    yield "vu sans ses compétences : page demandée", ec.a_exporter([SVE], [{**LU, "pot_min": None, "pot_max": None, "skills": None}]) == ["page de joueur de Sveinbjörnsson (Louisville)"]
    yield "base non lue : aucune page demandée, la demande reste rappelée", ec.a_exporter([SVE], None) == [] and "non lue à ce passage" in "\n".join(ec.bloc([SVE], None, None, [], EQUIPE, ANS, R, JOUR))
    yield "sans classe de draft : le joueur demandé se traite quand même", "| Sveinbjörnsson" in "\n".join(ec.bloc([CIBLE, SVE], [LU], None, CHOIX, EQUIPE, ANS, R, JOUR, NOS))
    yield "affiché jusqu'à « clos »", ec.bloc([{**SVE, "statut": "clos"}], [LU], classe(), CHOIX, EQUIPE, ANS, R, JOUR, NOS) == []
    yield "détail : un de nos joueurs par ligne", sum(f"| {x['nom']} |" in y for x in NOS for y in ec.details([SVE], [LU], None, [], EQUIPE, ANS, R, NOS)) == len(NOS)
    with tempfile.TemporaryDirectory() as d:
        f = Path(d) / "c.json"
        f.write_text(json.dumps([CIBLE, SVE], ensure_ascii=False), encoding="utf-8")
        ec.garder_fiches(ec.fiches_nouvelles([CIBLE, SVE], [LU]), f)
        garde = json.loads(f.read_text(encoding="utf-8"))
        yield "fiche vue en base : gardée au fichier, l'autre entrée intacte", garde[0] == CIBLE and garde[1]["fiche"]["pot_max"] == 78 and ec.fiche(garde[1], [])["note"] == 50


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    cas = [x for g in (simulation, fiches, rendu, joueur_demande) for x in g()]
    for nom, ok in cas:
        print(("OK  " if ok else "ECHEC ") + nom)
    print(f"{sum(ok for _, ok in cas)}/{len(cas)}")
    sys.exit(0 if all(ok for _, ok in cas) else 1)

"""Échange pour un joueur visé : simulation contre nos choix de draft (hors ligne). python -I pipelines/test_echange_hockeynation.py"""
import datetime as dt
import json
import sys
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
    star = {**CIBLE, "fiche": {**CIBLE["fiche"], "note": 74, "pot_min": 78, "pot_max": 95}}
    yield "demande juste : accepter", "| accepte |" in "\n".join(ec.bloc([star], [], classe(), CHOIX, JOUEURS, ANNEES, R, JOUR))
    yield "le fichier des joueurs visés se lit, chacun avec sa fiche", all({"poste", "age", "note", "pot_min", "pot_max", "jour"} <= set(c["fiche"]) and c["nom"] for c in ec.lire_cibles())
    d = "\n".join(ec.detail(etude()))
    yield "détail : un choix par ligne", sum(x.startswith("| n° ") for x in d.splitlines()) == 5


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    cas = [x for g in (simulation, fiches, rendu) for x in g()]
    for nom, ok in cas:
        print(("OK  " if ok else "ECHEC ") + nom)
    print(f"{sum(ok for _, ok in cas)}/{len(cas)}")
    sys.exit(0 if all(ok for _, ok in cas) else 1)

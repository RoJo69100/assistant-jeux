"""Choix des recruteurs refait chaque jour (hors ligne). Lancement : python -I pipelines/test_recruteurs_hockeynation.py"""
import datetime as dt
import json
import random
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import recruteurs_hockeynation as rc  # noqa: E402

JOUR = dt.date(2026, 12, 30)
POSTES = [("C", 23), ("LW", 21), ("RW", 16), ("RD", 16), ("LD", 15), ("G", 9)]  # répartition de la classe S27 (brief Finances du 25/10)
PAYS = [("Canada", 23), ("United States", 16), ("Netherlands", 12), ("Germany", 8), ("Finland", 6), ("Czechia", 5), ("Kazakhstan", 5),
        ("Switzerland", 5), ("Russia", 4), ("Norway", 3), ("Sweden", 13)]
CHOIX = [{"tour": t, "rang": r, "ligue": "L"} for t, r in ((1, 2), (2, 22), (3, 42), (4, 62), (5, 82))]
BESOINS = {"LD": 1.0, "G": 1.0, "RW": 0.75, "RD": 0.33, "C": 0.25, "LW": 0.0}


def classe(graine=28):
    r = random.Random(graine)
    tirer = lambda q: [x for x, n in q for _ in range(n)]  # noqa: E731
    p, n = tirer(POSTES), tirer(PAYS)
    r.shuffle(p), r.shuffle(n)
    return [{"actuelle": True, "rang": i + 1, "nom": f"J{i + 1}", "poste": a, "pays": b, "rapports": 0, "a_nous": i % 20 == 11, "ligue": "L"}
            for i, (a, b) in enumerate(zip(p, n))]


def sc(nom, poste, pays, chef=False):
    return {"nom": nom, "poste": poste, "pays": pays, "chef": chef, "salaire": 1500 if chef else 1000, "jour": "2026-12-28"}


SIX = [sc("McDonald", "RD", "United States", True), sc("Guindon", "LW", "Canada"), sc("Táborský", "C", "Czechia"),
       sc("Gardner", "RW", "United States"), sc("Löffler", "LD", "Germany"), sc("Koelewijn", "G", "Netherlands")]


def entrees(**plus):
    return {"scouts": SIX, "candidats": [], "budget": {"budget_left": 595000, "max_scouts": 8, "season_budget": 300000}, "choix": CHOIX, "classe": classe(), **plus}


def cand(nom, poste, pays, jour="2026-12-29"):
    return {"nom": nom, "poste": poste, "pays": pays, "age": 50, "jour": jour, "embauche": True}


def bloc(jour=JOUR, jour_saison=4, **plus):
    return "\n".join(rc.bloc(entrees(**plus), BESOINS, jour, jour_saison))


def regles():
    s, chef = sc("A", "C", "Canada"), sc("B", "C", "Canada", True)
    p = lambda poste, pays: {"poste": poste, "pays": pays}  # noqa: E731
    yield "durée d'une mission : 2 jours (chef 1), +1 hors poste, +1 hors pays", [rc.duree(s, p("C", "Canada")), rc.duree(s, p("C", "Russia")), rc.duree(s, p("G", "Russia")),
                                                                                   rc.duree(chef, p("C", "Canada"))] == [2, 3, 4, 1]
    u = {x["nom"]: x["poids"] for x in rc.utiles(classe(), CHOIX, BESOINS)}
    yield "nos propres U17 et les joueurs déjà vus ne comptent pas", "J12" not in u and len(rc.utiles([{**x, "rapports": 1} for x in classe()], CHOIX, BESOINS)) == 0
    c = {x["nom"]: x for x in classe()}
    yield "un poste qui nous manque pèse plus", all(u[n] == (1.0 if c[n]["poste"] in ("LD", "G") else 0.5) for n in u if c[n]["poste"] in ("LD", "G", "LW"))
    sans = [x["rang"] for x in rc.utiles(classe(), CHOIX[2:], BESOINS)]
    yield "choix n° 2 et n° 22 échangés : les joueurs trop haut classés ne servent plus", min(sans) >= 39 and len(sans) < len(u)

    t = bloc()
    yield "rien ne change : un titre et une seule ligne", len([x for x in t.splitlines() if x]) == 2 and "On garde les 6 recruteurs" in t and "|" not in t
    yield "la ligne dit joueurs vus, coût, budget et date", all(m in t for m in ("joueurs utiles", "390 000 $", "595 000 $", "relevé du 28/12"))

    double = [*SIX[:5], sc("Doublon", "LW", "Canada")]
    neuf = [cand("Jan Visser", "G", "Netherlands"), cand("Inutile", "LW", "Canada")]
    t = bloc(scouts=double, candidats=neuf)
    yield "doublon remplacé par le candidat qui voit des joueurs nouveaux", "| Jan Visser | G, Netherlands |" in t and "embaucher, à la place de Doublon" in t and "Inutile" not in t
    yield "tableau demandé, puis une conclusion", "| Recruteur | Poste, pays | Perfect | Total sans doublon | Décision |" in t and "Équipe conseillée : 6 recruteurs" in t
    ligne = next(x for x in t.splitlines() if "Guindon" in x)
    yield "chaque recruteur gardé est dans le tableau", ligne.endswith("| garder |") and t.count("| garder |") == 5

    peu = [{**x, "rapports": 0 if x["rang"] <= 30 else 3} for x in classe()]
    t = bloc(classe=peu, choix=CHOIX[:1])
    yield "peu de joueurs utiles : une équipe plus petite, économie chiffrée", "retirer" in t and "économisés" in t and "gardés pour la saison prochaine" in t
    un_de_moins = bloc(choix=CHOIX[1:])
    yield "un joueur de moins sur 78 pour 55 000 $ : l'équipe plus petite gagne", "5 recruteurs au lieu de 6, 77 joueurs utiles vus sur 78" in un_de_moins and "55 000 $ économisés" in un_de_moins
    yield "le chef n'est jamais retiré", next(x for x in t.splitlines() if "McDonald" in x).endswith("| garder |")
    t = bloc(budget={"budget_left": 220000, "max_scouts": 8, "season_budget": 300000})
    yield "budget trop court pour l'équipe : on réduit", "retirer" in t and "On garde les 6" not in t

    t = bloc(classe=[{**x, "actuelle": False} for x in classe()])
    yield "classe de la saison absente : la page à exporter, aucune décision", "exporte Draft class" in t and "|" not in t
    yield "recruteurs jamais relevés : la page à exporter", "exporte Scouting staff" in bloc(scouts=[])
    yield "lecture en échec : dit, rien d'inventé", "non lue à ce passage" in "\n".join(rc.bloc(None, BESOINS, JOUR, 4))
    yield "postes manquants non lus : on ne décide pas à moitié", "effectifs non lus à ce passage" in "\n".join(rc.bloc(entrees(), None, JOUR, 4))
    yield "vieilles candidatures : ignorées, et la page demandée", "Vieux" not in bloc(scouts=double, candidats=[cand("Vieux", "G", "Netherlands", "2026-12-20")]) and \
        "candidatures du 20/12" in bloc(scouts=double, candidats=[cand("Vieux", "G", "Netherlands", "2026-12-20")])
    yield "fin de saison : plus rien à décider", rc.bloc(entrees(), BESOINS, JOUR, 62) == []


def exactitude():
    """La recherche rapide donne la même équipe que l'essai de toutes les équipes."""
    from itertools import combinations
    r, ok = random.Random(1), True
    for g in range(6):
        cl = classe(g)
        cands = [{**sc(f"c{i}", r.choice(POSTES)[0], r.choice(PAYS)[0]), "candidat": True} for i in range(4)]
        joueurs, budget = rc.utiles(cl, CHOIX, BESOINS), 420000
        rapide = rc.chercher(SIX, cands, joueurs, 60, budget, 8, 35)
        tous = [rc.evaluer([*SIX[:1], *e], SIX, joueurs, 60, 35) for k in range(8) for e in combinations([*SIX[1:], *cands], k)]
        ok = ok and abs(rapide["note"] - max(e["note"] for e in tous if e["cout"] <= budget)) < 1e-9
    yield "recherche rapide = meilleure de toutes les équipes possibles", ok
    debut = time.monotonic()
    cands = [{**sc(f"c{i}", r.choice(POSTES)[0], r.choice(PAYS)[0]), "candidat": True} for i in range(10)]
    rc.chercher(SIX, cands, rc.utiles(classe(), CHOIX, BESOINS), 60, 595000, 8, 35)
    yield f"10 candidats : moins de 5 s ({time.monotonic() - debut:.1f} s)", time.monotonic() - debut < 5


def lecture():
    v = lambda k, d, texte: {"k": k, "v": json.dumps(d) if texte else d}  # noqa: E731
    for texte in (True, False):  # HTTPS rend le jsonb en texte, Postgres en objet
        rows = [v("scout", SIX[0], texte), v("candidat", cand("X", "C", "Canada"), texte), v("budget", {"budget_left": 1}, texte), v("choix", CHOIX[0], texte)]
        e = rc.entrees((["k", "v"], [(x["k"], x["v"]) for x in rows]), (list(classe()[0]), [tuple(classe()[0].values())]))
        yield f"entrées lues ({'texte' if texte else 'objet'})", (len(e["scouts"]), len(e["candidats"]), e["budget"]["budget_left"], len(e["choix"]), len(e["classe"])) == (1, 1, 1, 1, 1)
    sans_pays = rc.entrees((["k", "v"], [("scout", {**SIX[0], "pays": None})]), (["pays"], [(None,)]))
    yield "pays non lus : jamais comptés comme le même pays", sans_pays["scouts"][0]["pays"] != sans_pays["classe"][0]["pays"]
    yield "une des deux lectures en échec : rien", rc.entrees(None, ([], [])) is None and rc.entrees((["k", "v"], []), None) is None


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    cas = [x for g in (regles, exactitude, lecture) for x in g()]
    for nom, ok in cas:
        print(("OK  " if ok else "ECHEC ") + nom)
    print(f"{sum(ok for _, ok in cas)}/{len(cas)}")
    sys.exit(0 if all(ok for _, ok in cas) else 1)

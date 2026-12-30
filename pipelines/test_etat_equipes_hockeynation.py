"""Page « état des équipes » Hockey Nation (29/12) : en trop, couleurs, potentiel, matchs analysés. Sans base."""
import datetime as dt
import importlib.util
from pathlib import Path


def _module(nom):
    s = importlib.util.spec_from_file_location(nom, Path(__file__).resolve().parent / f"{nom}.py")
    m = importlib.util.module_from_spec(s)
    s.loader.exec_module(m)
    return m


E = _module("etat_equipes_hockeynation")
P = _module("projection_hockeynation")


def j(nom, note, poste="RW", pot=None, libre=True, liste=False):
    corps = {"firstname": "A", "lastname": nom, "age": 22, "rating": note, "positions": [poste], "tradable": libre, "onTradeBlock": liste,
             "skills": [{"id": "SKA", "lvl": 5, "max": True}], "talents": {"strongest": ["SKA"], "weakest": "DEF"}}
    return E.joueur(corps, None if pot is None else pot - 5, pot)


ailiers = [j(f"Titulaire{k}", 80 - k, pot=85) for k in range(4)]
surplus = [j("Vendre", 40, pot=50), j("Garder", 41, pot=90), j("Bloque", 39, pot=50, libre=False)]
E.statuer("PRO", ailiers + surplus, P.repartir, 66)
autres = E.statuer("HUA", [j(f"S{k}", 50, pot=50) for k in range(6)], P.repartir, 66)
perdu = E.match(["2026-12-05 18:00", "League", "L", "Dallas", 0, 4, {"shots": 27, "xGoalsFor": 2.7, "ppAttempts": 3}, {"shots": 40, "xGoalsFor": 4.5, "ppAttempts": 4},
                 [{"nous": False, "force": "PP"}, {"nous": False, "force": "PP"}], [{"nom": "Gardien", "b": {"saves": 36, "shotsFaced": 40}}]])
sans_page = E.match(["2026-12-03 18:00", "League", None, "Essen", 3, 4, None, None, None, None])
page = E.rendre({"PRO": {"jour": "2026-12-29", "joueurs": ailiers + surplus, "matchs": [perdu, sans_page]},
                 "ISL": {"jour": "2026-11-30", "joueurs": [j("Vieux", None, pot=None)], "matchs": []}}, dt.date(2026, 12, 29), "2026-12-30")

CAS = [
    ("en trop, potentiel sous le niveau titulaire : à échanger", surplus[0]["statut"] == E.ECHANGER),
    ("en trop avec du potentiel : jamais à échanger", surplus[1]["statut"] == E.GARDER),
    ("en trop non échangeable : dit", surplus[2]["statut"] == E.BLOQUE),
    ("titulaire : échangeable sans être en trop", ailiers[0]["statut"] == "échangeable"),
    ("sélection ou tournoi : aucun échange proposé", all(x["statut"] == "" for x in autres)),
    ("défaite : tirs, gardien, infériorité", all(t in E.causes(perdu, 94) for t in ("dominé aux tirs 27-40", "gardien à 90 %", "2 buts encaissés en infériorité"))),
    ("page de match absente : dit, résultat lu du score", E.causes(sans_page, 93) == "page du match pas en base" and not sans_page["gagne"]),
    ("page : les 7 équipes, une teinte chacune", all(f'id="{eq}" style="--h:{E.TEINTES[eq]}"' in page for eq in E.ORDRE) and len(set(E.TEINTES.values())) == 7),
    ("page : effectif ancien signalé, note cachée en tiret", "(29 jours : âges et notes peuvent avoir changé)" in page and ">None<" not in page),
    ("page : matchs de la saison passée dits", "dont 2 de la saison passée" in page),
]

def _eq(**joueurs):
    return {eq: {"jour": "2026-12-30", "joueurs": v} for eq, v in joueurs.items()}


depart = E.suivre({}, _eq(U21=[j("Monte", 40, pot=80), j("Part", 30, pot=40)], FRM=[j("Fixe", 50, pot=60)]), "2026-12-29")
suite = E.suivre(depart, _eq(U21=[], FRM=[j("Fixe", 53, pot=60), j("Monte", 40, pot=80)]), "2026-12-30")
change = E.suivre(depart, _eq(U21=[j("Monte", 40, pot=80)], FRM=[j("Fixe", 50, pot=60)]), "2026-12-30")
CAS += [
    ("suivi : premier relevé sans changement", depart["journal"] == []),
    ("suivi : montée d équipe et note", ["2026-12-30", "FRM", "A Monte : passé de U21 à FRM"] in suite["journal"]
     and ["2026-12-30", "FRM", "A Fixe : note 50 → 53"] in suite["journal"]),
    ("suivi : équipe non lue, personne de parti", not any("parti" in t for _, _, t in suite["journal"])),
    ("suivi : départ dit", change["journal"] == [["2026-12-30", "U21", "A Part : parti"]]),
]
# 30/12 (utilisateur : « roster Islande, attendre que je te dise », « roster Huaraz, je te l'ai fait il n'y a pas longtemps »)
OUVERT = {**E.reglages(), "nations": {"ouvert": True, "equipes": ["ISL", "ISL21"]}}
FERME = {**E.reglages(), "nations": {"ouvert": False, "equipes": ["ISL", "ISL21"]}}
SIX = {eq: {"jour": "2026-11-30"} for eq in E.ORDRE}
CAS += [
    ("effectif ancien : redemandé hors club, jamais nos 4 équipes", E.a_reexporter(SIX, dt.date(2026, 12, 30), OUVERT) == ["Roster Islande", "Roster Islande U21", "Roster Huaraz Lamas"]),
    ("effectif ancien des nations : pas tant que leurs coachs ne sont pas choisis", E.a_reexporter(SIX, dt.date(2026, 12, 30), FERME) == ["Roster Huaraz Lamas"]
     and E.en_attente(FERME) == ("ISL", "ISL21") and E.en_attente(OUVERT) == ()),
    ("effectif ancien de Huaraz : une fois tous les 30 jours", [E.a_reexporter({"HUA": {"jour": "2026-12-09"}}, d) for d in (dt.date(2026, 12, 30), dt.date(2027, 1, 7), dt.date(2027, 1, 8))]
     == [[], [], ["Roster Huaraz Lamas"]]),
]

if __name__ == "__main__":
    for nom, ok in CAS:
        print(("OK  " if ok else "KO  ") + nom)
    print(f"{sum(ok for _, ok in CAS)}/{len(CAS)}")
    raise SystemExit(0 if all(ok for _, ok in CAS) else 1)

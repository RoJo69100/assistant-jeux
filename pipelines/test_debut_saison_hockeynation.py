"""Routine de début de saison Hockey Nation (28/12). Cas tirés des décisions du soir. Lancement : python -I pipelines/test_debut_saison_hockeynation.py"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import debut_saison_hockeynation as ds  # noqa: E402
import projection_hockeynation as ph  # noqa: E402

R = ph.reglages()


def jr(nom, poste, age, note, pot, fin=False, eq="PRO"):
    return {"nom": nom, "equipe": eq, "age": age, "poste": poste, "postes": [poste], "note": note, "pot_max": pot, "fin_de_contrat": fin}


def nego(nom, age, actuel, premiere, statut="waiting_for_gm", gardien=False, humeur="happy", demande=None, ans=None, tours=1, releve="2026-12-28 22:36:00"):
    return {"releve": releve, "nom": nom, "age": age, "gardien": gardien, "actuel": actuel, "statut": statut, "humeur": humeur, "premiere": premiere,
            "demande": demande, "ans": ans, "tours": tours}


def offre(nom, age, salaire, elc, gardien=False):
    return {"releve": "2026-12-28 22:34:00", "nom": nom, "age": age, "id": nom, "salaire": salaire, "elc": elc, "gardien": gardien}


def libre(nom, postes, age, note, pot, vu="2026-12-30"):
    return {"id": nom, "nom": nom, "age": age, "note": note, "postes": postes, "pot": pot, "vu": vu}


def donnees(**plus):
    joueurs = [jr("Vieux Def", "LD", 31, 66, 66, True), jr("A G", "G", 29, 73, 75, True), jr("B G", "G", 29, 69, 69)]
    d = {"R": R, "joueurs": joueurs, "annees": [ph.annee(joueurs, n, R) for n in range(R["saisons"] + 1)], "marge": 4658000,
         "offres": [offre("Black", 20, 4651000, False, True), offre("Futselaar", 19, 1650000, True), offre("Jo", 21, 935000, True)],
         "libres": [libre("Schmidt", '["RW", "C"]', 19, 59, "(64,97)"), libre("Barnett", '["LD"]', 18, 63, "(67,79)"),
                    libre("Zed", '["LW"]', 19, 40, "(41,60)"), libre("Vieux", '["LD"]', 22, 65, "(65,90)"), libre("Moreau", '["LD"]', 21, 59, "(60,81)"),
                    libre("Futselaar", '["LW"]', 19, 68, "(69,89)")],
         "elc": {"Schmidt": {"salaire": 1000000, "possible": "true"}}, "negos": [], "potentiel": {}}
    d.update(plus)
    return d


d = donnees()
noms = [j["nom"] for j in ds.recrues(d)]
P = {"Conte": 73, "de Bruin": 72, "Burns": 66, "Jas": 95, "Nul": 58, "A G": 75, "Vieux Def": 66, "Munk": 66}
n = lambda **k: ds.decision(nego(**k), donnees(potentiel=P))  # noqa: E731
texte = "\n".join(ds.section(donnees(negos=[nego("Conte", 26, 3830000, 4420000)], potentiel=P)))

CAS = [
    ("recrues : 2 places libres, ni déjà offert, ni 22 ans, ni petit potentiel", len(noms) == 2 and not {"Futselaar", "Vieux", "Zed"} & set(noms)),
    ("recrues : ELC lu en base, sinon à lire à l'écran", "ELC 1 000 000 $" in texte and "ELC à lire à l’écran" in texte),
    ("aucune place : aucune recrue", ds.recrues(donnees(offres=[offre(f"x{i}", 20, 1, True) for i in range(5)])) == []),
    ("jeune à fort potentiel : sa première demande, 5 ans", n(nom="Conte", age=26, actuel=3830000, premiere=4420000) == "accepte si 4 420 000 $ au plus et 5 ans au plus, sinon relance"),
    ("vétéran : salaire actuel au plus, 2 ans", n(nom="de Bruin", age=32, actuel=3890000, premiere=3980000).startswith("accepte si 3 890 000 $ au plus et 2 ans")),
    ("vétéran : première demande si plus basse que le salaire", n(nom="de Bruin", age=32, actuel=3830000, premiere=3720000).startswith("accepte si 3 720 000 $")),
    ("19 ans, potentiel 95 : on accepte sa demande", n(nom="Jas", age=19, actuel=2460000, premiere=2370000).startswith("accepte si 2 370 000 $ au plus et 5 ans")),
    ("potentiel sous les remplaçants : pas de prolongation", n(nom="Nul", age=21, actuel=635000, premiere=None, statut=None) == "ne pas prolonger"),
    ("gardien pas commencé avec offre gardien en attente : attendre", n(nom="A G", age=29, actuel=1970000, premiere=None, statut=None, gardien=True) == "attends la réponse de Black"),
    ("pas commencé : lancé seulement si la saison le garde", n(nom="Vieux Def", age=31, actuel=2070000, premiere=None, statut=None).startswith("à lancer : 2 070 000 $")
     and n(nom="Munk", age=30, actuel=2280000, premiere=None, statut=None) == "ne pas lancer"),
    ("agent plus content : on ne relance plus, on refuse", n(nom="Conte", age=26, actuel=1, premiere=2, humeur="neutral").endswith("sinon refuse")),
    ("si tout signe : marge dite et ELC à descendre nommés", "Si tout signe : -2 578 000 $. Descends en U21 avant le prochain match PRO : Futselaar, Jo (marge 7 000 $)." in texte),
    ("scouts : une seule liste, dans aujourdhui_hockeynation (30/12)", "Scout" not in texte and not hasattr(ds, "lignes_scouts")),
]
import datetime as dt  # noqa: E402

MAINTENANT = dt.datetime(2026, 12, 29, 0, 12)

# 30/12 : les News de contrat sont triées en Python (le pare-feu refusait le filtre SQL)
_lu = ds._lire
ds._lire = lambda q: [{"contenu": "{player} replied to your offer", "liens": '[{"name": "player", "text": "Antonio Conte"}]', "quand": "2026-12-29T11:40:00"},
                     {"contenu": "{skill} of {player} increased", "liens": '[{"name": "player", "text": "Drew Berge"}]', "quand": "2026-12-29T11:40:00"}]
REPONSES = ds.lire_reponses()
ds._lire = _lu
CAS += [("News de contrat : seules celles d'une offre, avec le joueur cité", REPONSES == [{"joueur": "Antonio Conte", "quand": "2026-12-29T11:40:00"}] and "~*" not in ds.Q_REPONSES)]
HIER = {r: dt.datetime(2026, 12, 28, 22, 0) for r in (*ds.ROUTES.values(), ds.RECHERCHE)}
SAISON = {"season_day": 3, "day1": "2026-12-27", "next_event": "frenzy", "next_event_paris": "2026-12-29T21:00:00"}


def jour(n):
    return {**SAISON, "season_day": n}


def ecrans(releves, n, quand, ouverts=None):
    return [e for _, _, e in ds.exports_du_jour(releves, jour(n), quand, ouverts)]


TOUT_FERME = {"coachs": None, "reponses": [], "agents_libres": False}
OUVERTS = {"coachs": "4 refus : coachs libres à revoir", "reponses": ["Antonio Conte"], "agents_libres": True}
vue = max((Path(__file__).resolve().parents[1] / "sql" / "gold").glob("*.sql"),
          key=lambda f: ("create or replace view gold.hn_training_plan" in f.read_text(encoding="utf-8"), f.name)).read_text(encoding="utf-8")
CAS += [
    ("29/12 : relevés d'hier soir redemandés (réponses et Frenzy du jour)", ecrans(HIER, 3, MAINTENANT, OUVERTS) ==
     ["News du club", "Coach Center", "Contract talks, puis Salary cap", "Roster", "Free Agent Center"]),
    ("relevé du jour : pas redemandé", ecrans({r: MAINTENANT for r in HIER}, 3, MAINTENANT, {"agents_libres": True}) == []),
    ("après le jour 35 : News du club seulement", ecrans(HIER, 36, MAINTENANT) == ["News du club"]),
    ("offres en cours : l'entraînement attend", ds.mouvements_en_attente([offre("X", 20, 1, True)]) and not ds.mouvements_en_attente([{"nom": None}])),
    ("plan d'entraînement : nos rosters seulement, jamais celui d'un adversaire consulté", "(body->>'own')::boolean" in vue),
]
CAS += [
    ("décisions : ni seconde version des négociations ni des agents libres", ds.filtrer_decisions(
        ["Négociations : où en es-tu ?", "Agent libre à ta portée : X", "Head coach PRO : Y"], ["## Début de saison"]) == ["Head coach PRO : Y"]),
    ("après le jour 35 : les lignes restent", ds.filtrer_decisions(["Négociations : où en es-tu ?"], []) == ["Négociations : où en es-tu ?"]),
    ("offre déclarée hier : toujours connue aujourd'hui", "offre Mader" in ds.faits_recents(
        lambda j: "offre Mader" if j == dt.date(2026, 12, 28) else "", dt.date(2026, 12, 28))),
    ("relevé daté comme un humain l'écrit", ds.quand("2026-12-28T22:54:25.5") == "28/12 22:54"),
]
coachs, autres = ds.tableau_coachs([
    "Head coach PRO : Benjamin Mader (54 ans, note 67, 34 en match) à la place de Esteban Soriano (20) : gain +14, compte double, "
    "hors plafond, salaire non affiché (relevé du 28/12 21:27) — offre déjà déclarée faite", "repasser sous le plafond salarial"])
long = "Saisis la lineup PRO : [p](https://claude.ai/artifact/x). 24 case(s).\n\n| Case |"
CAS += [
    ("coachs en tableau, les autres lignes restent", "| Head coach PRO | Benjamin Mader | 54 | Esteban Soriano | +14 | offre faite |" in coachs
     and autres == ["repasser sous le plafond salarial"]),
    ("lineup lointaine et mouvements en attente : une ligne et le lien, sans les cases",
     ds.resume_lineup(long, ["| Case |"], True, dt.date(2027, 1, 3), dt.date(2026, 12, 29))
     == ("Rien à changer aujourd'hui : elle sera recalculée après les signatures. Fiche : [p](https://claude.ai/artifact/x)", None)),
    ("lineup du lendemain : entière, cases comprises",
     ds.resume_lineup(long, ["c"], True, dt.date(2026, 12, 30), dt.date(2026, 12, 29)) == (long, ["c"])),
    ("rien à exporter : une ligne", ds.tableau_exports([], {}, {}) == ["Exports à faire : aucun", ""]),
]
GROSSE = "select 'a'\nunion all select 'b'\nunion all select 'c'\nunion all select 'd'"
vus = []


def faux(q):
    vus.append(q)
    return ["k"], [(q.count("select"),)]


CAS += [
    ("grosse requête en paquets : toutes les branches lues", sum(r[0] for r in ds.en_morceaux(faux, GROSSE)(GROSSE)[1]) == 4 and len(vus) == 3),
    ("les autres requêtes passent telles quelles", ds.en_morceaux(faux, GROSSE)("select 1")[1] == [(1,)]),
    ("base muette : plan dit non fiable, rien d'autre", "non fiable" in ds.non_fiable({"divers": None}, dt.date(2026, 12, 29))
     and ds.non_fiable({"divers": (["k"], [])}, dt.date(2026, 12, 29)) is None),
]
def lente(q):
    if "gold.base_taille" in q:
        raise SystemExit("délai dépassé")
    return ["k"], [(1,)]


LOURDE = "select 'a'\nunion all select 'base' from gold.base_taille"
CAS += [("taille de la base muette : le reste du plan est lu", ds.en_morceaux(lente, LOURDE)(LOURDE)[1] == [(1,)])]
REFUS = [{"contenu": "{coach} rejected your offer as Head Coach of the {team1}. He accepted the offer as Head Coach of the {team2}.",
          "liens": '{"coach": "Benjamin Mader", "team1": "Chomelix Cows", "team2": "Humberside Hawks"}', "quand": "2026-12-29T14:10:00"}]
REFUS = [ds.refus_de(x) for x in REFUS]
sys.path.insert(0, str(Path(__file__).resolve().parent))
import aujourdhui as auj  # noqa: E402

CAS += [
    ("offre refusée : dite, avec le club choisi", "| Benjamin Mader | Head coach des Chomelix Cows | Humberside Hawks |" in ds.lignes_refus(REFUS)
     and ds.banniere_refus(REFUS)[0] == "Refus reçus : coachs Mader" and ds.lignes_refus([]) == ds.banniere_refus([]) == []),
    ("« tout fait pour Huaraz » : plus rien demandé", ds.huaraz_fait("- 11:31 — huaraz lamas : tout fait", auj.deja, "Huaraz Lamas")
     and not ds.huaraz_fait("- rien", auj.deja, "Huaraz Lamas")),
]
# 30/12 (utilisateur) : « avant 20 h ? on est à minuit, tu es sûr que ça sera passé », « roster, est-ce nécessaire chaque jour »,
# « salary cap, ça doit être avec la ligne suivante contract talks » ; relevés réels du passage du 30/12 à 00:11
NUIT = dt.datetime(2026, 12, 30, 0, 11)
REEL = {ds.ROUTES["News du club"]: dt.datetime(2026, 12, 29, 11, 27), ds.ROUTES["Coach Center"]: dt.datetime(2026, 12, 29, 13, 21),
        ds.ROUTES["Contract talks"]: dt.datetime(2026, 12, 29, 11, 29), ds.ROUTES["Salary cap"]: dt.datetime(2026, 12, 28, 22, 23),
        ds.ROUTES["Roster"]: dt.datetime(2026, 12, 29, 11, 29), ds.ROUTES[ds.LIBRES]: dt.datetime(2026, 12, 28, 22, 54),
        ds.RECHERCHE: dt.datetime(2026, 12, 29, 13, 17)}
FAIT_LE_30 = {r: dt.datetime(2026, 12, 30, 9, 30) for r in REEL}
FIN = ds.frenzy(jour(4))


def tableau(releves, n, quand, ouverts=None, saison=None):
    s = saison or jour(n)
    return ds.tableau_exports([e for _, _, e in ds.exports_du_jour(releves, s, quand, ouverts)], releves, s, quand, ouverts)


def a(j, m, h, mn=0):
    return dt.datetime(2026 if m > 6 else 2027, m, j, h, mn)


OFFRES = [{**offre("Black", 20, 1, False), "releve": "2026-12-28T22:54:00"}]
fini = ds.lignes_offres(ds.apres_frenzy(donnees(offres=OFFRES), FIN, NUIT, REEL[ds.RECHERCHE]))
relu = ds.apres_frenzy(donnees(offres=OFFRES), FIN, NUIT, a(30, 12, 0, 5))
# 30/12 : agents libres vus avant la Frenzy, puis recherche relue après sans eux
PERIMES = ds.lignes_offres(ds.apres_frenzy(donnees(offres=OFFRES, libres=[libre("Schmidt", '["RW"]', 19, 59, "(64,97)", "2026-12-28")]), FIN, NUIT, a(30, 12, 0, 5)))
CAS += [
    ("30/12 : la liste de la nuit, ligne à ligne", tableau(REEL, 4, NUIT, OUVERTS)[4:-1] == [
        "| News du club | réponses, scouting et entraînements | aujourd'hui | 29/12 11:27 |",
        "| Coach Center | 4 refus : coachs libres à revoir | aujourd'hui | 29/12 13:21 |",
        "| Contract talks, puis Salary cap | Conte : réponse à ton offre | aujourd'hui | 28/12 22:23 |",
        "| Roster | les 4 équipes à jour | aujourd'hui | 29/12 11:29 |",
        "| Free Agent Center | agents libres restants après la Frenzy | aujourd'hui | 29/12 13:17 |"]),
    ("30/12 : l'échéance de la veille ne s'affiche jamais, même si la base la donne encore", not any("20:00" in l for l in tableau(REEL, 4, NUIT, OUVERTS))),
    ("30/12 : l'échéance à venir porte sa date et passe devant", tableau(HIER, 3, MAINTENANT)[4] ==
     "| Free Agent Center | tes offres et les places libres | **29/12 20:00** | 28/12 22:00 |"),
    ("échéance vue la veille : datée du lendemain", "**29/12 20:00**" in tableau({r: a(27, 12, 22) for r in HIER}, 2, a(28, 12, 0, 11))[4]),
    ("base passée à l'échéance suivante : la Frenzy se compte depuis le jour 1", ds.frenzy({**jour(4), "next_event": "autre", "next_event_paris": "2027-01-30T21:00:00"}) == FIN
     == (a(29, 12, 20), a(29, 12, 21))),
    ("entre la fermeture des offres et la fin de la Frenzy : rien à y faire", "Free Agent Center" not in ecrans(REEL, 3, a(29, 12, 20, 30))),
    ("après la Frenzy : une fois, puis une semaine plus tard, plus rien après le jour 35", [
        "Free Agent Center" in ecrans({**REEL, ds.RECHERCHE: vu}, n, quand) for vu, n, quand in (
            (a(29, 12, 13), 4, NUIT), (a(30, 12, 9), 5, a(31, 12, 0, 11)), (a(30, 12, 9), 10, a(5, 1, 0, 11)), (a(30, 12, 9), 11, a(6, 1, 0, 11)), (a(5, 1, 9), 36, a(31, 1, 0, 11)))]
     == [True, False, False, True, False]),
    ("31/12, tout relevé le 30 : ce qui bouge encore, sans Free Agent Center", ecrans(FAIT_LE_30, 5, a(31, 12, 0, 11), OUVERTS) ==
     ["News du club", "Coach Center", "Contract talks, puis Salary cap", "Roster"]),
    ("tout est tranché : News du club seulement", ecrans(FAIT_LE_30, 5, a(31, 12, 0, 11), TOUT_FERME) == ["News du club"]),
    ("coachs réglés : Coach Center plus demandé", "Coach Center" not in ecrans(FAIT_LE_30, 5, a(31, 12, 0, 11), {"coachs": None})),
    ("une offre d'agent libre attend : Salary cap et Roster, pas Contract talks", ecrans(FAIT_LE_30, 5, a(31, 12, 0, 11), {**TOUT_FERME, "agents_libres": True}) ==
     ["News du club", "Roster", "Salary cap"]),
    ("Coach Center et Contract talks jamais relevés cette saison : demandés une fois", [e for e in ecrans({**REEL, ds.ROUTES["Coach Center"]: a(26, 12, 9), ds.ROUTES["Contract talks"]: a(26, 12, 9)},
                                                                                       4, NUIT, TOUT_FERME) if e.startswith("Co")] == ["Coach Center", "Contract talks, puis Salary cap"]),
    ("plus jamais « pas urgent »", not any("pas urgent" in l for l in tableau(REEL, 4, NUIT, OUVERTS))),
    ("pourquoi : 8 mots au plus", all(len(p.split()) <= 8 for p in [p for _, _, p in ds.EXPORTS_JOUR] + [p for _, p in ds.POURQUOI]
                                      + ["agents libres restants après la Frenzy", "nouveaux agents libres et prix demandés"])),
    ("demain : les mêmes règles, un jour plus loin ; ni refus ni réponse supposés", ds.pour_demain(REEL, jour(4), NUIT, OUVERTS) == ["News du club", "Roster", "Salary cap"]
     and ds.pour_demain({}, {}, None) == ["News du club"]),
    ("relevés non lus : aucun export inventé", ds.exports_du_jour({}, jour(4), NUIT) == []),
    ("Frenzy finie : l'entraînement attend le Roster d'après, pas plus", ds.mouvements_en_attente(OFFRES, FIN, NUIT, REEL[ds.ROUTES["Roster"]])
     and not ds.mouvements_en_attente(OFFRES, FIN, NUIT, a(30, 12, 9))),
    ("Frenzy finie : plus aucune offre « en cours », ni recrue d'une liste d'avant", "réponses dans les News" in fini[2] and not any("à offrir" in l or "en cours" in l for l in fini)),
    ("Frenzy finie : un agent libre vu seulement avant n'est pas proposé, et ni l'échéance ni l'ancien relevé ne s'affichent",
     not any("Schmidt" in l or "à offrir" in l or "28/12" in l or "en même temps" in l for l in PERIMES) and "Frenzy finie" in PERIMES[0]),
    ("Frenzy finie et agents libres relus : de nouvelles offres possibles", any("à offrir" in l for l in ds.lignes_offres(relu)) and "0 offres sur 5" in ds.lignes_offres(relu)[0]),
]
# 29/12 (utilisateur : « dominés aux tirs, ça n'explique rien ») : les matchs de Huaraz Lamas du 23 au 28/12, tels que lus en base
MOY = {"reussite": 0.107, "sup": 0.18, "inf": 0.82, "n": 304}


def hua(res, buts, tirs, sup=(0, 0), inf=(0, 0), dom=True):
    """inf = (buts encaissés, infériorités) ; dom=False : nous à l'extérieur."""
    nous, eux = ("dom", "ext") if dom else ("ext", "dom")
    b = dict(zip((nous, eux), buts))
    return {"quand": "26/12 01:45", "dom": dom, "home": "Huaraz" if dom else "Rivaux", "away": "Rivaux" if dom else "Huaraz", "home_score": b["dom"], "away_score": b["ext"],
            "my_result": res, f"tirs_{nous}": tirs[0], f"tirs_{eux}": tirs[1], f"av_{nous}": sup and sup[1], f"av_{eux}": inf and inf[1],
            f"bav_{nous}": sup and sup[0], f"bav_{eux}": inf and inf[0]}


def lit(*a, **k):
    return ds.tournoi([hua(*a, **k)], MOY)[6].split(" | ")[-1].rstrip(" |")


tout = [("W", (4, 2), (33, 36)), ("L", (2, 4), (24, 41)), ("L", (5, 6), (24, 42)), ("W", (4, 3), (52, 52)), ("L", (3, 4), (30, 38)), ("L", (1, 2), (33, 50))]
CAS += [
    ("Huaraz : gagné par le gardien, chiffré contre la moyenne", lit("W", (2, 0), (21, 28), (1, 1), (0, 3)) ==
     "gagné par le gardien : réussite au tir 10 % contre 0 %, gardien 100 % d'arrêts, supériorité 1 sur 1, infériorité tenue 3 sur 3"),
    ("Huaraz : les moyennes au-dessus du tableau", ds.tournoi([hua("W", (2, 0), (21, 28))], MOY)[2] ==
     "Moyenne de 304 matchs : réussite au tir 11 %, gardien 89 % d'arrêts, supériorité 18 %, infériorité tenue 82 %."),
    ("Huaraz : perdu à la finition", lit("L", (1, 2), (33, 50), (0, 3), (0, 2)).startswith("perdu à la finition et par trop de tirs laissés : ")
     and "réussite au tir 3 % contre 4 %" in lit("L", (1, 2), (33, 50))),
    ("Huaraz : perdu dans le but", "dans le but" in lit("L", (2, 5), (33, 29)).split(" : ")[0]),
    ("Huaraz : perdu en infériorité", "en infériorité" in lit("L", (2, 5), (30, 38), (0, 1), (3, 4)).split(" : ")[0]),
    ("Huaraz : les tirs seuls ne sont jamais la lecture", all("réussite au tir" in lit(*m) and "d'arrêts" in lit(*m) and "dominés" not in lit(*m) for m in tout)),
    ("Huaraz : même lecture à l'extérieur", lit("L", (2, 5), (30, 38), (0, 1), (3, 4)) == lit("L", (2, 5), (30, 38), (0, 1), (3, 4), dom=False)),
    ("Huaraz : avantage numérique absent de la page = dit", lit("L", (2, 5), (30, 38), None, None).endswith("supériorité et infériorité absentes de la page")),
    ("Huaraz : moyenne non lue = dit, la lecture reste", ds.tournoi([hua("L", (2, 5), (30, 38))], None)[2].startswith("Moyenne de tous les matchs non lue") and "réussite au tir 7 %" in ds.tournoi([hua("L", (2, 5), (30, 38))], None)[6]),
    ("moyennes : tous les matchs en base, une équipe-match par ligne", ds.moyennes_match([
        {"bn": 3, "tn": 30, "ppn": 4, "ppgn": 1, "ppe": 5, "ppge": 1}, {"bn": 1, "tn": 10, "ppn": None, "ppgn": 0, "ppe": None, "ppge": 0}])
     == {"reussite": 0.1, "sup": 0.25, "inf": 0.8, "n": 1} and ds.moyennes_match([]) is None),
]


# 29/12 : lectures nouvelles à côté des autres ; ni échec ni lenteur ne touchent le plan
import time  # noqa: E402


def capricieuse(q):
    if q == "casse":
        raise SystemExit("erreur SQL")
    if q == "pendue":
        time.sleep(5)
    return ["k"], [(q,)]


debut = time.monotonic()
lus = ds.a_cote(capricieuse, {"bonne": "bonne", "casse": "casse", "pendue": "pendue"}, delai=0.5)()
simultanees, maxi = [], []


def comptee(q):
    simultanees.append(q)
    maxi.append(len(simultanees))
    time.sleep(0.02)
    simultanees.remove(q)
    return ["k"], []


ds.a_cote(comptee, {str(i): str(i) for i in range(8)}, delai=5)()
CAS += [
    ("lectures à côté : la bonne est rendue, l'échec et l'attente valent None", lus == {"bonne": (["k"], [("bonne",)]), "casse": None, "pendue": None}),
    ("lectures à côté : une base pendue ne retient pas le plan", time.monotonic() - debut < 3),
    ("lectures à côté : deux à la fois au plus", len(maxi) == 8 and max(maxi) <= 2),
]
pleines = donnees(offres=[offre(f"x{i}", 20, 1, True) for i in range(5)])
CAS += [
    ("offres pleines : aucune relève, résolution simultanée dite", "si une offre est refusée" not in "\n".join(ds.lignes_offres(pleines))
     and "en même temps" in "\n".join(ds.lignes_offres(pleines))),
    ("coach offert : « offre faite », jamais « à déplacer »", "offre faite" in "\n".join(ds.tableau_coachs([
        "Assistant FRM : Edward Rask (57 ans, note 70, 31 en match) à la place de Anders Skaug (29) : gain +2 — offre déjà déclarée faite"])[0])),
    ("Huaraz : tirs lus côté nous, page absente dite", [x for x in ds.tournoi([
        {"quand": "28/12 17:45", "dom": False, "home": "Litija", "away": "Huaraz", "home_score": 0, "away_score": 2, "my_result": "W", "tirs_dom": None, "tirs_ext": None}], MOY)
        if x.startswith("| 2")] == ["| 28/12 17:45 | Litija | Victoire 2-0 | — | page du match pas en base |"]),
    ("choix de draft : le rang de chaque tour", ds.ligne_choix([{"tour": 1, "rang": 2}, {"tour": 3, "rang": 42}])[0]
     == "Tes choix de draft : 1er tour = n° 2 · 3e tour = n° 42"),
]
# 30/12 (utilisateur) : « contre-offre pas dans les News, mais dans les News il n'y a pas « le joueur a répondu à votre offre », donc tu ne demandes pas »,
# « tu n'as pas besoin de me donner les chiffres, tu me diras simplement accepte ou refuse »
CONTE, BURNS = nego("Antonio Conte", 26, 3830000, 4420000), nego("Gerard Burns", 31, 1940000, 2100000)
dit = lambda joueur, quand: {"joueur": joueur, "quand": quand}  # noqa: E731
sujets = lambda **k: ds.sujets_ouverts(donnees(offres=[], negos=[CONTE, BURNS], **k), REEL, FIN, NUIT)  # noqa: E731
PC = {"Antonio Conte": 73, "Gerard Burns": 66, "Nul": 58}
recue = lambda nom="Antonio Conte", age=26, demande=4420000, ans=5, **k: ds.contre_offres(  # noqa: E731
    donnees(negos=[nego(nom, age, 3830000, 4500000, demande=demande, ans=ans, **{"tours": 3, "releve": "2026-12-29T22:00:00", **k})], potentiel=PC), NUIT)
vide = "\n".join(ds.section(donnees(negos=[CONTE, BURNS], potentiel=PC), NUIT))
CAS += [
    ("négociation ouverte, aucune News d'un joueur : Contract talks n'est pas demandé", sujets()["reponses"] == [] and sujets(nouvelles=[dit("Un Autre", "2026-12-29T11:40:00")])["reponses"] == []
     and "Contract talks, puis Salary cap" not in ecrans(REEL, 4, NUIT, sujets())),
    ("une News dit qu'un joueur a répondu depuis le relevé : demandé, la raison le nomme", sujets(nouvelles=[dit("Antonio Conte", "2026-12-29T11:40:00")])["reponses"] == ["Antonio Conte"]
     and any("| Conte : réponse à ton offre |" in l for l in tableau(REEL, 4, NUIT, sujets(nouvelles=[dit("Antonio Conte", "2026-12-29T11:40:00")])))),
    ("la News date d'avant le relevé de Contract talks : la réponse est déjà lue", sujets(nouvelles=[dit("Antonio Conte", "2026-12-28T11:40:00")])["reponses"] == []),
    ("pas de contre-offre : aucune ligne à décider, les chiffres restent dans le tableau du détail", ds.contre_offres(donnees(negos=[CONTE, BURNS], potentiel=PC), NUIT) == []
     and "- Contre-offre" not in vide and "| Antonio Conte | accepte si 4 420 000 $" in vide),
    ("contre-offre : accepte, refuse, ou relance à X", [recue()[0][1], recue(demande=5000000)[0][1], recue(demande=5000000, humeur="angry")[0][1], recue(nom="Nul", age=21)[0][1]]
     == ["accepte", "relance à 4 500 000 $, 5 ans au plus", "refuse", "refuse"]),
    ("contre-offre lue il y a plus d'un jour : on ne sait pas s'il a déjà répondu, rien", recue(releve="2026-12-28T20:00:00") == []),
]
ko = [c for c, ok in CAS if not ok]
for c in ko:
    print("KO", c)
print(f"{len(CAS) - len(ko)}/{len(CAS)}")
if ko:
    raise SystemExit(1)

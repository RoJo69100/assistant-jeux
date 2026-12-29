"""Routine de début de saison Hockey Nation (28/12). Cas tirés des décisions du soir. Lancement : python -I pipelines/test_debut_saison_hockeynation.py"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import debut_saison_hockeynation as ds  # noqa: E402
import projection_hockeynation as ph  # noqa: E402

R = ph.reglages()


def jr(nom, poste, age, note, pot, fin=False, eq="PRO"):
    return {"nom": nom, "equipe": eq, "age": age, "poste": poste, "postes": [poste], "note": note, "pot_max": pot, "fin_de_contrat": fin}


def nego(nom, age, actuel, premiere, statut="waiting_for_gm", gardien=False, humeur="happy"):
    return {"releve": "2026-12-28 22:36:00", "nom": nom, "age": age, "gardien": gardien, "actuel": actuel, "statut": statut, "humeur": humeur, "premiere": premiere}


def offre(nom, age, salaire, elc, gardien=False):
    return {"releve": "2026-12-28 22:34:00", "nom": nom, "age": age, "id": nom, "salaire": salaire, "elc": elc, "gardien": gardien}


def libre(nom, postes, age, note, pot):
    return {"id": nom, "nom": nom, "age": age, "note": note, "postes": postes, "pot": pot}


def donnees(**plus):
    joueurs = [jr("Vieux Def", "LD", 31, 66, 66, True), jr("A G", "G", 29, 73, 75, True), jr("B G", "G", 29, 69, 69)]
    d = {"R": R, "joueurs": joueurs, "annees": [ph.annee(joueurs, n, R) for n in range(R["saisons"] + 1)], "marge": 4658000,
         "offres": [offre("Black", 20, 4651000, False, True), offre("Futselaar", 19, 1650000, True), offre("Jo", 21, 935000, True)],
         "libres": [libre("Schmidt", '["RW", "C"]', 19, 59, "(64,97)"), libre("Barnett", '["LD"]', 18, 63, "(67,79)"),
                    libre("Zed", '["LW"]', 19, 40, "(41,60)"), libre("Vieux", '["LD"]', 22, 65, "(65,90)"), libre("Moreau", '["LD"]', 21, 59, "(60,81)"),
                    libre("Futselaar", '["LW"]', 19, 68, "(69,89)")],
         "elc": {"Schmidt": {"salaire": 1000000, "possible": "true"}}, "negos": [], "potentiel": {}, "scouts": []}
    d.update(plus)
    return d


d = donnees()
noms = [j["nom"] for j in ds.recrues(d)]
P = {"Conte": 73, "de Bruin": 72, "Burns": 66, "Jas": 95, "Nul": 58, "A G": 75, "Vieux Def": 66, "Munk": 66}
n = lambda **k: ds.decision(nego(**k), donnees(potentiel=P))  # noqa: E731
texte = "\n".join(ds.section(donnees(negos=[nego("Conte", 26, 3830000, 4420000)], potentiel=P,
                                     scouts=[{"scout": "Rob Gardner", "rang": 12, "joueur": "Roberto Eichmann"}])))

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
    ("agent plus content : on arrête de relancer", n(nom="Conte", age=26, actuel=1, premiere=2, humeur="neutral").endswith("arrête de relancer et demande-moi")),
    ("si tout signe : marge dite et ELC à descendre nommés", "Si tout signe : -2 578 000 $. Descends en U21 avant le prochain match PRO : Futselaar, Jo (marge 7 000 $)." in texte),
    ("scouts : chaque joueur avec son numéro de draft", "| Rob Gardner | n° 12 Roberto Eichmann |" in texte),
]
import datetime as dt  # noqa: E402

MAINTENANT = dt.datetime(2026, 12, 29, 0, 12)
HIER = {r: dt.datetime(2026, 12, 28, 22, 0) for _, r, _ in ds.EXPORTS_JOUR}
vue = max((Path(__file__).resolve().parents[1] / "sql" / "gold").glob("*.sql"),
          key=lambda f: ("create or replace view gold.hn_training_plan" in f.read_text(encoding="utf-8"), f.name)).read_text(encoding="utf-8")
CAS += [
    ("29/12 : relevés d'hier soir redemandés (réponses et Frenzy du jour)", [e for _, _, e in ds.exports_du_jour(HIER, 3, MAINTENANT)] == [e for e, _, _ in ds.EXPORTS_JOUR]),
    ("relevé du jour : pas redemandé", ds.exports_du_jour({r: MAINTENANT for r in HIER}, 3, MAINTENANT) == []),
    ("après le jour 35 : rien", ds.exports_du_jour(HIER, 36, MAINTENANT) == []),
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
          "liens": '{"coach": "Benjamin Mader", "team1": "Chomelix Cows", "team2": "Humberside Hawks"}'}]
sys.path.insert(0, str(Path(__file__).resolve().parent))
import aujourdhui as auj  # noqa: E402

CAS += [
    ("offre refusée : dite, avec le club choisi", "| Benjamin Mader | Head coach des Chomelix Cows | Humberside Hawks |" in ds.lignes_refus(REFUS)
     and "1 offre(s) refusée(s)" in ds.banniere_refus(REFUS)[0] and ds.lignes_refus([]) == []),
    ("Contract talks : en dernier, pas urgent", ds.tableau_exports(["Contract talks", "Salary cap"], {}, {})[-2] == "| Contract talks | prolongations : accepter ou relancer | pas urgent | — |"),
    ("« tout fait pour Huaraz » : plus rien demandé", ds.huaraz_fait("- 11:31 — huaraz lamas : tout fait", auj.deja, "Huaraz Lamas")
     and not ds.huaraz_fait("- rien", auj.deja, "Huaraz Lamas")),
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
        if x.startswith("| 2")] == ["| 28/12 17:45 | Litija | Victoire 2-0 | — | page du match absente : à exporter |"]),
    ("choix de draft : le rang de chaque tour", ds.ligne_choix([{"tour": 1, "rang": 2}, {"tour": 3, "rang": 42}])[0]
     == "Tes choix de draft : 1er tour = n° 2 · 3e tour = n° 42"),
]
ko = [c for c, ok in CAS if not ok]
for c in ko:
    print("KO", c)
print(f"{len(CAS) - len(ko)}/{len(CAS)}")
if ko:
    raise SystemExit(1)

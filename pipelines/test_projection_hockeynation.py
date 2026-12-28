"""Fiche de saison et projection Hockey Nation (28/12) : règles de calcul sur joueurs fictifs, puis effectif S28 figé."""
import datetime as dt
import importlib.util
import json
import re
import tempfile
from pathlib import Path

ICI = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("p", ICI / "projection_hockeynation.py")
p = importlib.util.module_from_spec(spec)
spec.loader.exec_module(p)

R = {"saisons": 3, "croissance": [[18, 1.5], [21, 2.0], [24, 2.5], [28, 0.5]], "niveau_pro": {"titulaire": 70, "fond": 65}, "age_depart": 30}


def j(nom, eq, poste, age, note, pot=99, postes=None, fin=False):
    return {"nom": f"X {nom}", "equipe": eq, "age": age, "poste": poste, "postes": postes or [poste], "note": note, "pot_max": pot, "elc": False, "fin_de_contrat": fin}


def noms(v):
    return [p.court(x) for x in v]


def proche(a, b):
    return abs(a - b) < 1e-9


double = p.repartir([j("A", "PRO", "RW", 25, 70, postes=["RW", "C"])] + [j(f"R{k}", "PRO", "RW", 25, 60 + k) for k in range(4)])
an1 = p.annee([j("Vieux", "PRO", "LD", 29, 80, fin=True), j("Sous", "PRO", "LD", 29, 71), j("Farm", "FRM", "LD", 33, 79), j("Jeune", "U21", "LD", 20, 60),
               j("Moss", "U17", "C", 17, 68), j("Petit", "U17", "C", 16, 40), j("Inconnu", "U21", "G", 18, None, None)], 1, R)
an2 = p.annee([j("Sous", "PRO", "LD", 29, 71)], 2, R)
D = json.loads((ICI / "jeu_essai" / "hn_effectif_s28.json").read_text(encoding="utf-8"))["joueurs"]
VRAI = p.reglages()
annees = [p.annee(D, n, VRAI) for n in range(VRAI["saisons"] + 1)]
besoins = dict(p.besoins(annees, VRAI))
JOUR = dt.date(2026, 12, 28)
md, page = p.rendre_md(annees, 28, JOUR, VRAI, D), p.rendre_html(annees, 28, JOUR, VRAI, D)
faire = p.a_faire(annees, 28, D, VRAI)


def ecrits(base):
    with tempfile.TemporaryDirectory() as t:
        f, h = p.ecrire(28, JOUR, D, base=base, dossier=t)
        return p.EN_BASE in f.read_text(encoding="utf-8") and h.exists()


tous = [x["nom"] for e in p.EQUIPES for v in annees[2][e].values() for x in v]

plein = [j(f"D{k}", "PRO", "LD", 25, 70 - k) for k in range(3)] + [j("Surplus", "PRO", "LD", 19, 43)]
trop = p.annee(plein, 0, R)
vets = [j("Bon", "PRO", "G", 29, 73, 75, fin=True), j("Petit", "FRM", "G", 25, 55, 60), j("Solide", "PRO", "G", 27, 69, 69),
        j("Ailier", "PRO", "LW", 31, 66, 66, fin=True)] + [j(f"L{k}", "PRO", "LW", 24, 66 + k) for k in range(4)]
garde = p.a_garder([p.annee(vets, n, R) for n in range(2)], vets, R)
nul = j("Nul", "PRO", "RD", 21, 47, 58, fin=True)

CAS = [
    ("en trop en PRO : nommé dans la fiche et dans la page", p.phrase_en_trop([trop]) == "En trop en PRO, sans place dans les 20 : Surplus (LD, 43)."
     and "En trop en PRO" in md and "En trop en PRO" in page),
    ("personne en trop : aucune phrase", p.phrase_en_trop([p.annee(plein[:3], 0, R)]) == ""),
    ("en route : compté dans l'équipe d'arrivée", [x["equipe"] for x in p.arrivees([j("K", "PRO", "RW", 19, 56), j("A", "PRO", "RW", 21, 55)], {"X K": "U21"})] == ["U21", "PRO"]),
    ("mouvement déclaré : appliqué tant qu'aucun roster plus récent ne montre le joueur", p.declares([{"nom": "X H", "equipe": "FRM", "depuis": "2026-12-28T20:42"}], {"X H": "2026-12-28T09:04"}) == {"X H": "FRM"}
     and p.declares([{"nom": "X H", "equipe": "FRM", "depuis": "2026-12-28T20:42"}], {"X H": "2026-12-28T21:30"}) == {}),
    ("30 ans et plus : gardé un an si le remplaçant est trop faible, pas s'il fait l'affaire", [(p.court(v), p.court(x)) for v, x in garde] == [("Bon", "Petit")]),
    ("potentiel max sous la note des remplaçants : jamais prolongé", p.a_prolonger([nul], R) == ([], []) and p.a_n(nul, 1, R) is None and p.a_n(nul, 0, R) is not None
     and "À ne pas prolonger, potentiel max sous 65 : Nul (47)." in p.phrase_contrats([nul], 28, R)),
    ("progression : somme des saisons, tranche par âge", proche(p.note_future(j("A", "PRO", "C", 21, 60), 2, R), 64.5)),
    ("progression : jamais au-dessus du potentiel max", p.note_future(j("A", "PRO", "C", 21, 60, 61), 3, R) == 61),
    ("progression : une note déjà au-dessus du potentiel lu ne baisse pas", p.note_future(j("A", "PRO", "C", 21, 60, 58), 1, R) == 60),
    ("progression : 0 après la dernière tranche", p.note_future(j("A", "PRO", "C", 29, 60), 1, R) == 60),
    ("note inconnue : reste inconnue, sans plantage", p.note_future(j("A", "U21", "G", 18, None, None), 2, R) is None),
    ("double poste : bouche le trou au lieu d'être en trop", noms(double[0]["C"]) == ["A"] and len(double[0]["RW"]) == 4 and not double[1]),
    ("30 ans et contrat fini : parti ; 30 ans sous contrat : compté une saison", "Vieux" not in noms(an1["PRO"]["LD"]) and "Sous" in noms(an1["PRO"]["LD"])),
    ("30 ans, deux saisons plus tard : parti", an2["PRO"]["LD"] == []),
    ("un vétéran du FRM ne prend pas la place d'un jeune en PRO", noms(an1["PRO"]["LD"]) == ["Sous", "Jeune"]),
    ("un U17 de 17 ans devient U21 « à drafter », jamais PRO", noms(an1["U21"]["C"]) == ["Moss"] and an1["U21"]["C"][0]["a_drafter"] and an1["PRO"]["C"] == []),
    ("U17 plus jeune : reste en U17", noms(an1["U17"]["C"]) == ["Petit"]),
    ("note inconnue : tient sa place en U21, jamais en PRO", noms(an1["U21"]["G"]) == ["Inconnu"] and an1["PRO"]["G"] == []),
    ("manques : None sans joueur, écart au niveau sinon", p.manques({**{q: [] for q in p.QUOTA}, "LD": [j("A", "PRO", "LD", 25, 66), j("B", "PRO", "LD", 25, 70)]}, R)["LD"] == [4, 0, None]),
    ("note à acheter : plus basse quand la marge de progression est plus grande", p.note_a_acheter(21, R) == 63 and p.note_a_acheter(27, R) == 69),
    ("saison en cours : équipes réelles", all(x["equipe"] == e for e in p.EQUIPES for v in annees[0][e].values() for x in v)),
    ("personne deux fois", len(tous) == len(set(tous))),
    ("quota de chaque poste respecté sur 4 saisons", all(len(a[e][q]) <= n for a in annees for e in p.EQUIPES for q, n in p.QUOTA.items())),
    ("S28 : la défense gauche manque chaque saison", besoins["LD"] == [3, 3, 3, 3]),
    ("S28 : plus de gardien au niveau dès S29", besoins["G"][0] == 0 and besoins["G"][1] == 2),
    ("à chercher : défense gauche et gardien d'abord, avec le départ de Kovalev", faire[0].startswith("Défenseur gauche") and faire[1].startswith("Gardien") and "Kovalev finit son contrat" in faire[1]),
    ("contrats : les joueurs de moins de 30 ans à prolonger sont nommés", "Conte (73)" in md and "Kovalev (73)" in md),
    ("couleurs de la fiche : reprises de l'intersaison", p.categorie(j("A", "PRO", "C", 21, 50, 95)) == "future" and p.categorie(j("A", "PRO", "C", 24, 50, 95)) == "devenir"
     and p.categorie(j("A", "PRO", "C", 24, 50, 60)) == "bouche" and p.categorie(j("A", "PRO", "C", 31, 50, 95)) == "vieux"),
    ("fiche : les 4 équipes, en plus compris", all(f"## {e} aujourd'hui" in md for e in ("FRM", "U21", "U17")) and "## Équipe PRO" in md and "En plus : " in md),
    ("mots : jamais « x sur y » ni « sous le niveau » ; le joueur trop faible est nommé avec ses points manquants", not any(re.search(r"\d sur \d|sous le niveau", x) for x in (md, page))
     and "| LD | Burns 66 (il manque 4), Munk 66 (il manque 4), Koukal 63 (il manque 2) |" in md and "Koukal 63 (il manque 2)" in page),
    ("mots : l'équipe complète est dite complète", p.effectif_complet(annees) == "L'équipe PRO est complète aujourd'hui : chaque place a son joueur." and p.effectif_complet(annees) in md and "est complète" in page),
    ("mots : jamais de point d'interrogation à la place d'une note", "Nakipov note pas lue" in md and " ? " not in md and ">?<" not in page and "note pas lue" in page),
    ("fiche écrite depuis la base : elle le dit ; depuis une liste : non", ecrits(True) and not ecrits(False)),
    ("remarque d'équipe : dite dans la fiche et dans la page", "Il en manque un." in p.rendre_md(annees, 28, JOUR, VRAI, D, {"FRM": "Il en manque un."})
     and "Il en manque un." in p.rendre_html(annees, 28, JOUR, VRAI, D, {"FRM": "Il en manque un."})),
    ("page : complète, 4 saisons, noms échappés", page.startswith("<!DOCTYPE html>") and "S31 (N+3)" in page and "Hakkarainen" in page and "<script" not in page),
    ("tranches de croissance rangées par âge", [a for a, _ in VRAI["croissance"]] == sorted(a for a, _ in VRAI["croissance"])),
]
ko = [n for n, ok in CAS if not ok]
for n in ko:
    print("KO", n)
print(f"{len(CAS) - len(ko)}/{len(CAS)}")
raise SystemExit(1 if ko else 0)

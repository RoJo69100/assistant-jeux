"""Test global des règles d'intersaison Hockey Nation (consignes utilisateur du 22/12), sur données fictives."""
import importlib.util
import json
from pathlib import Path

spec = importlib.util.spec_from_file_location("i", Path(__file__).resolve().parent / "intersaison_hockeynation.py")
i = importlib.util.module_from_spec(spec)
spec.loader.exec_module(i)


def j(nom, eq, poste, age=25, note=60, postes=None, elc=False, forts=("SHO", "PAS"), faible="DEF"):
    return {"nom": nom, "equipe": eq, "age": age, "poste": poste, "postes": postes or [poste], "note": note,
            "elc": elc, "forts": list(forts), "faible": faible}


D = {"partent": ["Vieux Blednov"], "monte_pro": [], "monte_plus_tard": ["Frm Koukal"], "a_verifier": ["Frm Jeune"], "vers_u21": ["Frm Jeune"], "farm": ["U Farm"],
     "liberes": ["Frm Libre"], "import": "Imp Ok"}
JOUEURS = [j("Vieux Blednov", "PRO", "RW"), j("Pro C1", "PRO", "C"), j("Pro Double", "PRO", "RW", postes=["RW", "C"]), j("Pro R1", "PRO", "RW"), j("Pro R2", "PRO", "RW"),
           j("Frm Koukal", "FRM", "LD"), j("Frm Jeune", "FRM", "RW", age=18, elc=True), j("Frm Libre", "FRM", "C"),
           j("U Farm", "U21", "LW", age=21), j("U Sort", "U21", "LW", age=21), j("U Reste", "U21", "G", age=20),
           j("Junior Sort", "U17", "C", age=17), j("Junior Reste", "U17", "C", age=16)]
C = i.composer(JOUEURS, D)


def noms(eq, poste):
    return [x["nom"] for x in C[eq]["postes"][poste]]


CAS = [
    ("20 cases par équipe, ni plus ni moins",
     all(sum(len(v) for v in C[e]["postes"].values()) + sum(C[e]["vides"].values()) == 20 for e in i.EQUIPES)),
    ("aucun poste au-dessus du quota",
     all(len(C[e]["postes"][p]) <= n for e in i.EQUIPES for p, n in i.QUOTA.items())),
    ("joueur non prolongé absent partout", not any("Vieux" in n for e in i.EQUIPES for p in i.QUOTA for n in noms(e, p))),
    ("double poste comble le trou", "Pro Double" in noms("PRO", "C")),
    ("montée FRM vers PRO", "Frm Koukal" in noms("PRO", "LD") and "Frm Koukal" not in noms("FRM", "LD")),
    ("ELC redescend en U21", "Frm Jeune" in noms("U21", "RW")),
    ("21 ans : farm en FRM, sinon sort", "U Farm" in noms("FRM", "LW") and "U Sort" in C["U21"]["sorties"]),
    ("20 ans reste en U21", "U Reste" in noms("U21", "G")),
    ("U17 à 18 ans sort", "Junior Sort" in C["U17"]["sorties"] and "Junior Reste" in noms("U17", "C")),
    ("libéré listé en sortie", "Frm Libre" in C["FRM"]["sorties"]),
    ("descente refusée sans ELC", i.erreurs([j("X", "PRO", "C")], {**D, "vers_u21": ["X"]}) != []),
    ("nom de décision inconnu refusé", any("introuvable" in e for e in i.erreurs(JOUEURS, {**D, "partent": ["Nul"]}))),
    ("FRM pas montable cette saison", i.erreurs(JOUEURS, {**D, "monte_pro": ["Frm Koukal"]}) != []),
    ("FRM de moins de 25 ans non libérable", i.erreurs(JOUEURS + [j("Frm Petit", "FRM", "C", age=22)], {**D, "liberes": ["Frm Petit"]}) != []),
    ("décisions valides : aucune erreur", i.erreurs(JOUEURS, D) == []),
]
N = JOUEURS + [{**j("Nde", "U17", "RD", age=17), "nde": True}, j("U Vieux", "U21", "RD", age=21)]
R2 = i.composer(N, D)
CAS += [
    ("U17 non draftable de 17 ans monte en U21", "Nde" in [x["nom"] for x in R2["U21"]["postes"]["RD"]]),
    ("trou FRM évitable signalé", any("U Vieux" in e for e in i.trous_evitables(R2, N, D))),
    ("trou FRM comblé : plus d'erreur", not any("RD" in e for e in i.trous_evitables(i.composer(N, {**D, "farm": ["U Farm", "U Vieux"]}), N, {**D, "farm": ["U Farm", "U Vieux"]}))),
]
CAS += [("couleurs : star, place, trou, inconnu",
         [i.couleur(18, 95), i.couleur(23, 95), i.couleur(25, 90), i.couleur(26, 95), i.couleur(21, 61), i.couleur(20, None)]
         == ["🟦", "🟪", "🟪", "🟩", "🟥", "⬜"])]
reel = json.loads((Path(__file__).resolve().parent.parent / "outputs/hockeynation/intersaison-s28.json").read_text(encoding="utf-8"))
une = [cibles[0] for cibles in reel["draft"].values()]
CAS += [("draft : une cible 1 différente par choix", len(set(une)) == len(une)),
        ("draft : les cibles 1 couvrent défense gauche, droite et gardien", {"LD", "RD", "G"} <= {c.split()[-2] for c in une})]
CAS += [("draft : après le premier choix, la cible 1 n'est pas déjà partie (rang >= numéro - 5)",
         all(int(c[0].split("(")[1][:-1]) >= int(n) - 5 for n, c in list(reel["draft"].items())[1:]))]
essai = json.loads((Path(__file__).resolve().parent / "jeu_essai" / "hn_effectif_s27.json").read_text(encoding="utf-8"))
obtenu = i.proposer(essai["joueurs"], essai["signes"])
CAS += [(f"effectif reproduit : {k}", sorted(obtenu[k]) == sorted(v)) for k, v in essai["attendu"].items()]
ko = [nom for nom, ok in CAS if not ok]
for nom in ko:
    print("KO", nom)
print(f"{len(CAS) - len(ko)}/{len(CAS)}")
raise SystemExit(1 if ko else 0)

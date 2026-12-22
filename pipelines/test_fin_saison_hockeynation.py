"""Page et décisions de la commande unique de fin de saison Hockey Nation (sans base)."""
import contextlib
import importlib.util
import io
import tempfile
from pathlib import Path

spec = importlib.util.spec_from_file_location("f", Path(__file__).resolve().parent / "fin_saison_hockeynation.py")
f = importlib.util.module_from_spec(spec)
spec.loader.exec_module(f)

COMPOS = "# C\n\nintro\n\n## PRO\n\n| Poste | 1 |\n|---|---|\n| C | 🟩 A |\n"
D = {**f.SQUELETTE, "partent": ["Blednov"], "farm": ["Roponen", "Daněk"], "liberes": ["Gmür"], "monte_pro": ["Arnold"], "import": "Lamb",
     "draft": {"8": ["A RD (1)", "B LW (24)"], "28": ["C RW (46)"]}, "echeance_draft": "26/12 20:00"}
FAIT = {**D, "saisi": {"draft": {"8": D["draft"]["8"], "28": ["Z LD (2)"]}, "import": "Lamb", "farm": ["Daněk"],
                       "liberes": ["Gmür"], "partent": ["Blednov"]}}
# nom, âge, note, salaire, salaire suivant, fin du contrat suivant
FINS = [("Slava Blednov", 33, 74, 4370000, None, None), ("Jo Jeune", 24, 63, 900000, 1960000, 30),
        ("Ed Libre", 27, 60, 800000, None, None)]
a_faire, rien = f.actions(FAIT, FINS), f.actions({**FAIT, "farm": ["Daněk"], "draft": FAIT["saisi"]["draft"]}, FINS[:1])
neuf = f.actions(D, FINS)
contrats = f.contrats(FINS, FAIT, (57900000, 50884000, 22, 2925000, 4091000), 28)
md = f.assembler(29, a_faire, contrats, COMPOS, D["draft"], "Lamb", "")
CAS = [
    ("actions : seul ce qui n'est pas déclaré saisi", "n° 28 (C)" in a_faire and "n° 8" not in a_faire and "Roponen" in a_faire
     and "Daněk" not in a_faire and "Import" not in a_faire and "Blednov" not in a_faire),
    ("actions : rien de saisi, tout est demandé", all(x in neuf for x in ("n° 8", "Lamb", "Roponen", "Daněk", "Gmür", "Blednov"))),
    ("actions : montées en note de début de saison, pas en action", "Arnold" in a_faire.split("Au début")[1] and "Arnold" not in a_faire.split("Au début")[0]),
    ("actions : contrat qui finit sans décision", "prolongation de Ed Libre" in a_faire),
    ("actions : tout saisi", "Rien à saisir" in rien),
    ("contrats et plafond calculés", all(x in contrats for x in ("Blednov", "laisser partir (fait)", "déjà prolongé à 1,96 M", "à décider", "57,90 M", "marge 4,09 M"))),
    ("tableau de draft tiré des décisions", "| n° 8 | A RD (1) | B LW (24) |  |" in md),
    ("compositions, légende et import", "### PRO" not in md and "## Équipe PRO" in md and "🟦" in md and "Lamb" in md),
    ("sans rôles ni actions : pas de section vide",
     "Rôles" not in f.assembler(29, "", "", COMPOS, {}, "", "") and "## Actions" not in f.assembler(29, "", "", COMPOS, {}, "", "")),
    ("squelette de décisions complet",
     set(f.SQUELETTE) == {"partent", "monte_pro", "monte_plus_tard", "a_verifier", "vers_u21", "farm", "liberes", "signes", "import",
                          "draft", "saisi", "echeance_draft"}),
]


def ordre_des_lancements():
    """Main() à vide avec de faux modules : les tests doivent lire les décisions déjà écrites."""
    vide = {}

    class Faux:
        LEGENDE = ""

        def lire(self):
            return []

        def executer(self, q):
            return [], []

        def proposer(self, *a, **k):
            return {"partent": ["A"]} if len(a) == 2 and a[1] == [] else {"8": ["X RD (1)"]}

        def proposer_import(self, donnees):
            return "Lamb"

        def composer(self, *a):
            return {"U21": {"vides": {"G": 0}}}

        def verifier(self, draft):
            return []

    def lancer(*args):
        if (args[0].startswith("test_") or args[0] == "intersaison_hockeynation.py") and "vide" not in vide:
            vide["vide"] = not f.json.loads((f.HN / "intersaison-s29.json").read_text())["draft"]
        return f.subprocess.CompletedProcess(args, 0, "", "")

    with tempfile.TemporaryDirectory() as t:
        f.HN, f.BRIEFS, f.RACINE = Path(t), Path(t), Path(t)
        (Path(t) / "intersaison-s29.json").write_text(f.json.dumps(f.SQUELETTE))
        f._module, f.lancer, f.page = lambda nom: Faux(), lancer, lambda *a: None
        f.sys.argv = ["x", "29"]
        with contextlib.redirect_stdout(io.StringIO()):
            f.main()
    return vide["vide"] is False


CAS.append(("les tests passent après l'écriture des décisions (lancement à vide)", ordre_des_lancements()))
ko = [nom for nom, ok in CAS if not ok]
for nom in ko:
    print("KO", nom)
print(f"{len(CAS) - len(ko)}/{len(CAS)}")
raise SystemExit(1 if ko else 0)

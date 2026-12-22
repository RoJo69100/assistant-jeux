"""Page et décisions de la commande unique de fin de saison Hockey Nation (sans base)."""
import contextlib
import importlib.util
import io
import tempfile
from pathlib import Path

spec = importlib.util.spec_from_file_location("f", Path(__file__).resolve().parent / "fin_saison_hockeynation.py")
f = importlib.util.module_from_spec(spec)
spec.loader.exec_module(f)

BRIEF = "# T\n\n## Actions, dans l'ordre\n\n| Action |\n|---|\n| signer |\n\n## Draft (x)\n\nvieux tableau\n\n## Contrats PRO qui finissent\n\nBlednov\n"
COMPOS = "# C\n\nintro\n\n## PRO\n\n| Poste | 1 |\n|---|---|\n| C | 🟩 A |\n"
md = f.assembler(29, BRIEF, COMPOS, {"8": ["A RD (1)", "B LW (24)"]}, "Lamb", "")
CAS = [
    ("actions et contrats repris du point d'intersaison", "signer" in md and "Blednov" in md),
    ("tableau de draft tiré des décisions, pas de l'ancien texte", "| n° 8 | A RD (1) | B LW (24) |  |" in md and "vieux" not in md),
    ("compositions, légende et import", "### PRO" not in md and "## Équipe PRO" in md and "🟦" in md and "Lamb" in md),
    ("sans rôles ni point d'intersaison : pas de section vide",
     "Rôles" not in f.assembler(29, "", COMPOS, {}, "", "") and "## Actions" not in f.assembler(29, "", COMPOS, {}, "", "")),
    ("squelette de décisions complet",
     set(f.SQUELETTE) == {"partent", "monte_pro", "monte_plus_tard", "a_verifier", "vers_u21", "farm", "liberes", "signes", "import", "draft"}),
]

def ordre_des_lancements():
    """Main() à vide avec de faux modules : les tests doivent lire les décisions déjà écrites."""
    vide = {}

    class Faux:
        LEGENDE = ""

        def lire(self):
            return []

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

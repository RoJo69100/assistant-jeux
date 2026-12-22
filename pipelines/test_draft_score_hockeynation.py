"""Talents éliminatoires à la draft Hockey Nation (règle utilisateur du 22/12)."""
import importlib.util
import json
from pathlib import Path

spec = importlib.util.spec_from_file_location("d", Path(__file__).resolve().parent / "draft_score_hockeynation.py")
d = importlib.util.module_from_spec(spec)
spec.loader.exec_module(d)

CAS = [
    ("D faible DEF", "RD", ["SKA", "DSC"], "DEF", True),
    ("D aucun fort clé", "LD", ["PWR", "PAS"], "SHO", True),
    ("D conforme", "RD", ["SKA", "CHK"], "PAS", False),
    ("ailier faible SHO", "LW", ["PAS", "SKA"], "SHO", True),
    ("ailier faible DEF", "LW", ["SHO", "PAS"], "DEF", False),
    ("ailier faible SKA, fort PAS", "LW", ["PWR", "PAS"], "SKA", False),
    ("ailier aucun fort clé", "RW", ["PWR", "DEF"], "CHK", True),
    ("centre fort FOF", "C", ["FOF", "DEF"], "CHK", False),
    ("talents non vus", "RW", None, None, False),
]

L = lambda score, rang, pot, txt="SHO+PAS / -DEF", motif=None: (score, rang, f"r{rang}", "LW", 1.0, pot, txt, motif)
ordre = [l[1] for l in d.ordre([L(80, 5, "50-70"), L(40, 99, "60-95"), L(90, 2, "60-99", motif="faible SHO")])]
if ordre != [99, 5]:
    print("KO gros potentiel au rang 99 en tête, écarté absent :", ordre)
    raise SystemExit(1)
P = d.par_choix([L(90, 1, "1-2"), L(85, 13, "1-2"), L(80, 20, "1-2"), L(70, 32, "1-2"), L(60, 58, "1-2"), L(50, 76, "1-2")], (8, 28, 48))
if [[l[1] for l in P[c]] for c in (8, 28, 48)] != [[1, 13, 20], [32, 58, 76], [58, 76]]:
    print("KO répartition : rien du premier choix ni ancienne cible 1, remplaçants repris", P)
    raise SystemExit(1)
bon = {"8": ["A RD (1)", "B LW (24)"], "28": ["C LD (46)", "E LW (57)"], "48": ["N G (95)", "C LD (46)"]}
mauvais = {"8": ["A RW (1)"], "28": ["A RW (1)", "C LW (46)"], "48": ["C LW (46)", "A RW (1)"]}
if d.verifier(bon) or len(d.verifier(mauvais)) < 3:
    print("KO contrôle de la liste retenue", d.verifier(bon), d.verifier(mauvais))
    raise SystemExit(1)
reel = json.loads((Path(__file__).resolve().parent.parent / "outputs/hockeynation/intersaison-s28.json").read_text(encoding="utf-8"))
if d.verifier(reel["draft"]):
    print("KO liste de la saison", d.verifier(reel["draft"]))
    raise SystemExit(1)
essai = json.loads((Path(__file__).resolve().parent / "jeu_essai" / "hn_draft_s27.json").read_text(encoding="utf-8"))
obtenu = (d.proposer(essai["entrees"], True), d.proposer_import(essai["entrees"]))
if obtenu != (essai["draft"], essai["import"]):
    print("KO mêmes données, même liste et même import", obtenu)
    raise SystemExit(1)
ko = [nom for nom, poste, forts, faible, attendu in CAS if bool(d.ecarte(poste, forts, faible)) != attendu]
for nom in ko:
    print("KO", nom)
print(f"{len(CAS) - len(ko)}/{len(CAS)}")
raise SystemExit(1 if ko else 0)

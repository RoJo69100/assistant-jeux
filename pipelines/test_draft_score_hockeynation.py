"""Talents éliminatoires à la draft Hockey Nation (règle utilisateur du 22/12)."""
import importlib.util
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
P = d.par_choix([L(90, 1, "1-2"), L(80, 96, "1-2"), L(70, 30, "1-2")], (8, 28, 88))
if [[l[1] for l in P[c]] for c in (8, 28, 88)] != [[1], [30], [96]]:
    print("KO répartition par choix", P)
    raise SystemExit(1)
P = d.par_choix([L(90, 1, "1-2"), L(85, 5, "1-2"), L(80, 9, "1-2"), L(10, 13, "1-2")], (8,))
if [l[1] for l in P[8]] != [1, 5, 13]:
    print("KO filet : une cible classée après le choix", P)
    raise SystemExit(1)
ko = [nom for nom, poste, forts, faible, attendu in CAS if bool(d.ecarte(poste, forts, faible)) != attendu]
for nom in ko:
    print("KO", nom)
print(f"{len(CAS) - len(ko)}/{len(CAS)}")
raise SystemExit(1 if ko else 0)

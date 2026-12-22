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

ko = [nom for nom, poste, forts, faible, attendu in CAS if bool(d.ecarte(poste, forts, faible)) != attendu]
for nom in ko:
    print("KO", nom)
print(f"{len(CAS) - len(ko)}/{len(CAS)}")
raise SystemExit(1 if ko else 0)

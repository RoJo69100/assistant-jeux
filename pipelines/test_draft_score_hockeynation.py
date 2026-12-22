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
P = d.par_choix([L(90, 1, "1-2"), L(85, 5, "1-2"), L(80, 13, "1-2"), L(70, 20, "1-2")], (8,))
if [l[1] for l in P[8]] != [1, 13, 20]:
    print("KO une seule cible avant notre numéro, deux après", P)
    raise SystemExit(1)
P = d.par_choix([L(90, 40, "1-2"), L(80, 60, "1-2"), L(70, 62, "1-2"), L(60, 70, "1-2")], (8, 28, 48))
if [P[c][0][1] for c in (8, 28, 48)] != [40, 60, 62] or [l[1] for l in P[28]] != [60, 62, 70]:
    print("KO cibles 1 différentes, même ordre partout", P)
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
ko = [nom for nom, poste, forts, faible, attendu in CAS if bool(d.ecarte(poste, forts, faible)) != attendu]
for nom in ko:
    print("KO", nom)
print(f"{len(CAS) - len(ko)}/{len(CAS)}")
raise SystemExit(1 if ko else 0)

"""La grille des rôles lit le lineup saisi en jeu (fiche tactique), pas la vue recommandée."""
import importlib.util
from pathlib import Path

spec = importlib.util.spec_from_file_location("r", Path(__file__).resolve().parent / "roles_hockeynation.py")
r = importlib.util.module_from_spec(spec)
spec.loader.exec_module(r)

FICHE = """| poste | dans le jeu aujourd'hui | à saisir | raison | confiance |
|---|---|---|---|---|
| **Gardiens** | | | | |
| G titulaire | A Kov | A Kov | x | moyenne |
| PK4-1 FW2 | B Bled | C Stone 🔁 | x | moyenne |
| mises au jeu | automatique | rien | x | solide |

## Annexe
| L1 | 🔁 Z | Y | X | W |
"""
attendu = [("G", "titulaire", "A Kov"), ("PK4-1", "FW2", "B Bled")]
ok = r.lire_fiche(FICHE) == attendu
print("1/1" if ok else f"KO {r.lire_fiche(FICHE)}")
raise SystemExit(0 if ok else 1)

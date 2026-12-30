"""Onglets en haut d'une fiche, rendu commun à tous les jeux : un cas par règle, sans base.

  python -I pipelines/test_fiche_onglets.py   (code 1 si un cas se trompe)
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fiche_onglets as fo  # noqa: E402

FICHE = """# Jeu — fiche

## À faire

| Sujet | Action |
|---|---|
| Tactique | B 🔁 |

## Entraînement (Équipe → Training)

| Joueur | À mettre |
|---|---|
| A | garder |

## Marché : annonces

Rien.
"""


def test_un_onglet_par_partie_sans_menu():                    # u 30/12 : « les onglets en haut » comme Hockey Nation
    h, n = fo.page(FICHE, "Fiche X", "d")
    assert n == 1 and '<nav><a href="#p0">À faire</a><a href="#p1">Entraînement</a><a href="#p2">Marché</a></nav>' in h, h
    assert h.count("<section id=") == 3 and h.index("<nav>") < h.index("<section") and h.rstrip().endswith("</body></html>")


def test_le_menu_du_jeu_nomme_et_regroupe():
    h, _ = fo.page(FICHE, "Fiche X", "d", (("À faire", "À faire"), ("Entraînement", "Training")))
    assert '<nav><a href="#p0">À faire</a><a href="#p1">Training</a></nav>' in h and '<section id="p2">' in h, h


def test_une_fiche_sans_partie_reste_telle_quelle():
    h, _ = fo.page("# Jeu\n\nRien.\n", "Fiche X", "d")
    assert "<nav>" not in h and "Rien." in h


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    cas = [v for k, v in list(globals().items()) if k.startswith("test_")]
    ko = 0
    for t in cas:
        try:
            t()
            print("OK   ", t.__name__)
        except Exception as x:  # noqa: BLE001
            ko += 1
            print("ECHEC", t.__name__, ":", type(x).__name__, str(x)[:600])
    print(f"{len(cas) - ko}/{len(cas)}")
    sys.exit(1 if ko else 0)

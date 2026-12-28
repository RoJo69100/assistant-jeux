"""Ménage des sorties datées (audit du 21/12, § 2), approuvé par l'utilisateur le 22/12.

python -I pipelines/menage.py            liste ce qui dépasse les seuils
python -I pipelines/menage.py --ecrire   le supprime (git garde l'historique)
Les fait-*.md ne sont jamais touchés : le code les relit tous (décisions, refus, expériences).
Gardé aussi : tout fichier cité par son nom dans un test (pipelines/test_*.py) ou dans une page gardée (lien ou chemin).
"""
import argparse
import datetime as dt
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))  # python -I n'ajoute pas le dossier du script
import heure_paris  # noqa: E402  (28/12 : date de Paris, jamais celle du shell)

RACINE = Path(__file__).resolve().parent.parent
REGLES = (("*/briefs/*.md", 30), ("*/aujourdhui-*.md", 7), ("*/session-*.md", 7), ("*/plan-detail-*.md", 7),
          ("*/police-*.md", 90), ("*/que-faire-*.md", 60), ("*/base-indisponible-*.md", 30))
DATE = re.compile(r"(\d{4}-\d{2}-\d{2})")


def perimes(aujourdhui: dt.date, racine: Path = RACINE) -> list:
    """Fichiers de outputs/ plus vieux que leur seuil (date du NOM ; sans date : gardé), moins ceux qu'un test ou une page gardée cite."""
    racine = Path(racine)
    res = set()
    for motif, jours in REGLES:
        for f in (racine / "outputs").glob(motif):
            m = DATE.search(f.name)
            if m and (aujourdhui - dt.date.fromisoformat(m.group(1))).days > jours:
                res.add(f)
    cites = "".join(f.read_text(encoding="utf-8", errors="replace") for f in (racine / "pipelines").glob("test_*.py")
                    if f.name != "test_menage.py")
    while True:  # une page gardée pour ses liens garde à son tour ses cibles
        pages = [f for f in (racine / "outputs").rglob("*.md") if f not in res]
        texte = cites + "".join(f.read_text(encoding="utf-8", errors="replace") for f in pages)
        garde = {f for f in res if f.name in texte}
        if not garde:
            return sorted(res)
        res -= garde


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--ecrire", action="store_true")
    a = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    fs = perimes(heure_paris.aujourdhui())
    for f in fs:
        print(f.relative_to(RACINE).as_posix())
        if a.ecrire:
            f.unlink()
    print(f"{len(fs)} fichier(s) {'supprimé(s)' if a.ecrire else 'au-delà des seuils'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

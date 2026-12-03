"""03/12 (utilisateur) : l'agent tactique n'écrit plus aucune fiche ; CLAUDE.md et les skills basketvibe-aujourdhui / basketvibe-tactique
renvoient aux scripts fiche_amical_basketvibe.py (amical) et fiche_ligue_basketvibe.py (ligue, coupe)."""
import sys
from pathlib import Path

R = Path(__file__).resolve().parent.parent
FICHIERS = [R / "CLAUDE.md", R / ".claude/skills/basketvibe-aujourdhui/SKILL.md", R / ".claude/skills/basketvibe-tactique/SKILL.md"]
AMICAL = "python -I pipelines/fiche_amical_basketvibe.py <jour> <cle>"
LIGUE = "python -I pipelines/fiche_ligue_basketvibe.py <jour> <cle>"


def cas():
    for f in FICHIERS:
        t = f.read_text(encoding="utf-8")
        yield f"{f.relative_to(R)} : cite les deux scripts de fiche", AMICAL in t and LIGUE in t
        # « lance l'agent tactique » ne doit plus être une consigne à exécuter avec un agent
        yield f"{f.relative_to(R)} : jamais « `lance l'agent tactique` / » comme consigne d'agent", "`lance l'agent tactique` /" not in t
    yield "scripts présents", (R / "pipelines/fiche_amical_basketvibe.py").exists() and (R / "pipelines/fiche_ligue_basketvibe.py").exists()


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    res = list(cas())
    for nom, ok in res:
        print("OK " if ok else "ECHEC ", nom)
    ko = sum(not ok for _, ok in res)
    print(f"{len(res) - ko}/{len(res)}")
    sys.exit(1 if ko else 0)

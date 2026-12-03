"""outputs/basketvibe/learnings.md est gelé le 03/12/2026 (étape 1d-i ter) : historique, plus de nouvelle ligne.

Échoue si une ligne y est ajoutée, retirée ou modifiée (nombre de lignes et empreinte figés au gel). Les paris (conseils) vont dans
outputs/basketvibe/conseils.yaml. Dégel : décision de l'utilisateur seulement, puis nouvelle empreinte ici.

  python -I pipelines/test_learnings_gele.py
"""
import hashlib
import sys
from pathlib import Path

FICHIER = Path(__file__).resolve().parent.parent / "outputs" / "basketvibe" / "learnings.md"
LIGNES_AU_GEL = 322
EMPREINTE_AU_GEL = "7da385f040f3366f03f5be6c225578dc500c24561c7222748dfc35a6b9b0681d"


def _ecrit_learnings(chemin: Path) -> bool:
    """Une ligne demande-t-elle d'ajouter un conseil C-nnn dans learnings.md ?"""
    if not chemin.exists():
        return False
    for l in chemin.read_text(encoding="utf-8").splitlines():
        b = l.lower()
        if "learnings.md" in b and "conseil" in b and any(m in b for m in ("ajoute", "écris dans", "ajoute-y")) \
                and "gelé" not in b and "conseils_basketvibe.py ajouter" not in b:
            return True
    return False


def main() -> int:
    octets = FICHIER.read_bytes()
    texte = octets.decode("utf-8")
    n = texte.count("\n")
    cas = [("en-tête « GELÉ le 03/12/2026 »", "GELÉ le 03/12/2026 : historique, plus de nouvelle ligne" in texte),
           (f"aucune nouvelle ligne ({n} contre {LIGNES_AU_GEL} au gel)", n <= LIGNES_AU_GEL),
           ("contenu identique au gel (sha256)", hashlib.sha256(octets).hexdigest() == EMPREINTE_AU_GEL)]
    # 03/12 : agents, fiches BasketVibe et skill du plan écrivent les conseils par « conseils_basketvibe.py ajouter »
    racine = FICHIER.parent.parent.parent
    for f in ["academie.md", "transferts.md", "match.md", "analyste.md"]:
        cas.append((f"agent {f} : pas d'écriture de conseil dans learnings.md", not _ecrit_learnings(racine / ".claude" / "agents" / f)))
    for f in ["tactique.md", "academie.md", "transferts.md", "match.md", "entrainement.md"]:
        cas.append((f"fiche basketvibe/{f} : pas d'écriture de conseil dans learnings.md",
                    not _ecrit_learnings(racine / "docs" / "fiches" / "basketvibe" / f)))
    cas.append(("skill basketvibe-aujourdhui : conseils lus dans conseils.yaml",
                "conseils.yaml" in (racine / ".claude" / "skills" / "basketvibe-aujourdhui" / "SKILL.md").read_text(encoding="utf-8")))
    for nom, ok in cas:
        if not ok:
            print("ÉCHEC", nom, "— learnings.md est gelé : écrire dans outputs/basketvibe/conseils.yaml")
    ok = sum(ok for _, ok in cas)
    print(f"{ok}/{len(cas)}")
    return 0 if ok == len(cas) else 1


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())

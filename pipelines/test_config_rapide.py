"""30/12 : la configuration d'un jeu, relue des centaines de fois par plan, n'est analysée qu'une fois par contenu.
La porte lance les tests avec `python -I`, donc sans le chargeur C de PyYAML : test_regles_comportement dépassait les 180 s
et plus aucun code ne pouvait être poussé."""
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import yaml  # noqa: E402

import etat_jour as ej  # noqa: E402

TEXTE = "offres: {{seuil: {}}}\ndomaines: {{transferts: {{minimum_effectif: 9}}}}\netat_jour: {{evenements: {{academie: {{cout_test: 1}}}}}}\n"


def cas():
    appels, avant = [], yaml.safe_load

    def compte(x):
        appels.append(1)
        return avant(x)
    with tempfile.TemporaryDirectory() as d:
        f = Path(d) / "jeu.yaml"
        f.write_text(TEXTE.format(1), encoding="utf-8")
        yaml.safe_load = compte
        try:
            un = ej.charger_offres(chemin=f)
            un["seuil"] = 99
            deux = ej.charger_offres(chemin=f)
            ej.charger_personnel(chemin=f)
            n = len(appels)
            f.write_text(TEXTE.format(2), encoding="utf-8")
            trois = ej.charger_offres(chemin=f)
        finally:
            yaml.safe_load = avant
    yield "même contenu : analysé une seule fois pour trois lectures", n == 1
    yield "modifier le résultat ne change pas la lecture suivante", deux["seuil"] == 1
    yield "fichier modifié : relu", trois["seuil"] == 2


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    jeux = list(cas())
    for nom, ok in jeux:
        print("OK " if ok else "ECHEC ", nom)
    print(f"{sum(ok for _, ok in jeux)}/{len(jeux)}")
    sys.exit(0 if all(ok for _, ok in jeux) else 1)

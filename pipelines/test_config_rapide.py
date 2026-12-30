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


def partages():
    """30/12 : mêmes lectures en boucle côté Hockey Nation et conseils, et la même simulation refaite à chaque plan."""
    import conseils
    import echange_hockeynation as ec
    import etat_equipes_hockeynation as ee
    appels, avant = [], yaml.safe_load

    def compte(x):
        appels.append(1)
        return avant(x)
    yaml.safe_load = compte
    try:
        r = [ee.reglages() for _ in range(3)]
        n_regles = len(appels)
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / "conseils.yaml"
            f.write_text("conseils:\n- {id: C-1}\n", encoding="utf-8")
            un = conseils.charger(f)
            un[0]["id"] = "modifié"
            deux = conseils.charger(f)
        n_conseils = len(appels) - n_regles
    finally:
        yaml.safe_load = avant
    yield "réglages Hockey Nation : analysés une fois au plus pour trois lectures", n_regles <= 1 and r[0] == r[2]
    yield "conseils : analysés une fois, sans partager l'objet rendu", n_conseils == 1 and deux == [{"id": "C-1"}]

    R = {"plafond_reel": {"moyenne": 0.6, "ecart": 0.2}, "gains": [[40, [1, 2, 3]]]}
    j = {"nom": "A", "age": 20, "note": 50, "pot_min": 55, "pot_max": 80}
    croissance, hasard = ec.ph.croissance, ec.random.Random
    ec.ph.croissance = lambda age, regles: 1.0
    tirages = []
    ec.random.Random = lambda graine: (tirages.append(1), hasard(graine))[1]
    try:
        un, deux = ec.simuler(j, R, {}), ec.simuler(dict(j), R, {})
        trois = ec.simuler(dict(j, note=60), R, {})
    finally:
        ec.ph.croissance, ec.random.Random = croissance, hasard
    yield "simulation de joueur : mêmes entrées calculées une fois, entrées différentes recalculées", \
        len(tirages) == 2 and un == deux and trois != un

if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    jeux = [*cas(), *partages()]
    for nom, ok in jeux:
        print("OK " if ok else "ECHEC ", nom)
    print(f"{sum(ok for _, ok in jeux)}/{len(jeux)}")
    sys.exit(0 if all(ok for _, ok in jeux) else 1)

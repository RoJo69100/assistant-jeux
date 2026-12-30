"""Fiches joueurs FMP (potentiel, talents) : un cas par règle, sans base.

  python -I pipelines/test_fiche_fmp_joueur.py   (code 1 si un cas se trompe)
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fiche_fmp_joueur as fj  # noqa: E402


def page(nom, pot=None, club="Chomelix Calf"):
    rapport = (f"Résumé\n{pot}\n/25\nCOMPÉTENCES\nPhysique : Faible\nDéfense : Bon\nMilieu : Moyen\nAttaque : Moyen\n"
               "Bloom : Très Précoce (<15)\nTALENTS CACHÉS\nProfessionnalisme : Bourreau de travail (8/8)\n"
               "Leadership : Chef (7/8)\nPersonnalité : Irritable (2/8)\nSanté : Roc (6/8)\n") if pot else "Aucun rapport disponible\n"
    return (f"Saison 17 Semaine 12\n96. {nom}\n\nClub\t{club}\nSalaire\tⓕ 97,895x Semaine\nIQ\t19,714\nAge\t24.01\tTaille\t190 cm\n"
            "PFp\tGKL\tStatut\t\nOK\nForme\n\tTalents\t\nAda\n4/8\n\t\nAgi\n2/4\n\t\nPha\n1/4\n\t\nPui\n3/4\n" + rapport)


def test_une_fiche_lue_potentiel_et_talents():
    j = fj.lire_fiche(page("Moulaye Roncaglia", "14.5"))
    assert (j["nom"], j["club"], j["poste"], j["age"], j["taille"]) == ("Moulaye Roncaglia", "Chomelix Calf", "GKL", "24.01", 190)
    assert (j["agi"], j["pha"], j["pui"], j["ada"]) == ("2/4", "1/4", "3/4", "4/8")
    assert j["potentiel"] == 14.5 and j["def"] == "Bon" and j["bloom"] == "Très Précoce (<15)"
    assert (j["pro"], j["lead"], j["perso"], j["sante"]) == ("8/8", "7/8", "2/8", "6/8")


def test_sans_rapport_le_potentiel_reste_inconnu():
    j = fj.lire_fiche(page("Sans Rapport"))
    assert j["potentiel"] is None and j["pro"] is None and j["agi"] == "2/4"


def test_les_meilleurs_potentiels_en_tete_et_les_inconnus_a_la_fin():
    t = "\n".join(fj.section([fj.lire_fiche(page(n, p)) for n, p in (("Moyen", "14.5"), ("Inconnu", None), ("Star", "22.0"))]))
    assert t.index("Star") < t.index("Moyen") < t.index("Inconnu")
    assert "excellent" in t and "moyen" in t and "| ? | inconnu |" in t


def test_les_deux_clubs_sont_toujours_dits_et_jamais_d_u18():
    t = "\n".join(fj.section([fj.lire_fiche(page("Un", "14.5"))]))
    assert "## Chomelix — potentiel" in t and "Aucune fiche joueur reçue pour Ben Ahmed." in t and "U18" not in t


def test_qui_scouter_avec_quoi():
    s = [{"name": "A Dev", "phy": 10, "blo": 23, "psy": 10, "def": 10, "mid": 10, "att": 10},
         {"name": "B Mental", "phy": 10, "blo": 10, "psy": 22, "def": 10, "mid": 10, "att": 10},
         {"name": "C Mur", "phy": 10, "blo": 10, "psy": 10, "def": 24, "mid": 10, "att": 10}]
    j = dict(fj.lire_fiche(page("Star", "19.6")), poste="DCDMRR")
    assert fj.a_envoyer(j, s) == ["A Dev", "B Mental", "C Mur"] and fj.verdict(j) == "très fort potentiel"
    assert fj.a_envoyer(dict(j, potentiel=14.0), s) == [] and fj.verdict(dict(j, potentiel=14.0)) == "remplaçable"
    assert fj.a_envoyer(dict(j, potentiel=None, age="34.01"), s) == []


def test_un_scout_deja_recu_n_est_pas_a_renvoyer():
    texte = page("Star", "19.6") + ("Détails du Rapport\n16.8\n/25\nDate: 2026-12-06\nB Mental\n16.2\n/25\nAge: 16.06\n"
                                    "Liste des Scouts\nEntraînement\nType\t\tActions\nAilier (110%)\t[End:+30%]\n")
    j = fj.lire_fiche(texte)
    assert j["rapports"] == ["B Mental"] and j["programme"] == "Ailier (110%)"
    s = [{"name": n, "phy": 1, "blo": b, "psy": p, "def": 1, "mid": 1, "att": 1} for n, b, p in (("A Dev", 9, 1), ("B Mental", 1, 9))]
    assert fj.a_envoyer(j, s) == ["A Dev"]


def test_une_page_qui_n_est_pas_un_joueur_est_ignoree():
    assert fj.lire_fiche("Saison 17 Semaine 12\nStade\n") is None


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
            print("ECHEC", t.__name__, ":", type(x).__name__, x)
    print(f"{len(cas) - ko}/{len(cas)}")
    sys.exit(1 if ko else 0)

"""Fiche FMP du 30/12 au soir : couleurs, ordre de la page Entraînement, type + % + poste, compos avec toute la tactique."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import fiche_fmp_vue as vue  # noqa: E402


def _info(i: int, nom: str, notes: dict, forme: float = 22) -> dict:
    return {"info": {"id": i, "name": nom[0], "lastName": nom, "allRatings": notes, "rating": max(notes.values()), "form": forme}}


def _train(i: int, nom: str, equipe: int, age: int, typ: int, pc: int = 110) -> dict:
    return {"id": i, "fullName": nom, "teamID": equipe, "age": {"years": age}, "rating": 100, "form": 20, "training": [1] * 11,
            "trainingSetts": {"percentage": pc, "trainingType": typ, "actualTrainingFP": None}}


def _fiche(nom: str, poste: str, potentiel: float, mot: str = "Moyen") -> dict:
    return {"nom": nom, "poste": poste, "potentiel": potentiel, "phy": mot, "def": mot, "mil": mot, "att": mot, "bloom": "Tardif (19+)",
            "pro": "8/8", "lead": "8/8", "perso": "", "sante": "", "rapports": [], "capacites": {}, "salaire": 1000}


def _donnees() -> dict:
    compo = lambda champ, banc, tribune: {"field": champ, "reserves": banc, "tribune": tribune, "corders": [], "rorders": {},  # noqa: E731
                                          "tactics": {"pres": 40, "side": 0, "type": 0}}
    cows = compo([_info(1, "Ancien", {"DC": 150}), _info(3, "Parti", {"DC": 20})], [], [])
    calf = compo([_info(2, "Grand", {"DC": 80})], [], [])
    return {"compos": {9054: cows, 11567: calf},
            "train": {"gkList": [], "plList": [_train(2, "Zoé Grand", 11567, 17, 2), _train(1, "Yan Ancien", 9054, 33, 2, 100),
                                               _train(3, "Tom Parti", 11567, 14, 4)]},
            "ordre": ["Tom Parti", "Zoé Grand", "Yan Ancien"],
            "fiches": {"Tom Parti": _fiche("Tom Parti", "DCR", 16.4, "Bon"), "Zoé Grand": _fiche("Zoé Grand", "DCL", 22.0, "Excellent")},
            "club": {}, "jour": "2026-12-30", "calendrier": []}


def test_couleurs_en_cases():
    brut = vue.page("# T\n\n## Joueurs — Calf\n\n| Joueur | Pot |\n|---|---|\n| 🟣 🔁 Zoé | 🔴 Bas |\n")[0]
    assert 'class="c1 chg"' in brut and 'class="c5"' in brut and "<nav>" in brut
    barre = brut.split("<nav>")[1].split("</nav>")[0]  # la légende est dans la barre fixe, visible depuis tous les onglets
    for rond, sens in vue.COULEURS:
        assert f'<span class="{vue.CLASSES[rond]}">{sens}</span>' in barre, sens
    assert "à changer" in barre


def test_ordre_de_la_page_entrainement():
    texte = "Gardiens\t\n\tAlex MaurinU23\t2011\t\n\tYan Ancien\t1999\t\n"
    assert vue.ordre_entrainement(texte) == ["Alex Maurin", "Yan Ancien"]
    lignes = vue.fiche(_donnees(), "30/12").split("## Entraînement")[1].splitlines()
    noms = [n for l in lignes for n in ("Tom Parti", "Zoé Grand", "Yan Ancien") if n in l]
    assert noms == ["Tom Parti", "Zoé Grand", "Yan Ancien"], noms


def test_les_trois_reglages_d_entrainement():
    entetes = vue.fiche(_donnees(), "30/12").split("## Entraînement")[1]
    assert "| Joueur | Type | % | Poste entraîné | Gain semaine | Note → attendue | Explosion |" in entetes


def test_compos_avec_la_tactique_sans_tableaux_inutiles():
    texte = vue.fiche(_donnees(), "30/12")
    for attendu in ("Pressing au coup d'envoi", "Style de jeu", "Côté privilégié", "Capitaine, puis vice", "Corners et coups francs",
                    "Coups francs directs", "Penaltys", "remplacements programmés", "Scouts", "Tom Parti"):
        assert attendu in texte, attendu
    for retire in ("effectif (", "Vit | Mar", "Ben Ahmed"):
        assert retire not in texte, retire


def test_un_joueur_change_d_equipe_est_dans_la_bonne_compo():
    calf = vue.fiche(_donnees(), "30/12").split("## Compos — Calf, effectif")[1].split("##")[0]
    assert "Tom Parti" in calf


def test_postes_favoris():
    assert vue.postes_favoris("DMRL") == ["DMR"]
    assert vue.postes_favoris("FCOMRL") == ["FC", "OMR"] or vue.postes_favoris("FCOMRL") == ["FC", "OMR", "OML"]
    assert vue.postes_favoris("GK") == ["GK"]


def main() -> int:
    ko = 0
    tests = [v for k, v in globals().items() if k.startswith("test_")]
    for t in tests:
        try:
            t()
            print("OK   ", t.__name__)
        except Exception as x:  # noqa: BLE001
            ko += 1
            print("ECHEC", t.__name__, ":", type(x).__name__, str(x)[:600])
    print(f"{len(tests) - ko}/{len(tests)}")
    return 1 if ko else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())

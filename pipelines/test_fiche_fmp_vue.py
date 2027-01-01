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


def _ben_ahmed() -> dict:
    """Deuxième club, sans page Composition pour son équipe de jeunes."""
    d = _donnees()
    compo = dict(d["compos"][9054])
    compo["field"] = [_info(11, "Ane", {"DC": 140})]
    train = {"gkList": [], "plList": [_train(11, "Ali Ane", 10380, 27, 2), _train(12, "Sam Pouliche", 11486, 19, 2)]}
    scout = {"name": "Ayman Dahbi", "psy": 22.8, "blo": 14.6, "phy": 18.5, "def": 20.1, "mid": 20.5, "att": 18.8}
    return dict(d, club_nom="Ben Ahmed", equipes=(10380, 11486), compos={10380: compo}, train=train, ordre=["Ali Ane", "Sam Pouliche"],
                fiches={"Sam Pouliche": _fiche("Sam Pouliche", "DCL", 11.0, "Faible")},
                club={"scouts": [scout], "scouts_max": 11, "recrues": [{"nom": "Anas Aarab", "age": "16.01", "poste": "OMRL", "note": 11.8}]})


def test_deux_clubs_sans_la_composition_des_jeunes():
    texte = vue.fiche(_ben_ahmed(), "31/12")
    assert texte.startswith("# FMP Ben Ahmed — "), texte[:40]
    assert "Composition de Filly pas reçue" in texte and "Compos — Donkey, effectif" in texte
    assert "à vendre" not in texte.lower().split("## joueurs")[0].split("compos — filly")[1]  # 17 inconnus : aucune vente
    assert "Sam Pouliche" not in "".join(l for l in texte.splitlines() if "Transferts" in l)
    assert "1 sur 11 possibles" in texte and "Anas Aarab" in texte and "ne pas engager" in texte
    assert "Cows" not in texte and "Calf" not in texte


def test_un_rang_d_onglets_par_club():
    brut = vue.page(vue.fiche(_donnees(), "31/12") + vue.fiche(_ben_ahmed(), "31/12"))[0]
    barre = brut.split("<nav>")[1].split("</nav>")[0]
    assert barre.count('class="rang"') == 2 and barre.index("Chomelix") < barre.index("Ben Ahmed")
    ancres = [a.split('"')[0] for a in barre.split('href="#')[1:]]
    assert len(ancres) == len(set(ancres)) and all(f'<h2 id="{a}"' in brut for a in ancres)


def test_l_entrainement_est_celui_du_club():
    chomelix, ahmed = _donnees()["train"], _ben_ahmed()["train"]
    assert vue.choisir_entrainement([ahmed, chomelix], 9054) is chomelix
    assert vue.choisir_ordre([["Ali Ane", "Sam Pouliche"], ["Zoé Grand"]], {"Zoé Grand"}) == ["Zoé Grand"]


def test_les_numeros_des_types_sont_ceux_affiches_par_le_jeu():
    """01/01 « bijelic est bien ail » : même capture, type 7 = bouton Ail, type 6 = bouton Men."""
    assert vue.TYPES[7] == "Ail" and vue.TYPES[6] == "Men"
    assert {vue.TYPES[vue.TYPE_POSTE[p]] for p in ("ML", "MR", "OML", "OMR")} == {"Ail"}
    assert vue.TYPES[vue.TYPE_POSTE["OMC"]] == "Men"


def test_un_scout_parti_n_est_pas_propose_aujourd_hui():
    """01/01 « j ai fait hier deja ceux du 01/01 » : le statut lu sur la page prime."""
    scouts = [{"name": "A Dev", "phy": 1, "blo": 22, "psy": 1, "def": 1, "mid": 1, "att": 1}]
    fiches = {"X": {"nom": "X", "potentiel": 18.0, "age": 16, "rapports": [], "poste": "DC", "pro": "8/8"}}
    libre = vue.planning(scouts, fiches, {"X": 16}, "2027-01-01")
    parti = vue.planning(scouts, fiches, {"X": 16}, "2027-01-01", occupes=("A Dev",))
    assert libre[1][0][0] == "01/01", libre
    assert parti[1] and parti[1][0][0] == "02/01", parti


def test_une_recrue_a_son_entrainement_et_son_scout():
    """01/01 « quand tu me dis recrute, tu dois me dire quel entraînement lui mettre, prévoir un scout »."""
    scouts = [{"name": "A Dev", "phy": 1, "blo": 22, "psy": 1, "def": 1, "mid": 1, "att": 1}]
    recrue = {"nom": "Abou C", "potentiel": 16.8, "age": "15.07", "poste": "GKR"}
    noms, plan = vue.planning(scouts, {}, {}, "2027-01-01", occupes=("A Dev",), recrues=(recrue,))
    assert plan == [("02/01", ["Abou C"])], plan
    assert vue.consigne_recrue(recrue, noms, plan) == "Abou C (entraînement Réf (G) 110 %, scout Dev le 02/01)"
    assert "entraînement Déf" in vue.consigne_recrue(dict(recrue, poste="DCR"), noms, [])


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

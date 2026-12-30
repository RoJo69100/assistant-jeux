"""Fiche FMP (composition à cases rouges) : un cas par règle, sans base.

  python -I pipelines/test_fiche_fmp.py   (code 1 si un cas se trompe)
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fiche_fmp as f  # noqa: E402


def joueur(n, nom, position, notes, forme=20.0, pays="fr", blesse=None):
    return {"info": {"id": n, "firstName": "", "name": "A", "lastName": nom, "position": position, "form": forme,
                     "nationCode": pays, "injuried": blesse, "allRatings": dict({p: 20 for p in f.POSTES.values()}, **notes)}}


COMPO = {"field": [joueur(1, "Gardien", 0, {"GK": 150}), joueur(2, "Faible", 4, {"DC": 100}), joueur(3, "Buteur", 64, {"FC": 160})],
         "reserves": [joueur(4, "Fort", 132, {"DC": 140}), joueur(5, "Blesse", 192, {"FC": 190}, blesse=3)],
         "tribune": [joueur(6, "Las", 4, {"DC": 141}, forme=10.0, pays="be")],
         "rorders": {"captn": {"0": 2}}, "corders": [{"order": {"idin": 4, "idout": 2}}]}


def test_meilleur_onze_forme_comprise_et_sans_blesse():
    c = f.composer(COMPO)
    assert [(l["poste"], l["nom"], l["change"]) for l in c["onze"]] == [
        ("GK", "A.Gardien", False), ("DC", "A.Fort", True), ("FC", "A.Buteur", False)]
    assert "A.Blesse" not in [l["nom"] for l in c["onze"] + c["banc"]]


def test_consignes_qui_visent_un_joueur_sorti():
    c = f.composer(COMPO)
    assert any("capitaine" in a and "A.Faible" in a for a in c["alertes"])
    assert any("remplacement programmé" in a for a in c["alertes"])


def test_rouge_sur_la_seule_case_qui_change():
    texte = f.fiche({"Chomelix Cows": (COMPO, "2026-12-24"), "Ben Ahmed Donkey": None}, "30/12 11:00")
    h, n = f.page(texte)
    assert '<td class="chg">A.Fort</td>' in h and "<td>A.Buteur</td>" in h and n >= 1
    assert "<title>Fiche FMP</title>" in h
    assert "Ben Ahmed Donkey : ouvre la page Composition" in texte


def test_un_releve_du_jour_n_est_pas_a_rouvrir():
    assert "rouvre la page" not in f.fiche({"Chomelix Cows": (COMPO, "2026-12-30")}, "30/12 11:00")
    assert "rouvre la page" in f.fiche({"Chomelix Cows": (COMPO, "2026-12-24")}, "30/12 11:00")


def test_joueurs_du_pays_de_l_equipe():
    assert f.composer(dict(COMPO, teamID=9054))["pays"] == 4  # gardien, Fort, Buteur, Faible (banc) ; Las est belge
    maroc = dict(COMPO, teamID=10380, field=[joueur(7, "Atlas", 4, {"DC": 120}, pays="ma")], reserves=[], tribune=[])
    assert f.composer(maroc)["pays"] == 1


def test_kine_les_trois_formes_les_plus_basses_sous_16():
    assert f.kine(COMPO) == [("A.Las", 10.0)]


def test_tout_chomelix_puis_tout_ben_ahmed_avec_des_onglets():
    suite = ["## Ben Ahmed — potentiel", "", "x", "", "## Calendrier des 7 jours", "", "x", "", "## Chomelix Cows — stade", "", "x", "",
             "## Chomelix — entraînement", "", "x", ""]
    t = f.fiche({"Chomelix Cows": (COMPO, "2026-12-30"), "Ben Ahmed Donkey": None}, "30/12 11:00", suite)
    titres = [l[3:] for l in t.splitlines() if l.startswith("## ")]
    assert titres[0] == "À faire" and titres[-2:] == ["Ben Ahmed — potentiel", "Calendrier des 7 jours"]
    assert titres.index("Chomelix — entraînement") < titres.index("Chomelix Cows — stade") < titres.index("Ben Ahmed — potentiel")
    html_ = f.page(t)[0]
    nav = html_[html_.index("<nav>"):html_.index("</nav>")]
    assert all(n in nav for n in (">Compos<", ">Entraînement<", ">Stade<", ">Ben Ahmed<", ">Calendrier<"))
    assert nav.index(">Stade<") < nav.index(">Ben Ahmed<")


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

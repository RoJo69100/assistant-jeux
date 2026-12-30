"""Fiche FMP, le club entier (effectifs, jeunes, scouts, stade, finances, calendrier) : un cas par règle, sans base.

  python -I pipelines/test_fiche_fmp_club.py   (code 1 si un cas se trompe)
"""
import datetime as dt
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fiche_fmp_club as c  # noqa: E402


def j(n, fp, note, equipe=9054, blesse=None):
    return {"info": {"id": n, "name": f"Pre Nom{n}", "fp": fp, "rating": note, "qi": 100, "years": 19, "months": 2,
                     "teamID": equipe, "injuried": blesse}}


JOUEURS = [j(1, "GK", 90), j(2, "DC", 80, 11567), j(3, "FC", 70, 11567), j(4, "GK", 60, 11567), j(5, "FC", 99, 11567, blesse=2)]


def test_tous_les_joueurs_par_equipe():
    a = "\n".join(c.effectif("Chomelix Cows", [p for p in JOUEURS if p["info"]["teamID"] == 9054]))
    b = "\n".join(c.effectif("Chomelix Calf", [p for p in JOUEURS if p["info"]["teamID"] == 11567]))
    assert "(1 joueurs)" in a and "Pre Nom1" in a
    assert "(4 joueurs)" in b and "Pre Nom5 (blessé)" in b


def test_onze_sans_forme_sans_blesse_et_un_seul_gardien():
    onze = c.onze_sans_forme([p["info"] for p in JOUEURS if p["info"]["teamID"] == 11567])
    noms = {n: p for p, n, _ in onze}
    assert noms["Pre Nom4"] == "GK" and "Pre Nom5" not in noms
    assert noms["Pre Nom2"] == "DC" and noms["Pre Nom3"] == "FC" and len(onze) == 3


def test_scouts_tous_avec_leurs_six_notes():
    s = [{"name": "Un Scout", "age": {"years": 40}, "phy": 1.0, "psy": 2.0, "blo": 3.0, "def": 4.0, "mid": 5.0, "att": 6.0, "wage": 1500}]
    t = "\n".join(c.scouts("Chomelix Cows", s))
    assert "| Un Scout | 40 | 1.0 | 2.0 | 3.0 | 4.0 | 5.0 | 6.0 | 1 500 |" in t


def test_calendrier_sept_jours_saison_bornee():
    reg = [{"jour": "dimanche", "heure": "00:00", "quoi": "académie"},
           {"jour": "mardi", "heure": "19:40", "quoi": "championnat", "du": "2027-01-03", "au": "2027-03-20"}]
    t = "\n".join(c.calendrier(reg, [{"jour": "2026-12-30", "heure": "16:30", "quoi": "amical"}], dt.date(2026, 12, 30)))
    assert "| Mer 30/12 | 16:30 | amical |" in t and "| Dim 03/01 | 00:00 | académie |" in t
    assert "| Mar 05/01 | 19:40 | championnat |" in t and "29/12" not in t


def test_manques_dit_ce_qui_n_est_pas_recu():
    t = "\n".join(c.manques({"Chomelix Cows": {"joueurs": [1], "scouts": [1], "stade": {"a": 1}}, "Ben Ahmed Donkey": {}}, {"Chomelix Cows"}))
    assert "| Ben Ahmed Donkey | composition, joueurs, scouts, stade, infrastructures, finances |" in t
    assert "| Chomelix Cows | infrastructures, finances |" in t


def test_un_releve_ancien_est_dit_ancien():
    assert c.dater(["## Scouts", ""], "2026-12-20")[0] == "## Scouts — relevé du 20/12"
    t = "\n".join(c.manques({"Ben Ahmed Donkey": {"joueurs": [1], "dates": {"joueurs": "2026-12-20"}}}, set(), dt.date(2026, 12, 30)))
    assert "joueurs (ancien : 20/12)" in t


def test_infrastructures_entretien_lu_et_niveau_15_au_maximum():
    d = {"structures": {"academy": 15, "physio": 9},
         "structuresData": {"#Academy": {"maintainCost": 1046500, "levelCostNext": 17168000},
                            "#Physio": {"maintainCost": 75900, "levelCostNext": 1363100}}}
    t = "\n".join(c.structures("Chomelix Cows", d))
    assert "| Académie | 15 | 1 046 500 | max |" in t and "| Kinésithérapie | 9 | 75 900 | 1 363 100 |" in t


def test_les_jeunes_de_l_academie_sont_lus_et_tries():
    texte = ("Evaluation par l'Académie\n12.2/25\nEngager\nVirer\nY Faible\nAge\t16.01\nFPf\tDRL\nQI\t2\n"
             "Evaluation par l'Académie\n16.4/25\nEngager\nVirer\nA Fort\nAge\t15.08\nFPf\tDMCL\nQI\t29\n")
    t = "\n".join(c.academie_section("Chomelix Cows", c.lire_academie(texte)))
    assert "2 jeunes proposés" in t and t.index("A Fort") < t.index("Y Faible")
    assert "| A Fort | 15.08 | DMCL | 16.4 | 🔁 engager |" in t and "| 12.2 | ne pas engager |" in t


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

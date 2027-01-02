"""« que faire FMP » : lignes prises dans la fiche, registre du jour, résultats lus sur l'accueil du club, forme commune.
python -I pipelines/test_aujourdhui_fmp.py"""
import datetime as dt
import sys
from pathlib import Path
from zoneinfo import ZoneInfo

sys.path.insert(0, str(Path(__file__).resolve().parent))
import aujourdhui_fmp as fmp  # noqa: E402
import forme_commune  # noqa: E402
import plan_commun as pc  # noqa: E402

MAINTENANT = dt.datetime(2026, 12, 31, 16, 30, tzinfo=ZoneInfo("Europe/Paris"))
FICHE = """# FMP Chomelix — fiche du 31/12

## À faire

| Priorité | Catégorie | Action |
|---|---|---|
| 🟧 IMPORTANT | Composition | Cows : 3 joueurs à changer dans les 17, onglet Compos |
| 🟧 IMPORTANT | Entraînement | 17 joueurs à régler (type, %, poste), onglet Entraînement |
| 🟩 SUIVI | Académie/Draft | Recruter des scouts : ouvre la Page des Scouts depuis Académie |
| 🟩 SUIVI | Transferts | Proposés à la vente (ton accord d'abord) : Lilian Koffi |
| 🟩 SUIVI | Entraînement | Cows, kiné : L.Koffi (forme 15.9) |

## Compos — Cows, effectif

| Rôle | Joueur |
|---|---|
| Titulaire | Ali |

# FMP Ben Ahmed — fiche du 31/12

## À faire

| Priorité | Catégorie | Action |
|---|---|---|
| 🟧 IMPORTANT | Export | Ouvre la page Composition de Ben Ahmed Filly |
| 🟧 IMPORTANT | Entraînement | 24 joueurs à régler (type, %, poste), onglet Entraînement |
| 🟩 SUIVI | Académie/Draft | Académie : 3 jeunes proposés, aucun à engager (sous 15/25) |
"""
ACCUEIL = """
Clubhouse Chomelix Cows
Les 5 derniers Matchs Officiels
FC Concarneau
Ligue 3 (3.2)
E
Dec 24
Concarena
0-4
Shiwa Nantes
Ligue 3 (3.2)
D
Dec 26
Chomelix Farm's
7-0
Infrastructures
"""


def _plan(fait: str = "") -> str:
    plan = fmp.construire_plan(fmp.lignes_fiche(FICHE), fait, fmp.resultats(ACCUEIL, MAINTENANT.date()),
                               [("vendredi 01/01, 08:00", "soins")], MAINTENANT)
    return pc.rendre(plan, MAINTENANT, "FMP", "", "[page à cases rouges](https://claude.ai/artifact/x)")


def test_forme_commune_et_chomelix_avant_ben_ahmed():
    t = _plan()
    assert forme_commune.fautes(t) == [], forme_commune.fautes(t)
    faire = t.split("### À faire")[1].split("###")[0]
    assert faire.index("Cows : 3 joueurs") < faire.index("Chomelix : 17 joueurs") < faire.index("Ben Ahmed : 24 joueurs")
    assert "Ben Ahmed Filly" in t.split("### À faire")[0]
    assert "vendre ou non : Lilian Koffi" in t.split("### À décider avec toi")[1]
    assert "Page des Scouts" in t and "Rien à signaler" in t and "jeunes" in t.split("Rien à signaler")[1]


def test_une_action_declaree_faite_ne_revient_pas():
    t = _plan("- entraînement chomelix fait\n- entraînement fait pour donkey : non, pas encore\n")
    assert "17 joueurs à régler" not in t and "24 joueurs à régler" in t and "kiné" in t


def test_les_derniers_matchs_vus_de_notre_cote():
    r = fmp.resultats(ACCUEIL, MAINTENANT.date())
    assert r == ("victoire 7-0 contre Shiwa Nantes le 26/12 (Ligue 3 (3.2))"), r
    assert fmp.resultats(ACCUEIL.replace("7-0", "1-3"), MAINTENANT.date()).startswith("défaite 1-3")
    assert fmp.resultats("", MAINTENANT.date()) is None


def test_ensuite_les_sept_jours_a_venir():
    lignes = ["## Calendrier des 7 jours", "", "| Jour | Heure (Paris) | Quoi |", "|---|---|---|",
              "| jeudi 31/12 | 08:00 | passé |", "| jeudi 31/12 | 21:00 | ce soir |", "| Dim 03/01 | 00:00 | jeunes |", ""]
    assert fmp.ensuite(lignes, MAINTENANT) == [("jeudi 31/12, 21:00", "ce soir"), ("dim 03/01, 00:00", "jeunes")]


def test_une_page_d_hier_avec_des_actions_est_redemandee():
    fiche = FICHE.replace("# FMP Chomelix — fiche du 31/12\n", "# FMP Chomelix — fiche du 01/01\n\nPages lues : entraînement 31/12 10:42, composition Cows 30/12, composition Calf 01/01.\n")
    got = fmp.perimes(fiche, dt.date(2027, 1, 1))
    assert [a for _, _, a in got] == ["Composition, Chomelix Cows : relevé du 30/12, à relire",
                                      "Entraînement, Chomelix : relevé du 31/12, à relire"], got
    assert fmp.perimes(fiche.replace("30/12", "01/01").replace("31/12 10:42", "01/01 00:10"), dt.date(2027, 1, 1)) == []


def test_la_liste_des_exports_est_ecrite_pour_la_verification():
    src = Path(fmp.__file__).read_text(encoding="utf-8")
    assert 'BASE / f"exports-{maintenant.date().isoformat()}.md"' in src


def test_les_resultats_d_un_club_ne_passent_pas_a_l_autre():
    """01/01 « tu as mis le meme pour chomelix et ben ahmed »."""
    donkey = ACCUEIL.replace("Shiwa Nantes", "MAS Mediouna").replace("7-0", "1-0")
    got = fmp.accueils_surs({"Cows": [(3, donkey), (1, ACCUEIL)], "Donkey": [(2, donkey)]})
    assert got["Cows"] == (1, ACCUEIL) and got["Donkey"] == (2, donkey), got


def test_pas_de_transferts_avant_dimanche_ni_de_ligne_a_zero():
    fiche = FICHE.replace("Cows : 3 joueurs", "Cows : 0 joueurs")
    plan = fmp.construire_plan(fmp.lignes_fiche(fiche), "", None, [], MAINTENANT.replace(year=2027, month=1, day=1))
    actions = [a for _, _, a in plan["lignes"]]
    assert not any("vendre ou non" in a or "0 joueurs à changer" in a for a in actions), actions
    assert any("recruter des scouts" in a for a in actions), actions
    dimanche = fmp.construire_plan(fmp.lignes_fiche(FICHE), "", None, [], MAINTENANT.replace(year=2027, month=1, day=3))
    assert any("vendre ou non" in a for _, _, a in dimanche["lignes"])


def test_un_jeune_engage_n_est_plus_a_engager():
    fiche = FICHE.replace("| 🟩 SUIVI | Transferts |", "| 🟧 IMPORTANT | Académie/Draft | Engager : Abou C (entraînement Déf 110 %) |\n| 🟩 SUIVI | Transferts |")
    plan = fmp.construire_plan(fmp.lignes_fiche(fiche), "- [23:19] Jeunes engagés : Abou C (Chomelix)\n", None, [], MAINTENANT)
    actions = [a for _, _, a in plan["lignes"]]
    assert "Chomelix : Jeunes engagés, à régler : Abou C (entraînement Déf 110 %)" in actions, actions

def main() -> int:
    ko = 0
    tests = [(n, f) for n, f in globals().items() if n.startswith("test_")]
    for nom, f in tests:
        try:
            f()
            print(f"OK    {nom}")
        except Exception as e:  # noqa: BLE001
            ko += 1
            print(f"ECHEC {nom} : {type(e).__name__} {e}")
    print(f"{len(tests) - ko}/{len(tests)}")
    return 1 if ko else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())

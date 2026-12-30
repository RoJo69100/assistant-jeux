"""Jeunes FMP : académie lue sur la page, un scout par jour, entraînement, compo, contrôle. Sans base.

  python -I pipelines/test_fiche_fmp_jeunes.py   (code 1 si un cas se trompe)
"""
import json
import sys
import types
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fiche_fmp_club as c  # noqa: E402
import fiche_fmp_jeunes as fj  # noqa: E402
import fiche_fmp_joueur as joueurs  # noqa: E402

PAGE_ACADEMIE = ("Chomelix Cows\nEvaluation par l'Académie\n16.4/25\nEngager\nVirer\nA Fort\nAge\t15.08\nFPf\tDMCL\nQI\t29\n"
                 "Niveau actuel de l'académie\nScouts de votre équipe\nVirer\nLibre Un\nAge\t39.03\nSalaire\tⓕ 14,782x Semaine\n"
                 "Statut\tActuellement disponible\nPhy\tPsy\tBlo\tDéf\tMil\tAtt\n209\t103\t152\t160\t180\t194\n"
                 "Virer\nPris Deux\nAge\t41.00\nSalaire\tⓕ 14,719x Semaine\nStatut\tDisponible d'ici 1 jour\nPhy\tPsy\tBlo\tDéf\tMil\tAtt\n"
                 "155\t161\t159\t168\t178\t176\n")


def lire_avec(page: str) -> dict:
    """club.lire sur une fausse base : la réponse XHR ancienne dit « 0 jeune », la page lue ensuite en montre."""
    def executer(q, *a, **k):
        if "payload->>'text' like '%Niveau actuel%'" in q:
            return ["id", "le"], [["2", "2026-12-30"]]
        if "bronze.payload_at(2" in q:
            return ["valeur"], [[page]]
        if "page_type='team_academy'" in q:
            return ["id", "le"], [["1", "2026-12-30"]]
        if "bronze.payload_at(1" in q:
            return ["valeur"], [[json.dumps({"teamId": 9054, "scouts": [], "players": []})]]
        return [], []
    avant = sys.modules.get("sql")
    sys.modules["sql"] = types.SimpleNamespace(executer=executer)
    try:
        return c.lire(9054, 11567)
    finally:
        sys.modules.pop("sql")
        if avant:
            sys.modules["sql"] = avant


def test_l_academie_est_lue_sur_la_page_et_pas_sur_une_reponse_vide():
    d = lire_avec(PAGE_ACADEMIE)
    assert [j["nom"] for j in d["recrues"]] == ["A Fort"]
    assert [(s["name"], s["libre"], s["phy"]) for s in d["scouts"]] == [("Libre Un", True, 20.9), ("Pris Deux", False, 15.5)]


def test_des_jeunes_non_lus_ne_deviennent_jamais_zero():
    d = lire_avec("Chomelix Cows\nEngager\nVirer\nFormat inconnu\nNiveau actuel de l'académie\n")
    assert d["recrues"] is None
    t = "\n".join(c.academie_section("Chomelix Cows", d["recrues"]))
    assert "non lue" in t and "Aucun jeune" not in t
    assert lire_avec("Chomelix Cows\nNiveau actuel de l'académie\n")["recrues"] == []


def joueur(nom, pot, rapports=(), poste="DCR", club="Chomelix Calf", pro="6/8", prog="Standard (100%) Généraliste", age="15.00", niveau=5.0):
    return {"nom": nom, "potentiel": pot, "rapports": list(rapports), "poste": poste, "club": club, "pro": pro, "programme": prog,
            "age": age, "niveau": niveau, "capacites": {"End": 40}}


SCOUTS = [{"name": n, "libre": libre, "phy": phy, "blo": blo, "psy": psy, "def": df, "mid": 1, "att": 1} for n, libre, phy, blo, psy, df in
          (("A Dev", False, 1, 9, 1, 1), ("B Mur", True, 1, 1, 1, 9), ("C Phy", True, 9, 1, 1, 1), ("D Autre", True, 1, 1, 1, 1),
           ("E Mental", False, 1, 1, 9, 1))]


def test_un_scout_libre_une_seule_fois_par_jour():
    suivis = fj.jeunes_suivis([joueur("Haut", 20.0), joueur("Bas Pro", 21.0, pro="1/8"), joueur("Moyen", 16.0)], ("Chomelix Cows", "Chomelix Calf"))
    assert [j["nom"] for j in suivis] == ["Haut", "Moyen", "Bas Pro"]
    plan = fj.plan_du_jour(suivis, SCOUTS)
    assert sorted(a for a, _ in plan) == ["B Mur", "C Phy", "D Autre"]  # les libres, chacun une fois
    assert ("B Mur", "Haut") in plan and ("C Phy", "Haut") in plan


def test_assez_de_rapports_on_ne_scoute_plus():
    assert joueurs.a_envoyer(joueur("Vu", 20.0, ("w", "x", "y", "z")), SCOUTS) == []
    assert joueurs.a_envoyer(joueur("Moyen", 16.0), SCOUTS) == ["A Dev", "E Mental"]


def test_entrainement_compo_et_controle():
    cows = [joueur(f"Titulaire {i}", None, club="Chomelix Cows", age="28.00", niveau=12.0) for i in range(11)]
    jeune = joueur("Petit Nouveau", 16.8, club="Chomelix Cows", niveau=3.0)
    t = "\n".join(fj.sections(cows + [jeune], {"Chomelix": SCOUTS}, {"Chomelix": [j["nom"] for j in cows] + ["Sans Fiche"]}))
    assert "🔁 Défenseur (au lieu de Standard (100%) Généraliste)" in t and "🔁 non ; déplacer vers Calf" in t
    assert "| Dans l'effectif, sans fiche | Sans Fiche |" in t and "Petit Nouveau" in t.split("absent de l'effectif lu")[1]
    assert not fj.a_changer(joueur("Ok", 18.0, prog="Défenseur (110%)"))


def test_les_actions_se_lisent_dans_l_onglet_a_faire():
    cows = [joueur(f"Titulaire {i}", None, club="Chomelix Cows", age="28.00", niveau=12.0) for i in range(11)]
    haut = joueur("Cle Haut", 20.0)
    jeune = joueur("Al Jeune", 16.8, club="Chomelix Cows", niveau=3.0)
    t = "\n".join(fj.a_faire(cows + [haut, jeune], {"Chomelix": SCOUTS}))
    assert "## À faire — scouts à envoyer (Chomelix)" in t and "Rapports de Scouts" in t and "| Cle Haut | 🔁 B Mur, 🔁 C Phy" in t
    assert "| Al Jeune | 🔁 Défenseur | Standard (100%) Généraliste |" in t
    assert "## À faire — jeunes à passer en Calf" in t and "0,05" in t and "0,02" in t and "remplacement programmé" in t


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

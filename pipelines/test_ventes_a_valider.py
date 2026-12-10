"""Ventes « remplaçables » suspendues (10/12, consigne de l'utilisateur) : la règle vendre_remplacable / vendre pour profit est une
règle non écrite — à valider. Jusqu'à validation par l'utilisateur (offres.vente_remplacable du yaml = « validee »), aucune ligne
« Vendre » dans le plan court, la section Décisions, la routine (passage_quotidien) ni le détail (bloc 4, table « Qui vendre »).

Producteurs de décisions de vente relevés par grep le 10/12 :
  aujourdhui.vendre_remplacable  (appel : aujourdhui.plan)              → « Vendre X » (plan court, Décisions, détail)
  etat_jour.ventes_du_jour       (appels : etat_jour.lignes_transferts, passage_quotidien.candidats_plan)
                                                                         → « vente : X » (Décisions, bloc 4, routine)
  que_faire_blocs._table_vente   (verdict « vendable »)                  → détail, table « Qui vendre »
Un seul garde : etat_jour.ventes_a_valider(o). « Mets X en vente » (déclin à 31 ans, skill entraînement) n'est pas concerné.

  python -I pipelines/test_ventes_a_valider.py
"""
import datetime as dt
import inspect
import re
import sys
from pathlib import Path

ICI = Path(__file__).resolve().parent
sys.path.insert(0, str(ICI))
import aujourdhui as auj  # noqa: E402
import etat_jour as ej  # noqa: E402
import passage_quotidien as pq  # noqa: E402
import plan_court as pc  # noqa: E402
import que_faire_blocs as qfb  # noqa: E402

PRODUCTEURS = ("vendre_remplacable(", "ventes_du_jour(")


def regle_validee(cas):
    """Décorateur des anciens cas (générateurs) qui testent la règle de vente une fois validée : garde levé le temps du cas."""
    def enveloppe(*a, **k):
        garde = ej.ventes_a_valider
        ej.ventes_a_valider = lambda o=None: False
        try:
            yield from cas(*a, **k)
        finally:
            ej.ventes_a_valider = garde
    enveloppe.__name__ = cas.__name__
    return enveloppe


def appels_hors_tests():
    """(fichier, ligne, fonction appelante) de chaque appel d'un producteur hors définitions et hors tests."""
    res = []
    for f in sorted(ICI.glob("*.py")):
        if f.name.startswith("test_"):
            continue
        fonction = None
        for i, l in enumerate(f.read_text(encoding="utf-8").splitlines(), 1):
            m = re.match(r"def (\w+)\(", l)
            if m:
                fonction = m.group(1)
            if any(p in l for p in PRODUCTEURS) and not l.lstrip().startswith(("def ", "#", '"""')) and '"""' not in l:
                res.append((f.name, i, fonction))
    return res


def test_yaml_dit_a_valider():
    o = ej.charger_offres()
    assert o.get("vente_remplacable") == "a_valider", o.get("vente_remplacable")
    assert ej.ventes_a_valider(o), "le garde doit suspendre les ventes tant que l'utilisateur n'a pas validé"
    assert not ej.ventes_a_valider(dict(o, vente_remplacable="validee"))


def test_chaque_appel_passe_par_le_garde():
    """Un seul garde : chaque fonction qui appelle un producteur de vente lit ej.ventes_a_valider."""
    appels = appels_hors_tests()
    assert appels, "aucun appel trouvé : le grep est faux"
    mods = {"aujourdhui.py": auj, "etat_jour.py": ej, "passage_quotidien.py": pq, "que_faire_blocs.py": qfb, "plan_court.py": pc}
    for fichier, ligne, fonction in appels:
        src = inspect.getsource(getattr(mods[fichier], fonction))
        assert "ventes_a_valider(" in src, f"{fichier}:{ligne} ({fonction}) appelle un producteur de vente sans le garde"


def test_plan_court_et_decisions_sans_vendre():
    """Base réelle du 09/12 : « Vendre Étienne Bourdon : police d'abord » (vendre_remplacable) au plan court et aux Décisions."""
    import test_aujourdhui as TA
    import test_plan_court_vente as TV
    d = TA.figees(**TV.donnees())
    res = auj.plan(d, {}, TA.JOUR, TA.SOIR, "", {})
    assert not [a for a in res["actions"] if a[2].startswith("Vendre ")], [a[2] for a in res["actions"]]
    court = pc.construire(res, {}, TA.JOUR, TA.SOIR, police="", fiches=[])
    assert "Vendre " not in court, court
    assert any("vente remplaçable : règle non écrite — à valider" in g for g in res["garder"]), res["garder"]


def test_lignes_transferts_et_routine_sans_vente():
    import test_etat_jour as T
    rot = [["p1", "Jean Moyen", "SF", 48, 30, 4], ["p2", "Paul Banc", "SF", 51, 2, 1], ["p3", "Luc Absent", "SF", 50, 0, 0]]
    d = T.marche(rotation=rot, **T.effectif())
    assert ej.ventes_du_jour(d, T.O, 1.0), "jeu de données : Paul Banc doit rester vendable par la règle seule"
    ls = ej.lignes_transferts(d, 1_000_000, 1.0)
    assert not [x for x in ls if x["action"] and ("vente" in str(x["id"]) or str(x["consigne"]).startswith(("vente", "Vendre")))], ls
    assert any(x["id"] == "ventes-a-valider" and "à valider" in x["consigne"] for x in ls), ls
    d2 = dict(d, tolerance_vente=(["value"], [[1.0]]))
    S = {"cibles": [], "police": "", "refus_police": ""}
    assert pq.candidats_plan(d2, S, dt.datetime(2026, 11, 19, 10, 0)) == []


def test_detail_table_qui_vendre_sans_vendable():
    import test_que_faire_blocs as Q
    t = "\n".join(qfb.bloc_4(Q.donnees_4(), {}, 300000, 1.0))
    lignes = [l for l in t.splitlines() if l.startswith("| ") and "Maël Bernard" in l]
    assert lignes and not any(l.rstrip().endswith("| vendable |") for l in lignes), lignes
    assert any("à valider" in l for l in lignes), lignes


if __name__ == "__main__":
    ko = 0
    for nom, f in list(globals().items()):
        if nom.startswith("test_") and callable(f):
            try:
                f()
                print(f"OK  {nom}")
            except Exception as e:  # noqa: BLE001
                ko += 1
                print(f"KO  {nom} : {type(e).__name__}: {str(e)[:300]}")
    n = len([k for k in globals() if k.startswith("test_")])
    print(f"{n - ko}/{n}")
    sys.exit(1 if ko else 0)

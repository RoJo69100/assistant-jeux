"""09/12 : un test de potentiel d'académie déclaré un jour (« test académie : <nom> = decent » dans fait-<jour>.md) vaut pour tous
les jours suivants. Cas réel : Aubert testé le 04/12 (Decent, fait-2026-12-04.md l. 4), le plan du 09/12 14:30 disait encore
« Aubert : tester » car aujourdhui.academie ne lisait que le registre du jour. Registres figés dans un dossier temporaire, et
contrôle sur les vrais registres du dépôt (lecture seule).

  python -I pipelines/test_tests_declares_registres.py
"""
import datetime as dt
import sys
import tempfile
from pathlib import Path

ICI = Path(__file__).resolve().parent
sys.path.insert(0, str(ICI))
import aujourdhui as auj  # noqa: E402


def test_declaration_d_un_jour_passe_lue():
    with tempfile.TemporaryDirectory() as d:
        (Path(d) / "fait-2026-12-04.md").write_text("- 11:13 : déclaré\n  test académie : Édouard Aubert = decent\n", encoding="utf-8")
        (Path(d) / "fait-2026-12-09.md").write_text("- 11:59 : saisie de la fiche\n", encoding="utf-8")
        (Path(d) / "fait-2026-12-10.md").write_text("  test académie : malik masson = high\n", encoding="utf-8")
        t = auj.tests_declares_depuis(dt.date(2026, 12, 9), d)
        assert t == {"édouard aubert": "decent"}, t  # le 10/12 n'est pas encore lu le 09/12


def test_vrais_registres_aubert():
    t = auj.tests_declares_depuis(dt.date(2026, 12, 9))
    assert t.get("édouard aubert") == "decent", t


@__import__("test_test_rentable").rentable_suppose  # 10/12 : test supposé rentable (règle testée dans test_test_rentable)
def test_etat_compte_les_tests_declares():
    # état du détail (etat_jour._tests_academie) : 3 prospects « tester », Aubert déclaré Decent → 2 tests restants, Aubert ignoré
    import etat_jour as ej
    T = lambda cols, rows: (cols, rows)  # noqa: E731
    d = {"prospects": T(["slot", "name", "position", "age", "height_cm"], [
        (1, "Édouard Aubert", "PG", 17, 183), (2, "Raphaël Leroy", "SF", 17, 198), (3, "Malik Masson", "SF", 16, 192)]),
        "tests_academie": T(["slot", "teste", "potentiel", "brackets", "capture_paris"], []),
        "ps_poids": T(["position"], []), "ps_poste": T(["position", "ps_min", "ps_max"], []), "fatigue_roster": T(["name"], [])}
    n, verdicts, _ = ej._tests_academie(d, {"édouard aubert": "decent"})
    assert n == 2 and [(v["nom"], v["potentiel"], v["verdict"]) for v in verdicts] == [("Édouard Aubert", "decent", "ignorer")], (n, verdicts)


if __name__ == "__main__":
    ok = n = 0
    for nom, f in [(k, v) for k, v in dict(globals()).items() if k.startswith("test_")]:
        n += 1
        try:
            f()
            ok += 1
            print("OK  ", nom)
        except Exception as e:  # noqa: BLE001
            print("ÉCHEC", nom, type(e).__name__, str(e)[:300])
    print(f"{ok}/{n}")
    sys.exit(0 if ok == n else 1)

"""Processus d'un nouveau jeu : un cas par règle, sans base.

  python -I pipelines/test_nouveau_jeu.py   (code 1 si un cas se trompe)
"""
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import nouveau_jeu as nj  # noqa: E402

PAGES = [("team_lineup", 3, "2026-12-30"), ("team_academy", 2, "2026-12-30"), ("community_guide_topic", 9, "2026-12-30")]


def test_les_conditions_du_jeu_d_abord():
    with tempfile.TemporaryDirectory() as tmp:
        etapes = nj.etapes({"slug": "x", "nom": "X"}, PAGES, Path(tmp))
        assert etapes[0][0].startswith("Conditions du jeu") and etapes[0][1] is False
        assert nj.prochaine(etapes) == etapes[0][2]


def test_etapes_lues_sur_les_fichiers():
    with tempfile.TemporaryDirectory() as tmp:
        r = Path(tmp)
        for f in ("userscripts/x.user.js", "docs/fiches/x/resume.md", "pipelines/fiche_x.py"):
            (r / f).parent.mkdir(parents=True, exist_ok=True)
            (r / f).write_text("import fiche_onglets", encoding="utf-8")
        j = {"slug": "x", "nom": "X", "cgu": "ok", "equipes": ["A"], "rythme": [{"jour": "tous"}]}
        fait = [ok for _, ok, _ in nj.etapes(j, PAGES, r)]
        assert fait == [True, True, True, True, True, True, False, True, False], fait


def test_une_fiche_sans_onglets_n_est_pas_finie():           # u 30/12 : « rajoute-le au format global »
    with tempfile.TemporaryDirectory() as tmp:
        r = Path(tmp)
        (r / "pipelines").mkdir()
        (r / "pipelines" / "fiche_x.py").write_text("page = commun.page", encoding="utf-8")
        etape = next(e for e in nj.etapes({"slug": "x"}, PAGES, r) if e[0].startswith("Fiche à cases rouges"))
        assert etape[1] is False and "fiche_onglets" in etape[2], etape


def test_exports_par_domaine_dit_ce_qui_manque():
    lignes = dict((d, n) for d, n, _ in nj.exports(PAGES))
    assert lignes["Composition et tactique"] == 3 and lignes["Jeunes"] == 2 and lignes["Entraînement"] == 0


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

"""Page Hardwood à cases rouges : un cas par règle, sans base.

  python -I pipelines/test_fiche_html_hardwood.py   (code 1 si un cas se trompe)
"""
import re
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parent / "jeu_essai"))
import aujourdhui_hardwood as hw  # noqa: E402
import fiche_html_hardwood as page  # noqa: E402
import hardwood_30_decembre as j30  # noqa: E402

URL = "https://claude.ai/artifact/abc-123"


def fiche() -> str:
    return hw.construire(j30.vues(), j30.MAINTENANT, declare=j30.DECLARE)["fiche"]


def test_seules_les_cases_a_changer_sont_rouges():
    """u 30/12 : « qu'elle fasse comme sixzero et apres des cases rouges quand on change »."""
    md = fiche()
    h, n = page.page(md)
    assert n == md.count("🔁") == h.count('class="chg"') and "🔁" not in h, (n, md.count("🔁"))
    assert '<td class="chg">≥ 20 au lieu de ≥ -10</td>' in h and "<td>≥ 20 au lieu" not in h
    assert "<title>Fiche Hardwood</title>" in h and "Team Soccer" not in h and "football" not in h
    blocs = {b.split("</h2>")[0]: b for b in h.split("<h2>")[1:]}
    rouges = [t for t, b in blocs.items() if 'class="chg"' in b]
    assert [r.split(" (")[0].split(" de ")[0] for r in rouges] == ["Game Tactics : Half Time Adjustments", "Entraînement supplémentaire", "Recrutement : les recrues"], rouges


def test_onglets_en_haut_comme_hockeynation():
    """u 30/12 : « prends exemple sur hockeynation avec les onglets en hauts pour les equipes infra entrainement etc pour la fiche »."""
    h, _ = page.page(fiche())
    menu = re.findall(r'<a href="#(\w+)">([^<]+)</a>', h.split("<nav>")[1].split("</nav>")[0])
    assert [nom for _, nom in menu] == ["À faire", "Composition", "Tactique", "Gestion", "Entraînement", "Recrutement", "Coachs", "Calendrier"], menu
    assert h.index("<nav>") < h.index("<h2") and all(f'<section id="{i}">' in h for i, _ in menu)
    assert sum(s.count("<h2") for s in re.findall(r"<section.*?</section>", h, re.S)) == h.count("<h2")      # aucune partie hors d'un onglet


def test_donnee_inconnue_en_blanc():
    d = j30.vues()
    d["ajustements"] = [dict(a, extend=None) for a in d["ajustements"]]
    h, _ = page.page(hw.construire(d, j30.MAINTENANT, declare=j30.DECLARE)["fiche"])
    assert re.search(r'<td>Extend</td><td class="vide"></td>', h), "case blanche"


def test_lien_seulement_si_la_page_montre_la_fiche():
    md = fiche()
    with tempfile.TemporaryDirectory() as tmp:
        base = Path(tmp)
        lien, consigne = page.ecrire(md, base)
        assert lien is None and "fiche_html_hardwood.py --publiee" in consigne and (base / "pages" / "fiche.html").exists()
        (base / "fiche-2026-12-30.md").write_text(md, encoding="utf-8")
        page.publiee(URL, base)
        lien, consigne = page.ecrire(md, base)
        assert URL in lien and consigne is None
        lien, consigne = page.ecrire(md.replace("+5 🔁", "+6 🔁"), base)      # la fiche a changé : même adresse, à publier avant de répondre
        assert URL in lien and URL in consigne and "avant de répondre" in consigne


def test_la_commande_genere_la_page():
    import inspect
    assert "fiche_html_hardwood.ecrire" in inspect.getsource(hw.main)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    ko = 0
    for nom, f in list(globals().items()):
        if nom.startswith("test_"):
            try:
                f()
                print("OK   ", nom)
            except Exception as x:  # noqa: BLE001
                ko += 1
                print("ECHEC", nom, ":", type(x).__name__, str(x)[:500])
    sys.exit(1 if ko else 0)

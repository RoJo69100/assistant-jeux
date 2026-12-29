"""Page Six Zero League à cases rouges : un cas par règle, sans base.

  python -I pipelines/test_fiche_html_sixzeroleague.py   (code 1 si un cas se trompe)
"""
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import aujourdhui_sixzeroleague as sz  # noqa: E402
import fiche_html_sixzeroleague as page  # noqa: E402

FICHE = """# Six Zero League — fiche

## Les sept et les remplaçants

| Rôle | Titulaire | Remplaçant |
|---|---|---|
| GK | A <b> (16) 🔁 | B (12) |
"""
URL = "https://claude.ai/artifact/abc-123"


def test_rouge_sur_la_case_seule_et_titre_du_jeu():
    h, n = page.page(FICHE)
    assert n == 1 and '<td class="chg">A &lt;b&gt; (16)</td>' in h and "<td>B (12)</td>" in h
    assert "<title>Fiche Six Zero League</title>" in h and "Team Soccer" not in h and "football" not in h


def test_lien_seulement_si_la_page_montre_la_fiche():
    with tempfile.TemporaryDirectory() as tmp:
        base = Path(tmp)
        lien, consigne = page.ecrire(FICHE, base)
        assert lien is None and "fiche_html_sixzeroleague.py --publiee" in consigne and (base / "pages" / "fiche.html").exists()
        (base / "fiche-2026-12-29.md").write_text(FICHE, encoding="utf-8")
        page.publiee(URL, base)
        lien, consigne = page.ecrire(FICHE, base)
        assert URL in lien and consigne is None


def test_la_commande_genere_la_page():
    import inspect
    assert "fiche_html_sixzeroleague.ecrire" in inspect.getsource(sz.main)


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

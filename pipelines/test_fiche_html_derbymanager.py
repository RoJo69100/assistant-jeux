"""Page Derby Manager à cases rouges : un cas par règle, sans base.

  python -I pipelines/test_fiche_html_derbymanager.py   (code 1 si un cas se trompe)
"""
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fiche_html_derbymanager as page  # noqa: E402

FICHE = """# Derby Manager — fiche

## Match – Aberdeen (ligue, domicile, 01/01 12:00) : 5-4-1

| Poste | Joueur |
|---|---|
| GK | A <b> 🔁 |
| DL | B |
"""
URL = "https://claude.ai/artifact/abc-123"


def test_rouge_sur_la_case_seule_et_couleur_de_ligue():
    h, n = page.page(FICHE)
    assert n == 1 and '<td class="chg">A &lt;b&gt;</td>' in h and "<td>B</td>" in h and "🔁" not in h
    assert "<title>Fiche Derby Manager</title>" in h and '<div class="tw ligue">' in h


def test_lien_seulement_si_la_page_montre_la_fiche():
    with tempfile.TemporaryDirectory() as tmp:
        base = Path(tmp)
        lien, consigne = page.ecrire(FICHE, base)
        assert lien is None and "fiche_html_derbymanager.py" in consigne and (base / "pages" / "fiche.html").exists()
        (base / "fiche-2026-12-31.md").write_text(FICHE, encoding="utf-8")
        page.publiee(URL, base)
        lien, consigne = page.ecrire(FICHE, base)
        assert URL in lien and consigne is None
        lien, consigne = page.ecrire(FICHE.replace("| B |", "| C |"), base)
        assert URL in lien and "même adresse " + URL in consigne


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

"""Page Team Soccer à cases rouges : un cas par règle, sans base.

  python -I pipelines/test_fiche_html_teamsoccer.py   (code 1 si un cas se trompe)
"""
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fiche_html_teamsoccer as page  # noqa: E402

FICHE = """# Team Soccer — fiche

## Gymnase Cows

| Joueur | Actuel | À mettre |
|---|---|---|
| A <b> | Passe 70 % | Contrôle 60 % 🔁 |
"""
URL = "https://claude.ai/artifact/abc-123"


def test_rouge_sur_la_case_seule():
    h, n = page.page(FICHE)
    assert n == 1 and '<td class="chg">Contrôle 60 %</td>' in h and "<td>Passe 70 %</td>" in h
    assert "A &lt;b&gt;" in h and "🔁" not in h


def test_lien_seulement_si_la_page_montre_la_fiche():
    with tempfile.TemporaryDirectory() as tmp:
        base = Path(tmp)
        lien, consigne = page.ecrire(FICHE, base)
        assert lien is None and "nouvelle page" in consigne and (base / "pages" / "fiche.html").exists()
        (base / "fiche-2026-12-28.md").write_text(FICHE, encoding="utf-8")
        page.publiee(URL, base)
        lien, consigne = page.ecrire(FICHE, base)
        assert URL in lien and consigne is None
        lien, consigne = page.ecrire(FICHE.replace("60 %", "40 %"), base)
        assert URL in lien and "même adresse " + URL in consigne and "ne relance pas" in consigne  # 30/12 : citée tout de suite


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

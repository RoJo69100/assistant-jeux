"""Page Team Soccer à cases rouges : un cas par règle, sans base.

  python -I pipelines/test_fiche_html_teamsoccer.py   (code 1 si un cas se trompe)
"""
import re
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


def test_onglets_en_haut_comme_hockey_nation():
    """u 30/12 : « prends exemple sur hockeynation avec les onglets en haut pour les équipes infra entraînement etc »."""
    titres = ("À faire", "Cows – Rival FC (ligue, domicile)", "Gymnase Cows", "Club – Cows", "Jeunes – Cows", "Recrutement (marché) – Cows",
              "Donkey – BOT (amical, extérieur, bot)", "Gymnase Donkey", "Club – Donkey", "Jeunes – Donkey", "Recrutement (marché) – Donkey",
              "Test du moteur", "Comment les consignes sont choisies", "Exports de la semaine")
    h, n = page.page_onglets("# Fiche\n\n" + "\n\n".join(f"## {t}\n\n| A | B |\n|---|---|\n| {t} | x 🔁 |" for t in titres))
    nav = re.search(r"<nav>(.*?)</nav>", h)[1]
    assert re.findall(r">([^<]+)</a>", nav) == ["À faire", "Cows", "Cows · Entraînement", "Cows · Infra", "Cows · Jeunes", "Cows · Marché",
                                              "Donkey", "Donkey · Entraînement", "Donkey · Infra", "Donkey · Jeunes", "Donkey · Marché",
                                              "Moteur", "Exports"], nav
    assert n == len(titres) and h.index("<nav>") < h.index("<h2") and h.count("<section ") == h.count("</section>") == len(titres)
    lus = re.findall(r"<h2[^>]*>([^<]+)</h2>", h)   # u 31/12 : tout Cows, puis tout Donkey, puis le commun
    clubs = [0 if "Cows" in t else 1 if "Donkey" in t else 2 for t in lus[1:]]
    assert clubs == sorted(clubs), lus
    cible = re.search(r'href="#(p\d+)">Cows · Infra<', nav)[1]
    assert f'<section id="{cible}"><h2>Club – Cows</h2>' in h
    assert '<h2 class="amical">Donkey – BOT' in h and '<div class="tw amical">' in h   # la couleur suit sa partie
    with tempfile.TemporaryDirectory() as tmp:
        page.ecrire(FICHE, tmp)
        assert "<nav>" in (Path(tmp) / "pages" / "fiche.html").read_text(encoding="utf-8")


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

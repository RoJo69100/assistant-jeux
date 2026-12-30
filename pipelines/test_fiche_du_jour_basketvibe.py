"""Test de pipelines/fiche_du_jour_basketvibe.py (30/12/2026) : une seule fiche, tous les matchs à préparer, cases à changer en rouge. Sans base.
  python -I pipelines/test_fiche_du_jour_basketvibe.py   (code 1 si un cas se trompe)"""
import datetime as dt
import re
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fiche_du_jour_basketvibe as fj  # noqa: E402
import fiche_html_basketvibe as fhb  # noqa: E402

M = dt.datetime(2026, 12, 30, 11, 0)
PG, SG, C = "Boyer", "Leclerc", "Bernard"


def fiche(titre, verrou, adversaires, but, tir="1"):
    return f"""{titre}
Verrou : jeu. {verrou} (match, à domicile) — à saisir
Adversaire : X (aperçu du 29/12 10:24 : 17 joueurs) — {but}
## À saisir
### Écran 1 — Composition
| | PG | SG | SF | PF | C |
|---|---|---|---|---|---|
| Q1 | Boyer | Leclerc | Bourdon | Legrand | Bernard |
| Prol. | Boyer | Leclerc | Bourdon | Legrand | Bernard |
### Écran 2 — Consignes
| Joueur | Poste | Q1 | Q2 | Q3 | Q4 | Prol. | Min | Off. focus | Rôle | Tir | Agress. |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Boyer | PG | PG | — | — | — | PG | 12 | 3 | 3 | {tir} | 3 |
| Richard | PG | — | — | — | — | — | 0 | 3 | 3 | 1 | 3 |
### Écran 3 — Adversaires
| Adversaire | Poste | Focus défensif (1-5) | Zone |
|---|---|---|---|
{adversaires}
---
## Annexe — pourquoi
"""


LIGUE = fiche("J2 : Wrzos Zmigrod (30/12)", "30/12 19:45", "| Mazur | PG | 3 | Perimeter (1) |\n| Petravičius | SG | 4 | Middle (3) |",
              "Intense sur Petravičius (plus gros volume de tirs), Normal ailleurs")
AMICAL = fiche("Amical contre Boston Mustangs (31/12)", "31/12 07:45", "| 1er PG | PG | 3 | Rim (5) |\n| 2e PG | PG | 3 | Middle (3) |",
               "test E2 niveau B : focus de tir 3 à l'écran (cran 2, référence), le reste = nos réglages ; en plus, test E6 en défense : un sur deux", tir="3")
COL = ["opponent", "joueur", "q1", "q2", "q3", "q4", "prol", "off_focus", "role", "tir", "agress", "sauvegarde_match", "export_paris"]
CAL = """# BasketVibe — calendrier

Chaque jour, sans exception : le Marché (toutes les pages), la page Équipe.

| Jour | Matchs | Avant de saisir | Après le match | Chaque semaine | Ce que je rends |
|---|---|---|---|---|---|
| mer 30/12 | ligue 20:00 Wrzos | — | page du match Wrzos ; classement de ma ligue | — | fiche |
| dim 03/01 | aucun en base | — | — | la page Entraînement | x |
"""
ENTR = """# Rapport

## 1. Fiche de saisie

| Poste | Joueur | Principale | Secondaire | Décision |
|---|---|---|---|---|
| PG | Baron | 3 points | Défense | garder (defaut) |
| PG | Boyer | Passes | Rebond | changer (au_dela_80) |
"""


def base_de_test(sql):
    """L'écran de la ligue capturé hier ; aucun écran pour l'amical de demain, le dernier amical enregistré à la place."""
    if "bv_saisie_adversaires" in sql:
        return ["opponent", "adversaire", "focus", "zone"], [["Wrzos Zmigrod", "Mazur", 3, "Middle (3)"], ["Wrzos Zmigrod", "Petravičius", 3, "Middle (3)"]]
    if "max(match_day)" in sql:
        assert "kind = 'amical'" in sql and "sauvegarde_match" in sql and "< '2026-12-31'" in sql, sql
        return ["match_day"] + COL[:-2], [["2026-12-30", "Bologna Ravens", "Boyer", "PG", "—", "—", "—", "PG", 3, 3, 1, 3], ["2026-12-30", "Bologna Ravens", "Leclerc", "SG", "—", "—", "—", "SG", 3, 3, 1, 3]]
    if "kind = 'ligue'" in sql:
        return COL, [["Wrzos Zmigrod", "Boyer", "PG", "—", "—", "—", "PG", 3, 3, 3, 3, False, "2026-12-29T10:24:00"],
                     ["Wrzos Zmigrod", "Richard", "—", "—", "—", "—", "—", 3, 3, 1, 3, False, "2026-12-29T10:24:00"],
                     *[["Wrzos Zmigrod", n, p, "—", "—", "—", p, 3, 3, 3, 3, False, "2026-12-29T10:24:00"] for n, p in (("Leclerc", "SG"), ("Bourdon", "SF"), ("Legrand", "PF"), ("Fournier", "C"))]]
    return COL, []


REPONSE = """## 🏀 BasketVibe · mercredi 30 décembre

### Exports à faire

| Page | Pourquoi |
|---|---|
| **Marché** | — |

### À faire

| Sujet | Action |
|---|---|
| 🟥 **Composition** | Saisis ligue contre Wrzos Zmigrod avant 19:45 — [fiche](https://github.com/x/y.md) |

### À décider avec toi

| Sujet | Ma proposition |
|---|---|
| 🟧 **Transferts** | Marco Damiani : enchère max 900 000 |
"""


def etats():
    return [{"type": "match", "genre": "amical", "fiche": "briefs/a.md", "coup_envoi": dt.datetime(2026, 12, 31, 8), "echeance": dt.datetime(2026, 12, 31, 7, 45)},
            {"type": "match", "genre": "ligue", "fiche": "briefs/l.md", "coup_envoi": dt.datetime(2026, 12, 30, 20), "echeance": dt.datetime(2026, 12, 30, 19, 45)},
            {"type": "match", "genre": "ligue", "fiche": "briefs/passe.md", "coup_envoi": dt.datetime(2026, 12, 29, 20), "echeance": dt.datetime(2026, 12, 29, 19, 45)},
            {"type": "enchere", "fiche": None}]


def cas():
    with tempfile.TemporaryDirectory() as d:
        b = Path(d)
        (b / "briefs").mkdir()
        for n, t in (("a", AMICAL), ("l", LIGUE), ("passe", LIGUE), ("2026-12-27-entrainement", ENTR)):
            (b / "briefs" / f"{n}.md").write_text(t, encoding="utf-8")
        ref = lambda t: fj.reference(t, M.date(), base_de_test)  # noqa: E731
        t = fj.construire(etats(), M, REPONSE, CAL, b, ref)
        yield "un titre par match, dans l'ordre des heures, jamais le match passé", re.findall(r"^## (.+)$", t, re.M) == [
            "À faire", "À décider avec toi", "Wrzos Zmigrod (ligue, aujourd'hui 20:00, à domicile)", "Boston Mustangs (amical, demain 08:00, à domicile)",
            "Entraînement", "Exports de la semaine"], re.findall(r"^## (.+)$", t, re.M)
        lig, ami = t.split("## Wrzos")[1].split("## Boston")
        ami = ami.split("## Entraînement")[0]
        yield "ligue : rouge = différent de l'écran du match capturé", "| Q1 | Boyer | Leclerc | Bourdon | Legrand | Bernard 🔁 |" in lig \
            and "| Boyer | PG | 12 | 3 | 3 | 1 🔁 | 3 |" in lig and "capturé le 29/12 à 10:24" in lig, lig
        yield "défense de la ligue : focus et zone à changer en rouge", "| Mazur | PG | 3 | Perimeter (1) 🔁 |" in lig and "| Petravičius | SG | 4 🔁 | Middle (3) |" in lig, lig
        yield "heure limite et but dits en clair", "À saisir et sauvegarder avant 19:45" in lig and "Intense sur Petravičius, Normal ailleurs." in lig, lig
        yield "qui ne joue pas est nommé, sans ligne de consignes", "Ne jouent pas : Richard." in lig and "| Richard |" not in lig, lig
        yield "amical sans capture : comparé au dernier amical enregistré, jamais un export demandé", "ton dernier amical enregistré (Bologna Ravens, 30/12)" in ami \
            and "| Boyer | PG | 12 | 3 | 3 | 3 🔁 | 3 |" in ami and "| Q1 | Boyer | Leclerc | Bourdon 🔁 | Legrand 🔁 | Bernard 🔁 |" in ami and "xport" not in ami, ami
        yield "amical : défense par place, rouge = différent de Normal et Middle", "| 1er PG | PG | 3 | Rim (5) 🔁 |" in ami and "| 2e PG | PG | 3 | Middle (3) |" in ami, ami
        yield "test de l'amical en clair, sans numéro d'expérience", "Test : focus de tir 3 à l'écran, le reste = nos réglages ; en plus, test en défense : un sur deux." in ami \
            and not re.search(r"\bE\d\b", ami), ami
        yield "actions sans lien, décisions comprises", "avant 19:45 |" in t and "https://" not in t and "Marco Damiani" in t, t[:700]
        yield "entraînement : le changement en rouge", "| Boyer | PG | Passes 🔁 | Rebond 🔁 |" in t and "| Baron | PG | 3 points | Défense |" in t and "1 à changer, à sauvegarder avant dimanche 03/01 04:00." in t, t
        yield "exports de la semaine, jour par jour", "| mer 30/12 | ligue 20:00 Wrzos | page du match Wrzos<br>classement de ma ligue |" in t and "Chaque jour : le Marché" in t \
            and "| dim 03/01 | aucun en base | la page Entraînement |" in t, t
        h, n = fj.rendre_page(t)
        yield "page : une couleur par compétition, cases rouges comptées, aucun code affiché", '<h2 class="ligue">Wrzos' in h and '<h2 class="amical">Boston' in h \
            and n == t.count("🔁") and h.count('<td class="chg">') == n and "🔁" not in h and "&lt;br" not in h and "**" not in h, (n, t.count("🔁"))
        muet = fj.construire(etats(), M, REPONSE, CAL, b, lambda t: (_ for _ in ()).throw(SystemExit("base muette")))
        yield "base muette : cases blanches, aucun match en moins", "Boyer ⬜" in muet and "## Boston Mustangs" in muet and "vérifie tout" in muet, muet[:900]
        f, lien, consigne = fj.ecrire(t, M, b)
        yield "première page : adresse à noter", f.name == "fiche-2026-12-30.md" and lien is None and "nouvelle page" in consigne and "fiche_du_jour_basketvibe.py --publiee" in consigne, consigne
        fj.moteur.publiee("https://claude.ai/artifact/abc", b)
        _, lien, consigne = fj.ecrire(t.replace("Bernard", "Fournier"), M, b)
        yield "ensuite : la même adresse, citée tout de suite, à publier avant de répondre", lien == "[page à cases rouges](https://claude.ai/artifact/abc)" and "même adresse" in consigne, (lien, consigne)
        yield "page déjà à jour : rien à publier", (fj.moteur.publiee("https://claude.ai/artifact/abc", b), fj.ecrire(t.replace("Bernard", "Fournier"), M, b)[2])[1] is None
        yield "le lien du jour : seulement si la page montre la fiche du jour", fj.lien_du_jour(M.date(), b) == "[page à cases rouges](https://claude.ai/artifact/abc)" \
            and fj.lien_du_jour(dt.date(2026, 12, 31), b) is None
        import passage_quotidien as pq
        from unittest import mock
        lien, consigne = pq.fiche_du_jour(etats(), M, REPONSE, base_de_test, b)
        yield "le passage écrit la fiche et cite la page", lien == "[page à cases rouges](https://claude.ai/artifact/abc)" and "capturé le 29/12" in (b / "fiche-2026-12-30.md").read_text(encoding="utf-8")
        with mock.patch.object(fj, "construire", side_effect=ValueError("tableau absent")):
            yield "fiche en échec : le passage continue avec la fiche de chaque match", pq.fiche_du_jour(etats(), M, REPONSE, base_de_test, b) == (None, None)
        with mock.patch.object(pq, "CHRONO", [("départ", 0.0), ("lecture de la base", 65.4), ("police", 250.0)]):
            yield "durée de chaque étape", pq.durees() == "Durée : 4 min 10 s (lecture de la base 1 min 5 s, police 3 min 4 s)", pq.durees()
    for r in ("rapport", ""):  # vieux rapport ou aucun
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "briefs").mkdir()
            if r:
                (Path(d) / "briefs" / "2026-12-20-entrainement.md").write_text(ENTR, encoding="utf-8")
            yield f"entraînement : rien si {'le rapport a plus de 7 jours' if r else 'aucun rapport'}", fj.entrainement(d, M) == []


def main() -> int:
    ko = 0
    for nom, ok, *detail in cas():
        print(("OK   " if ok else "ECHEC"), nom, *([] if ok else detail))
        ko += not ok
    return 1 if ko else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())

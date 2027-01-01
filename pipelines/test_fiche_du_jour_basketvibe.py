"""Test de pipelines/fiche_du_jour_basketvibe.py (30/12/2026) : une seule fiche, tous les matchs à préparer, cases à changer en rouge. Sans base.
  python -I pipelines/test_fiche_du_jour_basketvibe.py   (code 1 si un cas se trompe)"""
import datetime as dt
import re
import sys
import tempfile
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fiche_du_jour_basketvibe as fj  # noqa: E402
import fiche_html_basketvibe as fhb  # noqa: E402
import fiche_suivi_basketvibe as sv  # noqa: E402
import plan_court  # noqa: E402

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
        richard = next((x for x in lig.splitlines() if x.startswith("| Richard |")), "")
        yield "01/01 : qui ne joue pas a sa ligne, à 0 minute, sans rouge", richard.startswith("| Richard | PG | 0 |") and "🔁" not in richard, lig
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


def plan_essai():
    """Le calcul du passage, réduit à ce que les parties de la grande page lisent."""
    fin = dt.datetime(2026, 12, 30, 17, 13)
    achat = lambda nom, **k: {"nom": nom, "poste": "C", "decision": "acheter", "plafond": 1127500, "fin": fin, "gain_fit": 3.1, **k}  # noqa: E731
    ignore = lambda nom, raison: {"nom": nom, "decision": "ignorer", "raison": raison}  # noqa: E731
    decisions = [achat("Józef Zalewski"), achat("Refusé Police"), achat("Petit Prix", plafond=200000, gain_fit=3.4),
                 ignore("A", "0 sur notre cinq réel (il en faut 3)"), ignore("B", "1,5 sur notre cinq réel"), ignore("C", "ne pas tester : potentiel 8"),
                 ignore("D", "prix au-dessus de l'enchère max")]
    niveaux = {"A": "focus de tir 5", "B": "focus de tir 3 à l'écran"}
    choix = {"statuts": {"E1": {"statut": "non_concluable"}, "E2": {"statut": "en_cours"}},
             "etats": {"E1": {"etat": {"par_niveau": {"A": 10, "B": 6}}}, "E2": {"etat": {"par_niveau": {"A": 3, "B": 2}}}},
             "fichier": {"E1": {"reglage": "agressivité défensive", "n_requis": {"n": 352}, "niveaux": niveaux},
                         "E2": {"reglage": "focus de tir", "n_requis": {"n": 31}, "niveaux": niveaux}}, "propose": ("E2", "B")}
    return {"achats": {"decisions": {d["nom"]: d for d in decisions}}, "ventes_rotation": None,
            "actions": [(None, 3, "Académie, rapport du 24/12 : Léo Besson (PG, low) : ignorer", "", "academie")],
            "moteur": {"jour_amical": dt.date(2026, 12, 31), "choix": choix}}


POLICE = "## achat — Refusé Police — 10:00\n- Décision : ne pas acheter Refusé Police en l'état (trop cher).\n"
ETUDE = "- Deux points → pts/36, arrières : +2,63 par +10 pts — 91 joueurs\n- Rebond → rebonds/36, intérieurs : +1,87 — 115 joueurs\n"
RENDU = ("matchs ajoutés : 21 (ligue 0, amical 1) · 699 en base · étude à jour au 29/12\n"
         "Pour comprendre le Match Engine, j'ai besoin de : exporte les pages de match de ligue, parce que la base n'en a aucun.\n")


def parties():
    res = plan_essai()
    t = "\n".join(sv.transferts(res, POLICE, M, "ventes : aucune — 12 joueurs", [{"name": "Julien Petit", "vendu": True, "settled_at": "2026-12-28 10:00"}]))
    yield "transferts : annonces comptées et rangées par raison, sans nom écarté", "7 annonces du Marché examinées : 2 n'améliorent pas assez notre cinq" in t \
        and "1 trop chers" in t and "| A |" not in t and "Refusé Police" not in t, t
    yield "transferts : un gros achat pas vérifié n'est pas conseillé, un petit l'est", "| Józef Zalewski | C | fin 17:13 | +3,1 | pas encore vérifié : n'enchéris pas" in t \
        and "| Petit Prix | C | fin 17:13 | +3,4 | à acheter, 200 000 au plus, avec ton accord |" in t, t
    yield "transferts : ventes et mouvements récents", "Ventes : aucune — 12 joueurs." in t and "vendu Julien Petit (28/12)" in t, t
    yield "marché non évalué : dit, jamais vide", "Marché non évalué" in "\n".join(sv.transferts({}, "", M))
    a = "\n".join(sv.academie(res, M))
    yield "académie : ce qu'il y a à faire et le prochain jeudi", "- Rapport du 24/12 : Léo Besson (PG, low) : ignorer" in a and "jeudi 31/12" in a, a
    p = "\n".join(sv.personnel([{"role": "Médecin", "hired": 1}], {"roles": [{"role": "Medecin", "garder": 2, "cout_unitaire": 5000}]}))
    yield "personnel : l'écart en rouge", "| Medecin | 1 | 2 🔁 | 5 000 |" in p, p
    with mock.patch.object(plan_court, "ligne_sponsor", return_value="Sponsor : contrat choisi"), \
            mock.patch.object(plan_court, "ligne_finances", return_value="Finances : solde 2 000 000 ([détail](https://x/y.md))"):
        f = "\n".join(sv.argent(res, {}, M))
    yield "finances et sponsor sans lien, infrastructure dite absente", "- Finances : solde 2 000 000" in f and "- Sponsor : contrat choisi" in f \
        and "https://" not in f and "Infrastructure" in f, f
    m = "\n".join(sv.moteur(res, RENDU, {"date": "2026-12-28", "groupe_ligue": "v5 ligue"}, ETUDE))
    yield "moteur : ce qui est sûr, en français", "| Deux points | arrières | +2,63 points par 36 minutes |" in m and "699 matchs en base" in m and "ancien moteur (v5)" in m, m
    yield "moteur : les tests et leur avancement", "| E1 | agressivité défensive | 16 sur 352 | trop long pour les amicaux : je ne le pousse plus |" in m \
        and "| E2 | focus de tir | 5 sur 31 | en cours |" in m and "à l'amical du 31/12 : E2, focus de tir 3 à l'écran." in m, m
    yield "moteur : ce qu'il me faut de toi, sans la justification", "- Exporte les pages de match de ligue" in m and "parce que" not in m, m
    with tempfile.TemporaryDirectory() as d:
        s = "\n".join(sv.sections(res, {}, RENDU, M.date(), M, d, d))
        yield "toutes les parties, dans l'ordre, même sans étude ni relevé", re.findall(r"^## (.+)$", s, re.M) == [
            "Transferts", "Académie", "Personnel", "Finances et sponsor", "Match Engine (le moteur du jeu)"], s
        yield "une partie en échec est dite, les autres restent", "🟥 Partie non calculée" in "\n".join(sv.sections(res, "faux", "", M.date(), M, d, d))
    page = fj.construire([], M, "", "", Path("."), None, ["## Transferts", "", "rien"])
    yield "couleurs dites et parties dans la page", "vert = ligue, bleu = coupe, jaune = amical" in page and "## Transferts" in page, page


def reponse_une_seule_page():
    import reponse_finale as rfin
    etat = {"type": "match", "genre": "ligue", "fiche": "briefs/l.md", "evenement": "ligue contre X", "echeance": dt.datetime(2026, 12, 30, 19, 45)}
    (_, _, ligne), = rfin.rangs_fiches([etat], M, lambda e, m: True, lien_page=lambda f: "[page](https://x/y)", une_seule=True)
    yield "composition : aucun lien par match quand la page du jour existe", "https://" not in ligne and "briefs" not in ligne and "avant 30/12 19:45" in ligne, ligne


def onglets():
    texte = "\n\n".join(["# BasketVibe — fiche", "## À faire", "rien", "## Wrzos Zmigrod (ligue, aujourd'hui 20:00, à l'extérieur)", "x",
                         "## Boston Mustangs (amical, demain 08:00, à domicile)", "x", "## Entraînement", "x", "## Transferts", "x",
                         "## Finances et sponsor", "x", "## Exports de la semaine", "x"]) + "\n"
    html, _ = fj.rendre_page(texte)
    nav = html.split("<nav>")[1].split("</nav>")[0] if "<nav>" in html else ""
    noms = [x.split("<")[0] for x in nav.split('">')[1:]]
    voulu = ["À faire", "Wrzos Zmigrod", "Boston Mustangs", "Entraînement", "Transferts", "Finances et infra", "Exports"]
    yield "onglets en haut : un par match, puis les domaines", noms == voulu, noms
    yield "chaque onglet mène à sa partie, avant la première", all(f'href="#p{i}"' in nav and f'<section id="p{i}">' in html for i in range(len(voulu))) \
        and html.index("<nav>") < html.index("<section"), nav
    yield "les couleurs de match restent", '<h2 class="ligue">' in html and '<h2 class="amical">' in html, html[:200]


def saisie_declaree():
    import reponse_finale as rfin
    etat = {"type": "match", "genre": "amical", "fiche": "briefs/a.md", "evenement": "amical contre Boston Mustangs, 31/12",
            "echeance": dt.datetime(2026, 12, 30, 19, 45)}
    cles = [{"nom": "Boston Mustangs", "date": dt.date(2026, 12, 31), "jour": M.date(), "fichier": "fait.md"}]
    marques = [dict(etat), dict(etat, evenement="amical contre Montreal Frenchies, 01/01"), dict(etat, perimee="blessé")]
    rfin.marquer_declarees(marques, cles)
    yield "déclarée faite : marquée ; un autre match ou une fiche périmée non", [bool(x.get("declaree")) for x in marques] == [True, False, False], marques
    yield "déclarée faite : plus de ligne « saisis et sauvegarde »", rfin.rangs_fiches(marques[:1], M, lambda e, m: True) == [], ""
    with tempfile.TemporaryDirectory() as d:
        b = Path(d)
        (b / "briefs").mkdir()
        (b / "briefs" / "a.md").write_text(AMICAL, encoding="utf-8")
        ref = lambda t: {"libelle": "x", "joueurs": {"Personne": {}}, "adversaires": {}}  # noqa: E731 — tout diffère
        avant = fj.construire([etat], M, "", "", b, ref)
        apres = fj.construire(marques[:1], M, "", "", b, ref)
    yield "déclarée faite : la compo reste, sans rouge ni « à saisir »", "🔁" in avant and "🔁" not in apres and "À saisir" not in apres \
        and "Saisie déclarée faite" in apres and "**Composition**" in apres, apres[:600]


def main() -> int:
    ko = 0
    for nom, ok, *detail in [*cas(), *parties(), *reponse_une_seule_page(), *onglets(), *saisie_declaree()]:
        print(("OK   " if ok else "ECHEC"), nom, *([] if ok else detail))
        ko += not ok
    return 1 if ko else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())

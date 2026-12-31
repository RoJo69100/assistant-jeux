"""Test de pipelines/fiche_html_basketvibe.py (28/12/2026) : cases rouges = ce qui diffère de la dernière page du match exportée. Sans base.
  python -I pipelines/test_fiche_html_basketvibe.py   (code 1 si un cas se trompe)"""
import datetime as dt
import re
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fiche_html_basketvibe as fh  # noqa: E402
import horizon_saisie  # noqa: E402
import passage_quotidien as pq  # noqa: E402
import reponse_finale as rf  # noqa: E402

MAINT = dt.datetime(2026, 12, 28, 17, 0)
FICHE = """J1 : Sierra <Nevada> (28/12)
Verrou : lun. 28/12 19:45 (match 20:00, à domicile) — preset
Adversaire : Sierra <Nevada>
<!-- généré le 2026-12-28 16:59 Paris -->
## À saisir
### Écran 1 — Composition
| | PG | SG | SF | PF | C |
|---|---|---|---|---|---|
| Q1 | Un | Deux | Trois | Quatre | Cinq |
| Q2 | Six | Deux | Trois | Quatre | Cinq |
### Écran 2 — Consignes
| Joueur | Poste | Q1 | Q2 | Min | Off. focus | Rôle | Tir | Agress. |
|---|---|---|---|---|---|---|---|---|
| Un | PG | PG | — | 12 | 1 | 1 | 3 | 3 |
| Deux | SG | SG | SG | 24 | 5 | 5 | 3 | 3 |
| Six | PG | — | PG | 12 | 2 | 2 | 1 | 3 |
### Écran 3 — Adversaires
| Adversaire | Poste | Focus défensif (1-5) | Zone |
|---|---|---|---|
| Hola | SG | 3 | Perimeter (1) |
| Holub | PF | 4 | Middle (3) |
## Après sauvegarde, vérifie
---
## Annexe — pourquoi
| x | y |
"""


def saisie(**k):
    """Saisie identique à la fiche, sauf ce que le cas change."""
    j = lambda q1, q2, *r: {"Q1": q1, "Q2": q2, "Off. focus": r[0], "Rôle": r[1], "Tir": r[2], "Agress.": r[3]}  # noqa: E731
    s = {"export": "2026-12-28 16:37", "sauvegarde": False,
         "joueurs": {"Un": j("PG", "—", 1, 1, 3, 3), "Deux": j("SG", "SG", 5, 5, 3, 3), "Six": j("—", "PG", 2, 2, 1, 3),
                     "Trois": j("SF", "SF", 3, 3, 3, 3), "Quatre": j("PF", "PF", 3, 3, 3, 3), "Cinq": j("C", "C", 3, 3, 3, 3)},
         "adversaires": {"Hola": (3, "Perimeter (1)"), "Holub": (4, "Middle (3)")}}
    s.update(k)
    return s


def rouges(h):
    return re.findall(r'<td class="[^"]*\br\b[^"]*">([^<]*)</td>', h)


def base_factice(lignes_joueurs, lignes_adv, vus):
    def executer(q):
        vus.append(q)
        r = lignes_joueurs if "bv_saisie_joueurs" in q else lignes_adv
        return (list(r[0]), [list(x.values()) for x in r]) if r else ([], [])
    return executer


def cas():
    html_page = fh.page(FICHE, None)[0]
    style = html_page.split("<style>")[1].split("</style>")[0]
    yield "couleurs (31/12) : palette claire fixe, sans light-dark(), texte posé sur chaque case", \
        "light-dark(" not in style and "color:var(--ink)" in style.split("th,td{")[1].split("}")[0]
    yield "identité : ligue", fh.identite(FICHE) == ("ligue", "28/12", "Sierra <Nevada>")
    yield "identité : amical", fh.identite("Amical contre Barcelona Jaguars (29/12)\n") == ("amical", "29/12", "Barcelona Jaguars")
    yield "identité : coupe", fh.identite("Coupe contre Landis Club (25/12)\n") == ("coupe", "25/12", "Landis Club")
    yield "date du match : décembre vers janvier", fh.date_match("02/01", dt.date(2026, 12, 31)) == dt.date(2027, 1, 2)

    h, n = fh.page(FICHE, saisie())
    yield "saisie conforme : zéro case rouge, et c'est dit", n == 0 and rouges(h) == [] and "saisie conforme" in h
    s = saisie()
    s["joueurs"]["Deux"].update({"Tir": 5})
    s["adversaires"]["Hola"] = (3, "Middle (3)")
    h, n = fh.page(FICHE, s)
    yield "réglage et zone différents : ces deux cases seulement", n == 2 and rouges(h) == ["3", "Perimeter (1)"]
    s = saisie()
    s["joueurs"]["Six"]["Q2"], s["joueurs"]["Un"]["Q2"] = "—", "PG"
    h, n = fh.page(FICHE, s)
    yield "place différente : comptée une fois, rouge aux Écrans 1 et 2", n == 1 and rouges(h) == ["Six", "—", "PG"]
    s = saisie()
    s["adversaires"]["Holub"] = (3, "Middle (3)")
    yield "focus défensif différent", rouges(fh.page(FICHE, s)[0]) == ["4"]
    h, n = fh.page(FICHE, None)
    yield "aucun export du match : aucun rouge, et la page le dit", n is None and rouges(h) == [] and "Aucun export" in h
    s = saisie()
    del s["joueurs"]["Six"]
    s["joueurs"]["Un"]["Q2"] = "PG"
    h, _ = fh.page(FICHE, s)
    yield "joueur absent de l'export : nommé, réglages sans rouge", "Absents de l'export : Six" in h and rouges(h) == ["Six", "—"]
    yield "page : nom échappé, export daté, annexe absente", "Sierra &lt;Nevada&gt;" in h and "<Nevada>" not in h and "28/12 16:37" in h and "<td>y" not in h
    yield "page : titre et heure de verrou", "<title>Fiche Sierra &lt;Nevada&gt; 28/12</title>" in h and "avant 19:45" in h

    j = {"opponent": "Sierra <Nevada>", "joueur": "Deux", "q1": "SG", "q2": "SG", "q3": "—", "q4": "—", "prol": "—", "off_focus": 5, "role": 5,
         "tir": 3, "agress": 3, "sauvegarde_match": True, "export_paris": "2026-12-28T17:23:12"}
    a = {"opponent": "Sierra <Nevada>", "adversaire": "Hola", "focus": 3, "zone": "Perimeter (1)"}
    vus = []
    lu = fh.lire_saisie(FICHE, MAINT.date(), base_factice([j], [a], vus))
    yield "lecture : joueurs, adversaires, date de l'export", lu["joueurs"]["Deux"]["Tir"] == 3 and lu["joueurs"]["Deux"]["Q1"] == "SG" and \
        lu["adversaires"] == {"Hola": (3, "Perimeter (1)")} and lu["export"] == "2026-12-28 17:23" and lu["sauvegarde"]
    yield "lecture : match cherché par genre et par date", all("kind = 'ligue'" in q and "'2026-12-28'" in q for q in vus)
    yield "lecture : aucun export du match = None", fh.lire_saisie(FICHE, MAINT.date(), base_factice([], [], [])) is None
    yield "lecture : deux amicaux le même jour, l'autre adversaire est ignoré", \
        fh.lire_saisie(FICHE, MAINT.date(), base_factice([dict(j, opponent="Autre"), dict(j, opponent="Encore")], [a], [])) is None

    yield "empreinte : l'heure de génération et l'annexe n'y comptent pas", \
        fh.empreinte(FICHE) == fh.empreinte(FICHE.replace("16:59", "17:10").replace("| x | y |", "| z | y |")) != fh.empreinte(FICHE.replace("| 5 | 5 |", "| 4 | 5 |"))

    with tempfile.TemporaryDirectory() as t:
        t = Path(t)
        (t / "briefs").mkdir()
        rel = "briefs/2026-12-27-tactique-sierra-nevada-28-12.md"
        (t / rel).write_text(FICHE, encoding="utf-8")
        etats = [{"type": "match", "genre": "ligue", "evenement": "ligue contre Sierra", "fiche": rel, "echeance": dt.datetime(2026, 12, 28, 19, 45)},
                 {"type": "match", "genre": "ligue", "evenement": "loin", "fiche": "briefs/loin.md", "echeance": dt.datetime(2026, 12, 31, 19, 45)}]
        s = saisie()
        s["joueurs"]["Deux"]["Tir"] = 5
        L = fh.pages_du_passage(etats, MAINT, base=t, lire=lambda *a: s)
        yield "passage : page écrite et consigne de publication", (t / "pages" / (Path(rel).stem + ".html")).is_file() and len(L) == 1 and \
            "nouvelle page" in L[0] and "--publiee" in L[0]
        yield "passage : pas publiée, pas de lien", fh.lien_page(rel, base=t) is None
        l = fh.publiee(t / rel, "https://claude.ai/artifact/abc", base=t)
        yield "publiée : lien rendu, puis plus rien à publier", l == "[Fiche Sierra <Nevada> 28/12, cases rouges](https://claude.ai/artifact/abc)" and \
            fh.lien_page(rel, base=t) == l and fh.pages_du_passage(etats, MAINT, base=t, lire=lambda *a: s) == []
        L = fh.pages_du_passage(etats, MAINT, base=t, lire=lambda *a: saisie())
        yield "nouvel export : même adresse à republier", len(L) == 1 and "https://claude.ai/artifact/abc" in L[0] and "nouvelle page" not in L[0]
        r = rf.rangs_fiches(etats, MAINT, horizon_saisie.a_saisir_aujourdhui, lien_page=lambda f: fh.lien_page(f, base=t))
        sans = rf.rangs_fiches(etats, MAINT, horizon_saisie.a_saisir_aujourdhui, lien_page=lambda f: None)
        yield "réponse finale : un seul lien, la page à cases rouges, sinon la fiche (30/12)", "claude.ai/artifact/abc" in r[0][2] and "2026-12-27-tactique-sierra" not in r[0][2] \
            and "2026-12-27-tactique-sierra" in sans[0][2]
        yield "que-faire : lien de la page dans « À saisir »", "claude.ai/artifact/abc" in pq.a_saisir(etats, MAINT, base=t)
        (t / rel).write_text(FICHE.replace("| 5 | 5 |", "| 4 | 5 |"), encoding="utf-8")
        yield "fiche changée : l'ancienne page n'est plus citée", fh.lien_page(rel, base=t) is None and "claude.ai" not in pq.a_saisir(etats, MAINT, base=t)

        def casse(*a):
            raise SystemExit("base injoignable")
        L = fh.pages_du_passage(etats, MAINT, base=t, lire=casse)
        yield "base illisible : une ligne rouge, jamais d'arrêt", len(L) == 1 and L[0].startswith("🟥") and "base injoignable" in L[0]
        yield "générateur : un échec de page n'arrête pas la fiche", "non générée" in fh.apres_fiche(t / rel, base=t, lire=casse)
        yield "générateur : une fiche hors de briefs n'a pas de page", fh.apres_fiche(t / "x.md", base=t, lire=casse) == ""
        (t / "neuf").mkdir()
        (t / "neuf" / "briefs").mkdir()
        (t / "neuf" / rel).write_text(FICHE, encoding="utf-8")
        yield "déjà conforme et jamais publiée : rien à publier", fh.pages_du_passage(etats, MAINT, base=t / "neuf", lire=lambda *a: saisie()) == []
        yield "adresse refusée si ce n'est pas un artifact", _leve(lambda: fh.publiee(t / rel, "https://example.com/x", base=t))
    for g in ("fiche_ligue_basketvibe.py", "fiche_amical_basketvibe.py"):
        yield f"{g} écrit la page après la fiche", "apres_fiche(sortie)" in (Path(__file__).parent / g).read_text(encoding="utf-8")


def _leve(f):
    try:
        f()
    except ValueError:
        return True
    return False


def main() -> int:
    res = [(n, bool(ok)) for n, ok in cas()]
    for n, ok in res:
        print("OK   " if ok else "ECHEC", n)
    print(f"{sum(ok for _, ok in res)}/{len(res)}")
    return 0 if all(ok for _, ok in res) else 1


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())

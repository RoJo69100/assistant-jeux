"""29/12 (utilisateur : « corrige que TOUS les que faire doivent être sous la même forme ») : sept parties, même ordre, pour chaque jeu.

  python -I pipelines/test_forme_commune.py   (sans base ; code 1 si un cas se trompe)
"""
import datetime as dt
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import forme  # noqa: E402
import forme_commune as fc  # noqa: E402

M = dt.datetime(2026, 12, 30, 0, 41)
LIGNES = [("🟩 SUIVI", "Transferts", "Donkey : vente possible de X à la banque — seulement avec ton accord"),
          ("🟧 IMPORTANT", "Export", "Exporte Finances — Cows et Donkey : achat déclaré"),
          ("🟩 SUIVI", "Composition", "Donkey : rien — composition déjà saisie"),
          ("🟧 IMPORTANT", "Entraînement", "Cows : change 1 réglage au Gymnase"),
          ("🟧 IMPORTANT", "Analyse", "Donkey : défaite 0-1"),
          ("🟥 URGENT", "Composition", "Cows : saisis la composition | avant 16:25"),
          ("🟩 SUIVI", "Académie/Draft", "Cows : aucun jeune à monter")]
COURT = """# BasketVibe — 30/12 00:05

🟥 Transferts : 1 transfert(s) sans police du jour
Match du jour :
- ligue 28/12 Sierra Nevada : victoire 113-87 — réglages joués = fiche
  analyse : clé FT rate +17,6
11 officiels depuis le 02/12 : trop peu pour conclure

Exports à faire : le Marché (toutes les pages) : export de 14 h, seuil 6 h ; la page Personnel — export de 169 h

Pages de match manquantes (n'empêchent aucune fiche) :
- aucune

Matchs d’aujourd’hui et de demain :
- amical 30/12 08:00 Bologna Ravens : fiche [outputs/basketvibe/briefs/a.md](https://x/blob/main/outputs/basketvibe/briefs/a.md)
- ligue 30/12 20:00 Wrzos Zmigrod : fiche [outputs/basketvibe/briefs/b.md](https://x/blob/main/outputs/basketvibe/briefs/b.md)
- amical 31/12 08:00 Boston Mustangs : fiche périmée (effectif du 27/12) — à régénérer, ne pas la saisir

Décisions :
- aucune

Transferts : 182 annonces du Marché examinées ; 1 à acheter ou tester

| Priorité | Joueur | Poste | Âge | Note | Prix actuel | Enchère max | Fin | Gain dans notre cinq | Verdict |
|---|---|---|---|---|---|---|---|---|---|
| 🟧 IMPORTANT | Józef Zalewski | C | 26 | 56,4 | 1 000 023 | 1 155 000 | 30/12 17:13 | +3,1 | améliorer le cinq ; enchère seulement avec ton accord écrit |
| 🟩 SUIVI | Atanas Donchev | SG | 27 | 62,2 | 2 100 000 | — | 16:01 | +7,8 | écarté : prix au-dessus de l'enchère max |

ventes : aucune — Sacha Leclerc hors rotation mais gardé
Finances : rien — résultat hebdomadaire estimé +159 285
Entraînement : aucun changement : vérifie l'écran
Match Engine : fiches du jour · amicaux comptés → test E2 niveau A

Prochain match : ligue J2 le 30/12 20:00 contre Wrzos Zmigrod
Détail : [x](https://x)
"""


def partie(t, titre):
    return t.split(f"## {titre}")[1].split("\n## ")[0]


def cas():
    p = {"jeu": "Team Soccer", "qui": "(les deux clubs)", "maintenant": M, "lien": "LIEN", **fc.trier(LIGNES)}
    p["qui"] = "(Chomelix Cows et Ben Ahmed Donkey)"
    t = fc.rendre(p)
    yield "sept parties dans l'ordre", fc.fautes(t) == [], fc.fautes(t)
    yield "titre : jeu, jour, heure", t.startswith("# Que faire — Team Soccer — mercredi 30/12/2026, 00:41\n"), t[:80]
    yield "vide : la même forme", fc.fautes(fc.rendre({"jeu": "X", "maintenant": M})) == [], ""
    yield "aucune ligne perdue", all(a.replace("|", "/").split(" : ", 1)[-1][:25] in t for _, c, a in LIGNES if c != "Export") and "| Finances — Cows et Donkey | achat déclaré | aujourd'hui |" in t, t
    yield "à faire : l'urgent d'abord, le trait vertical neutralisé", partie(t, fc.FAIRE).index("saisis la composition / avant") < partie(t, fc.FAIRE).index("Gymnase"), t
    yield "un accord à donner va dans « À décider »", "vente possible de X" in partie(t, fc.DECIDER) and "vente possible" not in partie(t, fc.FAIRE), t
    q = fc.trier([("🟧 IMPORTANT", "Question", "Stade : garder 21 matchs ou revenir à 14 ?"), ("🟥 URGENT", "Question", "J'attends les exports")])
    yield "une question ouverte est à décider, une attente d'exports reste en tête", q["decider"] == [("Question", "Stade : garder 21 matchs ou revenir à 14 ?")] and len(q["faire"]) == 1, q
    yield "le match va dans « Derniers matchs »", "défaite 0-1" in partie(t, fc.MATCHS), t
    yield "« rien » et « aucun » vont en bas", "déjà saisie" in partie(t, fc.RIEN) and "aucun jeune" in partie(t, fc.RIEN), t
    yield "catégorie muette : dite", "**Tactique, Finances** : la commande n'a rien signalé." in t, partie(t, fc.RIEN)
    yield "forme.py accepte le tableau d'actions", forme.fautes_de(t, "teamsoccer") == [], forme.fautes_de(t, "teamsoccer")
    yield "désordre et partie absente : dits", fc.fautes(t.replace(f"## {fc.ETUDE}", "## autre")) == [f"partie « {fc.ETUDE} »"] \
        and "parties dans le désordre" in fc.fautes("# Que faire — X — lundi 01/01/2027\n" + "\n".join(f"## {x}" for x in reversed(fc.TITRES))), ""
    with tempfile.TemporaryDirectory() as d:
        f = Path(d) / "que-faire.md"
        fc.ecrire(f, t, "# le détail")
        fc.ecrire(f, t.replace("00:41", "09:00"))
        lu = f.read_text(encoding="utf-8")
        yield "fichier du jour : refait, le détail du passage gardé dessous", "09:00" in lu and "00:41" not in lu and lu.endswith("# le détail") and fc.conforme(lu), lu[-200:]
    ordre = fc.trier([("🟩 SUIVI", "Export", "Exporte Forum : règles"), ("🟥 URGENT", "Export", "Exporte Matchs : dates"), ("🟧 IMPORTANT", "Export", "Exporte Finances : solde")])
    yield "exports : ce qui bloque une décision d'abord", [e[0] for e in ordre["exports"]] == ["Matchs", "Finances", "Forum"], ordre["exports"]
    e = fc.rendre_exports(p)
    yield "exports d'abord : le même tableau, seul", "| Écran | Pourquoi | Avant |" in e and "Composition" not in e and "Réponds « fait »" in e, e

    b = fc.basketvibe(COURT, M, lien_page=lambda f: "[page A](https://a)" if f == "briefs/a.md" else None,
                      cases=lambda f: {"briefs/a.md": 2, "briefs/b.md": 0}.get(f))
    t = fc.rendre(b)
    yield "BasketVibe : la même forme", fc.fautes(t) == [] and forme.fautes_de(t, "basketvibe") == [], fc.fautes(t) + forme.fautes_de(t, "basketvibe")
    yield "exports séparés, écran et raison", "| Marché (toutes les pages) | export de 14 h, seuil 6 h |" in t and "| Page Personnel | export de 169 h |" in t, partie(t, fc.EXPORTS)
    yield "2 cases à changer d'après la page exportée, avec la page rouge", "2 cases à changer, [page A](https://a)" in partie(t, fc.FAIRE), partie(t, fc.FAIRE)
    yield "saisie conforme : rien à faire, vérifié", "Wrzos Zmigrod le 30/12 : ta saisie est conforme à la fiche" in partie(t, fc.RIEN) and "Wrzos" not in partie(t, fc.FAIRE), t
    yield "fiche périmée : jamais « saisis »", "Boston Mustangs le 31/12 à 08:00 : fiche périmée" in partie(t, fc.FAIRE), partie(t, fc.FAIRE)
    yield "l'achat est à décider, l'écarté n'y est pas", "Józef Zalewski" in partie(t, fc.DECIDER) and "Donchev" not in t, partie(t, fc.DECIDER)
    yield "le match et son analyse sur une ligne", "victoire 113-87 — réglages joués = fiche ; analyse : clé FT rate +17,6" in partie(t, fc.MATCHS), partie(t, fc.MATCHS)
    yield "demain : seulement les matchs du lendemain", "Boston Mustangs" in partie(t, fc.DEMAIN) and "Bologna" not in partie(t, fc.DEMAIN), partie(t, fc.DEMAIN)
    yield "l'étude en puces, l'alerte rouge en tête", "- Test E2 niveau A" in partie(t, fc.ETUDE) and t.index("🟥 Transferts : 1 transfert") < t.index(fc.EXPORTS), partie(t, fc.ETUDE)
    sans = fc.rendre(fc.basketvibe(COURT, M))
    yield "sans la base : « saisis la fiche », jamais « conforme »", "saisis la fiche [" in sans and "conforme" not in sans, partie(sans, fc.FAIRE)


def main() -> int:
    ko = n = 0
    for nom, ok, detail in cas():
        n, ko = n + 1, ko + (not ok)
        print("OK   " if ok else "ECHEC", nom, "" if ok else f": {str(detail)[:900]}")
    print(f"{n - ko}/{n}")
    return 1 if ko else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())

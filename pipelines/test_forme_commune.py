"""30/12 (utilisateur : « fais quelque chose de très lisible, épuré et simple à lire », même format pour tous les jeux).

  python -I pipelines/test_forme_commune.py   (sans base ; code 1 si un cas se trompe)
"""
import datetime as dt
import re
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
    """Le contenu d'une partie, vide quand elle n'est pas affichée."""
    return t.split(f"### {titre}\n")[1].split("\n### ")[0] if f"### {titre}\n" in t else ""


def cas():
    p = {"jeu": "Team Soccer", "maintenant": M, "lien": "LIEN", **fc.trier(LIGNES)}
    t = fc.rendre(p)
    yield "la forme est reconnue, forme.py l'accepte", fc.fautes(t) == [] and forme.fautes_de(t, "teamsoccer") == [], fc.fautes(t) + forme.fautes_de(t, "teamsoccer")
    yield "titre court : jeu et jour", t.startswith("## ⚽ Team Soccer · mercredi 30 décembre\n"), t[:80]
    vide = fc.rendre({"jeu": "X", "maintenant": M})
    yield "rien à faire : dit en une ligne, aucune partie vide", fc.fautes(vide) == [] and re.findall(r"^### (.+)$", vide, re.M) == [fc.FAIRE] and fc.VIDE in vide, vide
    yield "seules les parties qui ont quelque chose à dire, dans l'ordre", re.findall(r"^### (.+)$", t, re.M) == [fc.EXPORTS, fc.FAIRE, fc.DECIDER, fc.MATCHS], t
    yield "deux colonnes : la page et pourquoi", "| **Finances — Cows et Donkey** | achat déclaré |" in t, partie(t, fc.EXPORTS)
    yield "aucune action perdue", all(x in t for x in ("vente possible de X", "change 1 réglage au Gymnase", "défaite 0-1", "saisis la composition / avant 16:25")), t
    yield "à faire : l'urgent d'abord, 🟥 seulement pour lui", partie(t, fc.FAIRE).index("saisis la composition") < partie(t, fc.FAIRE).index("Gymnase") \
        and "| 🟥 **Composition** |" in t and all(l[2] in "🟥🟧🟩" for l in t.splitlines() if l.startswith("| ") and "**" in l and l.count("|") == 3 and l not in partie(t, fc.EXPORTS)), t
    yield "un accord à donner va dans « À décider », la règle dite une seule fois", "vente possible de X" in partie(t, fc.DECIDER) and "vente possible" not in partie(t, fc.FAIRE) \
        and t.count("sans ton accord") == 1 and "seulement avec ton accord" not in t, t
    q = fc.trier([("🟧 IMPORTANT", "Question", "Stade : garder 21 matchs ou revenir à 14 ?"), ("🟥 URGENT", "Question", "J'attends les exports")])
    yield "une question ouverte est à décider, une attente d'exports reste en tête", q["decider"] == [("Question", "Stade : garder 21 matchs ou revenir à 14 ?")] and len(q["faire"]) == 1, q
    yield "ce qui n'appelle aucune action tient en une ligne, l'explication va au détail", "Rien à signaler : jeunes, tactique, finances." in t \
        and "aucun jeune" not in t and "aucun jeune à monter" in fc.details(p), t
    yield "un sujet déjà dit plus haut n'est jamais « rien à signaler »", "composition" not in t.split(fc.RIEN)[1] and "transferts" not in t.split(fc.RIEN)[1], t
    yield "désordre, titre, partie absente ou inconnue : dits", fc.fautes(t.replace(f"### {fc.FAIRE}", "### autre")) == [f"partie « {fc.FAIRE} »", "partie inconnue « autre »"] \
        and "parties dans le désordre" in fc.fautes("## X · lundi 1er janvier\n" + "\n".join(f"### {x}" for x in reversed(fc.TITRES))) \
        and any("titre" in x for x in fc.fautes(t.replace("## ⚽ Team Soccer ·", "# Que faire —"))), ""
    with tempfile.TemporaryDirectory() as d:
        f = Path(d) / "que-faire.md"
        fc.ecrire(f, t, "# le détail")
        fc.ecrire(f, t.replace("achat déclaré", "achat changé"))
        lu = f.read_text(encoding="utf-8")
        yield "fichier du jour : refait, le détail du passage gardé dessous", "achat changé" in lu and "achat déclaré" not in lu and lu.endswith("# le détail") and fc.conforme(lu), lu[-200:]
    ordre = fc.trier([("🟩 SUIVI", "Export", "Exporte Forum : règles"), ("🟥 URGENT", "Export", "Exporte Matchs : dates"), ("🟧 IMPORTANT", "Export", "Exporte Finances : solde")])
    yield "exports : ce qui bloque une décision d'abord", [e[0] for e in ordre["exports"]] == ["Matchs", "Finances", "Forum"], ordre["exports"]
    e = fc.rendre_exports({"jeu": "X", "maintenant": M, "exports": ordre["exports"]})
    yield "liste d'exports seule : combien de pages, le tableau, la page de fond dedans, puis « fait »", "**3 pages à exporter**" in e and "| **Matchs** | dates |" in e \
        and "| **Forum** | règles |" in e and "Quand tu as le temps" not in e and e.rstrip().endswith(fc.FIN_EXPORTS) and fc.est_liste_exports(e) and not fc.est_plan(e), e
    j = fc.rendre({"jeu": "X", "maintenant": M, "demain": [("lundi 28/12 13:00", "J7 contre A"), ("lundi 28/12 21:00", "J8 contre B"), ("mardi 29/12", "agents en vente")],
                   "etude": [f"mesure {i}" for i in range(5)]})
    yield "ensuite : une ligne par jour", "- **lundi 28/12** : 13:00 J7 contre A ; 21:00 J8 contre B\n- **mardi 29/12** : agents en vente" in j, j
    yield "étude : trois lignes, la suite au détail", "Mesure 2" in j and "esure 3" not in j and "mesure 4" in fc.details({"etude": [f"mesure {i}" for i in range(5)]}), j
    l = fc.rendre({"jeu": "X", "maintenant": M, "etude": ["Étude : https://x.fr/a/etude-me.md", "voir la fiche [outputs/x/briefs/a.md](https://x.fr/a.md)"]})
    yield "jamais une adresse ni un chemin de fichier à l'écran", "Étude : [ouvrir](https://x.fr/a/etude-me.md)" in l and "[fiche](https://x.fr/a.md)" in l and "outputs/" not in l, l

    b = fc.basketvibe(COURT, M, lien_page=lambda f: "[page A](https://a)" if f == "briefs/a.md" else None,
                      cases=lambda f: {"briefs/a.md": 2, "briefs/b.md": 0}.get(f))
    t = fc.rendre(b)
    yield "BasketVibe : la même forme", fc.fautes(t) == [] and forme.fautes_de(t, "basketvibe") == [], fc.fautes(t) + forme.fautes_de(t, "basketvibe")
    yield "exports dits simplement : le Marché en dernier, Personnel dans le même tableau", "| **Marché**, toutes les pages | juste avant ton « fait » : les prix bougent vite |" in t \
        and "| **Personnel** | une fois par semaine |" in t and "Quand tu as le temps" not in t and "seuil 6 h" not in t, partie(t, fc.EXPORTS)
    yield "2 cases à changer d'après la page exportée, avec la page rouge", "2 cases à changer, [page A](https://a)" in partie(t, fc.FAIRE), partie(t, fc.FAIRE)
    yield "saisie conforme : rien à faire, vérifié", "Wrzos Zmigrod le 30/12 : ta saisie est conforme à la fiche" in fc.details(b) and "Wrzos" not in partie(t, fc.FAIRE), t
    yield "fiche périmée : jamais « saisis »", "Boston Mustangs le 31/12 à 08:00 : fiche périmée" in partie(t, fc.FAIRE), partie(t, fc.FAIRE)
    yield "l'achat est à décider, l'écarté n'y est pas", "Józef Zalewski" in partie(t, fc.DECIDER) and "Donchev" not in t, partie(t, fc.DECIDER)
    yield "le match et son analyse sur une ligne", "victoire 113-87 — réglages joués = fiche ; analyse : clé FT rate +17,6" in partie(t, fc.MATCHS), partie(t, fc.MATCHS)
    yield "ensuite : le match du lendemain", "Boston Mustangs" in partie(t, fc.DEMAIN) and "Bologna" not in partie(t, fc.DEMAIN), partie(t, fc.DEMAIN)
    yield "le test du prochain amical dit en clair, l'alerte rouge en tête", "- Test du prochain amical : " in partie(t, fc.ETUDE) and "E2" not in t \
        and t.index("🟥 Transferts : 1 transfert") < t.index(fc.EXPORTS), partie(t, fc.ETUDE)
    sans = fc.rendre(fc.basketvibe(COURT, M))
    yield "sans la base : « saisis la fiche », jamais « conforme »", "saisis la [fiche](" in sans and "conforme" not in sans, partie(sans, fc.FAIRE)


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

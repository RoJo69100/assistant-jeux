"""29/12 : le que-faire Hockey Nation a la forme commune à tous les jeux et ne perd rien.  python -I pipelines/test_forme_hockeynation.py"""
import datetime as dt
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import forme_commune as fc  # noqa: E402
import forme_hockeynation as fh  # noqa: E402

M = dt.datetime(2026, 12, 29, 15, 45)
VRAI = Path(__file__).resolve().parent / "jeu_essai" / "hockeynation" / "que-faire-2026-12-29.md"  # copie du plan réel du 29/12
TITRES_REMPLACES = ("Que faire — Hockey Nation", "À saisir aujourd'hui", "Décisions : à toi", "Début de saison", "Prochain match :", "À exporter pour demain :",
                    "Écran", "Fiche de saison", "Détail", "🟥 5 offre(s) refusée(s)")  # 30/12 : dits autrement, liens sur une ligne


def norme(x):
    return re.sub(r"[^\wÀ-ÿ]+", "", x).lower()


def perdus(source, rendu) -> list:
    """Cellules et lignes de la source absentes du rendu."""
    r = norme(rendu)
    morceaux = [re.sub(r"^#+ ", "", c.strip()) for l in source.splitlines() for c in (l.strip("|").split("|") if l.startswith("|") else [l])]
    return [c for c in morceaux if len(norme(c)) > 3 and norme(c)[:40] not in r and not c.startswith(TITRES_REMPLACES)]


def partie(t, titre):
    return t.split(f"### {titre}\n")[1].split("\n### ")[0] if f"### {titre}\n" in t else ""


def cas():
    s = VRAI.read_text(encoding="utf-8")
    t, tout = fh.rendre(s, M), fh.fichier(s, M)
    yield "même forme que les autres jeux", fc.fautes(t) == [] and t.startswith("## 🏒 Hockey Nation · mardi 29 décembre\n"), fc.fautes(t)
    yield "rien n'est perdu : affiché, ou sous le trait du fichier", perdus(s, tout) == [], perdus(s, tout)
    yield "exports : la page et pourquoi, l'heure limite avec la page", "| **Free Agent Center**, avant 20:00 | onglet de tes offres, et les places libres |" in t \
        and "dernier relevé" not in t and "Free Agent Center : dernier relevé 28/12 22:54" in tout, partie(t, fc.EXPORTS)
    f = partie(t, fc.FAIRE)
    yield "lineup à moins de 24 h : 🟥, avec sa page, et les cases dessous", re.search(r"\| 🟥 \*\*Composition\*\* \| Huaraz Lamas contre Miami Lightning.*claude\.ai/artifact", f) \
        and "| L3 LW | Paulina Tillmann | Nina Stepanova |\n" in f, f[:600]
    yield "la lineup sans changement n'est pas une action", "Forest Hills" not in f and "PRO contre Forest Hills Rangers" in tout.split(fc.SEPARATION)[1], f[:400]
    d = partie(t, fc.DECIDER)
    yield "à décider : les prolongations et les joueurs en trop", all(x in d for x in ("Prolongations (relevé", "En trop en PRO")), d[:900]
    yield "une offre déjà faite n'est plus à décider : on attend la réponse", "Simo Kangassalo" in partie(t, fc.DEMAIN) and "Schmidt" in partie(t, fc.DEMAIN) \
        and "Kangassalo" not in d and "Offres refusées" not in t and "🟥 5 offres refusées : Bradtke, Bříza, Mader, Hansen, Corvi." in t, partie(t, fc.DEMAIN)
    non = s.replace("| Dustin Bradtke |", "| Simo Kangassalo | Head coach des Chomelix Cows | Ireland Football Club |\n| Dennis Black | Joueur des ? | ? |\n| Dustin Bradtke |", 1)
    x = partie(fh.rendre(non, M), fc.DEMAIN)
    yield "un refus reçu après le relevé des offres : plus « attendu », la marge « si tout signe » disparaît (30/12)", "- **coachs** : Simo Kangassalo a refusé" in x \
        and "- **agents libres** : Black a refusé" in x and "réponses attendues** : coachs Jürg Hasler" in x and "si tout signe" not in x, x
    yield "les 7 jours de Huaraz : le match et pourquoi, en trois colonnes", "3 V, 4 D sur 7 jours" in partie(t, fc.MATCHS) \
        and "| 23/12 | Brest Puck Bunnies : défaite 2-4 | dominés aux tirs (tirs 24-41) |" in t, partie(t, fc.MATCHS)[:300]
    yield "ensuite : les deux prochains matchs", "**30/12** : 01:15 Huaraz Lamas" in partie(t, fc.DEMAIN) and "**03/01** : 17:15 PRO" in partie(t, fc.DEMAIN), partie(t, fc.DEMAIN)
    e = fh.exports_seuls(s, M)
    yield "étape 1 : les exports seuls", "Free Agent Center" in e and "Coachs" not in e and e.rstrip().endswith(fc.FIN_EXPORTS) and fc.est_liste_exports(e), e
    neuf = s.replace("### Prolongations", "### Bloc jamais vu\n\nUne ligne neuve.\n\n### Recruteurs : la meilleure équipe\n\nGarde les six.\n\n### Trio L3/L4 : 2 matchs sur 5\n\nPas encore jugé.\n\n### Prolongations", 1)
    t = fh.rendre(neuf, M)
    yield "un bloc inconnu reste visible ; recruteurs à décider, trio dans l'apprentissage", "Une ligne neuve." in t and "Garde les six." in partie(t, fc.DECIDER) \
        and "Pas encore jugé." in partie(t, fc.ETUDE), partie(t, fc.ETUDE)
    bloc = "### Huaraz Lamas : échange L3/L4\n\n🟧 Échange L3/L4 décidé le 29/12, pas encore saisi : Stepanova - Peralta - Jansone en L3. [Lineup](https://x)\nÀ saisir avant le 30/12 12:00.\nConstat de départ, 11 matchs : trio dominé.\n\n---\n"
    t = fh.rendre(s.replace("---\n", bloc, 1), M)
    yield "l'échange décidé : une seule ligne, quoi, avant quand, le lien ; le constat au détail", "| 🟥 **Composition** | Huaraz Lamas : Stepanova - Peralta - Jansone en L3. À saisir avant le 30/12 12:00. [Lineup](https://x) |" in t \
        and "Constat de départ" not in t, partie(t, fc.FAIRE)[:900]
    t = fh.rendre(s.replace("---\n", bloc.replace("pas encore saisi", "2 matchs sur 5 avant le jugement"), 1), M)
    yield "une fois saisi : dans ce que j'apprends", "2 matchs sur 5" in partie(t, fc.ETUDE) and "échange L3/L4 :" not in partie(t, fc.FAIRE), partie(t, fc.ETUDE)
    ech = ("### Échanges demandés\n\n| Joueur | L'autre club demande | Conseil | Propose d'abord | Au plus | Chances qu'il soit meilleur que ce « au plus » |\n|---|---|---|---|---|---|\n"
           "| Þórsson (LD) | 1er tour (n° 2) | refuse, contre-propose | 3e tour (n° 42) | 2e tour (n° 22) | 92 % |\n\nÞórsson, pour : défense 10. Contre : patinage 2 (fiche du 29/12).\n\n"
           "Pour donner ton 1er tour (n° 2) contre Þórsson, il faudrait que plus personne ne soit noté 57.\n\nÀ ne jamais donner pour Sveinbjörnsson : Berge.\n\n"
           "Sveinbjörnsson (Louisville) : pas encore vu en base. Exporte sa page de joueur.\n\nRien n'est envoyé : c'est toi qui décides.\n\n")
    tout = fh.fichier(s.replace("### Prolongations", ech + "### Prolongations", 1), M)
    t, bas = tout.split(fc.SEPARATION)
    d = partie(t, fc.DECIDER)
    yield "échanges demandés : tableau court, ce qui ferait basculer, qui garder, la page qui manque ; le pour et le contre au détail (30/12)", \
        "| Þórsson (LD) | 1er tour (n° 2) | refuse, contre-propose | 3e tour (n° 42) | 2e tour (n° 22) |" in d and all(x in d for x in ("Pour donner ton 1er tour", "À ne jamais donner", "Exporte sa page")) \
        and "patinage 2" not in t and "patinage 2" in bas and "92 %" in bas, d
    yield "scouts et nombre de cases : ni titre répété, ni « case(s) » (30/12)", "Scouts : Scouts" not in t and "case(s)" not in fh.rendre(s.replace("---\n", "### PRO contre Ours, 03/01 17:15 — avant 03/01 16:15\n\nSaisis la lineup PRO. 24 case(s) à changer.\n\n---\n", 1), M), ""
    yield "base muette : le message passe tel quel", fh.rendre("# Que faire — Hockey Nation\n\n🟥 Plan non fiable", M).startswith("# Que faire — Hockey Nation\n\n🟥 Plan non fiable"), ""
    yield "urgence au passage d'année", fh._urgence("PRO — avant 03/01 16:15", M) == "🟧 IMPORTANT" and fh._urgence("PRO — avant 03/01 16:15", dt.datetime(2027, 1, 2, 20, 0)) == "🟥 URGENT", ""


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

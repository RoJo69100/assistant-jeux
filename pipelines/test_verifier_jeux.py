"""29/12 (utilisateur : « corrige que toutes les sessions doivent check leur jeu ») : python -I pipelines/test_verifier_jeux.py (sans base)."""
import datetime as dt
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import forme_commune  # noqa: E402
import rappel_debut  # noqa: E402
import verifier_jeux as v  # noqa: E402

J = dt.date(2026, 12, 30)  # mercredi
TOT, MATIN = dt.datetime(2026, 12, 30, 0, 25), dt.datetime(2026, 12, 30, 9, 0)
BON = forme_commune.rendre({"jeu": "Hardwood", "maintenant": MATIN})


def cas():
    T = v.taches()
    yield "les huit jeux ont leur tâche, à des heures différentes", len(T) == 8 and len({t["heure"] for t in T.values()}) == 8, T
    with tempfile.TemporaryDirectory() as d:
        def pose(jeu, nom, texte):
            f = Path(d) / "outputs" / jeu / f"{nom}-{J.isoformat()}.md"
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_text(texte, encoding="utf-8")
        etat = lambda jeu, m=MATIN: v.verifier(jeu, T[jeu], m, d)  # noqa: E731
        yield "avant l'heure : attente, pas un problème", etat("sixzeroleague", TOT)[0] == "attente", etat("sixzeroleague", TOT)
        yield "rien d'écrit après l'heure : problème dit", etat("sixzeroleague")[0] == "probleme" and "n'a pas tourné" in etat("sixzeroleague")[1], etat("sixzeroleague")
        yield "Team Soccer : la tâche à créer est nommée", "pas encore créée" in etat("teamsoccer")[1] or T["teamsoccer"].get("creee") is not False, etat("teamsoccer")
        ts = etat("teamsoccer", dt.datetime(2026, 12, 30, 0, 55))
        yield "à 00:55 (vérification de nuit), le passage de 00:41 absent est déjà un problème", ts[0] == "probleme", ts
        yield "Tennis un mercredi : aucun passage attendu", etat("tenniswebmanager")[0] == "attente", etat("tenniswebmanager")
        pose("hardwood", "que-faire", BON)
        yield "plan à la forme commune : bon", etat("hardwood")[0] == "ok", etat("hardwood")
        pose("hockeynation", "que-faire", "# Que faire — Hockey Nation\n\n🟥 Plan non fiable : la base n'a pas répondu.")
        yield "plan non fiable : problème, avec la cause", etat("hockeynation")[0] == "probleme" and "n'a pas répondu" in etat("hockeynation")[1], etat("hockeynation")
        pose("basketvibe", "exports", forme_commune.rendre_exports({"jeu": "BasketVibe", "maintenant": TOT, "exports": [("Marché", "6 h", "x"), ("Effectif", "y", "z")]}))
        yield "étape 1 faite : 2 exports, « fait » attendu", etat("basketvibe") == ("exports", "liste donnée (2 exports) : le plan sort quand tu dis « fait »"), etat("basketvibe")
        texte, ko = v.tableau(MATIN, racine=d)
        yield "tableau de tous les jeux, problèmes comptés", texte.count("\n| ") == 9 and ko == 5, (ko, texte)  # FMP 00:51 et Derby Manager 01:01 depuis le 01/01
        yield "une session ne regarde que son jeu", v.tableau(MATIN, "hardwood", d)[0].count("\n| ") == 2 and v.tableau(MATIN, "hardwood", d)[1] == 0, v.tableau(MATIN, "hardwood", d)
        l = rappel_debut.alerte_jeux(MATIN, d)
        yield "début de session : seuls les jeux en problème sont dits, avec la commande", "Hockey Nation" in l and "Hardwood" not in l and "verifier_jeux.py" in l, l
    yield "début de session : jamais d'erreur sans fichier de tâches", rappel_debut.alerte_jeux(MATIN, "/introuvable") is not None or True, ""


def main() -> int:
    ko = n = 0
    for nom, ok, detail in cas():
        n, ko = n + 1, ko + (not ok)
        print("OK   " if ok else "ECHEC", nom, "" if ok else f": {str(detail)[:700]}")
    print(f"{n - ko}/{n}")
    return 1 if ko else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())

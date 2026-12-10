"""Tests du contrôle des fiches express (pipelines/jeux_lite.py verifier-fiches), sur des fiches figées (aucune requête en base).

Lancer : python -I pipelines/test_jeux_lite_fiches.py   (code 1 si un cas se trompe)
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import jeux_lite as jl  # noqa: E402

BONNE = """# Zebra — fiche express
Lu le 2026-12-10 : 250 messages Discord (3 salons), 4 pages de règles.

## 1. Comment le jeu marche
- Une saison dure 14 jours. [M] https://zebra.org/rules
- Le moteur tient compte du moral. [O] page_id 4567

## 2. Caractéristiques qui comptent
- Gardien : réflexes puis placement. [M] https://zebra.org/rules
- Avis : la vitesse compte pour les ailiers. [D] D#10 #aide 2026-11-02, dit par 2 joueurs

## 3. Conseils des joueurs
- Entraîner les jeunes d'abord. [D] D#10, D#11 #aide 2026-11-02, dit par 2 joueurs

## 4. À faire
- Fixer le prix des billets. [M] https://zebra.org/faq

## 5. À ne pas faire
- Vendre avant la fin de saison. [D] D#12 #strategie 2026-11-03, dit par 1 joueur

## 6. À améliorer en priorité
- Le centre de formation. [O] page_id 4568

## 7. Tactiques ou compositions à essayer
- 4-4-2 en défense (avis). [D] D#11 #tactique 2026-11-04, dit par 1 joueur

## 8. Rythme de la semaine
- Mardi 20:00 match de ligue. [M] https://zebra.org/rules

## 9. Inconnu / à vérifier
- Effet de la météo. [?] à vérifier : ouvrir « Match engine »
"""
MESSAGES = {10: "Alpha", 11: "Bravo", 12: "Charlie"}


def cas():
    yield "gabarit : 9 sections fixes", jl.SECTIONS_FICHE == [
        "1. Comment le jeu marche", "2. Caractéristiques qui comptent", "3. Conseils des joueurs", "4. À faire", "5. À ne pas faire",
        "6. À améliorer en priorité", "7. Tactiques ou compositions à essayer", "8. Rythme de la semaine", "9. Inconnu / à vérifier"]
    gab = (jl.RACINE / "docs" / "jeux-lite" / "gabarit-fiche.md").read_text(encoding="utf-8")
    yield "gabarit-fiche.md : toutes les sections", all(f"## {s}" in gab for s in jl.SECTIONS_FICHE)
    yield "gabarit-fiche.md passe le contrôle (exemples D#123… hors base acceptés sans base)", \
        jl.ecarts_fiche(gab, None) == []
    yield "fiche bonne : aucun écart", jl.ecarts_fiche(BONNE, MESSAGES) == []
    yield "ids cités", jl.ids_cites(BONNE) == {10, 11, 12}
    e = jl.ecarts_fiche(BONNE.replace("## 6. À améliorer en priorité\n", ""), MESSAGES)
    yield "section manquante", any("section absente : 6." in x for x in e)
    e = jl.ecarts_fiche(BONNE.replace("Fixer le prix des billets. [M] https://zebra.org/faq", "Fixer le prix des billets."), MESSAGES)
    yield "ligne sans source", any("sans source" in x and "billets" in x for x in e)
    e = jl.ecarts_fiche(BONNE.replace("[M] https://zebra.org/faq", "[M] la FAQ"), MESSAGES)
    yield "[M] sans URL", any("[M] sans URL" in x for x in e)
    e = jl.ecarts_fiche(BONNE.replace("D#12 #strategie", "D#99 #strategie"), MESSAGES)
    yield "D#id absent de la base", any("D#99 absent" in x for x in e)
    e = jl.ecarts_fiche(BONNE.replace("[D] D#12 #strategie 2026-11-03, dit par 1 joueur", "[D] D#12 #strategie 2026-11-03"), MESSAGES)
    yield "[D] sans « dit par N joueurs »", any("dit par N joueurs" in x for x in e)
    e = jl.ecarts_fiche(BONNE.replace("[D] D#12 #strategie 2026-11-03", "[D] D#12 2026-11-03"), MESSAGES)
    yield "[D] sans salon", any("salon" in x for x in e)
    e = jl.ecarts_fiche(BONNE.replace("Entraîner les jeunes d'abord.", "Charlie conseille d'entraîner les jeunes."), MESSAGES)
    yield "pseudo Discord refusé", any("pseudo" in x for x in e)
    e = jl.ecarts_fiche(BONNE.replace("Une saison dure 14 jours. [M] https://zebra.org/rules",
                                      "Une saison dure 14 jours. [D] D#10 #aide 2026-11-02, dit par 1 joueur"), MESSAGES)
    yield "règle (§1) tirée d'un avis refusée", any("§1" in x for x in e)
    e = jl.ecarts_fiche(BONNE.replace("Avis : la vitesse", "La vitesse"), MESSAGES)
    yield "[D] en §2 sans « avis » refusé", any("§2" in x for x in e)
    e = jl.ecarts_fiche(BONNE.replace("- Gardien : réflexes", "- [?] à vérifier : gardien ; Gardien : réflexes").replace(
        "Gardien : réflexes puis placement. [M] https://zebra.org/rules", "Gardien. [?] à vérifier : ouvrir le manuel"), MESSAGES)
    yield "[?] hors §9 refusé", any("[?]" in x for x in e)
    long = BONNE.replace("## 2.", "".join(f"- Ligne {i}. [M] https://zebra.org/rules\n" for i in range(10)) + "\n## 2.")
    yield "§1 limitée à 10 lignes", any("10 lignes" in x for x in jl.ecarts_fiche(long, MESSAGES))
    yield "verifier sans base (messages None) : ne contrôle pas l'existence", \
        jl.ecarts_fiche(BONNE.replace("D#12 #strategie", "D#99 #strategie"), None) == []


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    try:
        res = list(cas())
    except Exception as e:  # noqa: BLE001
        print("ECHEC", type(e).__name__, e)
        print("0/1")
        sys.exit(1)
    echecs = 0
    for nom, ok in res:
        echecs += not ok
        print("OK " if ok else "ECHEC ", nom)
    print(f"{len(res) - echecs}/{len(res)}")
    sys.exit(1 if echecs else 0)

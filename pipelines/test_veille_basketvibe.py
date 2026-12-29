"""Veille BasketVibe du 18/12/2026 (V-20261218-1 à -9) : chaque nouveauté est dans la fiche du jeu, l'ancien texte n'y est plus
(29/12, utilisateur : « les 9 nouveautés doivent être intégrées et testées »).

  python -I pipelines/test_veille_basketvibe.py   (code 1 si un cas se trompe)
Source de chaque ligne : outputs/basketvibe/veille/2026-12-18.md. Mesures sur nos données : nouveautes_basketvibe.py.
"""
import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
S = ".claude/skills/basketvibe-"
# (proposition, fichier, ce qu'on doit lire, ce qui ne doit plus s'y lire)
CAS = [
    (1, S + "tactique/references/04-focus-defensif-par-adversaire-par-match.md", ["les joueurs présents sur le terrain", "**Lock libère les autres**"], []),
    (2, S + "tactique/references/04-focus-defensif-par-adversaire-par-match.md", ["c'est le **% au tir** qui baisse"], []),
    (2, S + "communaute/references/02-1-moteur-de-match-versions-et-calibrage.md", ["Déployé en ligue et en coupe le 27/11"], ["ligue = v4 jusqu'au déploiement"]),
    (3, S + "joueurs/references/10-blessures.md", ["**2 blessures par équipe et par match**", "tirage indépendant"], []),
    (4, S + "tactique/references/02-depth-chart.md", ["**un depth chart distinct par preset**"], []),
    (4, S + "tactique/references/05-presets-et-verrouillage.md", ["annoncé par preset, à vérifier dans le jeu"], []),
    (5, S + "communaute/references/02-1-moteur-de-match-versions-et-calibrage.md", ["Le hasard réduit date du 28/11"], []),
    (6, S + "joueurs/references/05-forme-110.md", ["**équilibré autour du milieu**"], []),
    (7, S + "academie/references/05-potentiel-cache-des-prospects.md", ["potentiel **décimal**", "**non décidée**"], []),
    (8, S + "communaute/references/09-8-a-venir-non-joue-ne-pas-en-tenir-compt.md", ["Équipes nationales (V-20261218-8)"], ["Moteur v4 en ligue en saison 2"]),
    (9, S + "saison/references/02-ligue-et-saison.md", ["ne vont **pas** sur le marché"], []),
    (0, "docs/fiches/basketvibe/resume.md", ["moteur **v6** |"], ["moteur **v4** |"]),
    (0, "outputs/basketvibe/veille/etat.md", ["V-20261218-1 à -9 : appliquées le 29/12"], ["V-20261218-1 à -9 (non appliquées)"]),
]


def ecarts() -> list:
    res = []
    for num, chemin, presents, absents in CAS:
        f = RACINE / chemin
        t = f.read_text(encoding="utf-8") if f.exists() else ""
        res += [f"V-{num} {chemin} : manque « {x} »" for x in presents if x not in t]
        res += [f"V-{num} {chemin} : reste « {x} »" for x in absents if x in t]
    return res


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    e = ecarts() + ([] if {c[0] for c in CAS} >= set(range(1, 10)) else ["une des 9 nouveautés n'a pas de cas"])
    print("\n".join(e))
    print(f"{len(CAS)} cas, {len(e)} écart(s)")
    sys.exit(1 if e else 0)

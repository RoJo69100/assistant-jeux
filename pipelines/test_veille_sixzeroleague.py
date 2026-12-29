"""Veille du 29/12/2026 (V-20261229-1 à -18) : chaque fait nouveau est dans son skill et l'ancien n'y est plus.

  python -I pipelines/test_veille_sixzeroleague.py   (code 1 si un cas se trompe)

Source de chaque ligne : outputs/sixzeroleague/veille/2026-12-29.md (accord de l'utilisateur : « Appliquer les 18 »).
"""
import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
S = ".claude/skills/sixzeroleague-"
MATCH, JOUEURS, CLUB = S + "match/references/", S + "joueurs/references/", S + "club/references/"
ENTR, COM = S + "entrainement/references/", S + "communaute/references/"

# (proposition, fichier, ce qu'on doit lire, ce qui ne doit plus s'y lire)
CAS = [
    (1, MATCH + "02-le-match.md", ["Pas de forme du jour"], []),
    (2, JOUEURS + "04-comment-les-competences-jouent.md", ["moyenne des seules compétences"],
     ["pas la simple moyenne"]),
    (3, JOUEURS + "04-comment-les-competences-jouent.md", ["mauvais côté coûte **20 %**"],
     ["jouent mieux du côté de leur main forte"]),
    (4, MATCH + "06-mises-a-jour-v-20261026-1-3-5.md", ["place avancée", "loadouts"], []),
    (5, CLUB + "03-marche-des-transferts.md", ["**2 jours** par annonce", "**5 dernières minutes**"],
     ["Toutes les 2 journées de ligue"]),
    (5, CLUB + "08-mises-a-jour-v-20261029-3-4.md", ["Sponsor"], ["règlement ensuite toutes les 2 journées"]),
    (5, MATCH + "04-le-rythme-du-jeu.md", ["5 dernières minutes"], ["non tranché"]),
    (6, CLUB + "03-marche-des-transferts.md", ["SZL Agents", "**4 jours**"], []),
    (7, ENTR + "01-fonctionnement.md", ["**2 séances par semaine**", "jeudi et dimanche 11:00"],
     ["2 journées de ligue terminées", "parfois 6"]),
    (8, ENTR + "08-personnel.md", ["8 postes", "Chief scout"], []),
    (8, S + "entrainement/SKILL.md", ["08-personnel.md"], ["cycle de 2 journées"]),
    (9, ENTR + "02-l-age.md", ["vieillissement plus dur"], []),
    (10, JOUEURS + "05-blessures.md", ["Durée **en jours**"], ["1 à 6 matchs du club", "passeront bientôt"]),
    (11, ENTR + "04-academie-u18.md", ["25 jours", "Chief scout 15", "18/01/2027"],
     ["8 journées de ligue terminées", "max = 18 + 2", "8 journées plus tard"]),
    (12, ENTR + "03-formation-a-un-2e-role.md", ["**18 semaines réelles**"], ["36 journées"]),
    (12, COM + "03-2-roles-et-formation-de-role.md", ["**18 semaines réelles**"], ["**2 saisons au total**"]),
    (13, MATCH + "04-le-rythme-du-jeu.md", ["semaines réelles", "rapport financier dimanche 21:00"],
     ["2 journées par jour", "toutes les 2 journées"]),
    (13, COM + "02-1-rythme-reel-du-jeu-essentiel-pour-la-p.md", ["mercredi 21:00 et samedi 19:00"],
     ["2 journées par jour", "9 à 11 jours", "coup d'envoi suivant"]),
    (13, COM + "09-mises-a-jour-v-20261029-1-3-8-10-11-12.md", ["Calendrier en semaines réelles"], ["2e tour"]),
    (13, CLUB + "01-finances.md", ["dimanche 21:00"], ["2 journées de ligue terminées"]),
    (13, CLUB + "04-infrastructures.md", ["entretien payé chaque semaine"], ["cycle de 2 journées"]),
    (14, MATCH + "03-competitions.md", ["**Amicaux**", "21:00"], []),
    (15, MATCH + "02-le-match.md", ["toutes les compétitions officielles"], []),
    (16, CLUB + "04-infrastructures.md", ["**Medical Center**", "**Office**", "rembourse une partie"],
     ["n'est jamais remboursé"]),
    (17, JOUEURS + "09-talent-sang-froid-perks-v-20261108.md", ["niveau 11 (2026-12-29)"], ["au niveau 6 : perks"]),
    (18, COM + "04-3-divisions-bots-saison.md", ["bots progressent à peine"], []),
    (0, "docs/fiches/sixzeroleague/resume.md", ["Bireme", "division 4", "2 jours"],
     ["Vanadium", "pas de personnel", "pas d'amical", "toutes les 2 journées"]),
    (0, "docs/fiches/sixzeroleague/veille.md", ["News du jeu"], []),
]


def ecarts() -> list:
    res = []
    for n, chemin, presents, absents in CAS:
        f = RACINE / chemin
        t = f.read_text(encoding="utf-8") if f.exists() else ""
        res += [f"V-{n} {chemin} : manque « {x} »" for x in presents if x not in t]
        res += [f"V-{n} {chemin} : reste « {x} »" for x in absents if x in t]
    return res


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    e = ecarts()
    print("\n".join(e))
    print(f"{len(CAS)} cas, {len(e)} écart(s)")
    sys.exit(1 if e else 0)

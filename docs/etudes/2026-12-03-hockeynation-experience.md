# Hockey Nation — l'expérience (XP) pèse-t-elle sur les résultats ? (étude du 03/12/2026)

Étude, lecture seule, aucune décision. Script : `pipelines/etudes/etude_experience_hockeynation.py` (graine 20261203, 2000 tirages bootstrap sur les matchs).

## Question et mesure
À note moyenne égale, l'XP moyenne des 20 joueurs alignés est-elle associée à la victoire (`my_result` = W) ou à l'écart de buts (mesure secondaire) ?
- Plan A (voulu) : dXP = XP moyenne des alignés chez nous − chez l'adversaire, contrôlée par dNote (même calcul sur `rating`).
- Plan B (repli) : XP moyenne de nos alignés, centrée par équipe (niveau) et type de match, contrôlée par notre note centrée de la même façon. La force adverse n'est pas contrôlée.
- Effet minimal qui compterait : +5 points de taux de victoire par point d'XP moyenne.
- Version du moteur : inconnue (aucune date de patch en base). Les groupes sont donc les types de match (`game_type`), pas des versions.

## Données (même tour)
- 250 matchs terminés avec détail, 10 000 lignes d'alignement (20 par côté), 2 918 joueurs distincts.
- Captures avec XP : 1 328 lignes, 275 joueurs seulement (`silver.hn_player_snapshots` et `silver.hn_league_players`).
- Une capture compte si elle date de 14 jours au plus avant ou après le match, et un côté compte si au moins 80 % de ses alignés sont couverts. Résultat : 113 de nos 245 côtés sont couverts, mais **4 côtés adverses sur 255** seulement.

## Résultat
| groupe | n alignés | n matchs | estimé (victoire, par point d'XP) | IC 95 % | méthode | verdict |
|---|---|---|---|---|---|---|
| A, tous types (dXP contre l'adversaire) | — | 0 | — | — | — | donnée absente |
| B, ligue (nos alignés) | 107 × 20 | 107 | −0,42 | [−1,65 ; +0,82] | MCO + bootstrap sur les matchs, 2000 tirages, graine 20261203 | indéterminé : n trop petit (variation trop faible) |
| B, ligue, écart de buts | 107 × 20 | 107 | −0,81 but | [−6,93 ; +5,65] | idem | indéterminé |
| B, amical / FriendlyCup / playoffs | — | 2 / 3 / 1 | — | — | — | indéterminé : n trop petit (< 8) |

Le plan B est vide de sens en pratique. D'un match à l'autre, l'écart-type de l'XP moyenne de nos alignés, au sein d'une même équipe, ne vaut que 0,04 à 0,16 point. L'intervalle couvre donc ±1 victoire par point d'XP, alors que le jeu n'offre jamais de variation d'un point. Le nombre de matchs requis n'a pas d'estimation utile : multiplier les matchs ne fera pas varier l'XP.

## Verdict
**Indécelable avec les données actuelles.** Ni présence ni absence d'effet n'est démontrée.

## Limites
- **XP, âge et note sont confondus** : au niveau joueur, corr(XP, note) = 0,83 et corr(XP, âge) = 0,94 (n = 270, dernière capture). Au niveau match (plan B), corr(XP centrée, note centrée) = 0,75. Même avec les données des adversaires, séparer l'XP de la note demandera beaucoup de matchs.
- L'XP se gagne en match officiel (`.claude/skills/hockeynation-joueurs/references/05-attributs-caches-experience-capitaine.md`). Elle mesure donc aussi le temps de jeu passé : un facteur de confusion avec l'ancienneté de l'effectif.
- Entre nos équipes, l'XP varie surtout d'un niveau à l'autre (PRO, FRM, U21, U17). Or ces niveaux ne jouent pas les mêmes adversaires : une comparaison entre niveaux mesurerait le niveau, pas l'XP.
- La vue `silver.hn_league_players` ne garde que le dernier relevé de chaque joueur, donc pas l'XP à la date du match.
- **Hypothèse** : un effet de l'XP passerait par le capitaine et par « Veteran Leadership » (duels), pas par la moyenne. Pour la confirmer ou l'infirmer : des mises au jeu gagnées associées à l'XP des centres, à note égale (événements Faceoff × alignement). Cette mesure n'a pas été faite ici.

## Ce qui prouverait le contraire
Une fois l'XP des adversaires couverte (environ 100 matchs de ligue), un coefficient de dXP dont l'IC 95 % exclut zéro à dNote égale, et qui garde le même signe quand on relance le script sur les matchs suivants.

## Export demandé
Pour comprendre le Match Engine, j'ai besoin de : exporte la page effectif (roster) de chaque équipe adverse le jour du match, parce que l'XP et la note des joueurs adverses manquent (4 côtés adverses couverts sur 255). Il faudra aussi une vue silver qui garde l'historique des relevés : l'actuelle ne garde que le dernier.

# Fiche de ligue et de coupe à partir du preset — conception (26/12/2026, à valider par l'utilisateur)

## Pourquoi
L'utilisateur, le 26/12 : « oui partir du preset, tu veux partir de quoi sinon ». Aujourd'hui la fiche repart de zéro à chaque match : le
code recalcule le cinq et chaque réglage, sans regarder le preset. Depuis le 05/12 : −2,1 de marge ajustée (4 matchs) contre +11,2 avec
le preset (9 matchs), écart non prouvé (`docs/etudes/2026-12-26-fiches-contre-preset.md`).

## Approches
1. **Preset recopié, changé seulement pour une raison nommée (proposée)** : stable, chaque écart se juge après le match.
2. Garder le calcul et baisser quelques seuils : on ne saurait toujours pas ce qui aide. Écartée.
3. Plus de fiche : aucune réaction à une blessure ni à l'adversaire. Écartée.

## Le preset « League Tactic » (relevé en base le 26/12)
| | PG | SG | SF | PF | C |
|---|---|---|---|---|---|
| Q1, Q3, prolongation | Richard | Bonnet | Gimenez | Lefebvre | Fournier |
| Q2, Q4 | Boyer | Bonnet | Gimenez | Legrand | Bernard |

## Les seuls changements permis
1. **Joueur blessé ou parti** : remplacé, dans ses quarts, par le meilleur ajustement au poste.
2. **Fatigue estimée au-dessus de 22** : un quart de moins (Q2, sinon Q3), jamais 0 minute.
3. **Écran 3, l'adversaire** : règles actuelles gardées (Intense sur le plus gros tireur, zone selon ses tirs à 3), car elles dépendent du match.

Focus offensif, rôle, tir et agressivité = ceux du preset. Un remplaçant prend ses propres réglages du preset, sinon 3 partout.
Chaque changement est écrit en tête de fiche avec sa raison ; sans changement : « preset tel quel, seul l'écran 3 est à saisir ».

## Règles remplacées, pour la ligue et la coupe seulement
- 36 min au plus : le preset fait jouer Bonnet et Gimenez 48 min, et ces 3 matchs de décembre ont été gagnés.
- Jeunes en Q2 et Q3 (03/12), réglages calculés par joueur (05/12, 09/12, 22/12), agressivité 5 en coupe (22/12). Le leurre (22/12), retiré d'abord, est remis le 26/12 (utilisateur : « Remettre le focus ») : 4e changement permis, seulement si l'adversaire freine les marqueurs plus que la ligue.
- Les amicaux ne changent pas : ils servent aux tests.

## Construction
- Lecture du dernier preset de ligue exporté ; absent ou illisible : pas de fiche, et la page de tactique du match est demandée.
- Tests hors base écrits avant le code ; règle ajoutée dans `docs/regles-utilisateur.md` ; validateur de fiche adapté.
- Première fiche concernée : Sierra Nevada, 28/12.

## Faux si
Sur les 10 prochains officiels, la marge ajustée avec ces fiches est sous +11,2.

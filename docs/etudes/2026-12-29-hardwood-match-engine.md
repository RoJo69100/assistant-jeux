# Hardwood — étude du moteur, 29/12/2026

Saison 2055 : 15 feuilles de match, dont 12 officielles (9 V, 3 D). Échantillon petit : aucune mesure de résultat ci-dessous n'est une preuve.

## Ce que ça change

- Ajustement n° 1 (écart ≥ -10) appliqué comme la règle le dit sur 15 matchs sur 15 : « seul le premier rempli s'applique », donc le n° 2 (≥ 20) ne part jamais. Il aurait eu à partir 1 fois cette saison. Inverser les deux.
- Le « 9 V, 3 D » du plan ne décrit que la 1re mi-temps : la 2e se joue le plus souvent en Zone 55, Pressure 30, Extend -2.
- Non mesurable : l'effet de nos réglages (un seul plan joué), de Green Light et des minutes (jamais variés).
- Signal à tester, un réglage à la fois : Green Light selon le rendement de la section 6.
- Données à ajouter : des feuilles de matchs d'autres équipes (elles entrent dans silver.hw_game_teams d'après le SQL ; jamais essayé).

## 1. Ajustement de mi-temps réellement appliqué

| Match | Écart à la mi-temps | 2e mi-temps demandée | Écart de la 2e | Points encaissés en 2e |
|---|---|---|---|---|
| Purdue Northwest | +15 | Pace 0, Emphasis o - Defense  Man-to-Man 15%, Zone 55%, Pressure 30%, Extend -2 - Sub-Mode Staggered B | +5 | 43 |
| Franklin | -2 | Pace 0, Emphasis o - Defense  Man-to-Man 15%, Zone 55%, Pressure 30%, Extend -2 - Sub-Mode Staggered B | -17 | 45 |
| Kenyon | +7 | Pace 0, Emphasis o - Defense  Man-to-Man 15%, Zone 55%, Pressure 30%, Extend -2 - Sub-Mode Staggered B | -11 | 55 |
| Stephen F. Austin | +25 | Pace 0, Emphasis o - Defense  Man-to-Man 15%, Zone 55%, Pressure 30%, Extend -2 - Sub-Mode Staggered B | +3 | 34 |
| Pacific | +8 | Pace 0, Emphasis o - Defense  Man-to-Man 15%, Zone 55%, Pressure 30%, Extend -2 - Sub-Mode Staggered B | +10 | 30 |
| Oklahoma Baptist | +19 | Pace 0, Emphasis o - Defense  Man-to-Man 15%, Zone 55%, Pressure 30%, Extend -2 - Sub-Mode Staggered B | -12 | 47 |
| Maryville | +5 | Pace 0, Emphasis o - Defense  Man-to-Man 15%, Zone 55%, Pressure 30%, Extend -2 - Sub-Mode Staggered B | +0 | 33 |
| Mississippi College | -7 | Pace 0, Emphasis o - Defense  Man-to-Man 15%, Zone 55%, Pressure 30%, Extend -2 - Sub-Mode Staggered B | +10 | 43 |
| Southern Miss | +14 | Pace 0, Emphasis o - Defense  Man-to-Man 15%, Zone 55%, Pressure 30%, Extend -2 - Sub-Mode Staggered B | +9 | 39 |
| Rutgers University-Camden | -18 | aucun changement | +28 | 26 |
| Susquehanna | -13 | aucun changement | +6 | 37 |
| Case Western Reserve | +16 | Pace 0, Emphasis o - Defense  Man-to-Man 15%, Zone 55%, Pressure 30%, Extend -2 - Sub-Mode Staggered B | +25 | 38 |
| Cameron | +15 | Pace 0, Emphasis o - Defense  Man-to-Man 15%, Zone 55%, Pressure 30%, Extend -2 - Sub-Mode Staggered B | +21 | 26 |
| Rockford | -11 | aucun changement | -13 | 45 |
| Lehigh | -10 | Pace 0, Emphasis o - Defense  Man-to-Man 15%, Zone 55%, Pressure 30%, Extend -2 - Sub-Mode Staggered B | -20 | 42 |

## 2. Points par tir et par zone (officiels)

| Zone | Nous en victoire | Nous en défaite | Eux en victoire | Eux en défaite |
|---|---|---|---|---|
| cercle | 1,52 (92 tirs) | 1,25 (24 tirs) | 1,70 (53 tirs) | 1,41 (34 tirs) |
| intérieur | 1,27 (143 tirs) | 1,14 (42 tirs) | 0,88 (125 tirs) | 1,09 (55 tirs) |
| mi-distance | 0,93 (151 tirs) | 0,45 (49 tirs) | 0,81 (150 tirs) | 0,80 (45 tirs) |
| 3 points | 0,93 (214 tirs) | 1,05 (66 tirs) | 0,90 (220 tirs) | 1,04 (78 tirs) |

## 3. Possessions (officiels, estimées depuis le box score)

| Mesure | Nous en victoire | Nous en défaite | Eux en victoire | Eux en défaite |
|---|---|---|---|---|
| points pour 100 possessions | 116,0 | 78,4 | 92,3 | 117,9 |
| pertes pour 100 | 13,4 | 14,5 | 22,9 | 12,0 |
| rebonds offensifs pour 100 tirs | 13,6 | 13,6 | 14,2 | 19,2 |
| lancers pour 100 tirs | 35,7 | 30,5 | 32,8 | 21,9 |

## 4. Niveau des effectifs

Corrélation entre l'écart de SI pondéré (nous - eux) et l'écart au score : 0,56 sur 12 matchs officiels.

## 5. Fatigue selon les minutes jouées (nos joueurs, toutes les feuilles)

| Minutes | Matchs-joueurs | Fatigue modérée ou forte | Aucune fatigue |
|---|---|---|---|
| 0 à 20 | 28 | 0 % | 100 % |
| 21 à 28 | 3 | 0 % | 67 % |
| 29 à 32 | 32 | 38 % | 25 % |

## 6. Rendement de nos tireurs (40 tirs au moins)

| Joueur | Tirs | Points par tir (lancers comptés) | Tirs par minute |
|---|---|---|---|
| F. Howell | 50 | 1,41 | 0,28 |
| M. McDowell | 83 | 1,24 | 0,37 |
| D. Young | 49 | 1,19 | 0,23 |
| K. McCormick | 79 | 1,11 | 0,36 |
| P. Rush | 80 | 1,03 | 0,39 |
| D. Wilkerson | 62 | 1,03 | 0,43 |

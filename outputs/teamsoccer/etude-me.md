# Team Soccer — étude du moteur, refaite le 31/12/2026 à 11:35

## Ce que ça change

- Étude du moteur : 21 matchs lus sur 56 joués, aucune mesure sûre, la règle fixe reste (consignes : 2 actions sur 80 ; formations : 6 matchs sur 10)
- Prochain test du moteur, Cows, au prochain amical contre un BOT : une seule consigne changée, Lucas David en zone Médiane, Passer → milieux au lieu de Dribbler ; environ 22 matchs pour un premier verdict, consigne habituelle comprise ; 0 action sur 80 avec Passer → milieux, 0 avec Dribbler

## Ce que la base contient

- 56 matchs joués, 21 avec leur déroulé. Déroulés sans notre composition en base, qui ne disent rien des consignes : 7.
- Sur les 40 derniers jours : 22 matchs joués ; pages à exporter : 0 ; reçues deux jours différents sans déroulé : 0 ; absentes du jeu : 1.
- Les pages captées avant le 26/11 ont été retirées de la base le 26/12 ; elles sont dans la sauvegarde.
- 474 actions lues, moteur teamsoccer-engine-v3-formation-bias-r17-tactical-2d-weather-all (21 matchs). Actions qui portent les deux équipes, comptées à celle qui les commence : 212.
- Le déroulé ne dit pas dans quelle zone une action a lieu ni si le ballon a été passé ou porté : une action compte pour toutes les consignes des joueurs par qui elle passe.

## Consignes, à joueur égal

Même joueur, même poste, même formation, même style, même type d'adversaire, mêmes autres consignes. Mesure : part des actions passant par le joueur qui finissent par un tir. Sûr = l'intervalle exclut 0, 80 actions et 5 matchs au moins de chaque côté (choisi par Claude) ; l'intervalle s'élargit avec le nombre de comparaisons.

| Poste | Zone | Consigne A | Consigne B | Actions A / B | Écart B − A (points) | Verdict |
|---|---|---|---|---|---|---|
| défenseur central | Ultra déf. | Dégager | Dégager, Passer → milieux | 0 / 1 | ? | pas encore mesuré : 0 sur 80 |
| latéral | Médiane | Dribbler | Passer → extremos | 5 / 2 | ? | pas encore mesuré : 2 sur 80 |
| milieu | Ultra déf. | aucune | Dégager | 19 / 31 | ? | pas encore mesuré : 19 sur 80 |

## Consignes, chiffres bruts

À ne pas lire comme un effet : un bon dribbleur reçoit « Dribbler », le joueur et la consigne sont mélangés.

| Zone | Consigne | Matchs-joueurs | Actions | Ballon gardé | Finissent par un tir | Par un but |
|---|---|---|---|---|---|---|
| Ultra déf. | aucune | 29 | 146 | 47 % [30 ; 65] | 49 % [31 ; 67] | 12 % [0 ; 23] |
| Ultra déf. | Dégager | 94 | 268 | 47 % [36 ; 58] | 52 % [39 ; 64] | 11 % [3 ; 19] |
| Ultra déf. | Dégager, Passer → milieux | 6 | 6 | 17 % | 33 % | 0 % |
| Ultra déf. | Passer → milieux | 10 | 27 | 26 % [0 ; 52] | 30 % [0 ; 59] | 4 % [0 ; 13] |
| Défensive | aucune | 13 | 61 | 51 % [22 ; 80] | 52 % [23 ; 82] | 11 % [1 ; 22] |
| Défensive | Passer → attaquants | 24 | 82 | 48 % [34 ; 61] | 50 % [34 ; 66] | 9 % [0 ; 19] |
| Défensive | Passer → milieux | 102 | 304 | 44 % [34 ; 54] | 49 % [38 ; 59] | 11 % [5 ; 17] |
| Médiane | Dribbler | 54 | 201 | 53 % [43 ; 63] | 57 % [47 ; 68] | 13 % [6 ; 21] |
| Médiane | Dribbler, Passer → attaquants | 12 | 53 | 36 % [19 ; 53] | 40 % [16 ; 63] | 9 % [0 ; 19] |
| Médiane | Dribbler, Passer → milieux | 3 | 8 | 62 % [15 ; 100] | 62 % [15 ; 100] | 12 % [0 ; 58] |
| Médiane | Passer → attaquants, Dribbler | 14 | 82 | 41 % [27 ; 56] | 41 % [27 ; 56] | 9 % [0 ; 18] |
| Médiane | Passer → extremos | 6 | 16 | 25 % [0 ; 63] | 31 % [0 ; 87] | 6 % [0 ; 26] |
| Médiane | Passer → milieux | 50 | 87 | 41 % [27 ; 56] | 47 % [30 ; 64] | 8 % [2 ; 14] |
| Offensive | aucune | 10 | 9 | 22 % [1 ; 44] | 33 % [5 ; 62] | 0 % [0 ; 0] |
| Offensive | Centrer → attaquants | 31 | 100 | 38 % [24 ; 52] | 44 % [29 ; 59] | 9 % [1 ; 17] |
| Offensive | Centrer → attaquants, Dribbler | 6 | 28 | 39 % [2 ; 77] | 46 % [0 ; 100] | 7 % [0 ; 33] |
| Offensive | Centrer → extremos | 1 | 0 | ? | ? | ? |
| Offensive | Dribbler | 2 | 10 | 70 % | 80 % | 0 % |
| Offensive | Dribbler, Tirer | 19 | 59 | 63 % [47 ; 79] | 66 % [51 ; 81] | 10 % [0 ; 21] |
| Offensive | Dribbler, Tirer, Passer → attaquants | 6 | 30 | 50 % [19 ; 81] | 53 % [12 ; 94] | 13 % [0 ; 54] |
| Offensive | Passer → attaquants | 30 | 106 | 52 % [39 ; 65] | 55 % [41 ; 68] | 18 % [10 ; 26] |
| Offensive | Passer → attaquants, Tirer | 14 | 82 | 41 % [27 ; 56] | 41 % [27 ; 56] | 9 % [0 ; 18] |
| Offensive | Passer → milieux | 20 | 23 | 22 % [0 ; 44] | 26 % [7 ; 45] | 4 % [0 ; 15] |
| Finition | aucune | 20 | 36 | 25 % [5 ; 45] | 31 % [6 ; 55] | 3 % [0 ; 10] |
| Finition | Centrer → attaquants, Tirer | 6 | 28 | 39 % [2 ; 77] | 46 % [0 ; 100] | 7 % [0 ; 33] |
| Finition | Tirer | 107 | 353 | 48 % [39 ; 57] | 51 % [41 ; 61] | 12 % [6 ; 17] |
| Finition | Tirer, Dribbler | 6 | 30 | 50 % [19 ; 81] | 53 % [12 ; 94] | 13 % [0 ; 54] |

## Par type d'action

| Dans l'action | Nous | Finit par un tir | Par un but | Eux | Finit par un tir | Par un but |
|---|---|---|---|---|---|---|
| Approche du but | 96 | 100 % [100 ; 100] | 25 % [16 ; 34] | 91 | 100 % [100 ; 100] | 25 % [16 ; 34] |
| Tir déclenché | 96 | 100 % [100 ; 100] | 25 % [16 ; 34] | 91 | 100 % [100 ; 100] | 25 % [16 ; 34] |
| Centre | 5 | 0 % [0 ; 0] | 0 % [0 ; 0] | 6 | 0 % [0 ; 0] | 0 % [0 ; 0] |
| Centre dégagé | 11 | 55 % [26 ; 83] | 0 % [0 ; 0] | 10 | 40 % [7 ; 73] | 0 % [0 ; 0] |
| Tête | 9 | 100 % [100 ; 100] | 100 % [100 ; 100] | 10 | 100 % [100 ; 100] | 100 % [100 ; 100] |
| Tir arrêté | 39 | 100 % [100 ; 100] | 0 % [0 ; 0] | 25 | 100 % [100 ; 100] | 0 % [0 ; 0] |
| Tir contré | 9 | 100 % [100 ; 100] | 0 % [0 ; 0] | 7 | 100 % [100 ; 100] | 0 % [0 ; 0] |
| Tir à côté | 3 | 100 % [100 ; 100] | 0 % [0 ; 0] | 15 | 100 % [100 ; 100] | 0 % [0 ; 0] |
| Poteau | 15 | 100 % [100 ; 100] | 0 % [0 ; 0] | 17 | 100 % [100 ; 100] | 0 % [0 ; 0] |
| But | 15 | 100 % [100 ; 100] | 100 % [100 ; 100] | 13 | 100 % [100 ; 100] | 100 % [100 ; 100] |
| Penalty | 5 | 100 % [100 ; 100] | 60 % [3 ; 100] | 2 | 100 % | 100 % |
| Corner | 14 | 100 % [100 ; 100] | 14 % [0 ; 35] | 16 | 100 % [100 ; 100] | 38 % [18 ; 57] |
| Ballon intercepté | 87 | 0 % [0 ; 0] | 0 % [0 ; 0] | 88 | 0 % [0 ; 0] | 0 % [0 ; 0] |
| Mauvais contrôle | 42 | 0 % [0 ; 0] | 0 % [0 ; 0] | 19 | 0 % [0 ; 0] | 0 % [0 ; 0] |
| Ballon sorti | 23 | 0 % [0 ; 0] | 0 % [0 ; 0] | 17 | 0 % [0 ; 0] | 0 % [0 ; 0] |

Types que l'étude ne connaît pas encore : play_progression, play_reaction, var.

Informations du déroulé que l'étude n'utilise pas : variantSeed (ex. 999753).

## Nos formations

| Formation | Matchs | Contre des bots | Buts pour | Buts contre | Matchs avec déroulé | Part des actions | Tirs pour | Tirs contre |
|---|---|---|---|---|---|---|---|---|
| 1-3-5-2 | 1 | 1 | 1,0 | 0,0 | 1 | 44 % | 7,0 | 3,0 |
| 1-4-3-3 | 13 | 7 | 1,5 [0,6 ; 2,3] | 0,8 [-0,2 ; 1,9] | 6 | 65 % | 6,0 [2,3 ; 9,7] | 4,3 [-1,2 ; 9,9] |
| 1-4-4-2 | 25 | 12 | 1,3 [0,9 ; 1,8] | 1,3 [0,8 ; 1,8] | 14 | 49 % | 3,8 [2,2 ; 5,3] | 4,4 [1,6 ; 7,2] |

À club, lieu et niveau d'adversaire égaux (écart de note actuel, tranches de 5 points, choisi par Claude), B − A par match :

| Formation A | Formation B | Matchs A / B | Buts (nous − eux) | Tirs (nous − eux) | Part des actions (points) | Verdict |
|---|---|---|---|---|---|---|
| 1-3-5-2 | 1-4-4-2 | 1 / 3 | ? | ? | ? | pas encore mesuré : 1 sur 10 |
| 1-4-3-3 | 1-4-4-2 | 7 / 6 | +0,2 [-3,0 ; +3,3] | +2,1 [-15,6 ; +19,8] | +2 [-24 ; +29] | pas encore mesuré : 6 sur 10 |

## Formations d'en face

| Formation | Matchs | Contre des bots | Buts pour | Buts contre | Matchs avec déroulé | Part des actions | Tirs pour | Tirs contre |
|---|---|---|---|---|---|---|---|---|
| 1-4-3-3 | 1 | 0 | 1,0 | 0,0 | 1 | 74 % | 9,0 | 1,0 |
| 1-4-4-2 | 17 | 10 | 1,2 [0,5 ; 1,8] | 0,8 [0,3 ; 1,3] | 17 | 55 % | 4,6 [3,2 ; 6,0] | 3,0 [2,1 ; 3,9] |
| 1-4-5-1 | 1 | 0 | 0,0 | 4,0 | 1 | 13 % | 0,0 | 20,0 |

À club, lieu et niveau d'adversaire égaux (écart de note actuel, tranches de 5 points, choisi par Claude), B − A par match :

| Formation A | Formation B | Matchs A / B | Buts (nous − eux) | Tirs (nous − eux) | Part des actions (points) | Verdict |
|---|---|---|---|---|---|---|
| 1-4-4-2 | 1-4-5-1 | 3 / 1 | ? | ? | ? | pas encore mesuré : 1 sur 10 |

## Quelle compétence va avec les tirs, par poste

Un joueur = une observation (15 actions au moins, 6 joueurs au moins, choisi par Claude), comparé à la moyenne de son club. De −1 à +1 ; compétences d'aujourd'hui.

- Défenseurs (1 joueur) : pas assez de joueurs.
- Milieux (4 joueurs) : pas assez de joueurs.
- Attaquants (4 joueurs) : pas assez de joueurs.

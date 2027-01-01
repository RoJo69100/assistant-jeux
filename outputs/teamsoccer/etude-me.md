# Team Soccer — étude du moteur, refaite le 01/01/2027 à 09:39

## Ce que ça change

- Étude du moteur : 23 matchs lus sur 58 joués, aucune mesure sûre, la règle fixe reste (consignes : 2 actions sur 80 ; formations : 6 matchs sur 10)
- Prochain test du moteur, Cows, au prochain amical contre un BOT : une seule consigne changée, Lucas David en zone Médiane, Passer → milieux au lieu de Dribbler ; environ 22 matchs pour un premier verdict, consigne habituelle comprise ; 0 action sur 80 avec Passer → milieux, 0 avec Dribbler

## Ce que la base contient

- 58 matchs joués, 23 avec leur déroulé. Déroulés sans notre composition en base, qui ne disent rien des consignes : 7.
- Sur les 40 derniers jours : 24 matchs joués ; pages à exporter : 0 ; reçues deux jours différents sans déroulé : 0 ; absentes du jeu : 1.
- Les pages captées avant le 26/11 ont été retirées de la base le 26/12 ; elles sont dans la sauvegarde.
- 517 actions lues, moteur teamsoccer-engine-v3-formation-bias-r17-tactical-2d-weather-all (23 matchs). Actions qui portent les deux équipes, comptées à celle qui les commence : 231.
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
| Ultra déf. | Dégager | 113 | 348 | 47 % [38 ; 56] | 51 % [40 ; 62] | 10 % [4 ; 17] |
| Ultra déf. | Dégager, Passer → milieux | 6 | 6 | 17 % | 33 % | 0 % |
| Ultra déf. | Passer → milieux | 10 | 27 | 26 % [0 ; 52] | 30 % [0 ; 59] | 4 % [0 ; 13] |
| Défensive | aucune | 13 | 61 | 51 % [22 ; 80] | 52 % [23 ; 82] | 11 % [1 ; 22] |
| Défensive | Passer → attaquants | 24 | 82 | 48 % [34 ; 61] | 50 % [34 ; 66] | 9 % [0 ; 19] |
| Défensive | Passer → milieux | 121 | 384 | 45 % [36 ; 53] | 48 % [39 ; 58] | 10 % [5 ; 16] |
| Médiane | Centrer → attaquants | 1 | 3 | 33 % | 33 % | 0 % |
| Médiane | Dribbler | 61 | 242 | 51 % [42 ; 61] | 56 % [45 ; 66] | 12 % [5 ; 19] |
| Médiane | Dribbler, Passer → attaquants | 12 | 53 | 36 % [19 ; 53] | 40 % [16 ; 63] | 9 % [0 ; 19] |
| Médiane | Dribbler, Passer → milieux | 3 | 8 | 62 % [15 ; 100] | 62 % [15 ; 100] | 12 % [0 ; 58] |
| Médiane | Passer → attaquants, Dribbler | 14 | 82 | 41 % [27 ; 56] | 41 % [27 ; 56] | 9 % [0 ; 18] |
| Médiane | Passer → extremos | 6 | 16 | 25 % [0 ; 63] | 31 % [0 ; 87] | 6 % [0 ; 26] |
| Médiane | Passer → milieux | 61 | 123 | 44 % [34 ; 53] | 47 % [36 ; 58] | 9 % [3 ; 15] |
| Offensive | aucune | 10 | 9 | 22 % [1 ; 44] | 33 % [5 ; 62] | 0 % [0 ; 0] |
| Offensive | Centrer → attaquants | 37 | 127 | 35 % [24 ; 47] | 41 % [27 ; 54] | 7 % [0 ; 14] |
| Offensive | Centrer → attaquants, Dribbler | 6 | 28 | 39 % [2 ; 77] | 46 % [0 ; 100] | 7 % [0 ; 33] |
| Offensive | Dribbler | 5 | 22 | 64 % [22 ; 100] | 68 % [21 ; 100] | 9 % [0 ; 36] |
| Offensive | Dribbler, Tirer | 19 | 59 | 63 % [47 ; 79] | 66 % [51 ; 81] | 10 % [0 ; 21] |
| Offensive | Dribbler, Tirer, Passer → attaquants | 6 | 30 | 50 % [19 ; 81] | 53 % [12 ; 94] | 13 % [0 ; 54] |
| Offensive | Passer → attaquants | 36 | 143 | 55 % [44 ; 66] | 57 % [45 ; 68] | 16 % [7 ; 25] |
| Offensive | Passer → attaquants, Tirer | 14 | 82 | 41 % [27 ; 56] | 41 % [27 ; 56] | 9 % [0 ; 18] |
| Offensive | Passer → milieux | 25 | 27 | 19 % [0 ; 39] | 22 % [2 ; 42] | 4 % [0 ; 13] |
| Finition | aucune | 20 | 36 | 25 % [5 ; 45] | 31 % [6 ; 55] | 3 % [0 ; 10] |
| Finition | Centrer → attaquants, Tirer | 6 | 28 | 39 % [2 ; 77] | 46 % [0 ; 100] | 7 % [0 ; 33] |
| Finition | Tirer | 126 | 433 | 48 % [40 ; 56] | 51 % [41 ; 60] | 11 % [6 ; 16] |
| Finition | Tirer, Dribbler | 6 | 30 | 50 % [19 ; 81] | 53 % [12 ; 94] | 13 % [0 ; 54] |

## Par type d'action

| Dans l'action | Nous | Finit par un tir | Par un but | Eux | Finit par un tir | Par un but |
|---|---|---|---|---|---|---|
| Approche du but | 103 | 100 % [100 ; 100] | 24 % [16 ; 33] | 97 | 100 % [100 ; 100] | 24 % [15 ; 32] |
| Tir déclenché | 103 | 100 % [100 ; 100] | 24 % [16 ; 33] | 97 | 100 % [100 ; 100] | 24 % [15 ; 32] |
| Centre | 6 | 0 % [0 ; 0] | 0 % [0 ; 0] | 7 | 0 % [0 ; 0] | 0 % [0 ; 0] |
| Centre dégagé | 12 | 50 % [22 ; 78] | 0 % [0 ; 0] | 11 | 36 % [5 ; 67] | 0 % [0 ; 0] |
| Tête | 9 | 100 % [100 ; 100] | 100 % [100 ; 100] | 10 | 100 % [100 ; 100] | 100 % [100 ; 100] |
| Tir arrêté | 42 | 100 % [100 ; 100] | 0 % [0 ; 0] | 30 | 100 % [100 ; 100] | 0 % [0 ; 0] |
| Tir contré | 10 | 100 % [100 ; 100] | 0 % [0 ; 0] | 7 | 100 % [100 ; 100] | 0 % [0 ; 0] |
| Tir à côté | 5 | 100 % [100 ; 100] | 0 % [0 ; 0] | 16 | 100 % [100 ; 100] | 0 % [0 ; 0] |
| Poteau | 15 | 100 % [100 ; 100] | 0 % [0 ; 0] | 17 | 100 % [100 ; 100] | 0 % [0 ; 0] |
| But | 16 | 100 % [100 ; 100] | 100 % [100 ; 100] | 13 | 100 % [100 ; 100] | 100 % [100 ; 100] |
| Penalty | 5 | 100 % [100 ; 100] | 60 % [3 ; 100] | 2 | 100 % | 100 % |
| Corner | 15 | 100 % [100 ; 100] | 13 % [0 ; 32] | 16 | 100 % [100 ; 100] | 38 % [18 ; 57] |
| Ballon intercepté | 96 | 0 % [0 ; 0] | 0 % [0 ; 0] | 95 | 0 % [0 ; 0] | 0 % [0 ; 0] |
| Mauvais contrôle | 49 | 0 % [0 ; 0] | 0 % [0 ; 0] | 21 | 0 % [0 ; 0] | 0 % [0 ; 0] |
| Ballon sorti | 23 | 0 % [0 ; 0] | 0 % [0 ; 0] | 20 | 0 % [0 ; 0] | 0 % [0 ; 0] |

Types que l'étude ne connaît pas encore : play_progression, play_reaction, var.

Informations du déroulé que l'étude n'utilise pas : shootoutData (ex. {"scored": true, "awayScore": ), variantSeed (ex. 99964).

## Nos formations

| Formation | Matchs | Contre des bots | Buts pour | Buts contre | Matchs avec déroulé | Part des actions | Tirs pour | Tirs contre |
|---|---|---|---|---|---|---|---|---|
| 1-3-5-2 | 2 | 1 | 1,0 | 0,0 | 2 | 49 % | 5,0 | 4,0 |
| 1-4-3-3 | 14 | 7 | 1,4 [0,6 ; 2,2] | 0,8 [-0,2 ; 1,7] | 7 | 64 % | 5,7 [2,6 ; 8,8] | 3,9 [-0,8 ; 8,5] |
| 1-4-4-2 | 25 | 12 | 1,3 [0,9 ; 1,8] | 1,3 [0,8 ; 1,8] | 14 | 49 % | 3,8 [2,2 ; 5,3] | 4,4 [1,6 ; 7,2] |

À club, lieu et niveau d'adversaire égaux (écart de note actuel, tranches de 5 points, choisi par Claude), B − A par match :

| Formation A | Formation B | Matchs A / B | Buts (nous − eux) | Tirs (nous − eux) | Part des actions (points) | Verdict |
|---|---|---|---|---|---|---|
| 1-3-5-2 | 1-4-4-2 | 2 / 4 | -1,2 [-7,4 ; +5,0] | -2,4 [-8,9 ; +4,0] | -6 [-41 ; +29] | pas encore mesuré : 2 sur 10 |
| 1-4-3-3 | 1-4-4-2 | 7 / 6 | +0,2 [-3,0 ; +3,3] | +2,1 [-15,6 ; +19,8] | +2 [-24 ; +29] | pas encore mesuré : 6 sur 10 |

## Formations d'en face

| Formation | Matchs | Contre des bots | Buts pour | Buts contre | Matchs avec déroulé | Part des actions | Tirs pour | Tirs contre |
|---|---|---|---|---|---|---|---|---|
| 1-4-3-3 | 1 | 0 | 1,0 | 0,0 | 1 | 74 % | 9,0 | 1,0 |
| 1-4-4-2 | 19 | 10 | 1,1 [0,5 ; 1,7] | 0,7 [0,3 ; 1,2] | 19 | 55 % | 4,5 [3,2 ; 5,7] | 3,0 [2,1 ; 3,9] |
| 1-4-5-1 | 1 | 0 | 0,0 | 4,0 | 1 | 13 % | 0,0 | 20,0 |

À club, lieu et niveau d'adversaire égaux (écart de note actuel, tranches de 5 points, choisi par Claude), B − A par match :

| Formation A | Formation B | Matchs A / B | Buts (nous − eux) | Tirs (nous − eux) | Part des actions (points) | Verdict |
|---|---|---|---|---|---|---|
| 1-4-4-2 | 1-4-5-1 | 3 / 1 | ? | ? | ? | pas encore mesuré : 1 sur 10 |

## Quelle compétence va avec les tirs, par poste

Un joueur = une observation (15 actions au moins, 6 joueurs au moins, choisi par Claude), comparé à la moyenne de son club. De −1 à +1 ; compétences d'aujourd'hui.

- Défenseurs (2 joueurs) : pas assez de joueurs.
- Milieux (7 joueurs) : Passe +0,61 [-0,80 ; +0,99] ; Centres -0,51 [-0,98 ; +0,85] ; Conduite -0,32 [-0,97 ; +0,90].
- Attaquants (5 joueurs) : pas assez de joueurs.

# Team Soccer — étude du moteur, refaite le 30/12/2026 à 10:40

## Ce que ça change

- Étude du moteur : 16 matchs lus sur 54 joués, aucune mesure sûre, la règle fixe reste (consignes : 2 actions sur 80 ; formations : 6 matchs sur 10)
- Test du moteur, Donkey, amical contre BOT du 30/12 19:00 : une seule consigne changée, Ama Schmidt en zone Médiane, Dribbler au lieu de Passer → milieux ; environ 54 matchs pour un premier verdict, consigne habituelle comprise ; 0 action sur 80 avec Dribbler, 0 avec Passer → milieux. Le test est déjà dans la fiche ; exporte ensuite Composition, puis la page du match

## Ce que la base contient

- 54 matchs joués, 16 avec leur déroulé. Déroulés sans notre composition en base, qui ne disent rien des consignes : 6.
- Sur les 40 derniers jours : 20 matchs joués ; pages à exporter : 3 ; reçues deux jours différents sans déroulé : 0 ; absentes du jeu : 1.
- Les pages captées avant le 26/11 ont été retirées de la base le 26/12 ; elles sont dans la sauvegarde.
- 356 actions lues, moteur teamsoccer-engine-v3-formation-bias-r17-tactical-2d-weather-all (16 matchs). Actions qui portent les deux équipes, comptées à celle qui les commence : 154.
- Le déroulé ne dit pas dans quelle zone une action a lieu ni si le ballon a été passé ou porté : une action compte pour toutes les consignes des joueurs par qui elle passe.

## Consignes, à joueur égal

Même joueur, même poste, même formation, même style, même type d'adversaire, mêmes autres consignes. Mesure : part des actions passant par le joueur qui finissent par un tir. Sûr = l'intervalle exclut 0, 80 actions et 5 matchs au moins de chaque côté (choisi par Claude) ; l'intervalle s'élargit avec le nombre de comparaisons.

| Poste | Zone | Consigne A | Consigne B | Actions A / B | Écart B − A (points) | Verdict |
|---|---|---|---|---|---|---|
| défenseur central | Ultra déf. | Dégager | Dégager, Passer → milieux | 0 / 1 | ? | pas encore mesuré : 0 sur 80 |
| latéral | Médiane | Dribbler | Passer → extremos | 5 / 2 | ? | pas encore mesuré : 2 sur 80 |
| milieu | Ultra déf. | aucune | Dégager | 19 / 23 | ? | pas encore mesuré : 19 sur 80 |

## Consignes, chiffres bruts

À ne pas lire comme un effet : un bon dribbleur reçoit « Dribbler », le joueur et la consigne sont mélangés.

| Zone | Consigne | Matchs-joueurs | Actions | Ballon gardé | Finissent par un tir | Par un but |
|---|---|---|---|---|---|---|
| Ultra déf. | aucune | 29 | 146 | 47 % [30 ; 65] | 49 % [31 ; 67] | 12 % [0 ; 23] |
| Ultra déf. | Dégager | 54 | 154 | 48 % [27 ; 69] | 48 % [27 ; 69] | 12 % [0 ; 26] |
| Ultra déf. | Dégager, Passer → milieux | 6 | 6 | 17 % | 33 % | 0 % |
| Ultra déf. | Passer → milieux | 10 | 27 | 26 % [0 ; 52] | 30 % [0 ; 59] | 4 % [0 ; 13] |
| Défensive | aucune | 13 | 61 | 51 % [22 ; 80] | 52 % [23 ; 82] | 11 % [1 ; 22] |
| Défensive | Passer → attaquants | 17 | 62 | 50 % [33 ; 67] | 50 % [33 ; 67] | 11 % [0 ; 28] |
| Défensive | Passer → milieux | 69 | 210 | 42 % [28 ; 57] | 44 % [30 ; 58] | 10 % [2 ; 19] |
| Médiane | Dribbler | 38 | 141 | 53 % [38 ; 69] | 54 % [38 ; 69] | 13 % [5 ; 22] |
| Médiane | Dribbler, Passer → attaquants | 11 | 51 | 37 % [20 ; 55] | 41 % [17 ; 66] | 10 % [0 ; 20] |
| Médiane | Dribbler, Passer → milieux | 2 | 5 | 60 % | 60 % | 20 % |
| Médiane | Passer → attaquants, Dribbler | 12 | 74 | 45 % [31 ; 58] | 45 % [31 ; 58] | 9 % [0 ; 20] |
| Médiane | Passer → extremos | 6 | 16 | 25 % [0 ; 63] | 31 % [0 ; 87] | 6 % [0 ; 26] |
| Médiane | Passer → milieux | 30 | 46 | 37 % [2 ; 72] | 39 % [7 ; 71] | 7 % [0 ; 22] |
| Offensive | aucune | 10 | 9 | 22 % [1 ; 44] | 33 % [5 ; 62] | 0 % [0 ; 0] |
| Offensive | Centrer → attaquants | 23 | 76 | 36 % [16 ; 55] | 37 % [18 ; 56] | 8 % [0 ; 18] |
| Offensive | Centrer → attaquants, Dribbler | 6 | 28 | 39 % [2 ; 77] | 46 % [0 ; 100] | 7 % [0 ; 33] |
| Offensive | Dribbler | 1 | 3 | 100 % | 100 % | 0 % |
| Offensive | Dribbler, Tirer | 14 | 46 | 65 % [45 ; 86] | 65 % [45 ; 86] | 13 % [0 ; 28] |
| Offensive | Dribbler, Tirer, Passer → attaquants | 6 | 30 | 50 % [19 ; 81] | 53 % [12 ; 94] | 13 % [0 ; 54] |
| Offensive | Passer → attaquants | 16 | 53 | 49 % [16 ; 82] | 49 % [16 ; 82] | 19 % [2 ; 36] |
| Offensive | Passer → attaquants, Tirer | 12 | 74 | 45 % [31 ; 58] | 45 % [31 ; 58] | 9 % [0 ; 20] |
| Offensive | Passer → milieux | 11 | 14 | 29 % [0 ; 69] | 29 % [0 ; 69] | 7 % [0 ; 29] |
| Finition | aucune | 20 | 36 | 25 % [5 ; 45] | 31 % [6 ; 55] | 3 % [0 ; 10] |
| Finition | Centrer → attaquants, Tirer | 6 | 28 | 39 % [2 ; 77] | 46 % [0 ; 100] | 7 % [0 ; 33] |
| Finition | Tirer | 67 | 239 | 49 % [35 ; 62] | 49 % [35 ; 62] | 12 % [4 ; 20] |
| Finition | Tirer, Dribbler | 6 | 30 | 50 % [19 ; 81] | 53 % [12 ; 94] | 13 % [0 ; 54] |

## Par type d'action

| Dans l'action | Nous | Finit par un tir | Par un but | Eux | Finit par un tir | Par un but |
|---|---|---|---|---|---|---|
| Approche du but | 71 | 100 % [100 ; 100] | 27 % [15 ; 38] | 62 | 100 % [100 ; 100] | 26 % [13 ; 38] |
| Tir déclenché | 71 | 100 % [100 ; 100] | 27 % [15 ; 38] | 62 | 100 % [100 ; 100] | 26 % [13 ; 38] |
| Centre | 3 | 0 % [0 ; 0] | 0 % [0 ; 0] | 4 | 0 % [0 ; 0] | 0 % [0 ; 0] |
| Centre dégagé | 6 | 50 % [1 ; 99] | 0 % [0 ; 0] | 6 | 33 % [0 ; 81] | 0 % [0 ; 0] |
| Tête | 6 | 100 % [100 ; 100] | 100 % [100 ; 100] | 6 | 100 % [100 ; 100] | 100 % [100 ; 100] |
| Tir arrêté | 26 | 100 % [100 ; 100] | 0 % [0 ; 0] | 18 | 100 % [100 ; 100] | 0 % [0 ; 0] |
| Tir contré | 8 | 100 % [100 ; 100] | 0 % [0 ; 0] | 4 | 100 % | 0 % |
| Tir à côté | 3 | 100 % [100 ; 100] | 0 % [0 ; 0] | 9 | 100 % [100 ; 100] | 0 % [0 ; 0] |
| Poteau | 12 | 100 % [100 ; 100] | 0 % [0 ; 0] | 13 | 100 % [100 ; 100] | 0 % [0 ; 0] |
| But | 13 | 100 % [100 ; 100] | 100 % [100 ; 100] | 10 | 100 % [100 ; 100] | 100 % [100 ; 100] |
| Penalty | 5 | 100 % [100 ; 100] | 60 % [3 ; 100] | 1 | 100 % | 100 % |
| Corner | 9 | 100 % [100 ; 100] | 22 % [0 ; 56] | 9 | 100 % [100 ; 100] | 33 % [0 ; 69] |
| Ballon intercepté | 67 | 0 % [0 ; 0] | 0 % [0 ; 0] | 63 | 0 % [0 ; 0] | 0 % [0 ; 0] |
| Mauvais contrôle | 36 | 0 % [0 ; 0] | 0 % [0 ; 0] | 17 | 0 % [0 ; 0] | 0 % [0 ; 0] |
| Ballon sorti | 22 | 0 % [0 ; 0] | 0 % [0 ; 0] | 11 | 0 % [0 ; 0] | 0 % [0 ; 0] |

Types que l'étude ne connaît pas encore : play_progression, play_reaction, var.

Informations du déroulé que l'étude n'utilise pas : variantSeed (ex. 99949).

## Nos formations

| Formation | Matchs | Contre des bots | Buts pour | Buts contre | Matchs avec déroulé | Part des actions | Tirs pour | Tirs contre |
|---|---|---|---|---|---|---|---|---|
| 1-4-3-3 | 12 | 6 | 1,3 [0,5 ; 2,2] | 0,9 [-0,2 ; 2,0] | 4 | 71 % | 6,2 [2,0 ; 10,5] | 2,5 [0,5 ; 4,5] |
| 1-4-4-2 | 25 | 12 | 1,3 [0,9 ; 1,8] | 1,3 [0,8 ; 1,8] | 12 | 51 % | 3,8 [2,0 ; 5,7] | 4,3 [1,0 ; 7,7] |

À club, lieu et niveau d'adversaire égaux (écart de note actuel, tranches de 5 points, choisi par Claude), B − A par match :

| Formation A | Formation B | Matchs A / B | Buts (nous − eux) | Tirs (nous − eux) | Part des actions (points) | Verdict |
|---|---|---|---|---|---|---|
| 1-4-3-3 | 1-4-4-2 | 6 / 6 | +0,4 [-3,2 ; +4,0] | ? | ? | pas encore mesuré : 6 sur 10 |

## Formations d'en face

| Formation | Matchs | Contre des bots | Buts pour | Buts contre | Matchs avec déroulé | Part des actions | Tirs pour | Tirs contre |
|---|---|---|---|---|---|---|---|---|
| 1-4-3-3 | 1 | 0 | 1,0 | 0,0 | 1 | 74 % | 9,0 | 1,0 |
| 1-4-4-2 | 13 | 8 | 1,2 [0,4 ; 1,9] | 0,9 [0,3 ; 1,5] | 13 | 57 % | 4,2 [2,6 ; 5,7] | 2,8 [1,8 ; 3,9] |
| 1-4-5-1 | 1 | 0 | 0,0 | 4,0 | 1 | 13 % | 0,0 | 20,0 |

À club, lieu et niveau d'adversaire égaux (écart de note actuel, tranches de 5 points, choisi par Claude), B − A par match :

| Formation A | Formation B | Matchs A / B | Buts (nous − eux) | Tirs (nous − eux) | Part des actions (points) | Verdict |
|---|---|---|---|---|---|---|
| 1-4-4-2 | 1-4-5-1 | 2 / 1 | ? | ? | ? | pas encore mesuré : 1 sur 10 |

## Quelle compétence va avec les tirs, par poste

Un joueur = une observation (15 actions au moins, 6 joueurs au moins, choisi par Claude), comparé à la moyenne de son club. De −1 à +1 ; compétences d'aujourd'hui.

- Défenseurs (1 joueur) : pas assez de joueurs.
- Milieux (4 joueurs) : pas assez de joueurs.
- Attaquants (2 joueurs) : pas assez de joueurs.

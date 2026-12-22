# BasketVibe — nos curseurs et notre défense mesurés (22/12/2026)

Étude, pas de décision. Lecture seule. Scripts : `pipelines/etudes/curseurs_joueur.py` et `pipelines/etudes/defense_adversaires.py`.
Associations, pas causes : réglages choisis, pas tirés au sort ; amicaux majoritaires. Curseurs : joueur comparé à lui-même dans la même
version du moteur. Défense : versions regroupées depuis le 28/10. `*` = intervalle qui exclut zéro. Points par tir sans les lancers francs.

## Curseurs, effet d'un cran de plus sur le joueur
```
855 joueurs-matchs, 102 matchs
  role (écran) : 1 → 84, 2 → 158, 3 → 458, 4 → 115, 5 → 40
  focus (écran) : 1 → 34, 2 → 211, 3 → 428, 4 → 138, 5 → 44
  tir (écran) : 1 → 256, 2 → 73, 3 → 440, 4 → 20, 5 → 66
  agress (écran) : 1 → 315, 3 → 508, 5 → 32

effet d'un cran de plus | role | focus | tir | agress
tirs/36 | +2.80 [+1.88 ; +3.82] * | +1.19 [+0.30 ; +1.95] * | +0.21 [-0.40 ; +0.79] | +0.10 [-0.23 ; +0.45]
tirs à 3/36 | +0.40 [-0.06 ; +0.89] | +0.15 [-0.59 ; +0.73] | +2.73 [+2.45 ; +3.05] * | +0.13 [-0.07 ; +0.36]
passes déc./36 | -0.51 [-0.89 ; +0.03] | +0.37 [-0.15 ; +0.72] | -0.09 [-0.31 ; +0.14] | -0.07 [-0.22 ; +0.09]
pertes/36 | +0.36 [-0.04 ; +0.88] | -0.04 [-0.56 ; +0.48] | -0.05 [-0.28 ; +0.16] | -0.09 [-0.23 ; +0.05]
fautes/36 | -0.28 [-0.89 ; +0.19] | +0.32 [-0.10 ; +0.88] | -0.23 [-0.50 ; -0.00] * | +0.27 [+0.09 ; +0.42] *
points par tir | +0.10 [-0.02 ; +0.20] | -0.03 [-0.11 ; +0.08] | -0.06 [-0.12 ; -0.01] * | +0.00 [-0.03 ; +0.04]
éval/36 | +2.23 [+0.08 ; +4.54] * | +0.31 [-1.37 ; +2.24] | -1.20 [-2.69 ; +0.57] | +0.10 [-0.58 ; +1.11]

joueur | tirs à 2 | points par tir à 2 | tirs à 3 | points par tir à 3 | écart 3 − 2 [IC 95 %] (depuis le 28/10)
Naël Boyer | 373 | 1.17 | 150 | 0.94 | -0.23 [-0.49 ; +0.04]
Maël Bernard | 632 | 1.02 | 91 | 0.59 | -0.42 [-0.64 ; -0.21]
Noé Legrand | 681 | 1.20 | 95 | 0.82 | -0.37 [-0.70 ; -0.02]
Armand Fournier | 333 | 0.97 | 88 | 1.16 | +0.19 [-0.16 ; +0.55]
Sacha Leclerc | 391 | 1.00 | 304 | 0.82 | -0.18 [-0.35 ; +0.01]
Nolan Baron | 194 | 1.02 | 94 | 1.02 | +0.00 [-0.29 ; +0.33]
Léo Lefebvre | 522 | 1.20 | 89 | 0.94 | -0.25 [-0.51 ; +0.01]
Thibault Bonnet | 220 | 1.24 | 413 | 1.12 | -0.12 [-0.31 ; +0.05]
Hadrien Gimenez | 285 | 1.27 | 178 | 1.15 | -0.12 [-0.25 ; -0.00]
Oscar Richard | 104 | 1.27 | 53 | 0.57 | -0.70 [-1.08 ; -0.31]
Anselmo Albano | 251 | 1.20 | 128 | 0.70 | -0.50 [-0.74 ; -0.24]
Jonathan Durand | 163 | 1.10 | 89 | 0.84 | -0.26 [-0.67 ; +0.15]
Étienne Bourdon | 96 | 0.85 | 69 | 1.13 | +0.28 [-0.12 ; +0.65]
Min-jun Dang | 35 | 1.37 | 45 | 0.40 | -0.97 [-1.55 ; -0.37]
Catalin Ungureanu | 77 | 0.83 | 56 | 1.18 | +0.35 [-0.11 ; +0.76]
Loris Lecomte | 58 | 1.28 | 16 | 0.56 | -0.71 [-1.21 ; -0.14]
Soan Henry | 10 | 0.80 | 7 | 0.00 | -0.80 [-0.80 ; -0.80]
Elias Klein | 5 | 1.60 | 2 | 1.50 | -0.10 [-0.10 ; -0.10]
```

## Défense, adversaire comparé à ses autres matchs
```
536 adversaires-matchs, 65 matchs, dont 169 avec 60 min ailleurs ; moyenne : 2 pts 55.9 %, 3 pts 30.0 %

réglage | n | tirs 2 / 3 | réussite 2 pts | réussite 3 pts | pts/36 | tirs/36
zone Perimeter | 199 (31 matchs, 39) | 1321 / 830 | +2.5 [+0.3 ; +5.1] | -2.5 [-5.4 ; +0.4] | +0.5 [-2.1 ; +2.5] | +0.3 [-0.9 ; +1.6]
zone Middle | 287 (38 matchs, 95) | 1751 / 1251 | -0.1 [-2.2 ; +1.9] | +0.8 [-1.1 ; +3.0] | -0.3 [-1.2 ; +0.6] | +0.1 [-0.5 ; +0.9]
zone Rim | 50 (13 matchs, 35) | 364 / 119 | -1.8 [-9.3 ; +4.2] | +10.3 [+1.7 ; +17.3] | -0.9 [-3.5 ; +2.1] | -0.8 [-2.4 ; +0.8]
focus light | 23 (11 matchs, 19) | 144 / 114 | +2.8 [-8.0 ; +11.4] | -1.2 [-7.8 ; +6.1] | +4.3 [+0.4 ; +7.4] | +3.1 [+1.2 ; +5.1]
focus normal | 483 (64 matchs, 129) | 3075 / 1960 | +0.9 [-0.7 ; +2.4] | -0.0 [-1.8 ; +1.7] | +0.8 [-0.1 ; +1.7] | +0.5 [+0.1 ; +1.1]
focus intense | 18 (14 matchs, 17) | 121 / 79 | -7.3 [-18.7 ; +2.7] | -4.8 [-15.7 ; +4.4] | -6.3 [-9.5 ; -3.8] | -3.3 [-4.6 ; -2.1]
focus off | 5 (5 matchs, 4) | 31 / 14 | -4.6 [-21.0 ; +13.1] | -13.9 [-28.2 ; +11.4] | -14.1 [-17.8 ; -10.6] | -9.6 [-14.0 ; -3.1]
```
Focus « off » = Lock (5 cas seulement). Intense et Lock visent les gros marqueurs : une part de la baisse peut être un retour à la
moyenne. Rim : 119 tirs à 3 seulement, intervalle large.

## Avis de joueurs (silver.bv_discord_messages, non vérifiés)
- rene779, #engine, 18/11 : son meilleur tireur à 3 (76) a un bien meilleur pourcentage quand le Focus de tir est plus bas.
- vortexraijin, #general, 09/11 : un très bon joueur sera en Lock ; ne pas forcer le tir sur lui, s'en servir de leurre.
- grobarbrate, #general, 09/11 : face au Lock, décider s'il marque malgré tout ou s'il passe le ballon.
- jorgeac25, #portugal, 03/10 : un focus défensif bien placé a un effet net, à comparer aux matchs d'avant du joueur visé.

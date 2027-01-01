# Hockey Nation — étude PRO (2027-01-01)

65 matchs PRO avec feuille en base (54 de ligue), 28 relevés Lineups. Version du moteur inconnue. Comparaisons observées, sans variation décidée à l'avance : l'adversaire et la date jouent aussi.

## 1. Notre plan de jeu (matchs dont le réglage est prouvé)

| réglage | valeur | matchs | V-D | tirs pour | tirs contre | xG pour | xG contre | min. de pénalité |
|---|---|---|---|---|---|---|---|---|
| tempo | 1 | 31 | 15-16 | 35.5 | 30.7 | 4.04 | 3.24 | 6.9 |
| mentality | 2 | 31 | 15-16 | 35.5 | 30.7 | 4.04 | 3.24 | 6.9 |
| aggression | 0 | 31 | 15-16 | 35.5 | 30.7 | 4.04 | 3.24 | 6.9 |
| shiftLength | 0 | 30 | 14-16 | 35.3 | 30.8 | 3.99 | 3.26 | 6.9 |
| puckPressure | 1 | 31 | 15-16 | 35.5 | 30.7 | 4.04 | 3.24 | 6.9 |

Réglages présents dans les relevés : aggression, instructions, mentality, puckPressure, pullGoalie1, pullGoalie2, shiftLength, tempo.

## 2. Victoires contre défaites

| issue | matchs | V-D | tirs pour | tirs contre | xG pour | xG contre | min. de pénalité |
|---|---|---|---|---|---|---|---|
| victoires | 36 | 36-0 | 42.5 | 27.7 | 5.01 | 2.91 | 6.4 |
| défaites | 29 | 0-29 | 35.3 | 33.1 | 3.79 | 3.88 | 6.1 |

## 3. Joueurs (au moins 200 minutes), par 60 minutes

Moyenne de l'équipe : 7.9 tirs par joueur et par 60 min. « diff » = buts pour moins buts contre quand il est sur la glace (champ `diff` du jeu). Entre crochets, IC 95 % ; un écart n'est net que si l'intervalle exclut la référence (0 pour diff). Avec autant de joueurs comparés, un écart net isolé peut venir du hasard.

| joueur | matchs | min/match | tirs/60 [IC] | buts/60 | diff/60 [IC] | net |
|---|---|---|---|---|---|---|
| Conte | 65 | 12.4 | 6.1 [4.9 ; 7.3] | 0.52 | +2.45 [+0.97 ; +4.04] | tire moins, diff + |
| Kabát | 65 | 13.4 | 6.5 [5.1 ; 8.1] | 0.69 | +2.13 [+0.75 ; +3.63] | diff + |
| Stone | 65 | 14.3 | 11.4 [9.4 ; 13.7] | 1.48 | +1.55 [+0.19 ; +3.11] | tire plus, diff + |
| Burns | 65 | 16.4 | 3.3 [2.5 ; 4.3] | 0.39 | +1.41 [+0.27 ; +2.65] | tire moins, diff + |
| Munk | 33 | 14.9 | 1.5 [0.8 ; 2.1] | 0.00 | +1.35 [-0.36 ; +2.87] | tire moins |
| Papež | 65 | 14.7 | 8.7 [7.1 ; 10.4] | 1.19 | +0.94 [-0.43 ; +2.56] | — |
| Pålsson | 33 | 17.9 | 6.6 [4.8 ; 8.7] | 0.81 | +0.91 [-0.92 ; +2.80] | — |
| Lubowitz | 65 | 11.8 | 11.1 [9.3 ; 13.0] | 1.10 | +0.86 [-0.46 ; +2.23] | tire plus |
| Eskelinen | 32 | 20.6 | 5.4 [4.0 ; 7.0] | 0.91 | +0.82 [-0.82 ; +2.48] | tire moins |
| Blednov | 63 | 19.7 | 10.8 [9.4 ; 12.3] | 1.11 | +0.73 [-0.39 ; +1.84] | tire plus |
| Spinka | 65 | 17.7 | 5.9 [4.8 ; 7.1] | 0.47 | +0.47 [-0.47 ; +1.48] | tire moins |
| Sutherland | 32 | 9.8 | 8.4 [5.7 ; 11.5] | 1.34 | +0.38 [-1.71 ; +2.28] | — |
| Nokelainen | 33 | 21.7 | 3.9 [2.8 ; 5.0] | 0.34 | +0.34 [-1.17 ; +1.79] | tire moins |
| Kub | 32 | 18.2 | 15.1 [12.5 ; 17.9] | 1.34 | +0.31 [-1.13 ; +1.84] | tire plus |
| Yokoyama | 65 | 20.8 | 5.3 [4.4 ; 6.3] | 0.35 | +0.27 [-0.70 ; +1.28] | tire moins |
| de Bruin | 65 | 21.6 | 16.3 [14.3 ; 18.3] | 2.18 | +0.21 [-0.74 ; +1.20] | tire plus |
| Bélanger | 65 | 12.2 | 11.8 [10.1 ; 13.8] | 1.28 | +0.15 [-1.17 ; +1.48] | tire plus |
| Marquardt | 65 | 23.9 | 5.9 [5.0 ; 6.8] | 0.23 | +0.00 [-0.76 ; +0.78] | tire moins |
| Seppälä | 63 | 25.4 | 4.8 [3.9 ; 5.7] | 0.30 | -0.07 [-0.95 ; +0.79] | tire moins |
| Flink | 65 | 14.3 | 10.3 [8.8 ; 11.9] | 0.97 | -0.19 [-1.40 ; +1.02] | tire plus |
| Jasiński | 33 | 7.0 | 3.6 [1.6 ; 5.9] | 0.78 | -1.04 [-4.10 ; +2.01] | tire moins |
| Hakkarainen | 33 | 10.9 | 6.5 [3.9 ; 9.5] | 0.50 | -1.49 [-3.67 ; +0.51] | — |

## 4. Tirs cadrés et buts par période, par match

| issue | période | tirs pour | tirs contre | buts pour | buts contre |
|---|---|---|---|---|---|
| victoires | 1 | 14.4 | 9.0 | 1.75 | 0.83 |
| victoires | 2 | 13.1 | 9.7 | 1.56 | 0.78 |
| victoires | 3 | 14.8 | 8.9 | 1.92 | 0.61 |
| défaites | 1 | 11.1 | 11.8 | 0.69 | 1.45 |
| défaites | 2 | 11.9 | 10.0 | 0.86 | 1.52 |
| défaites | 3 | 11.8 | 10.7 | 1.00 | 1.38 |

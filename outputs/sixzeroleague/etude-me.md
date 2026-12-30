# Six Zero League — étude du moteur de match, 30/12/2026 10:46

- Étude : 12 feuilles de ligue sur 12 cette saison, 6 matchs avec le moteur actuel (0.6.8) ; il en faut 8 pour conclure.
- Aucun réglage n'a été changé seul depuis la 0.6.8 : l'effet de la tactique n'est pas encore mesurable.
- Prochain test, seulement avec ton accord : Direction d'attaque right-center au lieu de left-center, rien d'autre ne change, contre Melgacense (J13), Handballer Liliput (J14), Åkersberga HK (J15) puis les suivants ; il faut 10 matchs avec chaque réglage (6 déjà joués avec left-center), jugés sur notre réussite au tir.

## Moteur actuel (depuis la 0.6.8, 08/12/2026) : 6 matchs

| Match | Adversaire | Score | Réglages joués (défense, direction, agressivité, attaque) |
|---|---|---|---|
| J7 | Åkersberga HK | 20-26 | 5-1, left-center, normal, 5-1 |
| J8 | Pescadores | 20-31 | 5-1, left-center, normal, 5-1 |
| J9 | Porto Da Horta | 28-29 | 5-1, left-center, normal, 5-1 |
| J10 | Casablanca Crusaders | 26-20 | 5-1, left-center, normal, 5-1 |
| J11 | Ashwood HC | 27-19 | 5-1, left-center, normal, 5-1 |
| J12 | TBS II | 24-28 | 5-1, left-center, normal, 5-1 |

### Victoires (2) et défaites (4)

| Mesure | En victoire | En défaite | Écart [intervalle] | Verdict |
|---|---|---|---|---|
| notre réussite au tir | 61,9 % | 47,6 % | +14,3 [-40,9 ; +69,5] | trop peu de matchs (2 et 4) |
| les arrêts de notre gardien | 41,0 % | 24,4 % | +16,5 [-96,7 ; +129,7] | trop peu de matchs (2 et 4) |
| nos tirs | 43,0 | 48,5 | -5,5 [-31,3 ; +20,3] | trop peu de matchs (2 et 4) |
| nos pertes de balle | 11,0 | 14,0 | -3,0 [-20,1 ; +14,1] | trop peu de matchs (2 et 4) |
| nos exclusions | 5,0 | 4,0 | +1,0 [-12,6 ; +14,6] | trop peu de matchs (2 et 4) |
| nos jets de 7 m | 4,5 | 6,0 | -1,5 [-34,9 ; +31,9] | trop peu de matchs (2 et 4) |

### Réglages : aujourd'hui contre l'autre valeur jouée, tout le reste égal

| Réglage | Aujourd'hui | Autre valeur | Mesure | Écart [intervalle] | Écart au score | Verdict |
|---|---|---|---|---|---|---|
| Formation de défense | 5-1 | — | la réussite au tir de l'adversaire | — | — | jamais varié, donc pas mesurable |
| Direction d'attaque | left-center | — | notre réussite au tir | — | — | jamais varié, donc pas mesurable |
| Agressivité | normal | — | la réussite au tir de l'adversaire | — | — | jamais varié, donc pas mesurable |
| Formation d'attaque | 5-1 | — | notre réussite au tir | — | — | jamais varié, donc pas mesurable |

### Par poste, hors jets de 7 m

| Poste | Nous | Les deux équipes | Écart avec les autres postes | Verdict |
|---|---|---|---|---|
| CB | 42/92, 46 % [36 ; 56] | 81/154, 53 % [45 ; 60] | +1 [-12 ; +14] points | pas encore sûr |
| LB | 28/52, 54 % [41 ; 67] | 44/84, 52 % [42 ; 63] | +1 [-15 ; +16] points | pas encore sûr |
| LW | 24/46, 52 % [38 ; 66] | 41/80, 51 % [40 ; 62] | -1 [-16 ; +15] points | pas encore sûr |
| P | 11/16, 69 % [44 ; 86] | 31/47, 66 % [52 ; 78] | +16 [-5 ; +32] points | pas encore sûr |
| RB | 7/20, 35 % [18 ; 57] | 25/64, 39 % [28 ; 51] | -15 [-30 ; +3] points | pas encore sûr |
| RW | 10/21, 48 % [28 ; 68] | 26/49, 53 % [39 ; 66] | +1 [-18 ; +20] points | pas encore sûr |

### Nos joueurs (gardien : arrêts sur tirs subis ; autres : buts sur tirs, hors 7 m)

| Joueur | Poste | Note | Matchs | Rendement | Fautes techniques | Exclusions |
|---|---|---|---|---|---|---|
| Alain Fournier | CB | 18,0 | 6 | 42/92, 46 % [36 ; 56] | 16 | 4 |
| Aurélien Simon | CB | 12,0 | 6 | — | 0 | 0 |
| Emmanuel Bourgeois | GK | 12,0 | 6 | 65/218, 30 % [24 ; 36] | 0 | 0 |
| Sébastien Blanc | GK | 12,0 | 6 | — | 0 | 0 |
| Ramiro Rincón | LB | 22,0 | 6 | 28/52, 54 % [41 ; 67] | 4 | 4 |
| Alain Bertin | LB | 11,0 | 6 | — | 1 | 1 |
| Raymond Blanchard | LW | 18,0 | 6 | 24/46, 52 % [38 ; 66] | 7 | 0 |
| Jordan Lefebvre | LW | 14,0 | 6 | — | 0 | 0 |
| Julien Laurent | P | 27,0 | 6 | 11/16, 69 % [44 ; 86] | 3 | 4 |
| Benoît Chevalier | P | 10,0 | 6 | — | 0 | 0 |
| Nicolas Roger | RB | 12,0 | 6 | 7/20, 35 % [18 ; 57] | 8 | 8 |
| Teodoro Barros | RB | 11,0 | 6 | — | 0 | 0 |
| Denis Dupont | RW | 12,0 | 6 | 9/20, 45 % [26 ; 66] | 7 | 5 |
| Gabriel Bertin | RW | 11,0 | 6 | 1/1, 100 % [21 ; 100] | 0 | 0 |

Selon la note : pas mesurable, aucun poste n'a deux de nos joueurs à 30 tirs et de notes connues.
Note de notre équipe et résultat : pas mesurable (6 matchs avec des notes connues, il en faut 8).
Fatigue : la feuille ne donne ni la fatigue ni les minutes, pas mesurable par joueur. Repère d'équipe, 2e mi-temps moins 1re : +1,3 but par match sur 6 matchs.

## Moteur d'avant (08/11/2026 au 07/12/2026) : 6 matchs

| Match | Adversaire | Score | Réglages joués (défense, direction, agressivité, attaque) |
|---|---|---|---|
| J1 | CAP | 22-30 | 5-1, left-center, normal, 5-1 |
| J2 | Casablanca Crusaders | 23-27 | 5-1, left-center, normal, 5-1 |
| J3 | Ashwood HC | 33-36 | 6-0, left-center, normal, 5-1 |
| J4 | TBS II | 27-18 | 5-1, left-center, normal, 5-1 |
| J5 | Melgacense | 31-22 | 5-1, left-center, normal, 5-1 |
| J6 | Handballer Liliput | 25-22 | 5-1, left-center, normal, 5-1 |

### Victoires (3) et défaites (3)

| Mesure | En victoire | En défaite | Écart [intervalle] | Verdict |
|---|---|---|---|---|
| notre réussite au tir | 59,2 % | 53,1 % | +6,1 [-25,8 ; +38,1] | trop peu de matchs (3 et 3) |
| les arrêts de notre gardien | 40,4 % | 21,4 % | +19,0 [+0,3 ; +37,7] | trop peu de matchs (3 et 3) |
| nos tirs | 46,7 | 48,7 | -2,0 [-21,0 ; +17,0] | trop peu de matchs (3 et 3) |
| nos pertes de balle | 12,7 | 13,7 | -1,0 [-33,7 ; +31,7] | trop peu de matchs (3 et 3) |
| nos exclusions | 2,3 | 3,0 | -0,7 [-6,3 ; +4,9] | trop peu de matchs (3 et 3) |
| nos jets de 7 m | 4,3 | 6,7 | -2,3 [-11,7 ; +7,1] | trop peu de matchs (3 et 3) |

### Réglages : aujourd'hui contre l'autre valeur jouée, tout le reste égal

| Réglage | Aujourd'hui | Autre valeur | Mesure | Écart [intervalle] | Écart au score | Verdict |
|---|---|---|---|---|---|---|
| Formation de défense | 5-1 | 6-0 | la réussite au tir de l'adversaire | — | +1,8 contre -3,0 | trop peu de matchs (5 et 1) |
| Direction d'attaque | left-center | — | notre réussite au tir | — | — | jamais varié, donc pas mesurable |
| Agressivité | normal | — | la réussite au tir de l'adversaire | — | — | jamais varié, donc pas mesurable |
| Formation d'attaque | 5-1 | — | notre réussite au tir | — | — | jamais varié, donc pas mesurable |

### Par poste, hors jets de 7 m

| Poste | Nous | Les deux équipes | Écart avec les autres postes | Verdict |
|---|---|---|---|---|
| CB | 43/92, 47 % [37 ; 57] | 79/162, 49 % [41 ; 56] | -6 [-18 ; +6] points | pas encore sûr |
| LB | 28/44, 64 % [49 ; 76] | 48/87, 55 % [45 ; 65] | +3 [-13 ; +17] points | pas encore sûr |
| LW | 24/51, 47 % [34 ; 60] | 49/95, 52 % [42 ; 61] | -2 [-16 ; +13] points | pas encore sûr |
| P | 26/32, 81 % [65 ; 91] | 45/63, 71 % [59 ; 81] | +21 [+3 ; +35] points | sûr |
| RB | 13/23, 57 % [37 ; 74] | 33/66, 50 % [38 ; 62] | -3 [-20 ; +13] points | pas encore sûr |
| RW | 4/11, 36 % [15 ; 65] | 20/45, 44 % [31 ; 59] | -9 [-28 ; +11] points | pas encore sûr |

### Nos joueurs (gardien : arrêts sur tirs subis ; autres : buts sur tirs, hors 7 m)

| Joueur | Poste | Note | Matchs | Rendement | Fautes techniques | Exclusions |
|---|---|---|---|---|---|---|
| Alain Fournier | CB | 18,0 | 6 | 43/92, 47 % [37 ; 57] | 11 | 2 |
| Aurélien Simon | CB | 12,0 | 6 | — | 0 | 0 |
| Emmanuel Bourgeois | GK | 12,0 | 6 | 67/222, 30 % [25 ; 37] | 0 | 0 |
| Sébastien Blanc | GK | 12,0 | 6 | — | 0 | 0 |
| Ramiro Rincón | LB | 22,0 | 6 | 28/44, 64 % [49 ; 76] | 9 | 0 |
| Alain Bertin | LB | 11,0 | 6 | — | 0 | 0 |
| Nils Sundberg | LW | ? | 4 | 19/39, 49 % [34 ; 64] | 4 | 4 |
| Raymond Blanchard | LW | 18,0 | 2 | 5/11, 45 % [21 ; 72] | 5 | 2 |
| Jordan Lefebvre | LW | 14,0 | 2 | 0/1, 0 % [0 ; 79] | 1 | 0 |
| Gilbert Lemaire | LW | ? | 4 | — | 0 | 0 |
| Julien Laurent | P | 27,0 | 6 | 26/32, 81 % [65 ; 91] | 3 | 2 |
| Benoît Chevalier | P | 10,0 | 6 | — | 0 | 0 |
| Nicolas Roger | RB | 12,0 | 6 | 13/23, 57 % [37 ; 74] | 9 | 2 |
| Teodoro Barros | RB | 11,0 | 6 | — | 0 | 0 |
| Denis Dupont | RW | 12,0 | 6 | 4/11, 36 % [15 ; 65] | 9 | 4 |
| Gabriel Bertin | RW | 11,0 | 6 | — | 0 | 0 |

Selon la note : pas mesurable, aucun poste n'a deux de nos joueurs à 30 tirs et de notes connues.
Note de notre équipe et résultat : pas mesurable (1 match avec des notes connues, il en faut 8).
Fatigue : la feuille ne donne ni la fatigue ni les minutes, pas mesurable par joueur. Repère d'équipe, 2e mi-temps moins 1re : +3,3 but par match sur 6 matchs.

Écartés, moteur incertain (date inconnue, jour de la mise à jour, ou avant le 08/11/2026) : ?, ?.

## Le plus fort gagne-t-il plus souvent ? (tous les matchs de notre ligue)

Plus fort = meilleure différence de buts moyenne dans ses autres matchs de la saison. Le jeu ne donne pas la note des autres clubs.

| Moteur | Victoires du plus fort |
|---|---|
| Avant la 0.6.8 | 15/30, 50 % [33 ; 67] |
| Depuis la 0.6.8 | 22/30, 73 % [56 ; 86] |

Écart : +23 [-1 ; +44] points, pas encore sûr.

## Comment c'est compté

- Intervalles à 95 %. Pour les victoires et défaites et pour les postes, ils tiennent compte du nombre de mesures regardées ensemble.
- « Sûr » : l'intervalle exclut 0, 8 matchs au moins dont 4 de chaque côté (30 tirs pour un poste). Seuils choisis par Claude.
- Réglage joué : celui de la feuille ; sinon le dernier enregistré avant le match (7 jours au plus). Places de défense et ordres de match : la feuille ne les donne pas, pas mesurés.
- Matchs demandés pour un test : de quoi voir un écart de 10 points de réussite au tir quatre fois sur cinq.

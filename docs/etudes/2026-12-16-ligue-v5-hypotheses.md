# BasketVibe — Match Engine : matchs de ligue des 6 ligues, six hypothèses de l'utilisateur (v5, réplication v4)

Étude écrite le 15/12/2026 au soir (heure de Paris), datée du 16/12 à la demande. Base en lecture seule, une requête à la fois
(36 requêtes, mises en cache : `python -I pipelines/etudes/ligue_v5_hypotheses.py lire <cache>`). Méthode :
`.claude/agents/data-scientist.md` (graine 20261116, 2 000 tirages, bootstrap par grappes de matchs, un résultat par version du
moteur via `groupe()` = `docs/attentes/moteur-versions.yaml` : ligue v4 du 27/10 au 26/11, v5 depuis le 27/11, première journée
v5 le 28/11). Ce sont des **associations, pas des causes**. Tests : `pipelines/etudes/test_ligue_v5_hypotheses.py`.

## Résumé (en français simple)

1. **Données** : 118 matchs de ligue v5 complets (6 ligues, dont 8 à nous) et 393 en v4. Mais depuis le 05/12, seuls nos matchs sont
   exportés : 400 matchs v5 ne seront **pas** atteints cette saison (au mieux 226 ; 396 si les journées 15 à 19 manquantes sont récupérées).
2. **H1 focus défensif** : presque personne n'en pose. Aucun excès de baisses chez les meilleurs tireurs (v4 : −0,3 point [−4,2 ; +2,9],
   764 joueurs-matchs ; v5 : +0,9 [−5,0 ; +8,6], 220), soit **au plus ~6 % des matchs** en v4. Une équipe le fait à coup sûr :
   **Air Hache** (11 baisses sur 11 alertes, surtout sur le meilleur tireur) ; 5 autres « possibles ». Niveau (Intense ou Lock) : indéterminé.
3. **H1 suite** : inutile d'adapter notre attaque en général. Quand le meilleur tireur d'une équipe a un mauvais match, ce sont les
   remplaçants qui tirent plus (+1,34 point de part chacun [+1,05 ; +1,62], v4), pas le 2e tireur.
4. **H2 meilleurs par poste** : Léo Lefebvre est **2e ailier fort sur 102** en v5 (0,969 éval/min) ; Gimenez 22e ailier sur 102 ; les
   autres dans la moitié basse. Les meilleurs jouent ~24 min, nous 31 à 39 ; nos arrières tirent bien plus à 3 (Bonnet 78 % contre 42 %).
   Classement sur 3 matchs par joueur : à prendre comme indicatif.
5. **H3 focus de tir** : se voit très bien : **+16,4 points de tirs à 3 par cran [+12,4 ; +19,7]** (v5 amical, 25 matchs ; v5 ligue
   +15,7, v4 ligue +14,7). Identifiable pour **107 joueurs de la ligue sur 560** (65 réglés haut, 42 bas).
6. **H4 rôle** : c'est lui qui donne des tirs : **+4 à +7 points de part des tirs par cran** (v5 amical +6,35 [+2,80 ; +10,66], v5 ligue
   +4,09 [+3,35 ; +5,15]). Lisible pour ~70 à 100 joueurs sur 568.
7. **H5 focus offensif** : **aucun effet propre mesuré** (IC contenant 0 dans les 4 versions) ; nous l'avons presque toujours bougé avec
   le rôle (corrélation 0,88) : il manque des matchs où lui seul change. Non identifiable chez les autres (0 joueur).
8. **H6 agressivité** : **+0,36 faute /36 par cran [+0,05 ; +0,53]** (v5 amical), +2,7 fautes par match pour toute l'équipe ; +1 faute
   = **+1,54 lancer franc pour l'adversaire [+1,40 ; +1,68]** (v5, 118 matchs). Équipes agressives probables : Ballon Basket, Águias do Guadiana.
9. **Équipes « tout à 3 »** : aucune en v5 au-dessus de 45 % sur au moins 5 matchs ; en v4, 7 sur 72 (BC Gelrode 46,8 %, KK Glen Johnson,
   Nervi Skurtles…), BC Gelrode et Nervi Skurtles encore à 43 % en v5 : Perimeter sur leurs tireurs à 3.
10. **Ce qui manque** : les pages de match des autres équipes depuis le 05/12, et des amicaux où un seul réglage change (focus offensif
    seul, agressivité seule) ; détail au point 5.

## 0. Périmètre

Source : `python -I pipelines/etudes/ligue_v5_hypotheses.py perimetre <cache>`. Match complet = box période 0 + Q1 à Q4
(`silver.bv_match_player_stats`) + play-by-play avec coordonnées des tirs (`silver.bv_fixture_api`, `payload.sx`).

| version | matchs de ligue terminés | complets | à nous | du | au |
|---|---|---|---|---|---|
| v5 ligue | 118 | **118** | 8 | 28/11 | 14/12 |
| v4 ligue | 394 | **393** | 11 | 02/11 | 25/11 |

Un seul match incomplet (v4, quarts < 4). Tous les événements de tir des matchs complets ont leurs coordonnées (86 196 sur 86 196).

| ligue | v4 | v5 | | semaine ISO | v4 | v5 |
|---|---|---|---|---|---|---|
| 45ca | 65 | 18 | | S45 | 106 | 0 |
| 5fdd (la nôtre) | 66 | 28 | | S46 | 108 | 0 |
| 9217 | 65 | 18 | | S47 | 108 | 0 |
| a725 | 66 | 18 | | S48 | 71 | 36 |
| b880 | 66 | 18 | | S49 | 0 | 78 |
| f989 | 65 | 18 | | S50 | 0 | 3 |
| | | | | S51 | 0 | 1 |

**Le v5 s'arrête net le 02/12** : journées 12 à 14 complètes (36 matchs chacune, 6 ligues), journée 15 (05/12) : 6 matchs, notre
ligue seulement ; journées 16 à 19 : notre match seul. Les pages de match des autres équipes ne sont plus exportées depuis le 05/12.

| version | équipes | matchs par équipe (min / médiane / max) | joueurs par équipe (min / médiane / max) | joueurs distincts | joueurs-matchs | joueurs à >= 3 matchs | à >= 8 matchs |
|---|---|---|---|---|---|---|---|
| v5 ligue | 72 | 3 / 3 / 8 (nous : 8) | 6 / 11 / 16 (nous : 11) | 752 | 2 136 | 587 | 4 |
| v4 ligue | 72 | 10 / 11 / 11 (nous : 11) | 8 / 12 / 24 (nous : 13) | 902 | 7 206 | 762 | 602 |

En v5, 60 équipes sur 72 n'ont que 3 matchs : tout chiffre **par équipe** ou **par joueur adverse** reste sous le seuil de 8 matchs.

**Quand le v5 atteindra 400 matchs** (118 aujourd'hui, il en manque 282) :
- au rythme moyen depuis le 28/11 (6,94 par jour) : le 24/01/2027 ; au rythme depuis le 05/12 (1,00 par jour) : le 22/09/2027 ;
- mais la saison finit à la journée 22, le 21/12 (`silver.bv_fixtures`) : 3 journées restent (16, 19 et 21/12). **400 ne sera pas
  atteint cette saison** : au mieux 226 si les 6 ligues sont exportées pour ces 3 journées, 121 au rythme actuel. Avec les journées
  15 à 19 manquantes (5 × 36 − 10 = 170 matchs) en plus : 396. La date de la saison suivante n'est pas en base : je ne sais pas.

Cache : même mécanisme que l'étude du 09/12 (pickle passé en argument, une requête à la fois), repris après coupure (chaque
lecture est écrite dans le cache dès qu'elle arrive).

## 1. H1 — Les autres équipes posent-elles un focus défensif, et sur qui ?

**Question.** Pour chaque (équipe qui défend, joueur adverse, match) : le joueur s'écarte-t-il de sa propre production habituelle ?
**Méthode.** Source : `python -I pipelines/etudes/ligue_v5_hypotheses.py h1 <cache> 2000 20261116`. Δpart = part des tirs de son
équipe prise par le joueur dans ce match − sa moyenne dans ses **autres** matchs de la même version (effet fixe joueur ; >= 10 min
dans le match, >= 2 autres matchs). Mêmes écarts pour pts/36, tirs/36 et réussite. Calibration sur nos matchs de ligue où le focus
posé est connu (`silver.bv_match_tactics.defensive_focus`). Rang = rang du joueur dans son équipe selon sa part de tirs de référence.

**Calibration (nos matchs).**

| version | Intense | Lock | Normal | Light | Δpart Intense | Δpart Lock | Δpart Normal | Δpart Light |
|---|---|---|---|---|---|---|---|---|
| v5 ligue (8 matchs) | 5 j-m / 4 matchs | 1 / 1 | 43 / 8 | 7 / 3 | −4,32 | −3,16 | −0,19 | +1,97 |
| v4 ligue (10 matchs) | 11 / 8 | 3 / 3 | 50 / 10 | 12 / 6 | −2,62 | −12,76 | +0,32 | +4,35 |

Détecteur « Δpart <= −s » (IC Wilson) : en v4, meilleur seuil s = 6 → sensibilité 7/14 = 50,0 % [26,8 ; 73,2], fausses alertes
5/50 = 10,0 % [4,3 ; 21,4] ; s = 8 : 28,6 % [11,7 ; 54,6] contre 4,0 % [1,1 ; 13,5]. En v5, 4 matchs seulement avec Intense ou Lock :
**calibration indéterminée (n < 8 matchs)**. Un Intense ne baisse la part du joueur que de ~3 à 4 points en moyenne, moins que le
bruit d'un match (écart-type de Δpart 5,2 à 5,4) : un focus isolé n'est **pas lisible match par match**, seulement en cumul.

**Piège trouvé et corrigé.** Le taux brut d'alerte du meilleur tireur (27,4 % en v4, contre 10 % de fausses alertes) faisait croire à
43 % de focus sur les meilleurs marqueurs. C'est un artefact : le joueur classé 1er sur ses autres matchs régresse vers sa moyenne
(médiane de Δpart du rang 1 : −1,84 en v4, −3,10 en v5) et sa part varie plus. Test retenu : **symétrie autour de la médiane du
rang** (un focus creuse la queue basse ; sans focus, bas ≈ haut).

| version | rang | n j-m / matchs | bas (<= −6) | haut (>= +6) | excès bas − haut (pts) | IC 95 % | verdict |
|---|---|---|---|---|---|---|---|
| v5 ligue | 1 | 220 / 110 | 15,9 % | 15,0 % | +0,9 | [−5,0 ; +8,6] | indéterminé : IC contient 0 |
| v5 ligue | 2 | 220 / 110 | 17,3 % | 17,7 % | −0,5 | [−6,8 ; +6,8] | indéterminé : IC contient 0 |
| v5 ligue | 3+ | 1 304 / 110 | 8,1 % | 11,2 % | −3,1 | [−5,1 ; −1,0] | queue haute plus lourde |
| v4 ligue | 1 | 764 / 382 | 17,7 % | 17,9 % | −0,3 | [−4,2 ; +2,9] | indéterminé : IC contient 0 |
| v4 ligue | 2 | 763 / 382 | 14,0 % | 16,9 % | −2,9 | [−6,6 ; +0,7] | indéterminé : IC contient 0 |
| v4 ligue | 3+ | 5 145 / 382 | 6,7 % | 11,6 % | −4,9 | [−6,2 ; −3,7] | queue haute plus lourde |

**Résultat.**
- **Peu de focus dans la ligue.** Aucun excès de baisses sur les deux meilleurs tireurs, en v5 comme en v4 (mêmes signes). En v4, un
  joueur visé par Intense/Lock produit un excès bas − haut de +0,43 par joueur-match (nos 14 cas ; Normal : −0,04) ; la borne haute
  +2,9 points de l'IC donne **au plus ~6 % des matchs avec un focus Intense/Lock sur le meilleur tireur adverse** (2,9 ÷ 0,47).
  v5 : borne non calculable (calibration sur 4 matchs).
- **Quelques équipes le font (v4, 10-11 matchs chacune)** : test du signe bas contre haut sur les 2 meilleurs tireurs adverses, 6 équipes
  sur 71 à p < 0,05 (3,6 attendues par hasard) ; une seule passe la correction de Bonferroni : **Air Hache** (11 baisses contre
  0 hausse sur 22 joueurs-matchs ; visé : le meilleur tireur 8 fois, le 2e 3 fois ; −13,9 pts/36 et −11,9 points de réussite en
  moyenne sur ces 11 cas). Probables mais non prouvées : DenverNug (9 contre 0), Póvoa Riptide (10 contre 1), BC Rotterdam (12
  contre 3), KK Uola (8 contre 1), Providence Steamrollers (5 contre 0). v5 : **0 équipe sur 71** (3 matchs par équipe : puissance nulle).
- **Niveau** : non identifiable. Lock connu sur 3 matchs (v4) et 1 (v5), < 8 ; Light relève la part (+4,35 en v4) et se confond
  avec la queue haute, plus lourde chez les joueurs de rang 3+ pour une raison que je ne sais pas séparer (Light, redistribution ou
  asymétrie d'une part bornée à 0).
- **Sur quel joueur** : chez Air Hache, le meilleur tireur adverse (8 fois sur 11), postes SG 5, SF 3, PF 3. Dans les 5 autres
  équipes, rang 1 et rang 2 à parts égales (23 contre 21), un seul meneur (PG 1 sur 44).
- **Redistribution** (v4, 209 matchs où le meilleur tireur baisse de >= 6 points, contre les autres) : le 2e tireur ne récupère rien
  (−0,97 [−2,03 ; +0,07], indéterminé), le 3e non plus (+0,52 [−0,40 ; +1,44]) ; les joueurs de rang 4 et plus gagnent chacun
  +1,34 point de part [+1,05 ; +1,62]. Comme presque aucune de ces baisses n'est un focus, c'est la redistribution d'un « mauvais
  match » du meilleur tireur, pas celle d'un focus (association ; parts bornées à 100 %).

**Ce que ça change pour nos fiches.** Pas d'adaptation générale de notre attaque au focus adverse : la ligue n'en pose presque pas
(borne ~6 % des matchs, v4). Exception : **contre Air Hache, attendre un focus sur notre meilleur tireur** (v4 ; à revérifier en v5) ;
DenverNug, Póvoa Riptide, BC Rotterdam, KK Uola et Providence Steamrollers : « focus possible » seulement.

**Limites.** Détecteur fondé sur la part des tirs seule ; le focus adverse posé contre nous n'est pas en base (seul le nôtre l'est).
Calibration v4 sur 8 matchs avec Intense/Lock ; seuil choisi sur ces mêmes données (optimiste). Les tableaux « prévalence » (Rogan-Gladen)
et « sur quel joueur » de la sortie, qui utilisent une fausse alerte commune à tous les rangs, sont biaisés par la régression vers la
moyenne : non retenus. `is_human` (`silver.bv_standings_weekly`) vaut vrai pour les 71 équipes : il ne sépare rien.

## 2. H2 — Les meilleurs joueurs par poste (ligue v5)

**Méthode.** Source : `python -I pipelines/etudes/ligue_v5_hypotheses.py h2 <cache>` (118 matchs complets v5). Poste = poste le plus
fréquent au box. Seuil : **>= 3 matchs et >= 60 minutes** en ligue v5 (497 joueurs qualifiés sur 752). Classement par éval/min
(éval/somme des minutes) ; pts/36 et son rang à côté. Âge, taille et compétences : dernière capture de `silver.bv_club_roster`
(tranches de 20 points pour les autres clubs, date du relevé entre parenthèses ; 232 qualifiés sur 497 ont un relevé, le reste
« inconnues ») et `gold.bv_roster_now` pour nous (valeurs exactes). Descriptif, sans intervalle : **3 matchs par joueur** (60 équipes
sur 72), donc un classement bruité ; le relevé des compétences date souvent des 16-17/11.

Compétences : 2P, 3P, Déf (défense), Pas (passe), Dri (dribble), Reb (rebond), End (endurance), Ath (athlétisme).

### Meneurs (PG) — 93 qualifiés
| rang | joueur | club | matchs | min/match | éval/min | pts/36 (rang) | âge | taille | compétences (relevé) |
|---|---|---|---|---|---|---|---|---|---|
| 1 | Adriano Baldini | Vigolana Basket | 3 | 24,0 | 0,875 | 22,0 (4) | | | inconnues |
| 2 | Márton Gál | Pécs Panthers | 3 | 36,0 | 0,759 | 20,7 (7) | 26 | 186 | 2P 61-80 3P 41-60 Déf 61-80 Pas 61-80 Dri 41-60 Reb 21-40 End 41-60 Ath 41-60 (16/11) |
| 3 | Nicola Basile | Cesena Wave | 3 | 24,0 | 0,694 | 11,0 (47) | | | inconnues |
| 4 | Aldo Corona | Juventus Basket | 3 | 32,0 | 0,688 | 15,0 (20) | 26 | 199 | 2P 41-60 3P 41-60 Déf 61-80 Pas 61-80 Dri 61-80 Reb 41-60 End 41-60 Ath 61-80 (16/11) |
| 5 | Rafael Simões | Águias do Guadiana | 4 | 24,0 | 0,656 | 21,0 (5) | 26 | 192 | 2P 61-80 3P 21-40 Déf 41-60 Pas 61-80 Dri 41-60 Reb 41-60 End 41-60 Ath 41-60 (15/12) |
| 6 | Gianmarco Coppola | DenverNug | 3 | 32,0 | 0,646 | 17,2 (12) | 29 | 191 | 2P 41-60 3P 41-60 Déf 61-80 Pas 61-80 Dri 61-80 Reb 41-60 End 41-60 Ath 41-60 (17/11) |
| 7 | Innocenty Ruciński | Gloria Victis | 3 | 24,0 | 0,625 | 7,0 (71) | | | inconnues |
| 8 | Jeroen Hendrickx | BC Gelrode | 5 | 12,0 | 0,617 | 21,0 (5) | 26 | 197 | 2P 21-40 3P 41-60 Déf 61-80 Pas 41-60 Dri 61-80 Reb 21-40 End 41-60 Ath 61-80 (17/11) |
| 9 | Lukas Brazaitis | AlpaChino | 3 | 24,0 | 0,611 | 10,0 (51) | 28 | 185 | 2P 41-60 3P 41-60 Déf 21-40 Pas 81-99 Dri 61-80 Reb 21-40 End 41-60 Ath 41-60 (17/11) |
| 10 | Lino Castelli | Milano Jazz | 3 | 36,0 | 0,611 | 7,7 (65) | 28 | 192 | 2P 61-80 3P 41-60 Déf 61-80 Pas 61-80 Dri 61-80 Reb 21-40 End 41-60 Ath 41-60 (17/11) |

### Arrières (SG) — 87 qualifiés
| rang | joueur | club | matchs | min/match | éval/min | pts/36 (rang) | âge | taille | compétences (relevé) |
|---|---|---|---|---|---|---|---|---|---|
| 1 | Angelo Bianco | Vigolana Basket | 3 | 24,0 | 0,944 | 36,0 (1) | | | inconnues |
| 2 | Ante Čepić | KK Bedex | 3 | 24,0 | 0,931 | 34,5 (3) | 26 | 198 | 2P 61-80 3P 41-60 Déf 41-60 Pas 41-60 Dri 41-60 Reb 21-40 End 41-60 Ath 61-80 (17/11) |
| 3 | Gabriel Bilić | Papuk Velika | 3 | 24,0 | 0,875 | 30,0 (9) | 26 | 199 | 2P 61-80 3P 41-60 Déf 41-60 Pas 41-60 Dri 41-60 Reb 41-60 End 41-60 Ath 61-80 (16/11) |
| 4 | Dagnis Āboliņš | CBBadaloni | 3 | 22,2 | 0,871 | 26,5 (16) | | | inconnues |
| 5 | Atanas Donchev | Sakar SuperSonics | 3 | 22,9 | 0,859 | 29,9 (10) | 26 | 196 | 2P 41-60 3P 61-80 Déf 61-80 Pas 41-60 Dri 41-60 Reb 41-60 End 41-60 Ath 61-80 (17/11) |
| 6 | Florian Pająk | Gloria Victis | 3 | 24,9 | 0,817 | 33,7 (4) | | | inconnues |
| 7 | Rui Monteiro | Póvoa Riptide | 4 | 24,0 | 0,792 | 31,9 (5) | 26 | 194 | 2P 61-80 3P 61-80 Déf 41-60 Pas 41-60 Dri 41-60 Reb 41-60 End 41-60 Ath 61-80 (02/12) |
| 8 | Rinaldo Guerra | Cesena Wave | 3 | 32,0 | 0,740 | 31,9 (5) | | | inconnues |
| 9 | Jenő Varga | Pécs Panthers | 3 | 34,1 | 0,732 | 29,2 (11) | 26 | 194 | 2P 61-80 3P 61-80 Déf 41-60 Pas 41-60 Dri 41-60 Reb 41-60 End 41-60 Ath 61-80 (16/11) |
| 10 | Simone Guerra | DenverNug | 3 | 28,0 | 0,714 | 30,4 (8) | 26 | 192 | 2P 81-99 3P 41-60 Déf 41-60 Pas 41-60 Dri 41-60 Reb 41-60 End 41-60 Ath 61-80 (17/11) |

### Ailiers (SF) — 102 qualifiés
| rang | joueur | club | matchs | min/match | éval/min | pts/36 (rang) | âge | taille | compétences (relevé) |
|---|---|---|---|---|---|---|---|---|---|
| 1 | Guillaume Lecomte | Air Hache | 3 | 28,0 | 0,988 | 42,0 (1) | 25 | 203 | 2P 81-99 3P 61-80 Déf 21-40 Pas 41-60 Dri 41-60 Reb 21-40 End 41-60 Ath 81-99 (16/11) |
| 2 | Julius Černiauskas | Royal Academy Milano | 3 | 24,0 | 0,944 | 29,0 (8) | | | inconnues |
| 3 | Stanko Kovač | Velički Velikani | 3 | 24,0 | 0,944 | 23,0 (26) | | | inconnues |
| 4 | César Arce | CBBadaloni | 3 | 24,0 | 0,931 | 32,0 (5) | | | inconnues |
| 5 | Mattia Santoro | Potenza Brigands | 3 | 24,0 | 0,903 | 24,5 (18) | | | inconnues |
| 6 | Eduardo Castro | Póvoa Riptide | 4 | 24,0 | 0,896 | 31,9 (6) | 28 | 202 | 2P 61-80 3P 21-40 Déf 61-80 Pas 41-60 Dri 41-60 Reb 21-40 End 41-60 Ath 41-60 (02/12) |
| 7 | Enrico Amato | Vigolana Basket | 3 | 24,0 | 0,875 | 38,0 (2) | | | inconnues |
| 8 | Holger Schneider | KK Bedex | 3 | 24,0 | 0,861 | 31,5 (7) | 26 | 201 | 2P 61-80 3P 41-60 Déf 41-60 Pas 21-40 Dri 41-60 Reb 41-60 End 41-60 Ath 61-80 (17/11) |
| 9 | Žydrūnas Sakalauskas | Žirmūnai | 4 | 24,0 | 0,854 | 32,2 (4) | 26 | 198 | 2P 81-99 3P 41-60 Déf 41-60 Pas 21-40 Dri 41-60 Reb 41-60 End 41-60 Ath 61-80 (16/11) |
| 10 | Emil Perić | KK Bedex | 3 | 24,0 | 0,833 | 23,5 (23) | 26 | 199 | 2P 41-60 3P 41-60 Déf 61-80 Pas 41-60 Dri 21-40 Reb 41-60 End 41-60 Ath 61-80 (17/11) |

### Ailiers forts (PF) — 102 qualifiés
| rang | joueur | club | matchs | min/match | éval/min | pts/36 (rang) | âge | taille | compétences (relevé) |
|---|---|---|---|---|---|---|---|---|---|
| 1 | Amadeo Cattaneo | Milano Jazz | 3 | 36,0 | 1,083 | 26,7 (8) | 26 | 201 | 2P 61-80 3P 41-60 Déf 61-80 Pas 41-60 Dri 21-40 Reb 61-80 End 41-60 Ath 61-80 (17/11) |
| 2 | **Léo Lefebvre (nous)** | Chomelix Cow | 8 | 36,0 | 0,969 | 28,0 (4) | 29 | 209 | 2P 75 3P 54 Déf 65,5 Pas 51 Dri 54 Reb 73,9 End 58 Ath 63,3 (15/12) |
| 3 | Ödön Mészáros | Pécs Panthers | 3 | 36,0 | 0,963 | 23,3 (17) | 29 | 204 | 2P 61-80 3P 41-60 Déf 61-80 Pas 41-60 Dri 41-60 Reb 61-80 End 41-60 Ath 61-80 (16/11) |
| 4 | Maël Aubert | Gin Team of Sassenage | 3 | 32,0 | 0,927 | 27,8 (7) | | | inconnues |
| 5 | Grant Booth | Papuk Velika | 3 | 28,0 | 0,893 | 18,0 (36) | 26 | 203 | 2P 41-60 3P 41-60 Déf 61-80 Pas 41-60 Dri 41-60 Reb 61-80 End 41-60 Ath 41-60 (16/11) |
| 6 | Maciej Mikołajczyk | Dzikie Węże | 3 | 32,6 | 0,878 | 29,4 (1) | | | inconnues |
| 7 | Stanimir Stefanov | Sakar SuperSonics | 3 | 28,0 | 0,821 | 24,4 (14) | 25 | 205 | 2P 61-80 3P 41-60 Déf 61-80 Pas 41-60 Dri 41-60 Reb 61-80 End 41-60 Ath 41-60 (17/11) |
| 8 | Borislav Bošković | Palermo Knicks | 3 | 31,7 | 0,800 | 21,2 (21) | | | inconnues |
| 9 | Livio Calabrese | Vigolana Basket | 3 | 24,0 | 0,792 | 29,0 (2) | | | inconnues |
| 10 | Eugenio Bernal | The Answers | 3 | 30,8 | 0,790 | 24,5 (13) | | | inconnues |

### Pivots (C) — 113 qualifiés
| rang | joueur | club | matchs | min/match | éval/min | pts/36 (rang) | âge | taille | compétences (relevé) |
|---|---|---|---|---|---|---|---|---|---|
| 1 | Carlo Romani | Bergamo Timberwolves | 3 | 24,2 | 1,006 | 15,9 (22) | | | inconnues |
| 2 | Said Camara | Bergamo Timberwolves | 3 | 23,8 | 0,938 | 23,7 (1) | | | inconnues |
| 3 | Maciej Jasiński | Bratrstwo Wlkodlaka | 3 | 20,0 | 0,833 | 15,0 (28) | 26 | 221 | 2P 41-60 3P 41-60 Déf 81-99 Pas 41-60 Dri 21-40 Reb 81-99 End 41-60 Ath 41-60 (17/11) |
| 4 | Mathieu Bonnet | Ballon Basket | 3 | 24,0 | 0,806 | 20,0 (13) | 25 | 216 | 2P 61-80 3P 21-40 Déf 21-40 Pas 41-60 Dri 41-60 Reb 41-60 End 41-60 Ath 41-60 (16/11) |
| 5 | Mário Ferreira | Águias do Guadiana | 4 | 25,2 | 0,792 | 15,0 (32) | 23 | 215 | 2P 41-60 3P 41-60 Déf 41-60 Pas 41-60 Dri 41-60 Reb 81-99 End 41-60 Ath 41-60 (15/12) |
| 6 | Florian Martin | Gin Team of Sassenage | 3 | 32,0 | 0,792 | 12,8 (50) | | | inconnues |
| 7 | Hiroshi Pan | Østerbro Nord Goldeneyes | 3 | 24,7 | 0,782 | 16,5 (20) | 26 | 218 | 2P 41-60 3P 41-60 Déf 61-80 Pas 41-60 Dri 41-60 Reb 81-99 End 41-60 Ath 41-60 (16/11) |
| 8 | Ciro Colonna | Royal Academy Milano | 3 | 24,0 | 0,778 | 13,5 (44) | | | inconnues |
| 9 | Gianni Greco | Naked Spartans | 4 | 30,4 | 0,774 | 21,3 (7) | | | inconnues |
| 10 | Ettore Genovese | DenverNug | 3 | 24,4 | 0,765 | 13,3 (46) | 28 | 218 | 2P 41-60 3P 41-60 Déf 61-80 Pas 41-60 Dri 41-60 Reb 61-80 End 41-60 Ath 41-60 (17/11) |

### Profil médian des 10 % meilleurs (éval/min) contre nos joueurs
Compétences des autres : médiane des milieux de tranche (61-80 → 70,5, arrondie à 70), sur les seuls joueurs relevés (4 à 8 sur
9 à 13) ; les nôtres : valeurs exactes arrondies à l'unité.

| poste (top 10 %) | éval/min | pts/36 | tirs/36 | % tirs à 3 | passes/36 | rebonds/36 | fautes/36 | min/match | âge | taille | compétences médianes |
|---|---|---|---|---|---|---|---|---|---|---|---|
| PG (13) | 0,62 | 17,3 | 9,8 | 9,1 | 9,3 | 1,8 | 2,0 | 24,0 | 26 | 192 | 2P 50 3P 50 Déf 70 Pas 70 Dri 70 Reb 40 End 50 Ath 50 |
| Naël Boyer | 0,35 (rang 55/93) | 13,7 | 9,0 | 25,9 | 2,0 | 1,0 | 1,3 | 18,0 | 20 | 193 | 2P 51 3P 48 Déf 46 Pas 55 Dri 60 Reb 42 End 48 Ath 35 |
| Oscar Richard | 0,34 (58/93) | 7,0 | 5,3 | 21,6 | 6,7 | 0,6 | 2,0 | 31,5 | 25 | 191 | 2P 52 3P 47 Déf 47 Pas 70 Dri 78 Reb 37 End 57 Ath 58 |
| SG (9) | 0,86 | 31,9 | 18,5 | 41,8 | 3,5 | 3,4 | 4,5 | 24,0 | 26 | 196 | 2P 70 3P 70 Déf 50 Pas 50 Dri 50 Reb 50 End 50 Ath 70 |
| Thibault Bonnet | 0,36 (59/87) | 22,9 | 17,1 | 78,4 | 2,3 | 1,4 | 2,1 | 37,7 | 26 | 191 | 2P 78 3P 72 Déf 47 Pas 40 Dri 36 Reb 32 End 53 Ath 45 |
| SF (11) | 0,90 | 31,9 | 19,9 | 7,6 | 2,0 | 6,8 | 2,0 | 24,0 | 26 | 201 | 2P 70 3P 50 Déf 50 Pas 50 Dri 50 Reb 50 End 50 Ath 70 |
| Hadrien Gimenez | 0,66 (22/102) | 20,0 | 11,3 | 34,9 | 2,9 | 6,4 | 2,4 | 39,2 | 26 | 197 | 2P 64 3P 58 Déf 75 Pas 51 Dri 53 Reb 46 End 53 Ath 72 |
| Étienne Bourdon | 0,19 (96/102) | 10,3 | 11,6 | 42,6 | 3,2 | 1,9 | 3,2 | 28,0 | 16 | 191 | 2P 57 3P 54 Déf 55 Pas 47 Dri 52 Reb 48 End 55 Ath 53 |
| PF (11) | 0,88 | 24,6 | 16,4 | 11,6 | 1,1 | 12,6 | 2,0 | 31,7 | 26 | 204 | 2P 70 3P 50 Déf 70 Pas 50 Dri 50 Reb 70 End 50 Ath 63 |
| **Léo Lefebvre** | **0,97 (2/102)** | 28,0 | 20,3 | 3,7 | 1,1 | 16,9 | 2,0 | 36,0 | 29 | 209 | 2P 75 3P 54 Déf 66 Pas 51 Dri 54 Reb 74 End 58 Ath 63 |
| Noé Legrand | 0,65 (27/102) | 20,0 | 12,8 | 1,9 | 2,0 | 9,1 | 3,0 | 24,3 | 23 | 207 | 2P 65 3P 40 Déf 52 Pas 38 Dri 39 Reb 62 End 60 Ath 40 |
| C (13) | 0,78 | 15,9 | 12,1 | 6,1 | 1,1 | 16,0 | 3,0 | 24,2 | 26 | 218 | 2P 50 3P 50 Déf 70 Pas 50 Dri 50 Reb 90 End 50 Ath 50 |
| Armand Fournier | 0,54 (59/113) | 9,3 | 10,3 | 13,9 | 2,2 | 16,0 | 2,5 | 28,5 | 28 | 210 | 2P 45 3P 50 Déf 58 Pas 46 Dri 49 Reb 64 End 59 Ath 49 |
| Maël Bernard | 0,46 (79/113) | 12,6 | 13,4 | 11,9 | 0,4 | 13,6 | 3,6 | 22,5 | 18 | 210 | 2P 41 3P 34 Déf 52 Pas 44 Dri 51 Reb 72 End 35 Ath 61 |

Non qualifiés : Sacha Leclerc (SG) et Nolan Baron (PG), 1 match et 12 min chacun en ligue v5.

**Ce que ça dit.**
- Un seul de nos joueurs est dans un top 10 : **Léo Lefebvre, 2e ailier fort sur 102** (0,969 éval/min, au-dessus de la médiane du
  top 10 % : +0,090). Gimenez est 22e ailier sur 102 ; tous les autres sont dans la moitié basse de leur poste.
- **Les meilleurs jouent ~24 min par match** (médiane du top 10 % : 24,0 min à 4 postes sur 5, 31,7 en PF), nos titulaires 31 à 39
  (Bonnet 37,7, Gimenez 39,2) : association cohérente avec l'étude du 09/12 (concentration des minutes associée à une marge plus
  faible, B2) ; à 3 matchs par joueur, rien de plus.
- **Nos arrières tirent beaucoup plus à 3 points que les meilleurs** : Bonnet 78,4 % de ses tirs (top 10 % SG : 41,8 %), Gimenez
  34,9 % (top 10 % SF : 7,6 %), Boyer 25,9 % (PG : 9,1 %). Le top 10 % des ailiers et des meneurs tire à 2 points.
- **Meneurs** : le top 10 % passe 9,3 fois /36 ; Boyer 2,0, Richard 6,7. Défense des meneurs du top : 61-80, la nôtre 46-47.
- **Pivots** : le top 10 % a Reb 81-99 (médiane relevée), nos deux pivots 64 et 72, et sont plus petits (210 contre 218 cm).

**Limites.** Classement sur 3 matchs pour 60 équipes sur 72 ; compétences des autres en tranches de 20 points et souvent relevées
avant le v5 (16-17/11) ; âge de ces relevés. Éval/min dépend des minutes et des réglages (rôle, focus) : association, pas valeur
intrinsèque.

## 3. H3 à H6 — Les réglages par joueur des autres équipes (focus offensif, rôle, focus de tir, agressivité)

**Méthode.** Source : `python -I pipelines/etudes/ligue_v5_hypotheses.py h3 <cache> 2000 20261116`.
1. **Calibration** sur nos joueurs-matchs dont les consignes sont connues (`silver.bv_match_tactics.player_directives`, crans API 0 à 4,
   écran = cran + 1) et le box du même match (>= 10 min) : régression intra-joueur (effet fixe joueur) de chaque signature sur les
   **4 crans ensemble**, IC bootstrap par grappes de matchs. Amicaux : 51 avec consignes, dont les 6 du 29/11 au 04/12 exclus (v5 ou
   v6 non prouvé) → 45 (les 39 utilisables de l'étude du 15/12, moins ces 6, plus 12 joués avant le 24/10).
2. **Bruit** : écart-type entre joueurs de la ligue de même poste et même force (tercile d'éval/min dans le poste, >= 3 matchs),
   corrigé du bruit de match ; il contient aussi les réglages des autres, donc c'est une borne haute.
3. **Inversion** pour chaque joueur de la ligue : probabilité de chaque cran, a priori uniforme, y ~ N(médiane de sa case + β (cran − 2),
   bruit² + bruit de match / n). **Hypothèses** : le joueur médian de sa case est au cran par défaut 2 ; la signature mesurée en
   amical v5 vaut en ligue v5 (même moteur, « Engine v5 … activated in all competitions ») ; calibration retenue = celle de la même
   version dont β est établi, avec le plus de matchs.

**Calibration : effet d'un cran** (estimé [IC 95 %] ; « ind. » = IC contient 0 ou < 8 matchs)

| réglage | signature | v5 amical (25 matchs, 220 j-m) | v5 ligue (8 matchs, 66 j-m) | v4 ligue (10 matchs, 89 j-m) | v4 amical (14 matchs, 126 j-m) |
|---|---|---|---|---|---|
| **focus de tir** | part des tirs à 3 pts (points de %) | **+16,40 [+12,40 ; +19,72]** | **+15,66 [+8,58 ; +20,87]** | **+14,73 [+8,04 ; +18,78]** | +17,91 ind. |
| **rôle** (passeur → scoreur) | part des tirs de l'équipe | **+6,35 [+2,80 ; +10,66]** | **+4,09 [+3,35 ; +5,15]** | **+7,09 [+1,89 ; +12,63]** | +2,40 ind. |
| rôle | tirs /36 | **+3,88 [+0,70 ; +7,41]** | **+3,64 [+3,04 ; +6,33]** | **+6,78 [+1,09 ; +13,97]** | +3,51 ind. |
| rôle | passes /36 | −0,43 ind. | **−1,25 [−2,16 ; −0,48]** | +2,37 ind. | −0,30 ind. |
| **agressivité** | fautes /36 | **+0,36 [+0,05 ; +0,53]** | +0,30 ind. | −0,11 ind. | **+0,31 [+0,08 ; +0,50]** |
| agressivité | lancers francs tentés /36 (les siens) | +0,10 ind. | +0,02 ind. | +0,11 ind. | −0,08 ind. |
| **focus offensif** | part des tirs de l'équipe | +0,49 ind. | +1,83 ind. | −1,66 ind. | −4,09 ind. |
| focus offensif | passes /36 | +0,28 ind. | **+0,73 [+0,12 ; +1,46]** | −0,59 ind. | −0,84 ind. |

Colinéarité (corrélation intra-joueur des crans) : focus offensif et rôle **0,88** en v5 amical, 0,55 en v4 ligue, 0,24 en v5 ligue :
nous les avons presque toujours changés ensemble. Les tests sont nombreux (6 signatures × 4 crans × 7 groupes) : une association
isolée peut être un faux positif ; les lignes en gras se répètent d'une version ou d'une compétition à l'autre.

**Lecture.**
- **Focus de tir : signature nette et stable** (+15 à +16 points de tirs à 3 par cran, mêmes signes en v5 amical, v5 ligue, v4 ligue).
- **Rôle : c'est lui qui déplace les tirs** (+4 à +7 points de part par cran, +3,6 à +6,8 tirs /36) ; en ligue v5 il coupe aussi les
  passes (−1,25 /36).
- **Focus offensif : aucun effet propre établi** sur la part des tirs (4 versions, IC contenant 0) ; seule association : +0,73 passe /36
  en v5 ligue. Indéterminé, d'abord parce qu'il a bougé avec le rôle.
- **Agressivité : +0,3 à +0,36 faute /36 par cran** (v5 et v4 amical) ; au niveau équipe, **+2,73 fautes par match par cran moyen
  [+0,49 ; +3,84]** (v5 amical, 25 matchs ; v4 amical +2,01 [+0,06 ; +3,18]), soit l'ordre de grandeur de 5 joueurs × 0,36 × 48/36.
  Aucun effet sur les lancers francs que le joueur obtient. En ligue, nos crans n'ont presque pas varié (2,0 à 2,5 en v5) : indéterminé.

**Inversion sur la ligue** (joueurs à >= 3 matchs ; « identifiable » = un cran à P >= 0,8 ; « haut » = P(cran >= 3) >= 0,8 ;
« bas » = P(cran <= 1) >= 0,8)

| version | réglage | signature | calibration | β par cran | bruit (entre joueurs / avec bruit de match) | 4β ÷ bruit | joueurs | cran précis | haut | bas |
|---|---|---|---|---|---|---|---|---|---|---|
| v5 ligue | focus de tir | % tirs à 3 | v5 amical | +16,40 | 15,5 / 16,8 | 3,9 | 560 | 4 | **65 (11,6 %)** | **42 (7,5 %)** |
| v5 ligue | rôle | passes /36 | v5 ligue | −1,25 | 1,0 / 1,4 | 3,7 | 568 | 14 | 35 (6,2 %) | 36 (6,3 %) |
| v5 ligue | rôle | tirs /36 | v5 amical | +3,88 | 2,7 / 3,4 | 4,6 | 568 | 4 | 55 (9,7 %) | 46 (8,1 %) |
| v5 ligue | agressivité | fautes /36 | v5 amical | +0,36 | 0,0 / 0,9 | 1,6 | 568 | 50 | 53 (9,3 %) | 73 (12,9 %) |
| v5 ligue | focus offensif | part des tirs | — | β non établi | 4,5 / 4,8 | — | 568 | **non identifiable** | — | — |
| v4 ligue | focus de tir | % tirs à 3 | v4 ligue | +14,73 | 15,6 / 16,4 | 3,6 | 727 | 2 | 79 (10,9 %) | 59 (8,1 %) |
| v4 ligue | rôle | tirs /36 | v4 ligue | +6,78 | 2,1 / 2,6 | 10,4 | 731 | 392 (surtout « cran 2 ») | 24 (3,3 %) | 30 (4,1 %) |
| v4 ligue | agressivité | fautes /36 | v4 amical | +0,31 | 0,0 / 0,6 | 2,1 | 731 | 17 | 31 (4,2 %) | 83 (11,4 %) |
| v4 ligue | focus offensif | part des tirs | — | β non établi | 3,8 / 4,1 | — | 731 | **non identifiable** | — | — |

En clair : **focus de tir identifiable pour 107 joueurs sur 560 en v5** (65 haut + 42 bas ; 138 sur 727 en v4), le cran exact pour
4 seulement ; **rôle** pour ~70 à 100 joueurs sur 568 selon la signature ; **agressivité** pour 126 sur 568 (53 haut, 73 bas), avec un
bruit de match qui domine (aucune variance entre joueurs au-delà du bruit) ; **focus offensif : 0**. Le reste de la ligue est
compatible avec le cran par défaut ou indiscernable.

**Équipes « tout à 3 points » ou « tout agressif ».**
- Par joueurs : une seule équipe a la moitié de ses joueurs évalués « haut » en focus de tir — **BC Gelrode** (3 sur 6, v5) ; en v4,
  C.B.Granada (4 sur 7). Aucune équipe n'a la moitié de ses joueurs « haut » en agressivité (max 4 joueurs, v5 et v4).
- Par équipe : part des tirs à 3 — médiane 24,9 % en v5 (29,4 % en v4), maximum 46,7 % ; >= 45 % (près du plafond ~50 % du manuel
  [M§6.3]) : 1 équipe sur 72 en v5 (Cesena Wave 46,7 %, 3 matchs, indicatif), **7 sur 72 en v4** (BC Gelrode 46,8 %, KK Glen Johnson
  46,6 %, Nervi Skurtles 46,3 %, Velički Velikani 45,8 %, Wrzos Zmigrod 45,5 %, …). BC Gelrode et Nervi Skurtles restent à 43,0 % en
  v5 (5 et 3 matchs) : mêmes équipes.
- Fautes par match : médiane 17,7 en v5 (17,2 en v4). Un cran d'agressivité de toute l'équipe ≈ +2,7 fautes : au-dessus de ~20,4 en
  v5 — Nhegas All Stars 22,7, Bergamo Timberwolves 22,0, Águias do Guadiana 21,8, Ballon Basket 21,0, Žirmūnai 21,0 (3-4 matchs,
  indicatif) ; en v4 (11 matchs) Ballon Basket 21,8, Astur Hoops 20,9, Águias do Guadiana 20,5. **Ballon Basket et Águias do
  Guadiana sont en tête dans les deux versions** : « agressives probables ».
- **Ce que ça rapporte** : +1 faute de l'équipe ↔ **+1,54 lancer franc tenté par l'adversaire [+1,40 ; +1,68]** (v5, 118 matchs ;
  v4 +1,69 [+1,61 ; +1,76], 393 matchs). Une équipe jouée un cran plus agressif donne ~+4 lancers francs à l'adversaire par match.

**Ce que ça change pour nos fiches.**
- Contre **BC Gelrode, Nervi Skurtles, Cesena Wave** (et les 7 équipes à >= 45 % en v4) : leurs tireurs à 3 sont identifiés ;
  zone de focus **Perimeter** sur les joueurs « haut » en focus de tir (le skill tactique : Perimeter −3 % de réussite à 3).
- Contre **Ballon Basket, Águias do Guadiana** : attendre ~+4 lancers francs pour nous ; à exploiter en gardant nos meilleurs
  tireurs de lancers francs sur le terrain (hypothèse : l'effet de l'agressivité adverse sur notre réussite au tir n'est pas mesuré ici).
- Pour **nos** réglages : pour donner plus de tirs à un joueur, c'est le **rôle** qui agit (+4 à +7 points de part par cran) ; le focus
  offensif n'a aucun effet mesuré seul. Le focus de tir règle la part de tirs à 3 (+16 points par cran) sans changer le volume.

**Limites.** Inversion fondée sur des hypothèses (cran 2 médian, transfert amical → ligue) ; 3 matchs par joueur en v5 ; compétences
des autres inconnues pour la moitié des joueurs, donc un tireur à 3 « par compétence » et un tireur à 3 « par réglage » se confondent
(le bruit entre joueurs l'absorbe en partie, d'où peu de joueurs classés). L'agressivité individuelle se lit mal (σ de match 0,6 à
0,9 faute /36 pour un effet de 0,36 par cran).

## 5. Ce qui manque pour aller plus loin

- **Pour comprendre le Match Engine, j'ai besoin de : exporte les pages de match (period-box et play-by-play) des autres équipes des 6
  ligues pour les journées 15 à 22, parce que `silver.bv_matches` n'a que 10 matchs v5 depuis le 05/12** (6 de notre ligue le 05/12,
  puis notre match seul ; `silver.bv_fixtures` donne ces matchs finis). Ces pages arrivaient par `silver.bv_fixture_api`
  (`/fixtures/<id>/period-box` et `/play-by-play`) ; je ne sais pas si le jeu sert encore celles des journées 15 à 19. Avec elles :
  396 matchs v5 au 21/12 et ~6 matchs par équipe au lieu de 3, ce qui rendrait H1 (par équipe) et H2 bien plus fiables.
- **Pour comprendre le Match Engine, j'ai besoin de : exporte les compétences des clubs adverses (page club), parce que
  `silver.bv_club_roster` n'a un relevé que pour 232 des 497 joueurs qualifiés en v5**, souvent du 16-17/11 : sans elles, un tireur à
  3 « par compétence » et « par réglage » se confondent (H3).
- **Hypothèse à préciser (H5)** : le focus offensif n'a jamais bougé seul (corrélation 0,88 avec le rôle en v5 amical). Des amicaux
  où seul le focus offensif change d'un cran, rôle et tir constants, permettraient de mesurer son effet propre ; même chose pour
  l'agressivité (nos crans de ligue v5 n'ont varié que de 2,0 à 2,5).
- **Hypothèse à préciser (H1)** : le niveau (Intense ou Lock) demande au moins 8 matchs de ligue avec un Lock connu de notre part ;
  nous en avons 3 en v4 et 1 en v5. Le focus posé **contre nous** n'est pas exporté par le jeu (seul le nôtre l'est) : je ne sais pas
  s'il existe une page qui le montre.

## Sources (exécutées le 15/12 au soir, une requête à la fois, hors créneau 10:25-11:15)
- `python -I pipelines/etudes/ligue_v5_hypotheses.py lire <cache>` (37 requêtes au total : matchs, tactiques, box par paquets de 40,
  play-by-play par paquets de 40, effectifs, classement, calendrier, notre équipe, notre effectif).
- `… perimetre <cache>` (point 0), `… h1 <cache> 2000 20261116` (H1), `… h2 <cache>` (H2), `… h3 <cache> 2000 20261116` (H3 à H6).
- `python -I pipelines/sql.py` : inventaire des colonnes (`information_schema`), comptes par journée de `silver.bv_matches` et
  `silver.bv_fixtures`, endpoints de `silver.bv_fixture_api`.
- Tests : `python -I pipelines/etudes/test_ligue_v5_hypotheses.py` (8 tests).

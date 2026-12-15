# BasketVibe — Match Engine : matchs de ligue des 6 ligues, six hypothèses de l'utilisateur (v5, réplication v4)

Étude écrite le 15/12/2026 au soir (heure de Paris), datée du 16/12 à la demande. Base en lecture seule, une requête à la fois
(36 requêtes, mises en cache : `python -I pipelines/etudes/ligue_v5_hypotheses.py lire <cache>`). Méthode :
`.claude/agents/data-scientist.md` (graine 20261116, 2 000 tirages, bootstrap par grappes de matchs, un résultat par version du
moteur via `groupe()` = `docs/attentes/moteur-versions.yaml` : ligue v4 du 27/10 au 26/11, v5 depuis le 27/11, première journée
v5 le 28/11). Ce sont des **associations, pas des causes**. Tests : `pipelines/etudes/test_ligue_v5_hypotheses.py`.

<!-- RÉSUMÉ -->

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
  équipes, rang 1 et rang 2 à parts égales (23 contre 21), un seul meneur (PG 1 sur 46).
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

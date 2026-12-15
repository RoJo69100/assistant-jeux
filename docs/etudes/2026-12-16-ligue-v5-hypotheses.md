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

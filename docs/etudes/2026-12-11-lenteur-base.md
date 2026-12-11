# Lenteur et plantage de la base — 11/12/2026

Demande de l'utilisateur (11/12) : « je navigue sur Hockey Nation et boum la base plante ». Projet Supabase `smkariminvfityondmmc`, plan Free (500 Mo).
Mesures de la phase 0 : 11/12 entre 14:52 et 15:20 (heure de Paris), connecteur Supabase, une requête à la fois, `pg_sleep(2)` entre deux mesures, plafond 55 s.
**Seule écriture de la phase 0 : job `rafraichir-vues` (jobid 1) désactivé le 11/12 à 14:53:16 (Paris)**, condition d'urgence remplie (voir 0.2-0.3).

## Verdicts

| Hypothèse | Requête | Chiffre | Verdict |
|---|---|---|---|
| H1a : toute page nouvelle, quel que soit le jeu, lance un rafraîchissement complet | `cron.job_run_details` (jobs 1, 2, > 60 s) × pages `raw_pages.inserted_at` entre deux lancements | 52 lancements de plus de 60 s en 72 h (50 de 486 à 904 s, 2 échecs de démarrage de 63 et 84 s) ; 25 lancés après des pages **de Hockey Nation seules** (dont l'échec de 84 s) (ex. 09/12 10:00, 1 page HN → 534 s ; 11/12 13:00, 12 pages HN → 547 s) | **prouvée** |
| H1b : Hockey Nation n'alimente pas ces vues | dépendances récursives des 8 vues matérialisées jusqu'à `bronze.raw_pages` | `silver.hn_api` (captures **api** de hockeynation) alimente `core.standing`, `core.player_daily`, `gold.match_objective`, `gold.daily_alerts`, `gold.bv_matchs_autres` | **réfutée** : HN alimente 5 vues sur 8 ; ses captures **dom** n'en alimentent aucune |
| H1c : les lenteurs et plantages coïncident avec ces rafraîchissements | idem + journaux | 09/12 : 30 rafraîchissements, 271 min de calcul (45 % de 09:20-21:20) ; 10/12 10:40:23 « server restarted » à la fin d'un rafraîchissement de 623 s lancé à 10:30, puis 37 échecs (« job startup timeout », 2 coupures à 15 min) jusqu'à 13:55 | **coïncidence prouvée ; causalité non prouvée** (aucun journal de mémoire conservé : les journaux Free ne remontent qu'à ≈ 24 h) |
| H2 : après 5xx / délai / coupure, les userscripts renvoient le même gros paquet depuis chaque onglet | lecture de `userscripts/core.js` (`flush`, `busy`) ; journaux edge 24 h | code : le paquet n'est divisé que sur 4xx (hors 401/403), `busy` est propre à l'onglet. Journaux : 24 appels `ingest_raw_pages`, **tous 200**, 896 Ko et 3,18 s au plus | **prouvée dans le code ; effet non observé** sur les 24 h de journaux disponibles (le 10/12 10:40 est hors de la fenêtre) |
| H3 : des captures DOM n'ont aucun lecteur | `core.page_reader`, `pg_get_viewdef` des vues qui lisent `raw_pages`, grep `pipelines/` | hockeynation dom : aucun lecteur (`silver.hn_api` filtre `source = 'api'`, aucune ligne hockeynation `dom:` dans `core.page_reader`) ; 0,65 Mo sur 30 j pour `game_id`, < 0,04 Mo pour les autres | **prouvée pour hockeynation**, gain ≈ 0,025 Mo/jour |
| H4a : la base approche de la limite (+5,4 Mo/jour) | `pg_database_size`, `gold.base_taille_jour` | 343,96 Mo (68,8 % de 500) ; 364,3 le 04/12 → 338,3 le 05/12 (remplacement de l'index Discord, `sql/bronze/007`, `008`) → 343,8 le 11/12 : **+0,9 Mo/jour** sur 6 jours | **réfutée** au rythme actuel (≈ 173 jours de marge) |
| H4b : l'historique Discord HN n'est lu par aucune vue au-delà de 30 jours | lecteurs de `bronze.discord_messages` (pg_depend + définitions) | `silver.hn_trade_chat` : `game = 'hockeynation'`, `#trade`, 30 jours ; `silver.bv_discord_messages` : `basketvibe` seul ; `gold.base_taille` : comptes. 155 938 messages HN de plus de 35 jours, 54,2 Mo de lignes | **prouvée** |

## 0.1 Taille

`pg_database_size` = **343,96 Mo** (68,8 % de 500 Mo). Relevé quotidien `gold.base_taille_jour` : 01/12 346,5 · 02/12 357,2 · 03/12 361,0 · 04/12 364,3 · 05/12 338,3 · 06-09/12 338,4 · 10/12 342,4 · 11/12 343,8.

| Relation | Total Mo | Table | Index | TOAST |
|---|---|---|---|---|
| bronze.raw_pages | 183,92 | 14,88 | 9,10 | 159,91 |
| bronze.discord_messages | 91,63 | 69,73 | 21,82 | 0,02 |
| public.dugout_matches | 24,35 | 23,59 | 0,72 | 0,01 |
| core.page_meta | 7,21 | 6,24 | 0,68 | 0,26 |
| kb.claim | 5,72 | 3,06 | 2,60 | 0,02 |
| pg_catalog.pg_rewrite | 3,84 | 0,23 | 0,07 | 3,51 |
| pg_catalog.pg_attribute | 3,39 | 2,01 | 1,35 | 0,00 |
| core.player_daily | 2,94 | 2,55 | 0,35 | 0,01 |

Index de `discord_messages` : `discord_messages_cle_md5` 10,55 Mo, `discord_messages_game_time` 7,25, `discord_messages_pkey` 4,02 (l'index unique de 37,7 Mo du 04/12 n'existe plus).

## 0.2 Jobs et rafraîchissements (72 h, heure de Paris)

`cron.job` : 1 `rafraichir-vues` `*/10 * * * *` (`set statement_timeout = '15min'; select * from core.rafraichir_vues(false)`) ; 2 `rafraichir-demande` `* * * * *` (`… core.rafraichir_si_demande()`) ; 3 `purge-cron` 03:17 ; 9 `releve-taille-base` 02:07.
`core.rafraichi_etat` : last_page_id 103190, debut_a 11/12 13:20:00, rafraichi_a 13:28:52, durée 532,5 s, demande_a 09/12 18:37.

| Jour | Lancements > 60 s | Durée moyenne | Minutes de calcul | Échecs (tous) |
|---|---|---|---|---|
| 09/12 | 30 | 542 s | 271 | 0 |
| 10/12 | 20 | 528 s | 176 | 37 |
| 11/12 (jusqu'à 14:53) | 2 | 540 s | 18 | 0 |

Le 10/12 compte dans ses 20 lancements deux « job startup timeout » de 63 et 84 s. Échecs du 10/12 : 10:40:23 « server restarted » ; 12:00 et 13:40 coupure à 15 min (« canceling statement due to statement timeout ») ; 34 « job startup timeout » entre 10:45 et 13:55. Les durées réussies (486-652 s) dépassent les 457 s du 03/12.

## 0.3 Pages et rafraîchissements heure par heure (72 h)

Jeux des pages insérées entre le lancement précédent et chaque lancement de plus de 60 s :

| Lancement | Durée | Pages arrivées avant |
|---|---|---|
| 09/12 10:00 | 534 s | hockeynation 1 |
| 09/12 10:10 | 563 s | hockeynation 1 |
| 09/12 11:00 / 12:00 / 12:10 / 13:00 / 13:10 / 14:00 / 15:00 / 16:00 | 510-652 s | hockeynation 1 chacun |
| 09/12 14:10 / 15:10 | 600 / 579 s | hockeynation 2 |
| 09/12 21:10 | 542 s | hockeynation 2 |
| 10/12 10:30 | 623 s | hockeynation 1 (fin à 10:40:23 = « server restarted ») |
| 10/12 13:20 / 13:30 / 13:40 | 522 / 505 / 904 s (coupé) | hockeynation 1, 1, 2 |
| 10/12 15:00 / 16:30 / 19:10 / 19:50 | 518-553 s | hockeynation 3, 1, 6, 2 |
| 10/12 23:30 / 23:50 | 513 s | hockeynation 11, 2 |
| 11/12 13:00 | 547 s | hockeynation 12 |
| autres | 486-623 s | basketvibe seul ou les deux |

Pages par heure (extrait) : 09/12 18h basketvibe 33, hockeynation 166 ; 09/12 13h-15h hockeynation 2-3 par heure et 2 rafraîchissements par heure (≈ 18 min de calcul par heure). Liste complète : requête de la section « Requête de suivi ».

## 0.4 Charge d'ingestion (7 jours)

| Jeu | Source | Lignes | Mo (payload) |
|---|---|---|---|
| basketvibe | api | 396 | 1,94 |
| basketvibe | dom | 101 | 0,42 |
| hockeynation | api | 269 | 1,44 |
| hockeynation | dom | 122 | 0,20 |
| total | | 888 | 4,00 |

Premiers page_types : hockeynation api game_id 41 lignes 0,95 Mo · basketvibe api match 66 / 0,46 · friendly 60 / 0,40 · standings 89 / 0,32 · basketvibe dom match 25 / 0,16 · hockeynation dom game_id 37 / 0,07.
Hockey Nation, 5 fenêtres de 10 min les plus chargées : 09/12 18:40 146 lignes 1,216 Mo (65 instants d'insertion distincts) · 09/12 09:00 81 / 0,161 · 09/12 20:20 54 / 0,074 · 09/12 18:30 20 / 0,028 · 10/12 09:50 15 / 0,047.
Contenu volatil : sur 644 clés (jeu, page_type, source_url, jour), 92 recapturées dans la journée, toutes avec un `payload_sha256` différent (331 lignes, 1,05 Mo) ; aucune recapture identique.
**Le volume d'ingestion est faible (≈ 0,57 Mo/jour) : ce n'est pas lui qui charge la base, c'est le recalcul complet qu'il déclenche.**

## 0.5 Rôles et journaux

`rolconfig` : anon `statement_timeout=3s` ; authenticated 8s ; authenticator `statement_timeout=8s`, `lock_timeout=8s` ; postgres : search_path seul. `public.ingest_raw_pages` : aucun `statement_timeout` propre (`export_bronze` : 25s).
Journaux (fenêtre 10/12 15:00 → 11/12 14:00, les seuls conservés) : `ingest_raw_pages` 24 appels, 24 × 200 ; aucun « out of memory », « terminating » ni « restart » ; 21 « canceling statement due to statement timeout », **tous sur `/rest/v1/rpc/sql_ro`** (lectures de l'assistant, 10/12 16:04-16:05, 18:08-19:13, 11/12 10:41-10:44 Paris). Aucun échec d'ingestion par délai : `ingest_raw_pages` n'est pas modifiée.

## 0.6 Lecteurs des captures DOM

Lecteurs déclarés (`core.page_reader`, motif `dom:`) : basketvibe `personnel`, `roster_tiles` ; derbymanager `competitions_id`, `home`, `market`, `market_regions-tab`, `teams_id_*`, `transfers`, `players_id` ; hardwood `coach_results`, `depth_chart_id`, `development_id`, `game_id`, `game_tactics_id`, `player_id`, `recruiting_id`, `roster_id`, `statistics_id`, `team`, `team_id`, `schedule_id` ; teamsoccer `dashboard_match-viewer_id`. **hockeynation et sixzeroleague : aucun.**
Vues qui lisent `source = 'dom'` : `gold.bv_captures_manquantes` (basketvibe match/friendly/cup), `gold.bv_exports_state`, `gold.exports_state` (titre), `silver.bv_personnel_weekly`, `silver.bv_player_salary_weekly`, `silver.dm_pages`, `silver.dm_team_src`, `silver.hw_coach_market`, `silver.hw_pages`. `silver.hn_api`, `sz_api`, `ts_api`, `bv_api` filtrent `source = 'api'`. Les vues de surveillance sans filtre (`couverture_*`, `sante_collecte`, `derniere_capture`, `exports_nouvelles_cles`, `base_taille`) comptent les captures, n'en lisent pas le contenu métier.

| Jeu / page_type DOM (30 j) | Lignes | Mo | Mo/jour | Lecteur |
|---|---|---|---|---|
| basketvibe / match | 718 | 3,744 | 0,125 | `gold.bv_captures_manquantes` (box), `pipelines/aujourdhui.py` (1re capture) |
| hockeynation / game_id | 355 | 0,648 | 0,022 | aucun lecteur prouvé |
| basketvibe / friendly | 61 | 0,470 | 0,016 | `gold.bv_captures_manquantes` |
| basketvibe / cup | 35 | 0,327 | 0,011 | `gold.bv_captures_manquantes` |
| basketvibe / standings_schedule, standings, transfers, unknown… | ≤ 95 | ≤ 0,31 | ≤ 0,011 | non prouvé (aucune coupure) |
| hockeynation / club_lineups | 23 | 0,037 | 0,001 | aucun lecteur prouvé |
| hockeynation / club_overview | 24 | 0,033 | 0,001 | aucun lecteur prouvé |

## 0.7 Sauvegarde (API publique GitHub)

| Passage | Début (UTC) | Événement | Conclusion |
|---|---|---|---|
| 47856348573 | 07/12 15:37 | schedule | success |
| 46863987869 | 02/12 10:52 | workflow_dispatch | success |
| 46452776844 | 30/11 15:39 | schedule | failure |
| 45198542982 | 23/11 14:50 | schedule | success |
| 44305076551 | 18/11 12:33 | workflow_dispatch | success |

Dernier passage réussi : **07/12/2026 15:37 UTC**. Dernière insertion de messages Discord hockeynation : 08/11 (`max(inserted_at)`), antérieure.

## Phase 1 : rafraîchissement par jeu (`sql/core/041_rafraichir_par_jeu.sql`, appliquée le 11/12 vers 15:01)

H1a prouvée, H1b réfutée : le filtre se fait par jeu (les 16 jeux lite ne déclenchent plus rien ; Hockey Nation, qui alimente 5 vues, déclenche encore) et le rafraîchissement automatique démarre au plus une fois par 60 min (`debut_a`). La migration refait la déduction des jeux sur la base et s'annule si elle diffère.
Inventaire des copies (règle N51) : `core.rafraichir_vues` (041), `core.rafraichir_bloque` (034, inchangée), `core.rafraichir_si_demande` (inchangée, force), `public.rafraichir_avant_aujourdhui` (019/020, inchangée : « à jour » si `last_page_id` = max(id), que 041 fait avancer pour les pages hors des vues), commandes des jobs (041, 15 min), `passage_quotidien.py` (`CRENEAUX_BLOQUES`, `COUPURE_MIN` 15, `DUREE_ALERTE_MIN` 10, `PEREMPTION_H` 3, nouveau `INTERVALLE_AUTO_MIN` 60), `pipelines/rafraichir_avant_aujourdhui.py` (attente 330 s par défaut, écrite pour « ~3 min » : **plus courte qu'un rafraîchissement actuel de ≈ 9 min**, non changée ici ; `conseils_basketvibe.py` passe déjà 720 s). Contrôle unique : `pipelines/test_sql_rafraichir.py` (`cas_coherence`).
Vérifié après application : jobs 1 et 2 actifs, commandes à 15 min ; `core.rafraichir_vues(false)` → « (aucune page nouvelle) » ; essai annulé (`debut_a` à −20 min, une page nouvelle) → « (bloqué : dernier rafraîchissement lancé à 14:41, automatique au plus une fois par heure : pas avant 15:41) ».

## Phase 2 : userscripts

2.1 Réessais (H2) : `userscripts/core.js` — sur 5xx, 408, 429, délai dépassé ou coupure réseau, le paquet suivant est coupé en deux (captures et caractères) et l'attente suit 30 s, 60 s, 120 s, 300 s avec une gigue de −20 % ; bail de 90 s dans le stockage GM (`bail`), renouvelé à chaque paquet, rendu à la fin : un seul onglet du jeu envoie à la fois. Inchangés : file persistante, retrait après 2xx seulement, collecte passive. Scénarios 13-16 de `userscripts/test/scenarios.js`. `ingest_raw_pages` inchangée (0.5 : aucun échec d'ingestion par délai).

2.2 Captures DOM (H3) :

| Coupure | Preuve de l'absence de lecteur | Mo/jour économisés |
|---|---|---|
| hockeynation, copie automatique de `/game/<id>` (page_type `game_id`, source dom) | `silver.hn_api` filtre `source = 'api'` ; aucune ligne hockeynation `dom:` dans `core.page_reader` ; aucune vue silver/gold/core ne lit `game = 'hockeynation'` avec `source = 'dom'` ; aucun `pipelines/*.py` ne lit de capture dom hockeynation | 0,022 (0,648 Mo / 30 j) |

Non coupés : basketvibe dom `match`, `friendly`, `cup` (lus par `gold.bv_captures_manquantes`) ; hockeynation `club_lineups`, `club_overview` (sans lecteur, mais 0,001 Mo/jour chacun : pas parmi les plus lourds) ; autres page_types basketvibe dom (absence de lecteur non prouvée). Aucune capture api touchée.

2.3 Mise à jour automatique : `pipelines/build_userscripts.py` ajoute `@updateURL` et `@downloadURL` (lien raw de `main`) à chaque script généré ; `userscripts/empreintes.json` garde version et empreinte de chaque script, et le build refuse un script changé sans `@version` plus haute. Les 22 scripts passent à la version mineure suivante (basketvibe 1.2.0, sixzeroleague 1.1.0, les autres 1.1.0). `@name` et `@namespace` inchangés.
À réinstaller UNE dernière fois à la main (scripts déjà installés, sans lien de mise à jour) :
- https://raw.githubusercontent.com/RoJo69100/assistant-jeux/main/userscripts/basketvibe.user.js
- https://raw.githubusercontent.com/RoJo69100/assistant-jeux/main/userscripts/hockeynation.user.js
- https://raw.githubusercontent.com/RoJo69100/assistant-jeux/main/userscripts/derbymanager.user.js
- https://raw.githubusercontent.com/RoJo69100/assistant-jeux/main/userscripts/hardwood.user.js
- https://raw.githubusercontent.com/RoJo69100/assistant-jeux/main/userscripts/sixzeroleague.user.js
- https://raw.githubusercontent.com/RoJo69100/assistant-jeux/main/userscripts/teamsoccer.user.js

## Phase 3 : Discord Hockey Nation (11/12, 15:06-15:17 Paris)

Portes : G1 passage 47856348573 réussi (07/12 15:37 UTC) > `max(inserted_at)` des lignes visées (08/11 14:35 UTC) ; G2 `import_discord.py --depuis` et `discord_garder_jours: 35` (`test_import_discord.py` 8/8) ; G3 comptes avant = après (`silver.hn_trade_chat` 0, `silver.bv_discord_messages` 24 544, `gold.bv_academy_chat` 2 233, `gold.bv_veille_feed` 20 775) ; G4 verrou 7140001 libre, 15:06 hors créneaux, `select 1` en 0,026 s.
Limite fixée une fois : `posted_at < 2026-11-06 14:06:55+00` et `lower(game) = 'hockeynation'`. Visées : 155 938 lignes (54,2 Mo de lignes), postées du 17/02/2022 au 06/11/2026, ids 8825-329618 (le jeu `HockeyNation` en majuscules n'avait aucune ligne visée).
Suppression par lots de 5 000, déclencheur d'immutabilité contourné par `set local session_replication_role = replica` (transaction seule, aucun `alter table`) : 11 lots d'une transaction chacun, puis le reste (100 938) en lots de 5 000 dans une seule transaction (chaque appel du connecteur demandait l'accord de l'utilisateur). Supprimées = visées (186 839 → 30 901). Après : `session_replication_role` = origin, `discord_messages_immutable` actif (O).
`VACUUM FULL bronze.discord_messages` puis `ANALYZE` : table 91,63 → 17,35 Mo (index 3,38 Mo) ; **base 343,96 → 269,69 Mo (−74,27 Mo, 53,9 % de 500 Mo)**.

## Rapport final

| Hypothèse | Verdict | Chiffre |
|---|---|---|
| H1 | toute page déclenche un recalcul complet : prouvée ; HN n'alimente pas les vues : réfutée ; plantage causé : non prouvée | 52 lancements > 60 s en 72 h, ≈ 9 min chacun, 25 après des pages HN seules ; restart 10/12 10:40 en fin de rafraîchissement |
| H2 | prouvée dans le code, non observée | 24/24 appels d'ingestion en 200 sur les 24 h de journaux |
| H3 | prouvée pour hockeynation dom | 0,022 Mo/jour coupés (`/game/<id>`) |
| H4 | limite proche : réfutée ; Discord HN non lu au-delà de 30 j : prouvée | +0,9 Mo/jour ; 155 938 messages purgés, −74,27 Mo |

Avant (72 h) : 09/12 30 rafraîchissements, 542 s en moyenne, 271 min ; 10/12 20, 528 s, 176 min, 37 échecs ; 11/12 (jusqu'à 14:53) 2, 540 s. Après : au plus 1 automatique par heure, plus les demandes explicites des passages.

Non fait et pourquoi :
- purge de `bronze.raw_pages` : interdite ici, et silver n'a aucune copie en table (les séries hebdomadaires n'existent que là) ;
- matérialisations n° 1, 6, 7… de l'étude du 03/12 : hors du périmètre de cet accord ; elles seules réduiraient les ≈ 9 min d'un rafraîchissement ;
- `rafraichir_avant_aujourdhui.py` attend 330 s par défaut, moins qu'un rafraîchissement actuel (≈ 9 min) : non changé (hors périmètre C) ;
- `silver.hn_trade_chat` filtre `game = 'hockeynation'` et ignore les 282 messages `HockeyNation` : non corrigé (hors périmètre) ;
- décision Pro avant le 18/12 : à 269,7 Mo et +0,9 Mo/jour, la limite de 500 Mo n'est plus proche ; la lenteur vient du calcul, pas de la taille. Décision à l'utilisateur.

## Requête de suivi (à relancer demain pour voir l'après)

```sql
select (start_time at time zone 'Europe/Paris')::date as jour,
       count(*) filter (where end_time - start_time > interval '60 seconds') as rafraichissements,
       round(avg(extract(epoch from end_time - start_time)) filter (where end_time - start_time > interval '60 seconds')) as duree_moy_s,
       round(sum(extract(epoch from end_time - start_time)) filter (where end_time - start_time > interval '60 seconds') / 60) as minutes,
       count(*) filter (where status = 'failed') as echecs
from cron.job_run_details where jobid in (1, 2) and start_time > now() - interval '72 hours' group by 1 order by 1;
```

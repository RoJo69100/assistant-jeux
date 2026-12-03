# Couche données : mesure et matérialisations — 03/12/2026

Étape DB-1. Session du 03/12/2026, 11:17 → 11:40 (heure de Paris). Projet Supabase `smkariminvfityondmmc`, une seule session sur la base.
**Lecture seule : rien n'a été créé, modifié ni supprimé.** Les mesures sont faites dans des blocs `DO` qui se terminent par `RAISE EXCEPTION` (transaction annulée), avec `pg_sleep(2)` entre deux mesures et `statement_timeout` à 55 ou 60 s. `select 1` : instantané.

## Méthode

- **Objets utilisés** : noms `silver.*`, `core.*`, `gold.*` cités dans `pipelines/*.py` hors `test_*` (91 noms). Sans les 4 fonctions (`core.js`, `core.strip`, `core.quotepath`, `core.rafraichir_vues`) et les 9 tables de référence ou d'état (`core.agenda_rule`, `alert_rule`, `club_strategy`, `engine_version`, `export_rule`, `game_params`, `objective_rule`, `rafraichi_etat`, `silver.hn_declared`), il reste **75 relations qui remontent à `bronze.raw_pages`** (68 vues et 7 vues matérialisées). 3 vues n'y remontent pas (`gold.bv_ps_weight`, `gold.decisions_a_evaluer`, `gold.hn_position_keys`).
- **Fermeture par dépendances** (`pg_rewrite` + `pg_depend`, récursif) : **234 objets**, dont 21 lisent `raw_pages` en direct.
- **Profondeur** : nombre maximal de niveaux de vues entre l'objet et `raw_pages`.
- **Durée** : `EXPLAIN (ANALYZE, BUFFERS)` de `select * from <objet>`, sans filtre. Les scripts filtrent parfois, la durée réelle peut donc être plus courte. Le cache était chaud (presque tout en *shared hit*).
- **Lignes lues dans raw_pages** : somme, sur les nœuds du plan qui lisent `raw_pages`, de (lignes rendues + lignes écartées par le filtre) × boucles. 10 001 = un parcours complet des pages BasketVibe.
- **Classe** : lent > 2 s · moyen 0,5–2 s · rapide < 0,5 s.

## Constats

1. **Statistiques absentes sur `raw_pages`** : `last_analyze` et `last_autoanalyze` sont nuls, `n_live_tup` = 516 pour environ 20 800 lignes. Le planificateur estime 1 ligne par parcours (vu sur `gold.bv_match_opp_focus`), donc il choisit des boucles imbriquées. `gold.bv_zone_jouee` lit 743 360 lignes, soit 74 parcours complets du bronze BasketVibe.
2. **`silver.bv_api` lit le payload pour filtrer** (`(payload->>'status')::int = 200`). Chaque ligne est donc décompressée (TOAST), alors que la colonne `http_status` est remplie sur 100 % des lignes. `hn_api` et `sz_api` font de même.
3. **`silver.bv_my_team`** (1 ligne : `/auth/me` le plus récent) parcourt 10 001 lignes à chaque appel. Elle est dans la fermeture de 13 des 20 objets les plus lents. `silver.bv_fixture_api` est dans 12, `silver.bv_matches` dans 11.
4. **Le rafraîchissement actuel dure déjà 7 min 26 s** (`core.rafraichi_etat` : 02/12 23:30 → 23:37 Paris, 445 559 ms) pour 7 vues matérialisées. Chaque vue matérialisée ajoutée allonge ce temps. C'est la limite de l'option « vue matérialisée ».
5. Le contenu de `bv_fixture_api` pèse 176,5 Mo non compressé pour 3 985 lignes. Il ne faut pas copier cette vue telle quelle : on dupliquerait le bronze.

## Tableau des objets (75)

Durée en ms. « Lignes bronze » = lignes lues dans `raw_pages`. VM = vue matérialisée : sa lecture ne touche pas le bronze, mais son rafraîchissement le fait.

| Objet | Prof. | Durée | Lignes bronze | Lignes rendues | Classe |
|---|---|---|---|---|---|
| gold.bv_match_opp_focus | 5 | > 49 000 (coupée) | inconnu | inconnu | lent |
| gold.bv_zone_jouee | 4 | 38 493 | 743 360 | 94 | lent |
| gold.bv_daily_alerts | 7 | 21 546 | 268 339 | 6 | lent |
| gold.bv_match_report | 6 | 21 017 | 68 319 | 89 | lent |
| gold.bv_match_factors_by_result | 7 | 19 650 | 68 319 | 6 | lent |
| gold.sante_collecte | 1 | 18 753 | 20 800 | 230 | lent |
| core.fixture | 6 | 6 624 | 157 448 | 598 | lent |
| silver.bv_api | 1 | 6 375 | 10 001 | 8 303 | lent |
| gold.bv_captures_manquantes | 7 | 5 722 | 141 702 | 36 | lent |
| core.finance_daily | 5 | 5 350 | 25 233 | 47 | lent |
| gold.hn_scout_board | 6 | 4 940 | 10 263 | 16 | lent |
| gold.bv_match_player_lines | 5 | 4 737 | 76 632 | 1 243 | lent |
| gold.finance_health | 6 | 4 390 | 25 233 | 7 | lent |
| silver.bv_match_events | 3 | 4 358 | 10 001 | 245 364 | lent |
| gold.bv_market_candidates | 7 | 4 058 | 270 027 | 20 | lent |
| silver.bv_match_player_stats | 4 | 3 874 | 28 315 | 73 628 | lent |
| core.market_listing | 5 | 3 468 | 235 390 | 3 372 | lent |
| silver.hn_api | 1 | 3 315 | 3 906 | 3 906 | lent |
| gold.bv_finance_projection | 5 | 3 221 | 150 015 | 1 | lent |
| gold.bv_etat_match | 7 | 3 010 | 140 014 | 15 | lent |
| gold.base_taille | 1 | 2 012 | 20 800 | 1 | lent |
| silver.bv_fixture_api | 2 | 1 462 | 10 001 | 3 985 | moyen |
| gold.bv_agenda | 4 | 1 447 | 80 008 | 19 | moyen |
| gold.bv_position_summary | 5 | 1 446 | 90 010 | 5 | moyen |
| gold.bv_potential_estimate | 6 | 1 399 | 30 003 | 97 | moyen |
| gold.bv_amical_reglage | 4 | 1 273 | 40 004 | 44 | moyen |
| gold.bv_finance_health | 4 | 1 271 | 70 007 | 1 | moyen |
| silver.sz_api | 1 | 1 253 | 1 324 | 1 323 | moyen |
| silver.bv_matches | 3 | 1 166 | 20 002 | 580 | moyen |
| gold.bv_fatigue_avant_match | 7 | 1 103 | 10 001 | 0 | moyen |
| gold.bv_slot_fit | 6 | 1 019 | 80 008 | 55 | moyen |
| gold.bv_roster_now | 5 | 992 | 80 008 | 11 | moyen |
| gold.bv_blessures_match | 7 | 972 | 80 008 | 0 | moyen |
| gold.bv_market_bargains | 5 | 877 | 50 005 | 20 | moyen |
| gold.bv_transfer_history | 3 | 858 | 30 003 | 1 784 | moyen |
| gold.hn_scout_targets | 6 | 686 | 2 838 | 124 | moyen |
| gold.hn_scout_liste | 7 | 631 | 2 838 | 6 | moyen |
| silver.hn_game_detail | 2 | 630 | 275 | 250 | moyen |
| gold.hn_training_plan | 6 | 568 | 563 | 88 | moyen |
| silver.bv_match_tactics | 3 | 455 | 10 001 | 81 | rapide |
| silver.bv_player_daily | 3 | 453 | 20 002 | 508 | rapide |
| silver.hn_players | 3 | 421 | 213 | 88 | rapide |
| gold.bv_price_ref_ps | 4 | 385 | 30 003 | 23 | rapide |
| gold.bv_training_gains_exact | 5 | 357 | 30 003 | 776 | rapide |
| gold.bv_training_options | 5 | 346 | 30 003 | 152 | rapide |
| gold.hn_player_fit | 4 | 338 | 213 | 103 | rapide |
| silver.bv_transfers | 2 | 324 | 10 001 | 1 907 | rapide |
| gold.bv_exports_state | 1 | 309 | 130 013 | 13 | rapide |
| gold.hn_exports_state | 2 | 297 | 3 906 | 13 | rapide |
| silver.bv_player_weekly | 4 | 264 | 20 002 | 116 | rapide |
| gold.bv_couverture_pages | 2 | 237 | 8 400 | 167 | rapide |
| gold.hn_tactique_controle | 5 | 229 | 1 664 | 5 | rapide |
| gold.bv_academy_prospects | 3 | 203 | 20 002 | 3 | rapide |
| silver.hn_games | 2 | 199 | 225 | 426 | rapide |
| gold.bv_personnel_status | 4 | 197 | 20 015 | 4 | rapide |
| gold.hn_today | 3 | 192 | 3 911 | 1 | rapide |
| gold.hn_saisie_lignes | 5 | 188 | 1 045 | 80 | rapide |
| silver.bv_players | 3 | 148 | 10 001 | 19 | rapide |
| gold.bv_saisie_joueurs | 2 | 96 | 10 001 | 645 | rapide |
| silver.bv_my_team | 2 | 86 | 10 001 | 1 | rapide (relue partout) |
| gold.bv_saisie_adversaires | 2 | 68 | 10 001 | 609 | rapide |
| gold.derniere_capture | 1 | 61 | 20 800 | 6 | rapide |
| silver.hn_lineups | 3 | 43 | 619 | 80 | rapide |
| silver.hn_club_news | 2 | 38 | 60 | 435 | rapide |
| silver.hn_training_log | 2 | 38 | 22 | 364 | rapide |
| silver.hn_my_teams | 2 | 10 | 68 | 4 | rapide |
| gold.bv_saisie_entrainement | 1 | 2 | 1 | 0 | rapide |
| silver.hn_cap_now | 2 | 0 | 1 | 1 | rapide |
| core.player_daily (VM) | 7 | 430 | 0 | 2 319 | rapide |
| core.standing (VM) | 8 | 19 | 0 | 370 | rapide |
| gold.bv_matchs_autres (VM) | 7 | 10 | 0 | 486 | rapide |
| gold.match_objective (VM) | 11 | 4,5 | 0 | 34 | rapide |
| gold.bv_sell_candidates (VM) | 8 | 2,2 | 0 | 11 | rapide |
| gold.bv_sell_replacement (VM) | 8 | 2,2 | 0 | 11 | rapide |
| gold.daily_alerts (VM) | 10 | 2,1 | 0 | 99 | rapide |

Bilan : 21 lents, 18 moyens, 36 rapides. 20 des 21 lents sont des objets BasketVibe ou multi-jeux qui passent par `silver.bv_api`.

## Préalable (avant toute matérialisation)

**P0. `ANALYZE bronze.raw_pages`**, puis planifier un ANALYZE après chaque gros import.
- Effet attendu : le planificateur connaît enfin le nombre de lignes et abandonne les boucles imbriquées qui relisent le bronze 74 fois. Le gain n'est pas chiffré : c'est la première chose à re-mesurer.
- Risque : faible. Certains plans peuvent changer dans l'autre sens ; on compare avant et après sur les 21 objets lents.

## Les 10 matérialisations, dans l'ordre du gain estimé

Le gain est la somme des durées mesurées des objets lents qui en dépendent. Ce sont des estimations : la part de chaque sous-vue dans un plan n'a pas été isolée (la mesure de `bv_zone_jouee` coûte 38 s).

| # | Objet | Matérialisation la plus simple | Taille estimée | Effet attendu | Risque |
|---|---|---|---|---|---|
| 1 | `silver.bv_match_player_stats` | Table incrémentale alimentée à l'ingestion (`public.ingest_raw_pages`, pages `…/period-box` des matchs, amicaux et coupes) | 73 628 lignes, ~14 Mo bruts (moins une fois compressés) | Débloque `bv_match_report` (21,0 s), `bv_match_factors_by_result` (19,7 s), `bv_daily_alerts` (21,5 s), `bv_match_player_lines` (4,7 s) et `bv_match_opp_focus` (> 49 s). Gain estimé : plus de 60 s cumulées ; chacun passerait sous la seconde. | L'ingestion fait le travail : une erreur d'extraction ferait échouer le lot du userscript. Il faut isoler l'extraction (bloc `exception`), ou utiliser un déclencheur `after insert` qui n'annule pas l'insertion. Il faut aussi un rattrapage initial sur l'historique. |
| 2 | `silver.bv_my_team` | Vue matérialisée rafraîchie par `core.rafraichir_vues` | 1 ligne | Supprime un parcours de 10 001 lignes à chaque appel, dans 13 des 20 objets lents (`bv_zone_jouee` 38,5 s, `bv_match_opp_focus`…). | Faible. Une seule donnée pourrait vieillir : le club du compte, qui ne change pas. Rafraîchissement d'environ 0,1 s. |
| 3 | `gold.bv_match_report` | Vue matérialisée rafraîchie par `core.rafraichir_vues` | 89 lignes | `bv_match_factors_by_result` et `bv_daily_alerts` lisent un résultat déjà calculé : environ −40 s cumulées. | Obsolète entre un export de match et le rafraîchissement : le rapport d'après-match doit lancer `rafraichir_avant_aujourdhui`. Ajoute jusqu'à 21 s au rafraîchissement, moins après #1. |
| 4 | `silver.bv_matches` | Vue matérialisée | 580 lignes | Présente dans 11 objets lents : supprime 20 002 lignes lues par appel. | Même risque d'obsolescence que #3. Faible coût (~1,2 s). |
| 5 | `gold.sante_collecte` | Vue réécrite sur `core.page_meta`, table déjà alimentée (à défaut : vue matérialisée) | 230 lignes | 18,8 s → moins de 0,5 s attendu : elle n'utilise que des métadonnées (jeu, type, date). | `page_meta` a du retard (18 338 lignes le 02/12 contre ~20 800 dans le bronze ; rattrapage par lots de 5 000). La santé de la collecte peut sous-estimer le jour même. |
| 6 | `silver.bv_match_tactics` | Table incrémentale à l'ingestion (pages `…/match-tactics`) | 81 lignes | Alimente `bv_zone_jouee`, `bv_match_opp_focus` et `bv_match_player_lines`. Gain estimé : 10 à 30 s, avec #2. | Même risque d'ingestion que #1, mais volume minime. |
| 7 | `core.fixture` | Vue matérialisée | 598 lignes, ~0,2 Mo | 6,6 s ; débloque `bv_captures_manquantes` (5,7 s) et `bv_etat_match` (3,0 s). Gain estimé : ~15 s cumulées. | Elle réunit 5 jeux (`adapt.*_fixture`) : le rafraîchissement doit suivre les exports de tous les jeux. Obsolète entre deux rafraîchissements. |
| 8 | `silver.bv_api` (et `hn_api`, `sz_api`) | Index : filtre sur `http_status = 200` au lieu de `payload->>'status'`, index partiel `(game, source, path, captured_at desc) where http_status = 200` | Index de ~1 Mo | 6,4 s → probablement 1 à 2 s (plus de décompression pour filtrer). Effet sur toute la chaîne BasketVibe. | Il faut d'abord vérifier que `http_status` = `payload->>'status'` sur toutes les lignes (vérifié le 03/12 : 0 écart, voir « Après ANALYZE »). Changer le filtre d'une vue de base touche 234 objets : comparer les lignes avant/après (test_filtre_http_status.py). |
| 9 | `core.finance_daily` | Vue matérialisée | 47 lignes | 5,4 s ; débloque `gold.finance_health` (4,4 s). Gain estimé : ~10 s. | Multi-jeux : même remarque que #7. |
| 10 | `core.market_listing` | Vue matérialisée | 3 372 lignes, ~2,1 Mo | 3,5 s ; débloque `bv_market_candidates` (4,1 s) et `bv_market_bargains` (0,9 s). Gain estimé : ~8 s. | Le marché change toutes les heures : une vue obsolète peut fausser une enchère. Il faut la rafraîchir avant chaque lecture du marché, ou plutôt une table incrémentale à l'ingestion. |

Hors des 10 : `silver.bv_match_events` (4,4 s, 245 364 lignes, 54 Mo bruts) serait candidate à une table incrémentale. Je ne la retiens pas : aucun objet lent mesuré n'en dépend, et elle coûte cher en place.

## Espace archivable (raw_pages de plus de 30 jours)

Taille = `pg_column_size(payload)` (compressé), mesurée au 03/12. Total des pages de plus de 30 jours : environ 72,4 Mo.

**Pages qu'aucun objet utilisé ne lit en direct** (les 21 lecteurs directs de la fermeture, filtres relevés dans leur définition) :

| Jeu / source | Lignes > 30 j | Mo > 30 j |
|---|---|---|
| hockeynation / dom | 318 | 16,34 |
| sixzeroleague / dom | 133 | 3,50 |
| teamsoccer / dom | 155 | 1,82 |
| basketvibe / dom hors pages de match, `personnel`, `training`, `roster_tiles` | 87 | 0,24 |
| derbymanager / api hors `dm_matches` | 61 | 0,01 |
| **Total** | **754** | **≈ 21,9** |

Réserves :
- `hockeynation/dom` contient le guide (5,98 Mo selon l'étude du 02/12). Il est probablement utile aux skills : à exclure.
- `silver.calendrier` lit le bronze selon les motifs d'URL de `core.calendrier_page`. Ces motifs n'ont pas été comparés aux pages dom.
- `gold.base_taille`, `derniere_capture`, `sante_collecte`, `bv_daily_alerts` et `couverture_pages` lisent toutes les lignes, mais seulement pour compter et dater. Il faut les passer sur `core.page_meta` avant d'archiver, sinon les compteurs changent.
- Les quelque 150 objets hors de la fermeture (autres vues, `kb_lot`, `kb_estimer`) n'ont pas été vérifiés.

**Gain apporté par les 10 matérialisations : presque rien en place.** `silver.bv_api`, `hn_api` et `sz_api` restent citées en direct par les scripts et lisent tout l'historique. Elles bloquent donc l'archivage de toutes les pages api de ces jeux. Seules les pages de match BasketVibe de plus de 30 jours copiées par #1 et #6 deviendraient archivables, si leurs autres lecteurs sont limités à 30 jours : environ 2,6 Mo (play-by-play, period-box, preview, match-tactics). Ces matérialisations servent la vitesse, pas la place. Pour libérer réellement l'espace, il faudra en plus un `VACUUM FULL` de `raw_pages`, qui pèse 172 Mo.

## Ordre d'exécution proposé (une étape = une migration = un commit, re-mesure après chacune)

1. P0 `ANALYZE bronze.raw_pages` → re-mesurer les 21 lents (si les boucles imbriquées disparaissent, les gains ci-dessus baissent).
2. #8 vérifier `http_status` puis changer le filtre et créer l'index de `bv_api`, `hn_api`, `sz_api` → test `pipelines/controles_donnees/test_filtre_http_status.py` avant et après.
3. #2 `bv_my_team` puis #4 `bv_matches` (vues matérialisées peu coûteuses, ajoutées à `core.rafraichir_vues`).
4. #1 puis #6 : tables incrémentales `bv_match_player_stats` et `bv_match_tactics`, avec un déclencheur `after insert` isolé et un rattrapage de l'historique ; comparer les lignes avec la vue actuelle avant de basculer.
5. #3 `bv_match_report` (vue matérialisée, peut-être inutile après l'étape 4 : à décider sur mesure).
6. #5 `sante_collecte` sur `page_meta`.
7. #7 `core.fixture`, #9 `core.finance_daily`, #10 `core.market_listing`, en surveillant la durée totale de `core.rafraichir_vues` (aujourd'hui 7 min 26 s ; plafond à fixer).
8. Archivage : seulement après le passage des compteurs sur `page_meta` et la vérification de `silver.calendrier`, une sauvegarde à jour et l'accord de l'utilisateur.

## Après ANALYZE (03/12, 12:55 → 13:15, Paris)

Seule modification de la base, faite avec l'accord de l'utilisateur du 03/12 : `ANALYZE bronze.raw_pages` (12:54:28 Paris). Tout le reste est en lecture seule. Même méthode qu'avant : `EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON) select * from <objet>` dans un bloc `DO` terminé par `RAISE EXCEPTION`, `pg_sleep(2)` entre deux objets, timeout de 55 à 60 s. `select 1` : instantané.

### Avant : pourquoi l'autoanalyze n'a jamais tourné
| mesure | valeur |
|---|---|
| n_live_tup / n_mod_since_analyze / n_ins_since_vacuum | 516 / 516 / 516 |
| last_analyze, last_autoanalyze, last_vacuum, last_autovacuum | tous nuls (compteurs à 0) |
| reloptions de la table | aucune |
| pg_class.reltuples / relpages | 20 149 / 1 702 (vrai compte : 20 800) |
| pg_stats | présentes sur les 13 colonnes |
| réglages de la base | autovacuum on, track_counts on, analyze_threshold 50, analyze_scale_factor 0,1, naptime 60 s (Postgres 17.6) |
| démarrage du serveur | 02/12 10:50 UTC (`pg_postmaster_start_time`) |

Explication : le redémarrage du serveur du 02/12 à 10:50 UTC (redémarrage ou restauration de la plateforme) a remis à zéro les compteurs cumulés (`pg_stat_user_tables`). Depuis, la table a reçu 516 lignes modifiées. Le seuil d'autoanalyze vaut 50 + 0,1 × reltuples = 50 + 0,1 × 20 149 = 2 065 : il n'a pas été atteint. **Les statistiques n'étaient pas absentes.** `reltuples` (20 149) et `pg_stats` venaient d'un ANALYZE antérieur, dont la date a été perdue avec les compteurs. Le constat 1 (« statistiques absentes ») est donc corrigé : seuls `n_live_tup` et les dates étaient faux. Or le planificateur se sert de `reltuples`, pas de `n_live_tup`. C'est pourquoi l'ANALYZE change peu de choses. L'estimation d'une ligne par parcours vient plutôt des filtres sur des expressions du payload (`payload->>…`), qui n'ont pas de statistiques.

### Contrôle de http_status (préalable à #8)
Lignes api lues par `bv_api`, `hn_api` et `sz_api`, `http_status` comparé à `(payload->>'status')::int` :

| jeu | lignes api | écarts de valeur | écarts de filtre (= 200) | valeurs de http_status |
|---|---|---|---|---|
| basketvibe | 8 313 | 0 | 0 | 200, 201 |
| hockeynation | 3 907 | 0 | 0 | 200, 201 |
| sixzeroleague | 1 324 | 0 | 0 | 200, 202 |

`silver.bv_api` comparée au filtre `http_status = 200` : différence symétrique de 0 ligne.

### Après l'ANALYZE
`last_analyze` = 03/12 11:54:28 UTC, `n_live_tup` = 20 800, `reltuples` = 20 800, `n_mod_since_analyze` = 0.

| Objet | Avant (ms) | Après (ms) | Lignes | Classe après |
|---|---|---|---|---|
| silver.bv_my_team | 86 | 87 | 1 | rapide |
| silver.bv_api | 6 375 | 582 | 8 303 | moyen |
| gold.bv_zone_jouee | 38 493 | 38 296 | 94 | lent |
| gold.bv_match_opp_focus | > 49 000 (coupée) | > 55 000 (coupée) | inconnu | lent |
| gold.bv_daily_alerts | 21 546 | 19 554 | 6 | lent |
| gold.bv_match_report | 21 017 | 14 519 | 89 | lent |
| gold.bv_match_factors_by_result | 19 650 | 29 093 | 6 | lent |
| gold.sante_collecte | 18 753 | 17 314 | 230 | lent |
| core.fixture | 6 624 | 5 614 | 598 | lent |
| gold.bv_captures_manquantes | 5 722 | 4 020 | 36 | lent |
| core.finance_daily | 5 350 | 3 721 | 47 | lent |
| gold.hn_scout_board | 4 940 | 5 050 | 16 | lent |
| gold.bv_match_player_lines | 4 737 | 4 299 | 1 243 | lent |
| gold.finance_health | 4 390 | 4 754 | 7 | lent |
| silver.bv_match_events | 4 358 | 2 755 | 245 364 | lent |
| gold.bv_market_candidates | 4 058 | 4 147 | 20 | lent |
| silver.bv_match_player_stats | 3 874 | 3 017 | 73 628 | lent |
| core.market_listing | 3 468 | 4 108 | 3 372 | lent |
| silver.hn_api | 3 315 | 3 573 | 3 906 | lent |
| gold.bv_finance_projection | 3 221 | 2 583 | 1 | lent |
| gold.bv_etat_match | 3 010 | 3 172 | 15 | lent |
| gold.base_taille | 2 012 | 1 706 | 1 | moyen |
| silver.sz_api (moyen, témoin) | 1 253 | 1 045 | 1 323 | moyen |

Bilan : 19 des 21 objets lents restent au-dessus de 2 s. Seuls `silver.bv_api` (6,4 → 0,6 s) et `gold.base_taille` (2,0 → 1,7 s) passent dessous. La cause de la baisse de `bv_api` (−91 %) n'est pas établie : `hn_api`, qui a le même plan, ne bouge pas (3,3 → 3,6 s). La mesure d'avant a peut-être été faite avec un cache froid. Les écarts de ±20 % sur les autres objets sont du bruit d'une seule mesure. `bv_match_factors_by_result` (+48 %) est à re-mesurer avant toute conclusion.

### Les 10 matérialisations après ANALYZE
| # | Objet | Mesure après | Verdict |
|---|---|---|---|
| 1 | bv_match_player_stats (table incrémentale) | 3,0 s ; lecteurs toujours à 4–29 s | **utile** |
| 2 | bv_my_team (VM) | 87 ms seule, mais `bv_zone_jouee` et `bv_match_opp_focus` inchangées | **utile** (à confirmer en mesurant `bv_zone_jouee` après) |
| 3 | bv_match_report (VM) | 14,5 s | **utile** |
| 4 | bv_matches (VM) | non re-mesurée (1,2 s avant) | utile comme dépendance des lents ; à re-mesurer |
| 5 | sante_collecte sur page_meta | 17,3 s | **utile** |
| 6 | bv_match_tactics (table incrémentale) | `bv_zone_jouee` 38 s, `bv_match_opp_focus` > 55 s | **utile** |
| 7 | core.fixture (VM) | 5,6 s | **utile** |
| 8 | filtre http_status + index | bv_api 0,6 s ; hn_api 3,6 s ; sz_api 1,0 s | **tombe pour BasketVibe** (< 2 s), reste utile pour `hn_api` ; filtre sans risque (0 écart) |
| 9 | core.finance_daily (VM) | 3,7 s | **utile** |
| 10 | core.market_listing | 4,1 s | **utile** |

L'ANALYZE ne remplace aucune matérialisation, sauf en partie la n° 8.

### Proposition (non exécutée) : relancer l'ANALYZE automatiquement
1. Ajouter `analyze bronze.raw_pages;` en **tête** de `core.rafraichir_vues`. C'est une fonction plpgsql, et un ANALYZE y est permis (pas un VACUUM). Les vues matérialisées sont alors recalculées avec des statistiques à jour. Coût : environ 1 à 2 s (échantillon de 30 000 lignes pour une table de 20 800 lignes), à comparer aux 7 min 26 s du rafraîchissement.
2. Filet de sécurité, sur cette table seulement : `alter table bronze.raw_pages set (autovacuum_analyze_scale_factor = 0.02, autovacuum_analyze_threshold = 200)`. Le seuil passe à environ 616 lignes au lieu de 2 065, soit à peu près un autoanalyze par jour d'exports.
3. Contrôle : `last_analyze` et `last_autoanalyze` de `raw_pages` dans `gold.sante_collecte`, avec une alerte au-delà de 48 h.

Chacun de ces points demande une migration, un commit et l'accord de l'utilisateur.

### Contrôle de la matérialisation n° 8
`pipelines/controles_donnees/test_filtre_http_status.py` tourne sur la base réelle, en lecture seule, et il est lancé par `controles_donnees/lancer.py`. Pour chaque jeu, il vérifie deux points : (a) l'ancien filtre et `http_status = 200` retiennent le même ensemble de lignes ; (b) les `capture_id` de la vue sont les mêmes que les id de l'ancien filtre recalculés sur le bronze. Il faut le lancer avant la migration, puis après : 0 écart attendu les deux fois. L'option `--sans-base` ne contrôle que la construction des requêtes.

## Durée réelle du passage (03/12, 14:20 → 15:40 Paris, lecture seule)

### Méthode
- **Requêtes** : texte SQL exact rendu par le code, sans filtre ajouté. 77 requêtes du plan (`aujourdhui.REQUETES`, qui
  contient les 50 de `etat_jour.REQUETES`, les 3 sondes et `SQL_FRAICHEUR` de `passage_quotidien.py`) ; puis les requêtes de
  `lire_donnees` des 4 générateurs (fiche d'amical, fiche de ligue, rapport d'entraînement, rapport de match). Pour ces
  dernières, l'exécuteur de collecte rend les vraies lignes d'ancrage (`core.fixture` du 28/11 au 05/12 lu en base ; semaine
  d'entraînement 2026-11-29) pour que le code aille jusqu'à sa dernière requête : amical Hannover Gamblers (03/12), ligue
  Naked Spartans (05/12), rapport du match de ligue contre Póvoa Riptide (02/12). 22 requêtes de plus.
- **Mesure** : `EXPLAIN (ANALYZE)` de chaque requête, une par une, `pg_sleep(2)` avant chacune, `statement_timeout` 58 s,
  bloc annulé à la fin (aucune écriture). Durée = « Execution Time » du serveur, sans le transport ni le temps Python.
- Les requêtes du plan sont lancées par 8 en parallèle (`aujourdhui.PARALLELE`) : la durée au mur n'a pas été mesurée ; la
  somme ci-dessous est la borne haute (exécution en série).

### Total
| bloc | requêtes | somme (ms) |
|---|---|---|
| plan du jour (69 REQUETES, 3 sondes, fraîcheur) et 1re requête des 4 générateurs | 77 | 96 306 |
| fiche d'amical (après `core.fixture`) | 6 | 7 366 |
| fiche de ligue (après `core.fixture`) | 6 | 9 100 |
| rapport d'entraînement (après la semaine) | 4 | 1 313 |
| rapport de match (après `bv_match_report`, déjà compté dans le plan) | 5 | 29 073 |
| **total en série** | **98** | **143 158 ≈ 2 min 23 s** |

Chaque rapport de match supplémentaire du jour ajoute 45 376 ms (`bv_match_report` 16 303 + les 5 requêtes suivantes).
Avec deux rapports de match le même jour, le total en série atteint 188,5 s, au-dessus de 3 minutes.

### Les 10 requêtes les plus lentes
| # | requête (script) | ms | objet qui la rend lente |
|---|---|---|---|
| 1 | `bv_match_factors_by_result` (rapport de match) | 19 365 | `gold.bv_match_report`, recalculée dedans (29 093 ms à 10:45 le même jour) |
| 2 | `gold.bv_daily_alerts` (plan) | 18 303 | `gold.bv_match_report`, lue par la vue (19 554 ms à 10:45) |
| 3 | `gold.bv_match_report` (rapport de match, 1re requête) | 14 370 ; 16 303 pour le 02/12 | `silver.bv_match_player_stats` + `silver.bv_matches`, recalculées sur le bronze |
| 4 | `gold.bv_captures_manquantes` (plan) | 8 632 | `core.fixture` |
| 5 | tirs adverses (fiche de ligue) | 6 041 | `silver.bv_match_player_stats`, `silver.bv_matches` |
| 6 | `mesure_semaine` (plan) | 5 583 | `core.fixture`, `core.finance_daily`, `silver.bv_match_player_stats` (part de chacune non isolée) |
| 7 | pts/36 adverses (rapport de match) | 4 500 | `silver.bv_match_player_stats`, `silver.bv_matches` |
| 8 | minutes de ligue (fiche d'amical) | 4 448 | `silver.bv_match_player_stats`, `silver.bv_matches` |
| 9 | `core.fixture` ±10 jours (fiche d'amical) | 3 451 | `core.fixture` (vue sur 5 jeux) |
| 10 | `etat_match` (plan) | 3 351 | `core.fixture` |

Au-dessus de 10 s : **3 requêtes** (n° 1 à 3). Au-dessus de 20 s : **aucune dans cette mesure**, mais n° 1 à 0,6 s de la limite
et mesurée à 29,1 s le matin même (« Après ANALYZE »).

### 3.3 Verdict contre la cible (total < 3 min, aucune requête > 20 s)
- **Total** : tenu en série avec un seul rapport de match (2 min 23 s) ; pas tenu avec deux rapports le même jour (3 min 9 s).
- **Aucune requête > 20 s** : tenu dans cette mesure, pas de façon fiable (19,4 s ici, 29,1 s le matin).
- Une seule matérialisation suffit, n° 3 (`gold.bv_match_report` en vue matérialisée). Calcul sur les durées mesurées :
  - `bv_match_report` : lecture de 89 lignes déjà calculées, au lieu de 14,4–16,3 s ;
  - `bv_match_factors_by_result` : 19,4 − 16,3 = 3,1 s au plus ;
  - `bv_daily_alerts` : 18,3 − 14,4 = 3,9 s au plus, si le rapport n'y est calculé qu'une fois (plan non isolé : à re-mesurer).
  - Total en série : 143,2 − (14,4 + 16,3 + 14,4 ≈ 45 s) ≈ 98 s ; un rapport de match de plus n'ajoute alors que ≈ 13 s.
  Toutes les requêtes passeraient sous 10 s (la suivante est n° 4, 8,6 s).
- Coût : `core.rafraichir_vues` dure ≈ 15 s de plus (7 min 26 s aujourd'hui).
- **Ordre minimal** : 1. n° 3 seule ; re-mesurer les 3 requêtes. Rien d'autre n'est nécessaire pour la cible. Les autres
  matérialisations (n° 1, 7…) ne servent qu'au-delà de la cible.
- Texte exact de la migration, avec contrôles et retour en arrière : `docs/etudes/2026-12-03-migration-bv-match-report.md`
  (non exécutée, accord écrit requis).

### Durées brutes (ms)
Plan : derniere_capture 760 · base_taille 2 964 · bv_captures_manquantes 8 632 · bv_agenda 1 075 · bv_exports_state 261 ·
bv_daily_alerts 18 303 · bv_finance_health 1 376 · finance_health 114 · bv_position_summary 1 460 · bv_market_bargains 443 ·
bv_market_candidates 260 · bv_personnel_status 198 · joueurs_declin 992 · decisions_achat 47 · encheres_ouvertes 463 ·
transferts_recents 471 · apercus 55 · derniere_vente 371 · alertes_match 7 · objectifs 9 · dernier_officiel 2 684 ·
calendrier 2 582 · regles_agenda 13 · prospects 196 · tests_academie 5 · ps_poste 2 · ps_poids 0 · bv_sell_replacement 2 ·
tolerance_vente 0 · bv_saisie_entrainement 3 · regle_entrainement 0 · blesses 993 · fatigue_avant_match 85 ·
fatigue_amical 167 · prix_cases 516 · annonces_24h 307 · annonces_actives 276 · annonces_export 1 259 · vendre 0 ·
captures_marche 236 · matchs_ajoutes 2 587 · matchs_captes 2 670 · matchs_autres 6 · exports_hebdo 12 · amical_reglage 1 218 ·
apercus_matchs 2 999 · a_evaluer 35 · decisions_proposees 0 · bv_finance_projection 2 302 · etat_match 3 351 ·
blessures_match 1 442 · ecran_joueurs 178 · adversaires_connus 66 · fatigue_roster 975 · seuil_fatigue 5 ·
historique_global 196 · prix_achat 768 · prix_cases_poste 688 · slot_fit 1 029 · prix_cases_revente 578 · revente_stock 205 ·
reventes_recentes 376 · pages_periodiques 4 · classements 82 · matchs_ligue 383 · matchs_en_base 256 · rotation 1 ·
tests_marche 94 · mesure_semaine 5 583 · sondes 0 / 0 / 6 · SQL_FRAICHEUR 0 · fixture amical 3 451 · fixture ligue 2 455 ·
semaine d'entraînement 348 · bv_match_report (03/12) 14 370.
Générateurs : amical 322 / 375 / 1 007 / 4 448 / 29 / 1 185 · ligue 343 / 9 / 1 671 / 1 002 / 34 / 6 041 ·
entraînement 261 / 348 / 362 / 342 · rapport de match (02/12) 16 303 (non sommé : remplacé par celui du 03/12) / 19 365 / 3 124 / 1 555 / 4 500 / 529.

## Après la migration n° 1 (03/12, 14:39 → 14:55 Paris)

**Migration faite** (`bv_match_report_materialisee`, accord écrit du 03/12 ; texte : `sql/gold/094_bv_match_report_materialisee.sql`).
- Contrôle avant : n = 89, n_distinct = 89. Contrôle après : écarts 0 / 0 (définition d'origine contre vue matérialisée).
  Empreinte md5 de `gold.bv_match_report` entière et de `gold.bv_daily_alerts` : identiques avant et après.
- Rapport du dernier match de ligue (Póvoa Riptide, 02/12), lignes de `bv_match_report` et `bv_match_factors_by_result` relues
  après la migration, rejouées dans `rapport_match_basketvibe.generer` : **0 ligne différente** sur 76 contre
  `pipelines/jeu_essai/rapport_match/povoa-riptide-02-12.md`. Les autres lectures du rapport (silver, `bv_match_player_lines`)
  ne passent pas par les objets migrés : reprises de la fixture.
- Code : `rapport_match_basketvibe.lire_donnees` vérifie la fraîcheur de `gold.bv_match_report_m` (plafond 0 h) avant de lire ;
  périmée → `rafraichir_avant_aujourdhui.py --attendre --max-s 720` ; toujours périmée → « vue périmée, rafraîchissement en
  cours », jamais « aucun match ». `VUES_MAT` du passage : 8 vues.

### Durées des 3 objets (ms ; avant = 03/12 14:40, même méthode ; entre parenthèses la mesure du matin)
| objet | avant | après |
|---|---|---|
| `gold.bv_match_report` (toute la vue) | 15 853 (14 370 – 16 303) | 0,07 |
| `gold.bv_match_factors_by_result` | 11 755 (19 365) | 0,26 à 15,5 |
| `gold.bv_daily_alerts` | 16 280 (18 303) | 3 238 à 9 904 (3 mesures : 3 503, 9 904, 3 238) |

Cible < 10 s chacune : tenue ; `bv_daily_alerts` a frôlé 9,9 s une fois, juste après le rafraîchissement complet (cache froid).

### Rafraîchissement (`core.rafraichir_vues`)
- Nouvelle ligne `gold.bv_match_report_m` (rafraîchissement concurrent seul, mêmes réglages mémoire) : **12 222 ms**.
- Durée totale : **457 760 ms** (7 min 38 s) contre 445 559 ms la veille (+12,2 s). Mesurée par le job `rafraichir-demande`
  (demande `public.rafraichir_avant_aujourdhui()` à 14:43, fin 14:51:38), pas par un `select * from core.rafraichir_vues(true)`
  direct : avec le plafond de 60 s par requête de la session, ce dernier aurait été annulé, et une annulation bloque le
  rafraîchissement automatique 60 min (`core.rafraichir_bloque`).
- **Risque** : le job est plafonné à 8 min (480 s) ; marge restante 22 s. Un rafraîchissement plus long serait annulé.

### Les 10 requêtes les plus lentes du passage, re-mesurées une à une (ms)
| # | requête | avant | après |
|---|---|---|---|
| 1 | `bv_match_factors_by_result` (rapport de match) | 19 365 | 15,5 |
| 2 | `gold.bv_daily_alerts` (plan) | 18 303 | 9 904 / 3 238 |
| 3 | `gold.bv_match_report` (rapport de match) | 14 370 | 0,07 |
| 4 | `gold.bv_captures_manquantes` (plan) | 8 632 | 5 719 |
| 5 | tirs adverses (fiche de ligue) | 6 041 | 3 659 |
| 6 | `mesure_semaine` (plan) | 5 583 | 4 514 |
| 7 | pts/36 adverses (rapport de match) | 4 500 | 5 068 |
| 8 | minutes de ligue (fiche d'amical) | 4 448 | 2 524 |
| 9 | `core.fixture` ±10 jours (fiche d'amical) | 3 451 | 3 159 |
| 10 | `etat_match` (plan) | 3 351 | 3 153 |
| | **somme des 10** | **88 044** | **37 716** (pire cas) |

Les n° 4 à 10 ne lisent pas les objets migrés : leurs écarts sont du bruit de mesure (cache, charge).
**Total du passage en série** : 143 158 ms avant ; après ≈ 143 158 − 88 044 + 37 716 = **92 830 ms ≈ 1 min 33 s**
(estimation : les 88 autres requêtes reprennent leur durée de 14:20, non re-mesurées). Aucune requête au-dessus de 10 s.

### Marge du rafraîchissement (03/12, 15:20 Paris)
- Coupure : `statement_timeout` dans la commande des deux jobs pg_cron (`rafraichir-vues`, `rafraichir-demande`) ; portée de **8 à 15 min** le 03/12 (`sql/core/037_rafraichir_coupure_15min.sql`, relue). Dernière exécution complète : 457,8 s ; **marge 442 s** (contre 22 s).
- Durée par vue de la dernière exécution : **non enregistrée** (le job jette les lignes de `core.rafraichir_vues`, `pg_stat_statements.track = top`). Requête de définition de chaque vue, mesurée seule (EXPLAIN ANALYZE, mêmes réglages mémoire, plafond 55-60 s) : `gold.daily_alerts` > 55 s · `gold.bv_sell_candidates` > 55 s · `core.standing` 19,4 s · `core.player_daily` 16,7 s · `gold.match_objective` 15,1 s · `gold.bv_match_report_m` 12,2 s (rafraîchissement réel) · `gold.bv_matchs_autres` 12,0 s · `gold.bv_sell_replacement` 3,7 s. Les 6 mesurées font 79 s ; le reste des 457,8 s (≈ 379 s) va à `daily_alerts`, `bv_sell_candidates`, `core.page_meta` et à la comparaison du rafraîchissement concurrent, sans partage possible.
- Alerte du passage : 🟨 au-dessus de 10 min, 🟥 si une demande reste sans exécution réussie au-delà de 16 min (hors créneaux du passage).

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
| 8 | `silver.bv_api` (et `hn_api`, `sz_api`) | Index : filtre sur `http_status = 200` au lieu de `payload->>'status'`, index partiel `(game, source, path, captured_at desc) where http_status = 200` | Index de ~1 Mo | 6,4 s → probablement 1 à 2 s (plus de décompression pour filtrer). Effet sur toute la chaîne BasketVibe. | Il faut d'abord vérifier que `http_status` = `payload->>'status'` sur toutes les lignes (non vérifié). Changer le filtre d'une vue de base touche 234 objets : passer la recette complète. |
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
2. #8 vérifier `http_status` puis changer le filtre et créer l'index de `bv_api`, `hn_api`, `sz_api` → recette `python pipelines/recette.py --tous`.
3. #2 `bv_my_team` puis #4 `bv_matches` (vues matérialisées peu coûteuses, ajoutées à `core.rafraichir_vues`).
4. #1 puis #6 : tables incrémentales `bv_match_player_stats` et `bv_match_tactics`, avec un déclencheur `after insert` isolé et un rattrapage de l'historique ; comparer les lignes avec la vue actuelle avant de basculer.
5. #3 `bv_match_report` (vue matérialisée, peut-être inutile après l'étape 4 : à décider sur mesure).
6. #5 `sante_collecte` sur `page_meta`.
7. #7 `core.fixture`, #9 `core.finance_daily`, #10 `core.market_listing`, en surveillant la durée totale de `core.rafraichir_vues` (aujourd'hui 7 min 26 s ; plafond à fixer).
8. Archivage : seulement après le passage des compteurs sur `page_meta` et la vérification de `silver.calendrier`, une sauvegarde à jour et l'accord de l'utilisateur.

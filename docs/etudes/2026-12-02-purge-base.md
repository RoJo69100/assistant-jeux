# Purge de la base — 02/12/2026

Session du 02/12/2026, 14:39 → 15:00 (heure de Paris). Projet Supabase `smkariminvfityondmmc`, une seule session sur la base.
Résultat : **aucune ligne supprimée, aucun VACUUM lancé.** Aucun page_type de `raw_pages` ne remplit les deux conditions de B, et l'import Discord n'est pas incrémental.

## Préalable : sauvegarde

Le workflow « Sauvegarde du bronze » (run 46863987869, 02/12 10:43 UTC = 11:43 Paris) est en succès, avec ✅ pour les deux tables :
- `raw_pages` : 20 284 lignes sauvegardées = 20 284 en base jusqu'à l'id 95273 ;
- `discord_messages` : 186 839 lignes sauvegardées = 186 839 en base jusqu'à l'id 380117.

À noter : le hook de début de session affiche « SAUVEGARDE BRONZE : jamais faite ». Il lit l'état local, pas le workflow GitHub.

## A. Inventaire

### Vues et fonctions qui lisent le bronze (pg_depend récursif + définitions)

- **`bronze.raw_pages`** : au moins 384 vues ou vues matérialisées en dépendent, dans `silver`, `core`, `gold` et `adapt` (8 niveaux ou plus, la requête s'arrête à 8). Elles se répartissent ainsi :
  - 32 vues la lisent directement ;
  - `silver.bv_api`, `hn_api`, `sz_api` et `ts_api` exposent toutes les pages d'un jeu, sans filtre de page_type ni de date. Les vues en aval filtrent sur l'URL ou le chemin, pas sur `page_type`.
- **Vues avec un filtre de date** (toutes les autres lisent tout l'historique) :

  | Vue | Fenêtre |
  |---|---|
  | `gold.sante_collecte` | 60 jours (+ 7 jours) |
  | `gold.couverture_captures`, `gold.couverture_pages`, `gold.ts_effectif_bilan` | 30 jours |
  | `gold.exports_nouvelles_cles` | 3 et 30 jours |
  | `gold.bv_market_price_ref` | 21 jours |
  | `gold.base_taille`, `gold.bv_captures_manquantes`, `gold.dm_exports_etat`, `gold.ts_daily_alerts` | 7 ou 8 jours |
  | `gold.agenda`, `bv_agenda`, `bv_player_outlook`, `bv_finance_projection`, `bv_finance_season_rates`, `ts_season_calendar`, `silver.dm_fixtures`, `silver.bv_player_weekly` | 1 jour (un décalage, pas une fenêtre) |

- **Vues avec un filtre de page_type littéral** (liste exhaustive des `page_type = '…'` et `= ANY(…)`) :
  - `gold.bv_saisie_entrainement` (training), `gold.dm_ecole_scouts` (players_id), `gold.dm_exports_etat` (competitions_id, transfers) ;
  - `silver.bv_personnel_weekly` (personnel), `silver.bv_player_salary_weekly` (roster_tiles), `silver.hw_coach_market` (coach_results) ;
  - `silver.dm_facilities`, `dm_finances`, `dm_money_flow`, `dm_school`, `dm_standings`, `dm_transfers`, `dm_market` (market, market_regions-tab) ;
  - `silver.hw_*` : coaches_id, depth_chart_id, development_id, game_id, roster_id, management, player_id, statistics_id, prospect_results, rankings, recruiting_id, schedule_id, conference_id, game_tactics_id, et `hw_own` (recruiting_id, depth_chart_id, development_id, team, team_id).
- **`bronze.discord_messages`** :
  - `silver.bv_discord_messages` (aucun filtre) → `gold.bv_academy_chat`, `gold.bv_veille_feed` ;
  - `silver.hn_trade_chat` (30 jours) ;
  - `gold.base_taille` (7 jours).
- **Fonctions** :
  - écriture : `public.ingest_raw_pages`, `public.ingest_discord_messages`, `core.page_meta_rattraper` (insert) ;
  - lecture : `public.export_bronze` (sauvegarde), `public.kb_lot`, `public.kb_estimer`, `core.rafraichir_vues`, `public.rafraichir_avant_aujourdhui`.

### Copie en table silver

**Aucune.** Les tables des schémas `silver` sont des référentiels ou des saisies (`hw_ref_scout_phrases`, `hw_ref_potential_caps`, `hw_ref_position_keys`, `hn_declared`, `ts_depenses_decidees`). Toutes les autres relations silver sont des vues qui relisent `bronze.raw_pages` à chaque requête. `core.page_meta` (18 338 lignes) ne garde que les métadonnées : page_id, game, captured_at, source, page_type, url, path, status, title. Le contenu (payload) n'y est pas.

### Par page_type (captures de plus de 30 jours, au 02/12 14:45)

Total `raw_pages` : 20 284 lignes, 172,0 Mo (table + TOAST + index). Plus vieille capture : 16/10/2026.

Le tableau donne les 40 page_types les plus lourds au-delà de 30 jours. La liste complète, avec les 187 page_types, est dans la requête 10 de la session. La colonne « Lecteurs » liste les vues dont la définition contient ce page_type en littéral. Ce n'est pas une preuve qu'aucune autre vue ne les lit : les vues `*_api` exposent toutes les pages, et l'aval filtre par URL. La colonne « Copie silver » vaut « non » partout.

| Jeu / page_type | Lignes | > 30 j | Mo > 30 j | Lecteurs (littéral) | Copie silver | Décision |
|---|---|---|---|---|---|---|
| hardwood/player_id | 712 | 707 | 6,50 | hw_player_profile, hw_recruit_page | non | gardé |
| hockeynation/guide | 40 | 40 | 5,98 | — | non | gardé (guide) |
| sixzeroleague/app_competitions | 381 | 253 | 4,70 | via sz_api | non | gardé |
| hockeynation/coach_id | 745 | 740 | 3,71 | via hn_api | non | gardé |
| hockeynation/coaching-staff | 385 | 382 | 3,09 | via hn_api | non | gardé |
| basketvibe/match | 4 116 | 256 | 1,94 | bv_captures_manquantes, bv_daily_alerts | non | gardé (Match Engine) |
| hockeynation/game_id | 843 | 112 | 1,95 | via hn_api | non | gardé (Match Engine) |
| derbymanager/teams_id_squad-tab | 95 | 15 | 1,92 | via dm_pages | non | gardé |
| derbymanager/matches_id_end-tab | 20 | 7 | 1,88 | via dm_pages | non | gardé |
| sixzeroleague/app_overview | 244 | 168 | 1,51 | via sz_api | non | gardé |
| basketvibe/unknown | 1 173 | 253 | 1,45 | via bv_api | non | gardé |
| teamsoccer/dashboard_forums | 647 | 640 | 1,42 | via ts_api (ts_forum_posts) | non | gardé |
| derbymanager/market_regions-tab | 28 | 10 | 1,32 | dm_market, dm_scout_youth | non | gardé |
| sixzeroleague/app_team | 300 | 237 | 1,29 | via sz_api | non | gardé |
| basketvibe/friendly | 604 | 192 | 1,27 | bv_fixture_api, bv_amical_reglage | non | gardé (Match Engine) |
| hockeynation/club_roster_id | 90 | 55 | 1,15 | via hn_api | non | gardé |
| hardwood/prospect_results | 13 | 11 | 1,11 | hw_prospects | non | gardé |
| hockeynation/club_training_id | 188 | 125 | 1,10 | via hn_api | non | gardé |
| hardwood/game_id | 37 | 18 | 1,09 | hw_games, hw_game_box, hw_game_teams | non | gardé |
| derbymanager/teams_id_training-tab | 19 | 8 | 1,01 | via dm_pages | non | gardé |
| hockeynation/office_draft-center | 53 | 41 | 0,97 | via hn_api | non | gardé |
| derbymanager/teams_id_overview-tab | 26 | 8 | 0,94 | via dm_pages | non | gardé |
| derbymanager/teams_id_news-tab | 21 | 9 | 0,91 | via dm_pages | non | gardé |
| derbymanager/market | 18 | 6 | 0,90 | dm_market | non | gardé |
| sixzeroleague/app_transfers | 157 | 144 | 0,87 | via sz_api | non | gardé |
| teamsoccer/dashboard_squad | 182 | 161 | 0,83 | via ts_api | non | gardé |
| hockeynation/player_id | 180 | 161 | 0,68 | via hn_api | non | gardé |
| sixzeroleague/app_visit_id | 130 | 91 | 0,64 | via sz_api | non | gardé |
| derbymanager/players_id | 51 | 22 | 0,58 | dm_ecole_scouts | non | gardé |
| derbymanager/transfers | 15 | 4 | 0,58 | dm_transfers, dm_exports_etat | non | gardé |
| hockeynation/coaching-staff_id | 23 | 23 | 0,57 | via hn_api | non | gardé |
| teamsoccer/dashboard_match-viewer_id | 284 | 284 | 0,54 | via ts_api | non | gardé |
| hockeynation/office_scouting | 158 | 68 | 0,53 | via hn_api | non | gardé |
| basketvibe/transfers_global-history | 257 | 95 | 0,51 | via bv_api | non | gardé |
| basketvibe/transfers | 393 | 122 | 0,49 | bv_transfers | non | gardé |
| basketvibe/club | 350 | 140 | 0,45 | bv_captures_manquantes | non | gardé |
| hockeynation/office_finances | 48 | 44 | 0,32 | via hn_api | non | gardé |
| hockeynation/club_overview_id | 237 | 146 | 0,30 | via hn_api | non | gardé |
| teamsoccer/dashboard_matches | 231 | 199 | 0,26 | via ts_api | non | gardé |
| teamsoccer/dashboard_league | 218 | 193 | 0,28 | via ts_api | non | gardé |

« via X_api » : le page_type n'apparaît pas en littéral, mais la vue pass-through du jeu l'expose à ses vues en aval. Je n'ai pas prouvé qu'aucune vue en aval ne le lit.

### Discord

- **Import complet, pas incrémental** : `pipelines/import_discord.py` relit tous les `.txt` de `data/discord/<jeu>/` (exports DiscordChatExporter entiers). `public.ingest_discord_messages` ignore les doublons (même salon, auteur, minute et texte). Un message supprimé serait donc réinséré au prochain import du même fichier.
- **Messages de plus de 30 jours** : 174 363 sur 186 839 (93,3 %), 118,8 Mo pour la table.

  | Jeu | Messages | > 30 j | Part |
  |---|---|---|---|
  | hockeynation | 156 000 | 155 849 | 99,9 % |
  | basketvibe | 24 544 | 17 262 | 70,3 % |
  | sixzeroleague | 620 | 426 | 68,7 % |
  | hardwood | 869 | 419 | 48,2 % |
  | derbymanager | 864 | 407 | 47,1 % |

  DerbyManager, Hardwood, HockeyNation et SixZeroLeague (avec majuscules) : 3 942 messages, tous de moins de 30 jours. Le nom du jeu y est écrit avec une casse différente, voir « À corriger ».
- **Citations** :
  - aucune par id de message : 0 dans `learn.decision`, et les nombres trouvés par grep dans `docs/` et `outputs/` sont des années (« Discord 2026 ») ;
  - `kb.claim` contient 745 affirmations de source `discord`, dont 337 avec une référence : salon et date (« QA 10-27 », « #general »), ligne de fichier (« D:L215 ») ou empreinte (« C:2c7a4c »). Elles désignent des messages anciens sans leur id.

### ids bronze cités

grep « bronze NNNNN » dans `docs/` et `outputs/` : 22 ids distincts. `kb.*` et `learn.*` ne citent aucun page_id (`learn.decision.evidence` : 0 mention de bronze ou de page_id). Ce point est sans effet, puisque rien n'est supprimé.

## B. Suppression

| Cible | Condition | Constat | Lignes supprimées |
|---|---|---|---|
| discord_messages > 30 j | import incrémental | import complet (dédoublonnage) | 0 |
| raw_pages > 30 j | aucune vue ne lit **et** copie en table silver | aucun page_type n'a de copie silver ; au moins 384 vues relisent le bronze | 0 |

## C. VACUUM et mesures

- Aucun VACUUM lancé : rien n'a été supprimé, et `discord_messages` n'a pas été réduite (condition du VACUUM FULL).
- Mesures du 02/12 vers 14:50 (avant = après) :
  - `pg_database_size` : 357,5 Mo ;
  - 5 plus grosses relations (taille totale) : `bronze.raw_pages` 172,0 Mo · `bronze.discord_messages` 118,8 Mo · `public.dugout_matches` 24,4 Mo · `core.page_meta` 6,5 Mo · `kb.claim` 5,7 Mo.
  - Lignes mortes : `pg_stat_all_tables` affiche 0 ligne vivante et 0 ligne morte pour `raw_pages`. Les statistiques ne sont pas à jour (aucun autovacuum ni analyze enregistré), donc pas de chiffre fiable.

## À corriger (non fait, hors périmètre)

- `discord_messages.game` mélange deux casses (`hockeynation` / `HockeyNation`…).
- Le hook de début de session dit « sauvegarde jamais faite » alors que le workflow est vert.

## Ce qui permettrait de libérer de l'espace (décisions de l'utilisateur)

1. **Discord HockeyNation 2022-2025** (155 849 messages, environ 90 % de la table) : il faut d'abord rendre l'import incrémental (`--after` de DiscordChatExporter, ou ignorer les messages antérieurs à un seuil) ; ensuite purger, puis VACUUM FULL.
2. **raw_pages** : comme silver est entièrement en vues, purger l'historique fait perdre les séries hebdomadaires (salaires, personnel, finances, classements). La voie sûre est de matérialiser ces séries en tables silver, puis de purger les page_types concernés.

# Base Supabase — mesure du 02/12/2026 (lecture seule) et plan de rétention (rien exécuté)

Taille mesurée : pg_database_size = 357 Mo (le tableau de bord en dit 390 : écart non expliqué, je ne sais pas d'où il vient).

## 15 plus grosses relations (Mo : total / table / index / toast)
| relation | total | table | index | toast |
|---|---|---|---|---|
| bronze.raw_pages | 171,8 | 13,4 | 7,0 | 151,4 |
| bronze.discord_messages | 118,8 | 69,7 | 49,0 | 0 |
| public.dugout_matches | 24,4 | 23,6 | 0,7 | 0 |
| core.page_meta | 6,5 | 5,6 | 0,6 | 0,3 |
| kb.claim | 5,7 | 3,1 | 2,6 | 0 |
| pg_catalog.pg_rewrite | 3,8 | 0,2 | 0,1 | 3,5 |
| pg_catalog.pg_attribute | 3,3 | 2,0 | 1,3 | 0 |
| core.player_daily | 2,6 | 2,3 | 0,3 | 0 |
| pg_catalog.pg_depend | 2,4 | 0,9 | 1,5 | 0 |
| pg_catalog.pg_proc | 2,3 | 1,5 | 0,6 | 0,2 |
| pg_catalog.pg_statistic | 1,7 | 0,6 | 0,1 | 1,0 |
| cron.job_run_details | 1,4 | 1,1 | 0,2 | 0 |
| learn.decision | 0,9 | 0,7 | 0,1 | 0,1 |
| pg_catalog.pg_class | 0,7 | 0,4 | 0,3 | 0 |
| pg_catalog.pg_description | 0,6 | 0,4 | 0,2 | 0 |

Par schéma : bronze 290,6 · public 25,7 · pg_catalog 19,8 · core 10,0 · kb 5,8 · le reste < 2.

## bronze.raw_pages (taille de ligne compressée, 14 jours)
- Par jour (Paris) : 18/11 0,4 · 19/11 3,0 · 20/11 0,3 · 22/11 0,0 · 23/11 1,0 · 24/11 0,6 · 25/11 7,4 · 26/11 0,6 · 27/11 3,7 · 30/11 6,5 · 01/12 2,4 → ≈ 26 Mo / 14 j ≈ 1,9 Mo/jour.
- Par type (14 j) : basketvibe match 10,3 · hockeynation game_id 5,4 · basketvibe friendly 1,4 · standings 1,4 · le reste < 1 chacun.
- Plus de 30 jours : 66,8 Mo (9 380 lignes ; en tête hardwood player_id 6,5, hockeynation guide 6,0, sixzeroleague app_competitions 4,7).
- Captures identiques (même jeu, type et payload_sha256) : 953 lignes en trop ≈ 4,5 Mo (derbymanager squad-tab 2,2, hockeynation coach_id 1,0…).

## bronze.discord_messages
- 186 839 lignes, aucun doublon exact (index unique jeu/canal/auteur/heure/contenu, 38 Mo à lui seul).
- Import par lots : 157 582 lignes le 23/10, 10 182 le 01/12 (≈ 6,5 Mo).

## Croissance par schéma
- bronze : ≈ 1,9 Mo/jour (raw_pages) + lots Discord (≈ 6,5 Mo le 01/12).
- public, core, kb, gold : non mesurable par jour (pas de date d'insertion lue) — inconnu.
- Les +60 Mo en 5 jours ne sont pas retrouvés : ≈ 19 Mo de lignes sur 27/11–01/12 ; le reste, je ne sais pas.

## Plan de rétention (dans l'ordre, rien exécuté, aucun index ajouté)
0. Avant tout : vérifier qu'aucune vue silver/core ne relit un bronze plus vieux que 30 jours (sinon l'historique disparaît des vues). Le bronze est « immuable » dans l'architecture : la suppression demande ton accord écrit.
1. Archive sur ton disque local, hors dépôt : `python -I pipelines/sauvegarde_bronze.py` (jamais lancée ; ~/backups/assistant-jeux/, NDJSON gzip). 0 Mo libéré.
2. Suppression des captures identiques de raw_pages (garder la plus ancienne) : ≈ 4,5 Mo.
3. Suppression de raw_pages de plus de 30 jours déjà archivées : ≈ 66,8 Mo (une partie recoupe l'étape 2).
4. Discord : suppression des messages déjà lus par la veille et archivés : gain inconnu tant que la date de lecture n'est pas mesurée.
5. VACUUM FULL, le plus petit d'abord, hors des heures de collecte : core.page_meta (1 232 lignes mortes, ≤ 6,5 Mo), puis bronze.raw_pages (rend ≈ 70 Mo ; réécrit ≈ 100 Mo, qui tiennent dans 357 + 100 < 500), puis discord_messages seulement si l'étape 4 a supprimé quelque chose.
Total sûr : ≈ 70 Mo (≈ 357 → 290 Mo), soit ≈ 5 semaines à 1,9 Mo/jour hors lots Discord.

# Croissance de la base Supabase — 04/12/2026

Mesures du 04/12/2026 vers 11:30 (heure de Paris), projet `smkariminvfityondmmc`. **Lecture seule : rien supprimé, créé ni modifié.**
Outil : connecteur Supabase, `select` uniquement. `pipelines/sql.py` refuse `pg_column_size(payload)` (bronze), d'où le connecteur.
Les « Mo de payload » = `pg_column_size(payload)` (taille compressée, hors index et surcoût TOAST).

## 1. Taille actuelle

- `pg_database_size` = **367,8 Mo** (357 le 02/12 selon `2026-12-02-retention-base.md`, 361 le 03/12 selon la demande). Limite plan gratuit : 500 Mo, reste 132,2 Mo.
- Le tableau de bord affichait 390 Mo le 02/12 contre 357 par `pg_database_size` : écart de 33 Mo **non expliqué** (déjà signalé le 02/12). Si l'écart persiste, le reste réel est de ≈ 99 Mo. Je ne sais pas laquelle des deux mesures déclenche la limite.

### Tables (total = table + TOAST + index), 4 schémas demandés

| Schéma.table | Total Mo | dont index Mo | Lignes |
|---|---|---|---|
| bronze.raw_pages | 178,48 | 8,27 | 21 325 |
| bronze.discord_messages | 118,76 | 48,95 | 186 839 |
| core.page_meta | 6,94 | 0,66 | 18 338 (estim.) |
| core.player_daily | 2,78 | 0,33 | 2 077 |
| core.standing | 0,41 | 0,13 | 430 |
| gold.bv_matchs_autres | 0,14 | 0,05 | 411 |
| gold.match_objective | 0,11 | — | 29 |
| gold.daily_alerts | 0,10 | — | 101 |
| gold.bv_match_report_m | 0,09 | — | 89 |
| core.page_reader | 0,08 | — | 130 |

Les 24 autres tables de bronze/silver/gold/core font ≤ 0,06 Mo chacune (liste complète : requête `pg_class`, 34 relations au total). Les vues ne pèsent rien.
Hors périmètre mais gros : `public.dugout_matches` 24,35 Mo (aucune ligne datée des 8 derniers jours : ne grossit pas), `kb.claim` 5,72, `cron.job_run_details` 1,41, `learn.decision` 0,86. Catalogue : `pg_rewrite` 3,84, `pg_attribute` 3,35 (stables depuis le 02/12).
Les statistiques (`pg_stat_user_tables`) sont remises à zéro : lignes mortes et bloat = **inconnus**.

## 2. Croissance sur 7 jours

### bronze.raw_pages (date d'insertion, heure de Paris, Mo de payload)

| Jour | Lignes | Mo | dont basketvibe/match | dont hockeynation/game_id | dont basketvibe/friendly | dont basketvibe/standings | reste |
|---|---|---|---|---|---|---|---|
| 27/11 | 658 | 3,45 | 1,60 | 0,49 | 0,25 | 0,20 | 0,91 |
| 28–29/11 | 0 | 0 | — | — | — | — | — |
| 30/11 | 1 226 | 6,04 | 3,19 | 0,43 | 0,20 | 0,36 | 1,86 |
| 01/12 | 526 | 2,27 | 0,10 | 1,54 | 0,21 | 0,02 | 0,40 |
| 02/12 | 555 | 2,17 | 0,32 | 0,48 | 0,16 | 0,07 | 1,14 |
| 03/12 | 435 | 2,13 | 1,28 | 0 | 0,08 | 0,16 | 0,61 |
| 04/12 (partiel) | 90 | 0,23 | 0 | 0 | 0,04 | 0,04 | 0,15 |

Moyenne 27/11–03/12 : **2,29 Mo/jour de payload**. Le total mesuré de la table (171,8 → 178,5 Mo entre le 02/12 et le 04/12, soit ≈ 3,6 Mo/jour) dépasse le payload : index, TOAST et un écart **non expliqué** d'environ 1,3 Mo/jour.

### bronze.discord_messages

- 0 ligne insérée depuis le 01/12 18:52 ; table stable à 118,8 Mo (02/12 → 04/12), 186 839 lignes (= sauvegarde du 02/12).
- Croissance **par lots** : 3 854 lignes le 08/11 et 10 182 le 01/12 (≈ 6,5 Mo mesurés le 02/12). Aucun autre jour d'insertion sur 30 jours. Lissé : 14 036 lignes en 30 jours × 0,64 Ko = ≈ 0,3 Mo/jour (estimation).
- 174 962 lignes ont plus de 30 jours (publiées depuis le 17/02/2022). Elles sont lues par `silver.bv_discord_messages` sans filtre de date.

## 3. Top 10 des postes qui grossissent

| # | Poste | Mo/jour | Source |
|---|---|---|---|
| 1 | raw_pages hors payload (index, TOAST, écart non expliqué) | ≈ 1,3 | 3,6 mesuré − 2,29 |
| 2 | raw_pages · basketvibe/match | 0,93 | 6,49 Mo / 7 j (1 096 lignes) |
| 3 | raw_pages · hockeynation/game_id | 0,42 | 2,94 Mo / 7 j (511 lignes) |
| 4 | discord_messages (import par lots, lissé 30 j) | ≈ 0,3 | estimation |
| 5 | core.page_meta | 0,24 | 6,5 → 6,94 Mo en 1,85 j ; 435–555 lignes/jour |
| 6 | raw_pages · basketvibe/friendly | 0,13 | 0,89 Mo / 7 j |
| 7 | raw_pages · basketvibe/standings | 0,12 | 0,82 Mo / 7 j |
| 8 | raw_pages · basketvibe/transfers | 0,08 | 0,56 Mo / 7 j |
| 9 | raw_pages · basketvibe/standings_players | 0,08 | 0,55 Mo / 7 j |
| 10 | raw_pages · basketvibe/player | 0,06 | 0,42 Mo / 7 j |

Le reste de `raw_pages` (autres page_types) ≈ 0,47 Mo/jour. Total attribué ≈ 4,1 Mo/jour ; croissance totale mesurée de la base : **5,4 Mo/jour** (357 → 367,8 en ≈ 2 jours) ; 4,7 Mo/jour selon la demande. Les ≈ 1,3 Mo/jour d'écart ne sont pas attribués (pas de date d'insertion sur les autres tables).

### Date de saturation (500 Mo)

| Hypothèse | Rythme | Reste | Jours | Date |
|---|---|---|---|---|
| `pg_database_size`, rythme de la demande | 4,7 | 132,2 | 28 | **01/01/2027** |
| `pg_database_size`, rythme mesuré | 5,4 | 132,2 | 24 | 28/12/2026 |
| écart du tableau de bord conservé (≈ 99 Mo) | 4,7 | 99 | 21 | 25/12/2026 |
| idem, rythme mesuré | 5,4 | 99 | 18 | **22/12/2026** |

Fourchette : **22/12/2026 – 01/01/2027**. Les pics du 30/11 (6 Mo) viennent des matchs ; un jour de semaine calme fait ≈ 2,2 Mo de payload.

## 4. Purge possible sur les postes du top 3 (rien supprimé)

| Poste | Candidat | Lignes | Mo libérés | Fait utile perdu ? |
|---|---|---|---|---|
| 1. raw_pages hors payload | doublons exacts (même jeu, page_type, payload_sha256) | 973 | 0,54 | non (identiques) |
| | index `raw_pages_game_idx1` identique à `raw_pages_game_idx` | — | 0,2 | non |
| 2. basketvibe/match | doublons exacts | ≈ 0 | 0,01 | non |
| | anciennes captures d'une même URL, 379 lignes (322 de taille ±10 % de la dernière, 305 de plus de 14 jours, **16 plus petites** que la dernière : captures partielles possibles) | 379 | ≈ 2,4 (379 × 6,4 Ko moyen, estimation) | **non prouvé** : contenu non comparé, Match Engine |
| 3. hockeynation/game_id | doublons exacts | 0 | 0 | — |
| | anciennes captures d'une même URL (512 lignes anciennes sur 413 URL, URL nulles incluses) | ≤ 512 | ≤ 3,8 | **non prouvé** : contenu non comparé |

Total des doublons exacts de `raw_pages` : 227 groupes, 973 lignes, **0,54 Mo** seulement. L'étude du 02/12 donnait 4,5 Mo (953 lignes) : écart d'unité ou de méthode, je ne sais pas lequel est exact ; la mesure d'aujourd'hui est en taille compressée.
Sans perte prouvée : **≈ 0,75 Mo**. Avec les anciennes captures match et game_id, après comparaison de contenu : ≤ 7 Mo.

### Levier hors top 3 (le seul qui compte)

L'index unique `discord_messages_game_channel_author_posted_local_content_s_key` pèse **37,7 Mo** (186 839 lignes). Le remplacer par un index unique sur un hash md5 de la clé (≈ 45 octets × 186 839 ≈ 8,4 Mo) libérerait **≈ 29 Mo sans supprimer une ligne**. Estimation non testée ; `public.ingest_discord_messages` (clause `ON CONFLICT`) est à adapter et n'a pas été lue dans cette étude.
Autre piste : valeurs de `game` en casse mixte dans `discord_messages` (`Hardwood`/`hardwood`, `DerbyManager`/`derbymanager`…), ≈ 5 000 lignes, < 1 Mo : sans effet sur la taille.

## Conclusion

Purge maximale réaliste ≈ 7 Mo de données (sous réserve de comparer les contenus) + ≈ 29 Mo d'index Discord = **≈ 36 Mo ≈ 8 jours de croissance** : elle repousse la saturation sans l'arrêter (≈ 140 Mo/mois).

**Pro (25 $/mois), à décider avant le 18/12/2026** (4 jours avant la date de saturation la plus proche, 22/12 ; la purge de l'index Discord ne gagne que ≈ 6 jours).

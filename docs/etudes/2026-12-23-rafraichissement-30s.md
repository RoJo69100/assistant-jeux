# Rafraîchissement des vues en moins de 30 s — 23/12/2026

Statut : approuvée le 23/12 ; lots 1 (047) et 3 (048) appliqués ; lot 2 obtenu par le lot 1 ; lots 4 (049) et 5 (le passage attend, 180 s au plus) faits.

## Pourquoi
Ce matin : exports finis à 10:51:24, vues à jour à 11:03:26 (trois rafraîchissements enchaînés de 5 à 6 min, plan sorti en code 2). Demande de l'utilisateur : un export d'un match ou du marché doit être pris en compte en 30 s.

## Objectif
- Un export BasketVibe (match ou marché) : vues à jour **30 s** au plus après la demande.
- Mêmes résultats qu'aujourd'hui (colonnes, types, règles de calcul).
- Non-objectifs : changer le plan du jour, les userscripts, `bronze.raw_pages`, le délai de 15 min ; aller sur une offre payante.

## Cause
Chaque rafraîchissement refait les 8 vues depuis le JSON brut ; les vues extraites sont relues plusieurs fois et l'optimiseur estime mal leur volume (étude du 22/12). La demande n'est prise qu'au job de la minute suivante.

## Mesures (23/12, base réelle, transaction annulée à chaque fois)
Méthode : les vues `silver` lues par la chaîne sont copiées dans des tables temporaires, la chaîne est recréée au-dessus, puis chronométrée.

| Calcul au-dessus des tables | s |
|---|---|
| ventes (`bv_sell_candidates`, aujourd'hui ≈ 125 s) : 11 lignes, 0 écart avec la vue en base | 1,2 |
| état des exports | 3,3 |
| objectif de match | 0,5 |
| remplaçants, rapport de match | 0,2 chacun |
| alertes par jeu (5), marché, calendrier, classement, matchs adverses, joueurs par jour | ≤ 0,1 chacun |
| **somme** | **≈ 6** |

| Extraction (préparation des tables) | s |
|---|---|
| BasketVibe, 18 objets en une fois | 27,4 |
| dont `bv_api` 6,4 · `calendrier` 5,5 · stats de match 5,2 · `bv_matches` 1,3 · enchères 1,7 · classement 1,7 | |

Non vérifié :
- **l'assemblage de `daily_alerts` au-dessus des tables n'a pas fini** dans le délai d'essai (55 s, préparation comprise), alors que chaque morceau prend 0,1 à 3,3 s ;
- aucune mesure de bout en bout sur la base matérialisée, ni pendant un autre rafraîchissement ;
- place prise par les nouvelles tables (base : 306 Mo sur 500).

## Approches
- **A, proposée : une couche extraite matérialisée.** Chaque vue d'extraction lourde devient une vue matérialisée ; la vue `silver` du même nom la lit, donc ses lecteurs ne changent pas. Une table n'est refaite que si une page d'un type qu'elle lit est arrivée. Pas de logique incrémentale : chaque table est recalculée entière depuis le brut.
- B : tables alimentées page par page. Le plus rapide, mais les règles d'extraction sont écrites deux fois et peuvent diverger du brut.
- C : ne recalculer que les vues touchées, sans couche extraite. Un match relance quand même les calculs lourds.

## Conception (A)
1. Pour chaque extraction : `silver.<nom>_src` (définition actuelle), `silver.<nom>_m` (vue matérialisée de `_src`, index unique), `silver.<nom>` = `select * from _m`. `security_invoker` et droits de `assistant_ro` conservés.
2. `core.extraction (nom, jeu, types_de_page, ordre)` : la liste des tables, ce que chacune lit, l'ordre de recalcul.
3. `core.rafraichir_vues` : recalcule d'abord les tables dont un type de page a du nouveau (dans l'ordre), puis les 8 vues. Le rafraîchissement automatique de l'heure recalcule **tout** : il rattrape une dépendance oubliée.
4. `daily_alerts` : chaque morceau (alertes par jeu, état des exports, calendrier, marché) est rangé dans une table avant l'assemblage.
5. Job `rafraichir-demande` : toutes les 10 s au lieu de chaque minute (pg_cron 1.6.4 le permet).
6. `passage_quotidien.py --apres-exports` : attend la fin du rafraîchissement au lieu de sortir en code 2.

Effet attendu (somme de mesures, pas une mesure) : export d'un match ≈ 20 s, du marché ≈ 10 s, tout BasketVibe d'un coup ≈ 35 s.

Conséquence à accepter : les lectures directes des vues extraites voient l'état du **dernier rafraîchissement**, plus la page arrivée à l'instant.

## Lot 1 — mesuré après application (23/12, demande de 11:54, journal du rafraîchissement)
0 écart sur les ventes (11 lignes). Total **165 s** (avant : 386 s à 10:57). Extractions 17 s · ventes 7 s (avant 136) · rapport de match 2,7 s (51) · matchs adverses 4,6 s (38) · remplaçants 0,8 s (16) · alertes 72 s (87) · classement 20 s · joueurs par jour 22 s · objectif 15 s. Place : 31 Mo (base 338 Mo sur 500).

## Lot 3 — mesuré après application (23/12, demande de 12:14, pages BasketVibe et Hockey Nation en attente)
Total **42,3 s** (165 s après le lot 1, 386 s avant). Extractions ≈ 23 s (stats de match 11,7 · matchs 6,1) · alertes 3 s (72) · classement 0,2 s (20) · joueurs par jour 0,8 s (22) · objectif 0,4 s (15). Attente avant démarrage : 32 s (job à la minute).
Écart à la conception : une pièce n'est recalculée que si son jeu a une page en attente ; tout est recalculé en automatique et au premier rafraîchissement du jour.

## Lot 4 — mesuré après application (23/12, 12:42 à 12:45)
- Demande réelle de 12:44:25 : démarrage 12:44:31, fin 12:44:47 (**22 s** de la demande aux vues à jour, calcul 16,1 s ; aucune page de match nouvelle).
- Simulations annulées en fin de transaction : export d'un match 21,0 s de calcul, du marché 15,5 s. Avec 10 s d'attente au pire : ≈ 31 s et 26 s.
- `silver.bv_fixture_api_t` : 4 438 lignes, 0 manquante, 0 en trop ; 35 Mo (base 384 Mo sur 500).

Écart à la conception (accord de l'utilisateur, 23/12) : les pages de match sont copiées dans une table au fil des arrivées, au lieu d'être recalculées entières.
Non mesuré : un vrai export de match de bout en bout.

## Lots (un commit chacun, test écrit avant)
| Lot | Contenu | Preuve |
|---|---|---|
| 1 | chaîne des ventes | 0 écart, durée lue dans `core.rafraichi_journal` |
| 2 | matchs et rapport | 0 écart |
| 3 | alertes et le reste | assemblage de `daily_alerts` mesuré d'abord ; 0 écart |
| 4 | recalcul par type de page, job à 10 s | export d'un match ≤ 30 s |
| 5 | le passage attend | test de régression du code 2 |

Chaque lot a son retour arrière en tête de migration (remettre le corps de `_src` dans la vue). Si un lot dépasse sa cible, on s'arrête et on le dit.

## Laissé à la réalisation
Liste exacte des extractions à matérialiser (les lourdes seulement), clés des index uniques, types de page de chaque table.

## Gabarit « que faire »
Reporté : aucun bloc de `docs/attentes/gabarit-que-faire-basketvibe.md` ne change, seule la vitesse des vues lues par le plan change.

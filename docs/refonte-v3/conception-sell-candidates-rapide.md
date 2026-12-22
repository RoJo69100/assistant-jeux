# Conception — accélérer gold.bv_sell_candidates (22/12/2026)

Statut : approuvée et appliquée le 22/12 (migration 098). Approche A.

## Pourquoi
Le rafraîchissement du passage lancé à 10:54 (Paris) a été coupé à 11:09 par le délai de 15 min, pendant `gold.bv_sell_candidates`, puis bloqué 60 min. Le plan du jour n'a donc pas de données fraîches.

## Mesures du 22/12 (base réelle)
| Mesure | Durée |
|---|---|
| Rafraîchissement complet, 08:21 UTC | 872 s |
| dont `gold.bv_sell_candidates` | 426 s (moyenne de la veille : 408 s) |
| `gold.bv_match_player_lines` lue en entier, puis filtrée sur la ligue | 8 s |
| la même, 4 colonnes et filtre ligue poussé dans la vue | > 55 s (coupée) |
| Requête réécrite complète (11 joueurs) | 45 s |

Cause : l'optimiseur estime 1 ligne partout (expressions sur le JSON brut). Quand le filtre `competition = 'league'` descend dans `bv_match_player_lines`, la lecture devient très lente ; la vue actuelle le fait deux fois.
Déduit des plans estimés et des durées ; pas de plan avec durées réelles de la vue actuelle.

## Objectif et limites
- But : `gold.bv_sell_candidates` sous 90 s dans `core.rafraichi_journal`.
- Attendu pour le total : environ 240 s un jour normal, 490 s dans les conditions de ce matin (calcul, pas mesure).
- Inchangés : colonnes, types, règles de calcul, délai de 15 min, blocage de 60 min, jobs, autres vues.
- Non traité : ce matin, d'autres vues étaient 2 à 7 fois plus lentes (`bv_matchs_autres` 108 s contre 15 s). Cause inconnue.

## Approches
- **A, retenue** : réécrire `gold.bv_sell_candidates_src` avec des CTE `as materialized`. Une migration, retour arrière simple.
- B : matérialiser les vues silver communes. Gain plus large, mais plus de vues à rafraîchir et risque de données périmées.
- Écartée : relever le délai. Elle masque la cause.

## Changement
1. Migration `sql/gold/098_bv_sell_candidates_rapide.sql` : `create or replace view gold.bv_sell_candidates_src`, `security_invoker` conservé.
   - `as materialized` sur `bv_player_outlook`, `bv_potential_estimate`, `bv_match_player_lines`, `bv_slot_fit`, `bv_roster_now`.
   - Point clé : `bv_match_player_lines` est lue sans filtre, la ligue est filtrée ensuite.
   - Retour arrière en tête de fichier : recréer la vue avec le corps de 089.
2. Test de régression écrit avant : le CTE des minutes de 098 donne les mêmes résultats que celui de 089 (12 min sur 4 matchs = 3,0), et la lecture des lignes n'est pas filtrée dans le CTE matérialisé.

## Preuve
- Comparaison faite avec la vue matérialisée de 10:35 : pour les 11 joueurs communs, seuls `best_slot`, `rank_in_slot` et `available_players` diffèrent. 4 joueurs sans PS ont disparu de l'effectif entre-temps, ce qui peut l'expliquer ; l'égalité stricte n'est pas prouvée, elle repose sur des règles de calcul identiques.
- Après application : durée lue dans `core.rafraichi_journal`. Au-dessus de 90 s, la correction est insuffisante.

## Gabarit « que faire »
Reporté : aucun bloc de `docs/attentes/gabarit-que-faire-basketvibe.md` ne change, seule la vitesse d'une vue lue par le plan change.

# Rejeu du rapport d'entraînement par le code (étape 1d-ii, 03/12/2026)

Commande : `python -I pipelines/rapport_entrainement_basketvibe.py --jour <jour> --sans-conseils` ; données figées dans
`pipelines/jeu_essai/rapport_entrainement/<jour>.json`. Règles : bloc `rapport_entrainement` de `docs/attentes/jeux/basketvibe.yaml`.

Limite des données : `silver.bv_player_weekly` ne garde qu'un relevé par joueur et par semaine ; pour la semaine du 22/11, le seul
relevé encore en base est celui du 27/11 (recapture), **postérieur** aux changements du 26/11. Les rejeux des 23, 25 et 26/11 lisent
donc les réglages saisis après le 26/11 (Baron 3 pts, Bernard 2 pts, Bourdon présent), pas ceux que voyait l'agent.

## Différences avec les briefs de l'agent

| Brief | Agent | Script | Raison |
|---|---|---|---|
| 23/11 | 12 × garder | 13 × garder (avec Bourdon) | Décisions identiques. Bourdon et les réglages Baron/Bernard : relevé du 27/11 (limite ci-dessus). |
| 23/11 | attendus Baron 1,60, Bernard 2,20 | Baron et Bernard principale « inconnu » | Gain de la semaine mesuré sur l'ancien réglage (Passes, Rebond) ; le relevé lu porte le nouveau. |
| 25/11 | 12 × garder | 13 × garder | Identique, même raison de données. |
| 26/11 | **changer** Bernard (Rebond → 2 pts / Défense) et Baron (Passes → 3 pts / Défense) | garder | Aucune règle sourcée ne s'applique : Rebond de Bernard 72 et Passes de Baron 61 sont sous 75 et 80 (`entre_75_80`, `au_dela_80`). L'agent a changé sur une projection de PS à 16 entraînements, qui n'est ni dans le skill ni dans la fiche. Si cette projection doit décider, elle devient une règle du YAML avec sa source. |
| 26/11 | Cousin à saisir s'il est signé | absent | Joueur non signé : hors de `silver.bv_player_weekly`. |
| 30/11 | 11 × garder | 11 × garder | Identique. |
| 30/11 | attendu = gain de la semaine précédente (Boyer 1,111 ; Bonnet 0,750 ; Gimenez 0,675 ; Legrand 1,190) | table × âge × niveau (Boyer 1,023 ; Bonnet 0,735 ; Gimenez 0,661 ; Legrand 1,152) | Le script applique la formule du skill (potentiel P du cycle précédent, facteur d'âge de `gold.bv_potential_estimate`) ; tous les écarts restent sous la tolérance de 0,15. |
| 30/11 | Bourdon attendu « 1,15 à 1,50 (C-144) » | inconnu (première mesure) | Pas de potentiel estimé avant la semaine du 29/11. |
| 30/11 | Boyer potentiel « 5 ou 6 » | 5 | Règle de la fiche : 2 valeurs seulement si moins de 2 semaines concordantes ; 7 semaines concordent. |
| 30/11 | statuts C-144, C-145, C-146 reportés à la main | conseil du cycle écrit dans `conseils.yaml` (type g), jugé au 06/12 | Étape 1d-ii, point 3. |

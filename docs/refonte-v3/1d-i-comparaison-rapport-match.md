# Étape 1d-i — rapport du code contre les briefs J12 et J13 (03/12/2026)

Sorties comparées : `pipelines/jeu_essai/rapport_match/eindhoven-wizards-30-11.md` (J13) et `chara-legends-28-11.md` (J12),
contre `outputs/basketvibe/briefs/2026-11-30-match-eindhoven.md` et `2026-11-30-match.md`. Données lues le 03/12 (fixtures figées).

Cause commune de toutes les différences de moyennes : `gold.bv_match_factors_by_result` couvre toute la ligue en base (S1 + S2) et
compte aujourd'hui 18 V / 18 D, J13 et J14 compris ; les briefs l'ont lue le 30/11 (17 V / 18 D pour J13, un autre périmètre pour J12).

## J13 Eindhoven Wizards
| Section | Brief | Rapport du code | Raison |
|---|---|---|---|
| En-tête | brief amont cité, compteur d'échecs (C-177, C-178) | aucun | le compteur d'échecs juge des leviers en prose : pas dans les sections demandées |
| Résultat | W 117-107 ext., +10 | identique | — |
| Facteurs | FT rate 45,1 / 28,4 ; moy. V 31,4 / 26,3 ; eFG V 53,9 / 45,9 ; OREB V 29,7 / 24,4 | même match ; moy. V 32,5 / 25,9, 53,4 / 46,1, 29,3 / 24,5 | moyennes relues le 03/12 (voir cause commune) |
| Facteur principal | les lancers, puis l'OREB | FT rate (+10,1), puis OREB (−2,0) | même conclusion, par la règle du YAML (écart au différentiel moyen des victoires) |
| Quarts | −5, −1, −4, +20 ; fatigue adverse « plausible, non prouvée » | identiques ; Q4 +20 décisif | aucune phrase libre : la fatigue adverse n'est pas écrite |
| Meilleurs | Lefebvre, Bonnet (aux points) | Lefebvre (1,28/min), Bernard (0,83/min, 12 min) | classement par éval/min à 12 min ou plus (YAML) ; Bonnet 0,53/min |
| Plus faible | Bourdon | Bourdon (0,12/min) | identique |
| Au-delà de 36 min | Gimenez 48 | Gimenez 48 + acquis ME (−2,62 pts, 930 / 465) | acquis demandé |
| Focus adverse | Bosman 26,1 %, de Boer 19,3 % en Light ; Huisman absent (grille) | mêmes parts ; tous les joueurs, dont Huisman Intense à 0 min | tableau complet de la vue |
| Contrôlable / chance | jugement en prose | aucun | aucune phrase libre |
| Conseils | C-177 et C-178 jugés en détail | C-174, C-177, C-178 repris mot pour mot du journal | déjà jugés : statuts repris sans réécriture ; C-174 cite « (J13) » |
| Grille 0 à 5 | intégrité, plan sauvegardé, timeouts | aucune | hors des sections demandées |
| Tableau des joueurs | 7 colonnes + remarque | 13 colonnes, mêmes valeurs | LF, 3 pts, rebonds en colonnes au lieu de la remarque |
| Pistes | 1 Gimenez → 36 ; 2 Light de Boer → Normal ; 3 Fournier FG% | 1 Gimenez → 36 ; 2 Light de Boer → Normal ; 3 Intense Huisman absent | piste 3 du brief sans règle du YAML : retirée ; « Intense sur un absent » est une règle |

## J12 Chara legends
| Section | Brief | Rapport du code | Raison |
|---|---|---|---|
| Forme | brief de passage : actions de J13, compteur, décisions, grille, amicaux | rapport du seul match J12 | le rapport couvre un match ; le plan du jour reste au que-faire |
| Résultat | W 108-92 dom. | identique, +16 | — |
| Facteurs | défense du tir, eFG adv. 39,5 contre 45,6 ; pertes et OREB adverses défavorables | eFG principal (+7,9) ; pertes −8,4 et OREB −8,3 | même lecture ; moyennes relues le 03/12 |
| Quarts | +10, −8, +1, +13 | identiques ; Q4 +13 décisif | — |
| Joueurs | Lefebvre 1,03, Fournier 0,78 ; Bourdon 0,21 | identiques | même règle (éval/min) |
| Focus adverse | Díaz 28,0 %, Navarro 23,0 % en Light ; Molina 0 min | identiques, tableau complet | — |
| Conseils | C-144, C-146, C-150, C-149, C-151, C-153 jugés | C-149 seul (repris) | les autres ne citent pas J12 dans leur critère (entraînement, finances, amicaux) |
| Victoires / défaites S2 | tableau n = 12 et corrélations | aucun | non demandé ; la vue gold couvre S1 + S2 |
| Amicaux | 29/11 et 30/11 | aucun | rapport réservé à la ligue et à la coupe |
| Pistes | 4 points pour J13 | Light Díaz, Light Navarro, Intense Molina absent | règles du YAML seulement ; le point 1 du brief (Light → Normal) est la même règle |

## Ce qui reste à l'agent
- Défaite : `analyste` continue sur le rapport (consigne du passage). Compteur d'échecs, contrôlable/chance et grille : prose de l'agent, sans chiffre nouveau.
- Conseils ouverts sans critère machine : « critère à écrire » (C-180 en J14) ; une entrée `rapport_match.criteres` par conseil les rend calculables (C-182 : non conforme, Q4 −4).

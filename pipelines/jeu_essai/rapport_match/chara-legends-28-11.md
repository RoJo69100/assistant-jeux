# Rapport de match BasketVibe — J12 Chara legends, 28/11/2026

Horizon : toute action est pour aujourd'hui. Chiffres calculés par `pipelines/rapport_match_basketvibe.py` (règles : YAML `rapport_match`) ; aucun chiffre écrit par un agent.

## 1. Résultat
- **W 108-92** (dom.), marge +16, ligue J12 (`gold.bv_match_report` : `my_result`, `margin`).

## 2. Facteurs du résultat (`gold.bv_match_report` contre `gold.bv_match_factors_by_result`, ligue : 18 V / 18 D)
| Facteur | Nous | Adv. | Diff. | Moy. victoires (nous / adv.) | Moy. défaites (nous / adv.) | Écart au diff. moyen des victoires |
|---|---|---|---|---|---|---|
| eFG % | 54,7 | 39,5 | +15,2 | 53,4 / 46,1 | 44,3 / 54,2 | +7,9 |
| pertes % | 17,0 | 12,9 | −4,1 | 15,7 / 20,0 | 17,7 / 15,1 | −8,4 |
| OREB % | 29,3 | 32,8 | −3,5 | 29,3 / 24,5 | 20,1 / 27,3 | −8,3 |
| FT rate | 27,1 | 18,0 | +9,1 | 32,5 / 25,9 | 31,5 / 28,1 | +2,5 |
| 3 pts % | 33,3 | 22,5 | +10,8 | 31,2 / 26,5 | 27,3 / 32,8 | +6,1 |
Pertes : différentiel = adversaire − nous. Facteur principal (plus grand écart dans le sens du résultat, règle de lecture) : **eFG %** (+7,9 pts).

## 3. Marges par quart (`quarter_margins`)
- Q1 +10 · Q2 −8 · Q3 +1 · Q4 +13 ; quart décisif (plus grande marge dans le sens du résultat) : **Q4 +13**.

## 4. Joueurs (`gold.bv_match_player_lines`, éval/min, 12 min ou plus)
- Meilleurs : Lefebvre 29 pts, éval 37 en 36 min (1,03/min, +15) ; Fournier 14 pts, éval 28 en 36 min (0,78/min, +24).
- Plus faible : Bourdon 7 pts, éval 5 en 24 min (0,21/min, −7).
- Au-delà de 36 min : aucun.

## 5. Focus adverse (calcul de `gold.bv_match_opp_focus` sur silver ; part de tirs = FGA / FGA de l'équipe)
| Joueur | Poste | Min | Pts | FG | Part de tirs | Notre focus |
|---|---|---|---|---|---|---|
| Félix Díaz | PG | 48,0 | 19 | 9/28 | 28,0 % | light |
| Edmundo Navarro | C | 48,0 | 30 | 12/23 | 23,0 % | light |
| Benjamín Moreno | SG | 48,0 | 18 | 5/22 | 22,0 % | normal |
| Jordi Durán | C | 48,0 | 19 | 7/13 | 13,0 % | normal |
| Cándido Hernández | PF | 37,0 | 2 | 1/12 | 12,0 % | normal |
| Baltasar Vázquez | SF | 11,0 | 4 | 1/2 | 2,0 % | light |
| Cristóbal Molina | SF | 0,0 | 0 | 0/0 | 0,0 % | intense |
| Fidel Soler | C | 0,0 | 0 | 0/0 | 0,0 % | light |
| Fortunato Romero | PG | 0,0 | 0 | 0/0 | 0,0 % | light |
| Gorka Suárez | SG | 0,0 | 0 | 0/0 | 0,0 % | light |
| Javier Aguayo | PF | 0,0 | 0 | 0/0 | 0,0 % | normal |
| Yago Vargas | PG | 0,0 | 0 | 0/0 | 0,0 % | light |
Focus de l'adversaire sur nos joueurs : inconnu (absent de la base).

## 6. Contrôle des conseils (`outputs/basketvibe/learnings.md`)
- **C-149** : déjà jugé, repris tel quel. Statut : ouvert (confiance faible : une rencontre passée, rotation Q3 testée une fois) Effet : **partiel (2026-11-30)** : `sauvegarde_match` vrai (`gold.bv_etat_match`) ; Richard, Bonnet, Gimenez, Lefebvre, Fournier 36 min, Durand 0, aucun `over_36` ; mais Boyer 12 (prévu 24), Bernard 24, Bourdon 24 (non prévu dans C-149, venu de C-150), Legrand 0 (prévu 12) ; Molina `our_focus` = intense mais 0 min (critère « Molina < 25 pts » vide) ; Díaz (28,0 %) et Navarro (23,0 %, 30 pts) en Light, donc critère « aucun light > 6 % » **non tenu** ; `oreb_pct` 29,3 ≥ 15 ok ; Q3 +1 > −5 ok
- Autres conseils ouverts, qui ne visent pas ce match : 125.

## 7. Pistes (règles `rapport_match.pistes`, 3 au plus)
1. Light sur Félix Díaz (28,0 % des tirs, rang 1 du match) : Normal au moins contre ce joueur — n = 2 matchs (L-033, L-043) ; source : manuel M§6.6.5 (Light seulement sur les peu utilisés) ; learnings L-033, L-043.
2. Light sur Edmundo Navarro (23,0 % des tirs, rang 2 du match) : Normal au moins contre ce joueur — n = 2 matchs (L-033, L-043) ; source : manuel M§6.6.5 (Light seulement sur les peu utilisés) ; learnings L-033, L-043.
3. Intense sur Cristóbal Molina, qui n'a pas joué : l'Intense n'a porté sur personne — n = 1 match (L-043 : Molina 0 min en J12) ; source : learnings L-043 (la Preview ne dit pas qui joue).

## 8. Joueurs
| Joueur | Poste | Min | Pts | FG | 3 pts | LF | Reb | Pd | Pertes | Fautes | +/- | Éval |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Lefebvre | PF | 36 | 29 | 13/23 | 0/2 | 3/6 | 17 | 0 | 2 | 3 | +15 | 37 |
| Bonnet | SG | 36 | 21 | 7/15 | 5/13 | 2/2 | 1 | 2 | 4 | 2 | +15 | 12 |
| Gimenez | SF | 36 | 16 | 5/10 | 0/2 | 6/7 | 3 | 4 | 4 | 5 | +24 | 17 |
| Fournier | C | 36 | 14 | 6/9 | 0/0 | 2/4 | 19 | 1 | 1 | 2 | +24 | 28 |
| Richard | PG | 36 | 4 | 2/4 | 0/0 | 0/0 | 1 | 10 | 1 | 5 | +24 | 13 |
| Bernard | C | 24 | 10 | 5/13 | 0/0 | 0/0 | 10 | 0 | 3 | 2 | −7 | 9 |
| Bourdon | SF | 24 | 7 | 2/7 | 2/4 | 1/2 | 2 | 3 | 2 | 2 | −7 | 5 |
| Boyer | PG | 12 | 7 | 3/4 | 0/0 | 1/2 | 0 | 0 | 0 | 1 | −8 | 5 |

Victoire : pas d'`analyste`.

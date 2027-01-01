# Rapport de match BasketVibe — Amical Montreal Frenchies, 01/01/2027

Horizon : toute action est pour aujourd'hui. Chiffres calculés par `pipelines/rapport_match_basketvibe.py` (règles : YAML `rapport_match`) ; aucun chiffre écrit par un agent.

## 1. Résultat
- **L 116-118** (dom.), marge −2, amical (`gold.bv_match_report` : `my_result`, `margin`).

## 2. Facteurs du résultat (`gold.bv_match_report` contre `gold.bv_match_factors_by_result`, amical : 42 V / 36 D)
| Facteur | Nous | Adv. | Diff. | Moy. victoires (nous / adv.) | Moy. défaites (nous / adv.) | Écart au diff. moyen des défaites |
|---|---|---|---|---|---|---|
| eFG % | 56,5 | 57,5 | −1,0 | 56,8 / 47,9 | 49,2 / 55,9 | +5,7 |
| pertes % | 15,2 | 15,7 | +0,5 | 14,7 / 16,6 | 16,4 / 14,2 | +2,7 |
| OREB % | 24,4 | 20,5 | +3,9 | 25,6 / 21,9 | 21,9 / 25,8 | +7,8 |
| FT rate | 17,2 | 40,0 | −22,8 | 28,1 / 20,9 | 23,7 / 25,8 | −20,7 |
| 3 pts % | 42,9 | 36,4 | +6,5 | 34,6 / 26,0 | 29,4 / 33,7 | +10,8 |
Pertes : différentiel = adversaire − nous. Facteur principal (plus grand écart dans le sens du résultat, règle de lecture) : **FT rate** (−20,7 pts).

## 3. Marges par quart (`quarter_margins`)
- Q1 −12 · Q2 +21 · Q3 0 · Q4 −11 ; quart décisif (plus grande marge dans le sens du résultat) : **Q1 −12**.

## 4. Joueurs (`gold.bv_match_player_lines`, éval/min, 12 min ou plus)
- Meilleurs : Bernard 22 pts, éval 42 en 36 min (1,17/min, +9) ; Fournier 7 pts, éval 9 en 12 min (0,75/min, −11).
- Plus faible : Leclerc 4 pts, éval 4 en 36 min (0,11/min, −23).
- Au-delà de 36 min : aucun.

## 5. Focus adverse (calcul de `gold.bv_match_opp_focus` sur silver ; part de tirs = FGA / FGA de l'équipe)
| Joueur | Poste | Min | Pts | FG | Part de tirs | Notre focus |
|---|---|---|---|---|---|---|
| Jackson Robinson | SG | 24,0 | 31 | 12/13 | 16,3 % | normal |
| Matthew Stewart | SF | 24,0 | 29 | 10/12 | 15,0 % | normal |
| Matthew Gagnon | C | 24,0 | 13 | 6/11 | 13,8 % | normal |
| Dominic Caron | PF | 24,0 | 6 | 2/7 | 8,8 % | normal |
| Matthew Gagné | SG | 12,0 | 2 | 1/6 | 7,5 % | normal |
| Matthew Roy | PG | 12,0 | 12 | 2/6 | 7,5 % | normal |
| Evan Bouchard | PF | 24,0 | 6 | 2/5 | 6,3 % | normal |
| Clyde Thomas | PG | 12,0 | 2 | 1/4 | 5,0 % | normal |
| Mason Anderson | C | 24,0 | 5 | 2/4 | 5,0 % | normal |
| Asher Campbell | SF | 12,0 | 2 | 0/3 | 3,8 % | normal |
| Hunter Thompson | PG | 12,0 | 3 | 1/3 | 3,8 % | normal |
| Asher Wilson | SG | 12,0 | 2 | 1/2 | 2,5 % | normal |
| Dainoras Mockus | SF | 12,0 | 0 | 0/2 | 2,5 % | normal |
| Nolan Murphy | PG | 12,0 | 5 | 2/2 | 2,5 % | normal |
Focus de l'adversaire sur nos joueurs : inconnu (absent de la base).

## 6. Contrôle des conseils (`outputs/basketvibe/conseils.yaml`, critères machine)
- **C-244** : **conforme** — test E2 niveau B : focus de tir 3 à l'écran (cran 2, référence, déjà en base) (agressivité écran 3, zone Perimeter, focus 3)
  - defense_tier des joueurs entrés = 2 (attendu = 2) : oui
  - joueurs au-delà de 36 min = 0 (attendu = 0) : oui
- Autres conseils ouverts, qui ne visent pas ce match : 5.

## 7. Pistes (règles `rapport_match.pistes`, 3 au plus)
Aucune piste.

## 8. Joueurs
| Joueur | Poste | Min | Pts | FG | 3 pts | LF | Reb | Pd | Pertes | Fautes | +/- | Éval |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Bernard | C | 36 | 22 | 10/13 | 1/1 | 1/1 | 20 | 2 | 1 | 4 | +9 | 42 |
| Boyer | PG | 36 | 22 | 10/16 | 1/1 | 1/2 | 4 | 1 | 4 | 1 | −2 | 16 |
| Legrand | PF | 36 | 22 | 10/18 | 0/1 | 2/2 | 8 | 0 | 3 | 2 | +9 | 22 |
| Baron | PG | 36 | 14 | 5/11 | 0/0 | 4/5 | 2 | 6 | 1 | 5 | +10 | 14 |
| Bourdon | SF | 36 | 14 | 6/11 | 0/2 | 2/3 | 5 | 1 | 3 | 4 | +9 | 12 |
| Leclerc | SG | 36 | 4 | 2/11 | 0/0 | 0/2 | 0 | 8 | 3 | 4 | −23 | 4 |
| Lefebvre | PF | 12 | 11 | 5/8 | 0/0 | 1/1 | 1 | 0 | 1 | 2 | −11 | 8 |
| Fournier | C | 12 | 7 | 3/5 | 1/2 | 0/0 | 2 | 0 | 0 | 1 | −11 | 9 |

Amical : un test, jugé par ses conseils.

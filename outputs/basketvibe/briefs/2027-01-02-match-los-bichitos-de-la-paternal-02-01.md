# Rapport de match BasketVibe — Amical Los Bichitos de la Paternal, 02/01/2027

Horizon : toute action est pour aujourd'hui. Chiffres calculés par `pipelines/rapport_match_basketvibe.py` (règles : YAML `rapport_match`) ; aucun chiffre écrit par un agent.

## 1. Résultat
- **W 114-99** (dom.), marge +15, amical (`gold.bv_match_report` : `my_result`, `margin`).

## 2. Facteurs du résultat (`gold.bv_match_report` contre `gold.bv_match_factors_by_result`, amical : 43 V / 36 D)
| Facteur | Nous | Adv. | Diff. | Moy. victoires (nous / adv.) | Moy. défaites (nous / adv.) | Écart au diff. moyen des victoires |
|---|---|---|---|---|---|---|
| eFG % | 59,6 | 50,0 | +9,6 | 56,8 / 47,9 | 49,2 / 55,9 | +0,7 |
| pertes % | 14,8 | 16,9 | +2,1 | 14,7 / 16,6 | 16,4 / 14,2 | +0,2 |
| OREB % | 23,7 | 27,7 | −4,0 | 25,6 / 22,1 | 21,9 / 25,8 | −7,5 |
| FT rate | 3,2 | 22,7 | −19,5 | 27,6 / 21,0 | 23,7 / 25,8 | −26,1 |
| 3 pts % | 34,5 | 25,0 | +9,5 | 34,6 / 26,0 | 29,4 / 33,7 | +0,9 |
Pertes : différentiel = adversaire − nous. Facteur principal (plus grand écart dans le sens du résultat, règle de lecture) : **3 pts %** (+0,9 pts).

## 3. Marges par quart (`quarter_margins`)
- Q1 +12 · Q2 −4 · Q3 +6 · Q4 +1 ; quart décisif (plus grande marge dans le sens du résultat) : **Q1 +12**.

## 4. Joueurs (`gold.bv_match_player_lines`, éval/min, 12 min ou plus)
- Meilleurs : Bernard 20 pts, éval 32 en 36 min (0,89/min, +3) ; Fournier 19 pts, éval 21 en 24 min (0,88/min, +13).
- Plus faible : Legrand 12 pts, éval 11 en 36 min (0,31/min, +14).
- Au-delà de 36 min : aucun.

## 5. Focus adverse (calcul de `gold.bv_match_opp_focus` sur silver ; part de tirs = FGA / FGA de l'équipe)
| Joueur | Poste | Min | Pts | FG | Part de tirs | Notre focus |
|---|---|---|---|---|---|---|
| Ignacio Martínez | PF | 36,0 | 14 | 6/17 | 19,3 % | normal |
| Ariel Villa | PF | 48,0 | 18 | 9/15 | 17,0 % | normal |
| Sebastián Farias | C | 24,0 | 13 | 5/13 | 14,8 % | normal |
| Dobromir Angelov | C | 48,0 | 12 | 5/10 | 11,4 % | normal |
| Lucas Figueroa | SF | 12,0 | 13 | 5/10 | 11,4 % | normal |
| Ángel Ortiz | PG | 48,0 | 12 | 5/9 | 10,2 % | normal |
| Salvador Ferrari | PG | 12,0 | 5 | 2/7 | 8,0 % | normal |
| Tomás Zapata | SG | 12,0 | 12 | 4/7 | 8,0 % | normal |
| Candelario Altamirano | C | 0,0 | 0 | 0/0 | 0,0 % | normal |
| Gian Alegre | PF | 0,0 | 0 | 0/0 | 0,0 % | normal |
| Kevin Quiroga | PG | 0,0 | 0 | 0/0 | 0,0 % | normal |
Focus de l'adversaire sur nos joueurs : inconnu (absent de la base).

## 6. Contrôle des conseils (`outputs/basketvibe/conseils.yaml`, critères machine)
- **C-250** : **conforme** — test E2 niveau A : focus de tir 5 à l'écran (cran 4, 3 pts) sur deux tireurs (Baron et Bourdon) (agressivité écran 3, zone Perimeter, focus 3)
  - defense_tier des joueurs entrés = 2 (attendu = 2) : oui
  - joueurs au-delà de 36 min = 0 (attendu = 0) : oui
- Autres conseils ouverts, qui ne visent pas ce match : 9.

## 7. Pistes (règles `rapport_match.pistes`, 3 au plus)
Aucune piste.

## 8. Joueurs
| Joueur | Poste | Min | Pts | FG | 3 pts | LF | Reb | Pd | Pertes | Fautes | +/- | Éval |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Bernard | C | 36 | 20 | 10/13 | 0/0 | 0/0 | 14 | 3 | 4 | 1 | +3 | 32 |
| Bourdon | SF | 36 | 20 | 7/16 | 6/13 | 0/0 | 5 | 1 | 2 | 4 | +19 | 16 |
| Boyer | PG | 36 | 17 | 7/16 | 2/8 | 1/1 | 3 | 6 | 2 | 3 | +9 | 18 |
| Leclerc | SG | 36 | 16 | 8/16 | 0/1 | 0/0 | 3 | 3 | 1 | 2 | +3 | 15 |
| Legrand | PF | 36 | 12 | 6/13 | 0/0 | 0/0 | 5 | 1 | 1 | 3 | +14 | 11 |
| Baron | PG | 36 | 10 | 4/4 | 1/1 | 1/2 | 4 | 6 | 3 | 4 | +14 | 16 |
| Fournier | C | 24 | 19 | 9/16 | 1/6 | 0/0 | 9 | 0 | 2 | 0 | +13 | 21 |

Amical : un test, jugé par ses conseils.

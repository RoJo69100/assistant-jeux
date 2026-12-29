# Rapport de match BasketVibe — Amical Barcelona Jaguars, 29/12/2026

Horizon : toute action est pour aujourd'hui. Chiffres calculés par `pipelines/rapport_match_basketvibe.py` (règles : YAML `rapport_match`) ; aucun chiffre écrit par un agent.

## 1. Résultat
- **W 117-98** (dom.), marge +19, amical (`gold.bv_match_report` : `my_result`, `margin`).

## 2. Facteurs du résultat (`gold.bv_match_report` contre `gold.bv_match_factors_by_result`, amical : 40 V / 35 D)
| Facteur | Nous | Adv. | Diff. | Moy. victoires (nous / adv.) | Moy. défaites (nous / adv.) | Écart au diff. moyen des victoires |
|---|---|---|---|---|---|---|
| eFG % | 53,2 | 46,4 | +6,8 | 56,5 / 47,9 | 49,0 / 55,9 | −1,8 |
| pertes % | 8,0 | 18,0 | +10,0 | 15,0 / 16,5 | 16,4 / 14,2 | +8,5 |
| OREB % | 29,8 | 28,0 | +1,8 | 25,4 / 21,8 | 21,8 / 25,9 | −1,8 |
| FT rate | 29,8 | 34,9 | −5,1 | 28,0 / 21,4 | 23,9 / 25,4 | −11,7 |
| 3 pts % | 26,7 | 24,3 | +2,4 | 34,6 / 25,9 | 29,0 / 33,6 | −6,3 |
Pertes : différentiel = adversaire − nous. Facteur principal (plus grand écart dans le sens du résultat, règle de lecture) : **pertes %** (+8,5 pts).

## 3. Marges par quart (`quarter_margins`)
- Q1 +1 · Q2 +23 · Q3 −8 · Q4 +3 ; quart décisif (plus grande marge dans le sens du résultat) : **Q2 +23**.

## 4. Joueurs (`gold.bv_match_player_lines`, éval/min, 12 min ou plus)
- Meilleurs : Bernard 26 pts, éval 40 en 36 min (1,11/min, +16) ; Lefebvre 9 pts, éval 10 en 12 min (0,83/min, +3).
- Plus faible : Baron 2 pts, éval 9 en 32 min (0,28/min, +12).
- Au-delà de 36 min : aucun.

## 5. Focus adverse (calcul de `gold.bv_match_opp_focus` sur silver ; part de tirs = FGA / FGA de l'équipe)
| Joueur | Poste | Min | Pts | FG | Part de tirs | Notre focus |
|---|---|---|---|---|---|---|
| Gael Suárez | SF | 24,0 | 7 | 3/12 | 14,5 % | normal |
| Alfonso Alfaro | SG | 24,0 | 11 | 3/11 | 13,3 % | normal |
| Justo Acevedo | SF | 24,0 | 19 | 7/11 | 13,3 % | normal |
| Esteban Avila | C | 24,0 | 15 | 4/9 | 10,8 % | normal |
| Hernán Arce | C | 24,0 | 11 | 4/9 | 10,8 % | normal |
| Mateo Delgado | SG | 24,0 | 17 | 7/9 | 10,8 % | normal |
| Jacinto Sanz | PG | 24,0 | 6 | 1/8 | 9,6 % | normal |
| Eloy Miranda | PG | 24,0 | 3 | 1/5 | 6,0 % | normal |
| Hipólito Núñez | PF | 24,0 | 3 | 1/5 | 6,0 % | normal |
| Hilario Torres | PF | 24,0 | 6 | 3/4 | 4,8 % | normal |
| Baltasar Quintana | SG | 0,0 | 0 | 0/0 | 0,0 % | normal |
| Fortunato Alcántara | C | 0,0 | 0 | 0/0 | 0,0 % | normal |
Focus de l'adversaire sur nos joueurs : inconnu (absent de la base).

## 6. Contrôle des conseils (`outputs/basketvibe/conseils.yaml`, critères machine)
- **C-237** : **conforme** — test E2 niveau A : focus de tir 5 à l'écran (cran 4, 3 pts) sur deux tireurs (Baron et Bourdon) (agressivité écran 3, zone Perimeter, focus 3)
  - defense_tier des joueurs entrés = 2 (attendu = 2) : oui
  - joueurs au-delà de 36 min = 0 (attendu = 0) : oui
- Autres conseils ouverts, qui ne visent pas ce match : 18.

## 7. Pistes (règles `rapport_match.pistes`, 3 au plus)
Aucune piste.

## 8. Joueurs
| Joueur | Poste | Min | Pts | FG | 3 pts | LF | Reb | Pd | Pertes | Fautes | +/- | Éval |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Legrand | PF | 36 | 27 | 11/28 | 1/3 | 4/11 | 10 | 1 | 3 | 3 | +16 | 11 |
| Bernard | C | 36 | 26 | 11/18 | 0/2 | 4/4 | 16 | 3 | 0 | 2 | +16 | 40 |
| Leclerc | SG | 36 | 20 | 9/16 | 0/1 | 2/2 | 3 | 1 | 1 | 2 | −4 | 19 |
| Boyer | PG | 36 | 19 | 7/11 | 0/0 | 5/6 | 4 | 3 | 1 | 0 | +27 | 20 |
| Bourdon | SF | 36 | 12 | 4/7 | 3/6 | 1/3 | 6 | 0 | 0 | 4 | +16 | 16 |
| Baron | PG | 32 | 2 | 1/4 | 0/2 | 0/0 | 2 | 7 | 1 | 6 | +12 | 9 |
| Lefebvre | PF | 12 | 9 | 4/7 | 0/0 | 1/2 | 5 | 1 | 1 | 1 | +3 | 10 |
| Fournier | C | 12 | 2 | 1/3 | 0/1 | 0/0 | 4 | 2 | 1 | 1 | +3 | 5 |
| Bonnet | SG | 4 | 0 | 0/0 | 0/0 | 0/0 | 0 | 1 | 0 | 2 | +6 | 1 |

Amical : un test, jugé par ses conseils.

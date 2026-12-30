# Rapport de match BasketVibe — Amical Bologna Ravens, 30/12/2026

Horizon : toute action est pour aujourd'hui. Chiffres calculés par `pipelines/rapport_match_basketvibe.py` (règles : YAML `rapport_match`) ; aucun chiffre écrit par un agent.

## 1. Résultat
- **W 123-92** (dom.), marge +31, amical (`gold.bv_match_report` : `my_result`, `margin`).

## 2. Facteurs du résultat (`gold.bv_match_report` contre `gold.bv_match_factors_by_result`, amical : 41 V / 35 D)
| Facteur | Nous | Adv. | Diff. | Moy. victoires (nous / adv.) | Moy. défaites (nous / adv.) | Écart au diff. moyen des victoires |
|---|---|---|---|---|---|---|
| eFG % | 59,3 | 45,6 | +13,7 | 56,6 / 47,9 | 49,0 / 55,9 | +5,0 |
| pertes % | 14,0 | 17,8 | +3,8 | 14,9 / 16,5 | 16,4 / 14,2 | +2,2 |
| OREB % | 29,3 | 27,5 | +1,8 | 25,5 / 22,0 | 21,8 / 25,9 | −1,7 |
| FT rate | 31,4 | 17,8 | +13,6 | 28,1 / 21,3 | 23,9 / 25,4 | +6,8 |
| 3 pts % | 31,6 | 28,6 | +3,0 | 34,5 / 26,0 | 29,0 / 33,6 | −5,5 |
Pertes : différentiel = adversaire − nous. Facteur principal (plus grand écart dans le sens du résultat, règle de lecture) : **FT rate** (+6,8 pts).

## 3. Marges par quart (`quarter_margins`)
- Q1 +11 · Q2 +10 · Q3 +8 · Q4 +2 ; quart décisif (plus grande marge dans le sens du résultat) : **Q1 +11**.

## 4. Joueurs (`gold.bv_match_player_lines`, éval/min, 12 min ou plus)
- Meilleurs : Legrand 15 pts, éval 15 en 12 min (1,25/min, +2) ; Lefebvre 26 pts, éval 36 en 36 min (1,00/min, +29).
- Plus faible : Baron 5 pts, éval 5 en 36 min (0,14/min, +20).
- Au-delà de 36 min : aucun.

## 5. Focus adverse (calcul de `gold.bv_match_opp_focus` sur silver ; part de tirs = FGA / FGA de l'équipe)
| Joueur | Poste | Min | Pts | FG | Part de tirs | Notre focus |
|---|---|---|---|---|---|---|
| Nino Bruni | SG | 24,0 | 15 | 7/15 | 16,7 % | normal |
| Leonardo Cenci | C | 36,9 | 5 | 1/12 | 13,3 % | normal |
| Elia Messina | SG | 24,0 | 8 | 3/11 | 12,2 % | normal |
| Matteo Palmieri | PG | 24,0 | 19 | 6/11 | 12,2 % | normal |
| Fabio Cesari | PF | 24,0 | 12 | 5/9 | 10,0 % | normal |
| Francesco Merlo | PG | 24,0 | 8 | 3/8 | 8,9 % | normal |
| Aldo Guerra | PF | 22,4 | 5 | 2/7 | 7,8 % | normal |
| Amadeo Valentini | C | 11,1 | 2 | 1/6 | 6,7 % | normal |
| Giorgio Costantini | SF | 24,0 | 11 | 5/6 | 6,7 % | normal |
| Costantino Bruno | SF | 24,0 | 7 | 3/5 | 5,6 % | normal |
| Baldo Esposito | PF | 1,6 | 0 | 0/0 | 0,0 % | normal |
| Gaudenzio Baldini | SF | 0,0 | 0 | 0/0 | 0,0 % | normal |
Focus de l'adversaire sur nos joueurs : inconnu (absent de la base).

## 6. Contrôle des conseils (`outputs/basketvibe/conseils.yaml`, critères machine)
- **C-242** : **conforme** — test E2 niveau A : focus de tir 5 à l'écran (cran 4, 3 pts) sur deux tireurs (Baron et Bourdon) (agressivité écran 3, zone Perimeter, focus 3)
  - defense_tier des joueurs entrés = 2 (attendu = 2) : oui
  - joueurs au-delà de 36 min = 0 (attendu = 0) : oui
- Autres conseils ouverts, qui ne visent pas ce match : 21.

## 7. Pistes (règles `rapport_match.pistes`, 3 au plus)
Aucune piste.

## 8. Joueurs
| Joueur | Poste | Min | Pts | FG | 3 pts | LF | Reb | Pd | Pertes | Fautes | +/- | Éval |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Lefebvre | PF | 36 | 26 | 9/17 | 0/1 | 8/8 | 15 | 1 | 1 | 3 | +29 | 36 |
| Bourdon | SF | 36 | 21 | 7/16 | 4/10 | 3/3 | 6 | 2 | 2 | 0 | +29 | 21 |
| Boyer | PG | 36 | 20 | 8/12 | 0/1 | 4/5 | 4 | 6 | 3 | 3 | +23 | 22 |
| Bernard | C | 36 | 19 | 7/12 | 0/0 | 5/9 | 11 | 1 | 2 | 3 | +29 | 26 |
| Leclerc | SG | 36 | 11 | 5/6 | 0/0 | 1/2 | 4 | 3 | 2 | 0 | +21 | 16 |
| Baron | PG | 36 | 5 | 2/6 | 1/3 | 0/0 | 2 | 6 | 4 | 3 | +20 | 5 |
| Legrand | PF | 12 | 15 | 7/10 | 1/1 | 0/0 | 3 | 0 | 0 | 1 | +2 | 15 |
| Fournier | C | 12 | 6 | 3/7 | 0/3 | 0/0 | 4 | 0 | 0 | 0 | +2 | 6 |

Amical : un test, jugé par ses conseils.

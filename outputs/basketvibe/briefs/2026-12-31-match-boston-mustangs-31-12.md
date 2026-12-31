# Rapport de match BasketVibe — Amical Boston Mustangs, 31/12/2026

Horizon : toute action est pour aujourd'hui. Chiffres calculés par `pipelines/rapport_match_basketvibe.py` (règles : YAML `rapport_match`) ; aucun chiffre écrit par un agent.

## 1. Résultat
- **W 148-84** (dom.), marge +64, amical (`gold.bv_match_report` : `my_result`, `margin`).

## 2. Facteurs du résultat (`gold.bv_match_report` contre `gold.bv_match_factors_by_result`, amical : 42 V / 35 D)
| Facteur | Nous | Adv. | Diff. | Moy. victoires (nous / adv.) | Moy. défaites (nous / adv.) | Écart au diff. moyen des victoires |
|---|---|---|---|---|---|---|
| eFG % | 64,1 | 47,7 | +16,4 | 56,8 / 47,9 | 49,0 / 55,9 | +7,5 |
| pertes % | 2,9 | 20,0 | +17,1 | 14,7 / 16,6 | 16,4 / 14,2 | +15,2 |
| OREB % | 31,7 | 20,0 | +11,7 | 25,6 / 21,9 | 21,8 / 25,9 | +8,0 |
| FT rate | 30,3 | 5,7 | +24,6 | 28,1 / 20,9 | 23,9 / 25,4 | +17,4 |
| 3 pts % | 38,5 | 27,0 | +11,5 | 34,6 / 26,0 | 29,0 / 33,6 | +2,9 |
Pertes : différentiel = adversaire − nous. Facteur principal (plus grand écart dans le sens du résultat, règle de lecture) : **FT rate** (+17,4 pts).

## 3. Marges par quart (`quarter_margins`)
- Q1 +8 · Q2 +24 · Q3 +17 · Q4 +15 ; quart décisif (plus grande marge dans le sens du résultat) : **Q2 +24**.

## 4. Joueurs (`gold.bv_match_player_lines`, éval/min, 12 min ou plus)
- Meilleurs : Lefebvre 26 pts, éval 29 en 12 min (2,42/min, +15) ; Bernard 24 pts, éval 38 en 36 min (1,06/min, +49).
- Plus faible : Fournier 2 pts, éval 2 en 12 min (0,17/min, +15).
- Au-delà de 36 min : aucun.

## 5. Focus adverse (calcul de `gold.bv_match_opp_focus` sur silver ; part de tirs = FGA / FGA de l'équipe)
| Joueur | Poste | Min | Pts | FG | Part de tirs | Notre focus |
|---|---|---|---|---|---|---|
| Clarence Berg | PF | 24,0 | 18 | 8/13 | 14,8 % | normal |
| Dan Gardner | C | 24,0 | 6 | 2/11 | 12,5 % | normal |
| Jamal Foster | SF | 24,0 | 12 | 5/11 | 12,5 % | normal |
| Jeremiah Powell | C | 24,0 | 10 | 5/11 | 12,5 % | normal |
| Adrian Coleman | PF | 24,0 | 13 | 5/10 | 11,4 % | normal |
| Dale Cook | SG | 24,0 | 11 | 5/10 | 11,4 % | normal |
| Douglas Bryan | PG | 24,0 | 8 | 4/8 | 9,1 % | normal |
| Trevon Edwards | SF | 24,0 | 6 | 3/7 | 8,0 % | normal |
| Amari Moore | PG | 24,0 | 0 | 0/4 | 4,5 % | normal |
| Dewey Ferguson | SG | 24,0 | 0 | 0/3 | 3,4 % | normal |
| Chester Long | PF | 0,0 | 0 | 0/0 | 0,0 % | normal |
| Jordan Bishop | PG | 0,0 | 0 | 0/0 | 0,0 % | normal |
Focus de l'adversaire sur nos joueurs : inconnu (absent de la base).

## 6. Contrôle des conseils (`outputs/basketvibe/conseils.yaml`, critères machine)
- **C-243** : **conforme** — test E2 niveau B : focus de tir 3 à l'écran (cran 2, référence, déjà en base) (agressivité écran 3, zone Perimeter, focus 3)
  - defense_tier des joueurs entrés = 2 (attendu = 2) : oui
  - joueurs au-delà de 36 min = 0 (attendu = 0) : oui
- Autres conseils ouverts, qui ne visent pas ce match : 4.

## 7. Pistes (règles `rapport_match.pistes`, 3 au plus)
Aucune piste.

## 8. Joueurs
| Joueur | Poste | Min | Pts | FG | 3 pts | LF | Reb | Pd | Pertes | Fautes | +/- | Éval |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Legrand | PF | 36 | 35 | 13/27 | 0/2 | 9/11 | 12 | 2 | 0 | 0 | +49 | 34 |
| Bourdon | SF | 36 | 25 | 10/14 | 3/5 | 2/2 | 7 | 5 | 0 | 0 | +49 | 35 |
| Bernard | C | 36 | 24 | 9/14 | 1/1 | 5/7 | 20 | 1 | 1 | 1 | +49 | 38 |
| Boyer | PG | 36 | 17 | 8/10 | 0/0 | 1/4 | 1 | 5 | 1 | 1 | +47 | 17 |
| Leclerc | SG | 36 | 10 | 5/9 | 0/0 | 0/1 | 2 | 4 | 1 | 1 | +40 | 11 |
| Baron | PG | 36 | 9 | 4/8 | 1/3 | 0/0 | 4 | 6 | 0 | 1 | +56 | 16 |
| Lefebvre | PF | 12 | 26 | 12/14 | 0/1 | 2/3 | 5 | 1 | 0 | 0 | +15 | 29 |
| Fournier | C | 12 | 2 | 0/3 | 0/1 | 2/2 | 2 | 1 | 0 | 0 | +15 | 2 |

Amical : un test, jugé par ses conseils.

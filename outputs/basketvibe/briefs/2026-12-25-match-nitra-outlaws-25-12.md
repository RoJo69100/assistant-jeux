# Rapport de match BasketVibe — Amical Nitra Outlaws, 25/12/2026

Horizon : toute action est pour aujourd'hui. Chiffres calculés par `pipelines/rapport_match_basketvibe.py` (règles : YAML `rapport_match`) ; aucun chiffre écrit par un agent.

## 1. Résultat
- **W 122-77** (dom.), marge +45, amical (`gold.bv_match_report` : `my_result`, `margin`).

## 2. Facteurs du résultat (`gold.bv_match_report` contre `gold.bv_match_factors_by_result`, amical : 39 V / 35 D)
| Facteur | Nous | Adv. | Diff. | Moy. victoires (nous / adv.) | Moy. défaites (nous / adv.) | Écart au diff. moyen des victoires |
|---|---|---|---|---|---|---|
| eFG % | 59,7 | 44,4 | +15,3 | 56,6 / 48,0 | 49,0 / 55,9 | +6,7 |
| pertes % | 12,0 | 22,8 | +10,8 | 15,1 / 16,4 | 16,4 / 14,2 | +9,5 |
| OREB % | 24,4 | 14,0 | +10,4 | 25,3 / 21,7 | 21,8 / 25,9 | +6,8 |
| FT rate | 28,4 | 11,3 | +17,1 | 28,0 / 21,0 | 23,9 / 25,4 | +10,1 |
| 3 pts % | 31,4 | 25,7 | +5,7 | 34,8 / 25,9 | 29,0 / 33,6 | −3,2 |
Pertes : différentiel = adversaire − nous. Facteur principal (plus grand écart dans le sens du résultat, règle de lecture) : **FT rate** (+10,1 pts).

## 3. Marges par quart (`quarter_margins`)
- Q1 +11 · Q2 +8 · Q3 +3 · Q4 +23 ; quart décisif (plus grande marge dans le sens du résultat) : **Q4 +23**.

## 4. Joueurs (`gold.bv_match_player_lines`, éval/min, 12 min ou plus)
- Meilleurs : Lefebvre 15 pts, éval 24 en 12 min (2,00/min, +23) ; Bernard 15 pts, éval 31 en 36 min (0,86/min, +22).
- Plus faible : Boyer 11 pts, éval 14 en 36 min (0,39/min, +42).
- Au-delà de 36 min : aucun.

## 5. Focus adverse (calcul de `gold.bv_match_opp_focus` sur silver ; part de tirs = FGA / FGA de l'équipe)
| Joueur | Poste | Min | Pts | FG | Part de tirs | Notre focus |
|---|---|---|---|---|---|---|
| Dalibor Holub | C | 48,0 | 17 | 7/22 | 27,5 % | normal |
| Adam Farkaš | SG | 48,0 | 16 | 6/16 | 20,0 % | normal |
| Dominik Hruška | PG | 44,4 | 12 | 5/15 | 18,8 % | normal |
| Peter Fabian | SF | 48,0 | 15 | 6/15 | 18,8 % | normal |
| Marek Dudáš | PF | 48,0 | 17 | 7/12 | 15,0 % | normal |
| Adam Koleník | SF | 0,0 | 0 | 0/0 | 0,0 % | normal |
| Boris Urban | PG | 0,0 | 0 | 0/0 | 0,0 % | normal |
| Juraj Mészáros | SG | 0,0 | 0 | 0/0 | 0,0 % | normal |
| Patrik Valent | PF | 0,0 | 0 | 0/0 | 0,0 % | normal |
| Richard Kollár | SF | 0,0 | 0 | 0/0 | 0,0 % | normal |
| Tomáš Jakubec | PF | 0,0 | 0 | 0/0 | 0,0 % | normal |
| Šimon Varga | C | 3,6 | 0 | 0/0 | 0,0 % | normal |
Focus de l'adversaire sur nos joueurs : inconnu (absent de la base).

## 6. Contrôle des conseils (`outputs/basketvibe/conseils.yaml`, critères machine)
- **C-217** : **conforme** — test E3 niveau A : focus offensif Primary (5 à l'écran) à chaque quart-temps (agressivité écran 3, zone Perimeter, focus 3)
  - defense_tier des joueurs entrés = 2 (attendu = 2) : oui
  - joueurs au-delà de 36 min = 0 (attendu = 0) : oui
  - Lefebvre : quarts en Off. focus 5 sur Q4 = 1 (attendu = 1) : oui
  - Legrand : quarts en Off. focus 5 sur Q1, Q2, Q3 = 3 (attendu = 3) : oui
- Autres conseils ouverts, qui ne visent pas ce match : 21.

## 7. Pistes (règles `rapport_match.pistes`, 3 au plus)
Aucune piste.

## 8. Joueurs
| Joueur | Poste | Min | Pts | FG | 3 pts | LF | Reb | Pd | Pertes | Fautes | +/- | Éval |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Leclerc | SG | 36 | 22 | 7/12 | 3/6 | 5/8 | 2 | 2 | 2 | 2 | +37 | 18 |
| Legrand | PF | 36 | 22 | 8/21 | 1/9 | 5/7 | 7 | 2 | 5 | 4 | +22 | 15 |
| Baron | PG | 36 | 18 | 8/14 | 2/6 | 0/0 | 0 | 4 | 0 | 0 | +34 | 16 |
| Bourdon | SF | 36 | 17 | 6/10 | 3/5 | 2/4 | 4 | 1 | 0 | 3 | +22 | 19 |
| Bernard | C | 36 | 15 | 6/16 | 1/7 | 2/2 | 23 | 2 | 2 | 0 | +22 | 31 |
| Boyer | PG | 36 | 11 | 4/5 | 0/1 | 3/4 | 2 | 4 | 3 | 1 | +42 | 14 |
| Lefebvre | PF | 12 | 15 | 7/9 | 1/1 | 0/0 | 9 | 1 | 0 | 0 | +23 | 24 |
| Fournier | C | 12 | 2 | 1/1 | 0/0 | 0/0 | 1 | 1 | 0 | 0 | +23 | 5 |

Amical : un test, jugé par ses conseils.

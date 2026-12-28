# Rapport de match BasketVibe — Amical Auckland City, 28/12/2026

Horizon : toute action est pour aujourd'hui. Chiffres calculés par `pipelines/rapport_match_basketvibe.py` (règles : YAML `rapport_match`) ; aucun chiffre écrit par un agent.

## 1. Résultat
- **W 103-95** (dom.), marge +8, amical (`gold.bv_match_report` : `my_result`, `margin`).

## 2. Facteurs du résultat (`gold.bv_match_report` contre `gold.bv_match_factors_by_result`, amical : 39 V / 35 D)
| Facteur | Nous | Adv. | Diff. | Moy. victoires (nous / adv.) | Moy. défaites (nous / adv.) | Écart au diff. moyen des victoires |
|---|---|---|---|---|---|---|
| eFG % | 55,0 | 47,1 | +7,9 | 56,6 / 48,0 | 49,0 / 55,9 | −0,7 |
| pertes % | 18,0 | 15,0 | −3,0 | 15,1 / 16,4 | 16,4 / 14,2 | −4,3 |
| OREB % | 17,5 | 20,4 | −2,9 | 25,3 / 21,7 | 21,8 / 25,9 | −6,5 |
| FT rate | 25,0 | 20,7 | +4,3 | 28,0 / 21,0 | 23,9 / 25,4 | −2,7 |
| 3 pts % | 30,3 | 21,6 | +8,7 | 34,8 / 25,9 | 29,0 / 33,6 | −0,2 |
Pertes : différentiel = adversaire − nous. Facteur principal (plus grand écart dans le sens du résultat, règle de lecture) : **3 pts %** (−0,2 pts).

## 3. Marges par quart (`quarter_margins`)
- Q1 −12 · Q2 +3 · Q3 +10 · Q4 +7 ; quart décisif (plus grande marge dans le sens du résultat) : **Q3 +10**.

## 4. Joueurs (`gold.bv_match_player_lines`, éval/min, 12 min ou plus)
- Meilleurs : Lefebvre 27 pts, éval 28 en 36 min (0,78/min, +1) ; Legrand 5 pts, éval 9 en 12 min (0,75/min, +7).
- Plus faible : Leclerc 10 pts, éval 7 en 36 min (0,19/min, +5).
- Au-delà de 36 min : aucun.

## 5. Focus adverse (calcul de `gold.bv_match_opp_focus` sur silver ; part de tirs = FGA / FGA de l'équipe)
| Joueur | Poste | Min | Pts | FG | Part de tirs | Notre focus |
|---|---|---|---|---|---|---|
| Archie Patel | SG | 29,6 | 18 | 6/12 | 13,8 % | normal |
| Seo-jun Dang | PG | 36,0 | 11 | 5/12 | 13,8 % | normal |
| Riley Evans | PF | 24,0 | 10 | 4/10 | 11,5 % | normal |
| Amit Hughes | C | 24,0 | 11 | 5/9 | 10,3 % | normal |
| Brody Reyes | SF | 36,0 | 6 | 2/9 | 10,3 % | normal |
| Caleb Bui | SF | 12,0 | 11 | 4/7 | 8,0 % | normal |
| Jin-woo Cox | C | 12,0 | 3 | 1/7 | 8,0 % | normal |
| Noah Foster | PF | 24,0 | 6 | 3/7 | 8,0 % | normal |
| Paolo Kumar | PG | 12,0 | 9 | 3/6 | 6,9 % | normal |
| Hunter Chen | C | 12,0 | 7 | 3/5 | 5,7 % | normal |
| Amit James | SG | 18,4 | 3 | 1/3 | 3,4 % | normal |
| Lucas Clark | SF | 0,0 | 0 | 0/0 | 0,0 % | normal |
Focus de l'adversaire sur nos joueurs : inconnu (absent de la base).

## 6. Contrôle des conseils (`outputs/basketvibe/conseils.yaml`, critères machine)
- **C-225** : **conforme** — test E3 niveau A : focus offensif Primary (5 à l'écran) à chaque quart-temps (agressivité écran 3, zone Perimeter, focus 3)
  - defense_tier des joueurs entrés = 2 (attendu = 2) : oui
  - joueurs au-delà de 36 min = 0 (attendu = 0) : oui
  - Lefebvre : quarts en Off. focus 5 sur Q1, Q2, Q3 = 3 (attendu = 3) : oui
  - Legrand : quarts en Off. focus 5 sur Q4 = 1 (attendu = 1) : oui
- Autres conseils ouverts, qui ne visent pas ce match : 22.

## 7. Pistes (règles `rapport_match.pistes`, 3 au plus)
Aucune piste.

## 8. Joueurs
| Joueur | Poste | Min | Pts | FG | 3 pts | LF | Reb | Pd | Pertes | Fautes | +/- | Éval |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Lefebvre | PF | 36 | 27 | 10/18 | 2/7 | 5/6 | 8 | 1 | 5 | 3 | +1 | 28 |
| Boyer | PG | 36 | 17 | 8/18 | 1/5 | 0/0 | 6 | 4 | 1 | 1 | −2 | 17 |
| Bourdon | SF | 36 | 16 | 5/9 | 2/3 | 4/4 | 6 | 2 | 2 | 2 | +1 | 19 |
| Baron | PG | 36 | 15 | 6/13 | 3/7 | 0/0 | 3 | 3 | 2 | 2 | +20 | 14 |
| Bernard | C | 36 | 11 | 4/8 | 0/3 | 3/4 | 14 | 4 | 4 | 1 | +1 | 21 |
| Leclerc | SG | 36 | 10 | 3/6 | 1/4 | 3/6 | 1 | 3 | 3 | 4 | +5 | 7 |
| Legrand | PF | 12 | 5 | 2/3 | 1/2 | 0/0 | 2 | 2 | 0 | 1 | +7 | 9 |
| Fournier | C | 12 | 2 | 1/5 | 0/2 | 0/0 | 6 | 1 | 1 | 1 | +7 | 4 |

Amical : un test, jugé par ses conseils.

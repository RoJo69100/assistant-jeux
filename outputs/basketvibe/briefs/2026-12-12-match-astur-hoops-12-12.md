# Rapport de match BasketVibe — J18 Astur Hoops, 12/12/2026

Horizon : toute action est pour aujourd'hui. Chiffres calculés par `pipelines/rapport_match_basketvibe.py` (règles : YAML `rapport_match`) ; aucun chiffre écrit par un agent.

## 1. Résultat
- **W 126-105** (ext.), marge +21, ligue J18 (`gold.bv_match_report` : `my_result`, `margin`).

## 2. Facteurs du résultat (`gold.bv_match_report` contre `gold.bv_match_factors_by_result`, ligue : 22 V / 19 D)
| Facteur | Nous | Adv. | Diff. | Moy. victoires (nous / adv.) | Moy. défaites (nous / adv.) | Écart au diff. moyen des victoires |
|---|---|---|---|---|---|---|
| eFG % | 59,7 | 47,9 | +11,8 | 54,6 / 46,2 | 43,7 / 53,5 | +3,4 |
| pertes % | 12,1 | 14,9 | +2,8 | 15,8 / 18,8 | 17,8 / 15,5 | −0,2 |
| OREB % | 36,2 | 31,5 | +4,7 | 30,6 / 24,4 | 20,7 / 27,2 | −1,5 |
| FT rate | 26,9 | 20,2 | +6,7 | 32,1 / 24,6 | 30,8 / 28,3 | −0,8 |
| 3 pts % | 41,9 | 26,1 | +15,8 | 32,1 / 26,7 | 26,4 / 32,4 | +10,4 |
Pertes : différentiel = adversaire − nous. Facteur principal (plus grand écart dans le sens du résultat, règle de lecture) : **3 pts %** (+10,4 pts).

## 3. Marges par quart (`quarter_margins`)
- Q1 +10 · Q2 +8 · Q3 +5 · Q4 −2 ; quart décisif (plus grande marge dans le sens du résultat) : **Q1 +10**.

## 4. Joueurs (`gold.bv_match_player_lines`, éval/min, 12 min ou plus)
- Meilleurs : Gimenez 43 pts, éval 51 en 48 min (1,06/min, +21) ; Fournier 6 pts, éval 16 en 24 min (0,67/min, +15).
- Plus faible : Richard 2 pts, éval 5 en 24 min (0,21/min, +15).
- Au-delà de 36 min : Bonnet 48 min, Gimenez 48 min, Lefebvre 48 min — acquis du Match Engine : +1 joueur au-delà de 36 min : −2,62 pts de marge [IC 95 % −3,63 ; −1,58] à force égale, v4 ligue (930 équipes-matchs / 465 matchs ; docs/etudes/2026-12-02-match-engine.md).

## 5. Focus adverse (calcul de `gold.bv_match_opp_focus` sur silver ; part de tirs = FGA / FGA de l'équipe)
| Joueur | Poste | Min | Pts | FG | Part de tirs | Notre focus |
|---|---|---|---|---|---|---|
| Casimiro Domínguez | PG | 36,0 | 14 | 7/18 | 19,1 % | normal |
| Jacinto Blázquez | C | 36,0 | 14 | 4/15 | 16,0 % | normal |
| César Boada | PF | 36,0 | 22 | 8/13 | 13,8 % | normal |
| Ignacio Cruz | SF | 36,0 | 16 | 5/11 | 11,7 % | normal |
| Marcos Aguayo | SG | 36,0 | 11 | 4/11 | 11,7 % | normal |
| Noah Carey | SG | 12,0 | 12 | 5/8 | 8,5 % | normal |
| Alfonso Vidal | PF | 12,0 | 5 | 2/7 | 7,4 % | normal |
| Camilo Hidalgo | PG | 12,0 | 4 | 2/5 | 5,3 % | normal |
| Eugenio Baeza | C | 12,0 | 5 | 2/4 | 4,3 % | normal |
| Eliseo Jiménez | SF | 12,0 | 2 | 0/2 | 2,1 % | normal |
| Baldassare Carbone | PG | 0,0 | 0 | 0/0 | 0,0 % | normal |
| Gonzalo Lozano | PG | 0,0 | 0 | 0/0 | 0,0 % | normal |
Focus de l'adversaire sur nos joueurs : inconnu (absent de la base).

## 6. Contrôle des conseils (`outputs/basketvibe/conseils.yaml`, critères machine)
- Aucun conseil du journal ne vise ce match.
- Autres conseils ouverts, qui ne visent pas ce match : 14.

## 7. Pistes (règles `rapport_match.pistes`, 3 au plus)
1. Bonnet a joué 48 min (> 36) : plafond 36 au prochain match officiel — n = 930 équipes-matchs / 465 matchs (−2,62 pts de marge par joueur au-delà de 36 min) ; source : docs/etudes/2026-12-02-match-engine.md ; manuel M§5.7.
2. Gimenez a joué 48 min (> 36) : plafond 36 au prochain match officiel — n = 930 équipes-matchs / 465 matchs (−2,62 pts de marge par joueur au-delà de 36 min) ; source : docs/etudes/2026-12-02-match-engine.md ; manuel M§5.7.
3. Lefebvre a joué 48 min (> 36) : plafond 36 au prochain match officiel — n = 930 équipes-matchs / 465 matchs (−2,62 pts de marge par joueur au-delà de 36 min) ; source : docs/etudes/2026-12-02-match-engine.md ; manuel M§5.7.

## 8. Joueurs
| Joueur | Poste | Min | Pts | FG | 3 pts | LF | Reb | Pd | Pertes | Fautes | +/- | Éval |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Gimenez | SF | 48 | 43 | 16/19 | 5/7 | 6/9 | 7 | 5 | 2 | 4 | +21 | 51 |
| Bonnet | SG | 48 | 37 | 14/28 | 8/20 | 1/2 | 3 | 3 | 4 | 4 | +21 | 27 |
| Lefebvre | PF | 48 | 27 | 10/23 | 0/0 | 7/12 | 22 | 2 | 4 | 1 | +21 | 31 |
| Boyer | PG | 24 | 7 | 3/6 | 0/3 | 1/2 | 0 | 1 | 0 | 1 | +6 | 6 |
| Fournier | C | 24 | 6 | 3/10 | 0/1 | 0/0 | 13 | 3 | 0 | 4 | +15 | 16 |
| Bernard | C | 24 | 4 | 2/5 | 0/0 | 0/0 | 8 | 1 | 1 | 1 | +6 | 9 |
| Richard | PG | 24 | 2 | 1/2 | 0/0 | 0/0 | 1 | 4 | 1 | 0 | +15 | 5 |

Victoire : pas d'`analyste`.

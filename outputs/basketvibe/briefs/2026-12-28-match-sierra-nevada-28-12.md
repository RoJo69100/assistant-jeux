# Rapport de match BasketVibe — J1 Sierra Nevada, 28/12/2026

Horizon : toute action est pour aujourd'hui. Chiffres calculés par `pipelines/rapport_match_basketvibe.py` (règles : YAML `rapport_match`) ; aucun chiffre écrit par un agent.

## 1. Résultat
- **W 113-87** (dom.), marge +26, ligue J1 (`gold.bv_match_report` : `my_result`, `margin`).

## 2. Facteurs du résultat (`gold.bv_match_report` contre `gold.bv_match_factors_by_result`, ligue : 25 V / 20 D)
| Facteur | Nous | Adv. | Diff. | Moy. victoires (nous / adv.) | Moy. défaites (nous / adv.) | Écart au diff. moyen des victoires |
|---|---|---|---|---|---|---|
| eFG % | 59,2 | 46,5 | +12,7 | 54,8 / 47,1 | 44,0 / 53,8 | +5,0 |
| pertes % | 17,2 | 20,9 | +3,7 | 15,6 / 18,6 | 17,7 / 15,4 | +0,7 |
| OREB % | 21,6 | 22,4 | −0,8 | 30,5 / 24,2 | 20,3 / 27,1 | −7,1 |
| FT rate | 40,8 | 14,1 | +26,7 | 32,1 / 23,0 | 30,9 / 27,5 | +17,6 |
| 3 pts % | 46,2 | 26,5 | +19,7 | 33,1 / 27,4 | 27,1 / 32,2 | +14,0 |
Pertes : différentiel = adversaire − nous. Facteur principal (plus grand écart dans le sens du résultat, règle de lecture) : **FT rate** (+17,6 pts).

## 3. Marges par quart (`quarter_margins`)
- Q1 +10 · Q2 0 · Q3 +12 · Q4 +4 ; quart décisif (plus grande marge dans le sens du résultat) : **Q3 +12**.

## 4. Joueurs (`gold.bv_match_player_lines`, éval/min, 12 min ou plus)
- Meilleurs : Lefebvre 32 pts, éval 41 en 36 min (1,14/min, +22) ; Fournier 6 pts, éval 19 en 24 min (0,79/min, +22).
- Plus faible : Legrand 11 pts, éval 6 en 24 min (0,25/min, +4).
- Au-delà de 36 min : aucun.

## 5. Focus adverse (calcul de `gold.bv_match_opp_focus` sur silver ; part de tirs = FGA / FGA de l'équipe)
| Joueur | Poste | Min | Pts | FG | Part de tirs | Notre focus |
|---|---|---|---|---|---|---|
| Aleš Holub | PF | 36,0 | 12 | 5/15 | 17,6 % | intense |
| Michal Hola | SG | 36,0 | 16 | 4/14 | 16,5 % | normal |
| Ondřej Dvořák | SG | 36,0 | 15 | 6/14 | 16,5 % | normal |
| Emil Beneš | SF | 36,0 | 16 | 7/9 | 10,6 % | normal |
| Jaroslav Dostál | C | 36,0 | 6 | 3/9 | 10,6 % | normal |
| Milan Tichý | SG | 12,0 | 8 | 4/8 | 9,4 % | normal |
| Odon Sadowski | C | 12,0 | 2 | 1/7 | 8,2 % | normal |
| František Kraus | PF | 12,0 | 4 | 2/4 | 4,7 % | normal |
| Tadeáš Zima | SF | 12,0 | 8 | 3/3 | 3,5 % | normal |
| Kamran Pirzada | PG | 12,0 | 0 | 0/2 | 2,4 % | normal |
| Ctirad Kadlec | PG | 0,0 | 0 | 0/0 | 0,0 % | normal |
| Libor Urban | C | 0,0 | 0 | 0/0 | 0,0 % | normal |
Focus de l'adversaire sur nos joueurs : inconnu (absent de la base).

## 6. Contrôle des conseils (`outputs/basketvibe/conseils.yaml`, critères machine)
- **C-233** : **conforme** — Intense (4) sur Holub (plus gros volume de tirs, joué dans 2 des 3 derniers matchs)
  - focus saisi sur Holub = intense (attendu = intense) : oui
  - Holub : pts/36 du match − pts/36 de saison (−8,8 attendu, hypothèse) = −2,9 (attendu < 0) : oui
- **C-234** : **conforme** — Prévision Rôle et Off. focus
  - prévisions Rôle et Off. focus dans l'intervalle (%) (8 sur 8 dans l'intervalle) = 100 (attendu ≥ 60) : oui
- **C-235** : **conforme** — Prévision Tir
  - prévisions Tir dans l'intervalle (%) (8 sur 8 dans l'intervalle) = 100 (attendu ≥ 60) : oui
- **C-236** : **conforme** — Prévision Zone
  - prévisions Zone dans l'intervalle (%) (2 sur 2 dans l'intervalle) = 100 (attendu ≥ 60) : oui
- Autres conseils ouverts, qui ne visent pas ce match : 23.

## 7. Pistes (règles `rapport_match.pistes`, 3 au plus)
Aucune piste.

## 8. Joueurs
| Joueur | Poste | Min | Pts | FG | 3 pts | LF | Reb | Pd | Pertes | Fautes | +/- | Éval |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Lefebvre | PF | 36 | 32 | 12/15 | 1/1 | 7/10 | 11 | 3 | 3 | 2 | +22 | 41 |
| Bonnet | SG | 36 | 25 | 8/17 | 4/9 | 5/5 | 2 | 2 | 6 | 3 | +26 | 16 |
| Gimenez | SF | 36 | 25 | 9/20 | 0/2 | 7/8 | 2 | 2 | 2 | 2 | +26 | 16 |
| Richard | PG | 36 | 5 | 2/4 | 0/0 | 1/4 | 2 | 10 | 0 | 2 | +22 | 13 |
| Legrand | PF | 24 | 11 | 5/9 | 1/1 | 0/0 | 1 | 0 | 3 | 2 | +4 | 6 |
| Boyer | PG | 24 | 7 | 2/5 | 0/0 | 3/4 | 1 | 6 | 2 | 0 | +4 | 10 |
| Fournier | C | 24 | 6 | 3/3 | 0/0 | 0/0 | 13 | 0 | 0 | 2 | +22 | 19 |
| Bernard | C | 24 | 2 | 1/3 | 0/0 | 0/0 | 14 | 0 | 1 | 0 | +4 | 14 |

Victoire : pas d'`analyste`.

# Rapport de match BasketVibe — Coupe Landis Club, 25/12/2026

Horizon : toute action est pour aujourd'hui. Chiffres calculés par `pipelines/rapport_match_basketvibe.py` (règles : YAML `rapport_match`) ; aucun chiffre écrit par un agent.

## 1. Résultat
- **L 92-106** (ext.), marge −14, coupe (`gold.bv_match_report` : `my_result`, `margin`).

## 2. Facteurs du résultat (`gold.bv_match_report` contre `gold.bv_match_factors_by_result`, coupe : 2 V / 2 D)
| Facteur | Nous | Adv. | Diff. | Moy. victoires (nous / adv.) | Moy. défaites (nous / adv.) | Écart au diff. moyen des défaites |
|---|---|---|---|---|---|---|
| eFG % | 49,4 | 53,1 | −3,7 | 49,7 / 47,4 | 57,0 / 61,0 | +0,3 |
| pertes % | 18,9 | 18,1 | −0,8 | 15,7 / 17,6 | 13,3 / 13,0 | −0,5 |
| OREB % | 17,4 | 25,0 | −7,6 | 32,2 / 21,6 | 29,1 / 32,0 | −4,7 |
| FT rate | 15,5 | 32,5 | −17,0 | 47,0 / 26,0 | 13,2 / 31,1 | +0,9 |
| 3 pts % | 38,2 | 42,9 | −4,7 | 27,5 / 33,3 | 43,6 / 50,3 | +2,0 |
Pertes : différentiel = adversaire − nous. Facteur principal (plus grand écart dans le sens du résultat, règle de lecture) : **OREB %** (−4,7 pts).

## 3. Marges par quart (`quarter_margins`)
- Q1 −7 · Q2 −1 · Q3 +4 · Q4 −10 ; quart décisif (plus grande marge dans le sens du résultat) : **Q4 −10**.

## 4. Joueurs (`gold.bv_match_player_lines`, éval/min, 12 min ou plus)
- Meilleurs : Lefebvre 17 pts, éval 22 en 36 min (0,61/min, −4) ; Richard 11 pts, éval 22 en 36 min (0,61/min, −7).
- Plus faible : Bernard 2 pts, éval 4 en 24 min (0,17/min, −17).
- Au-delà de 36 min : aucun.

## 5. Focus adverse (calcul de `gold.bv_match_opp_focus` sur silver ; part de tirs = FGA / FGA de l'équipe)
| Joueur | Poste | Min | Pts | FG | Part de tirs | Notre focus |
|---|---|---|---|---|---|---|
| Eden Morel | SG | 36,0 | 27 | 11/19 | 23,8 % | normal |
| Kilian Fabre | PF | 36,0 | 20 | 9/18 | 22,5 % | normal |
| Alexis Dupuis | SF | 36,0 | 33 | 11/17 | 21,3 % | normal |
| Jonathan Masson | PG | 36,0 | 9 | 3/8 | 10,0 % | normal |
| Malik Blanchet | PF | 36,0 | 5 | 2/7 | 8,8 % | normal |
| Mathieu Robert | C | 36,0 | 8 | 3/7 | 8,8 % | normal |
| Gaspard Gilles | C | 24,0 | 4 | 2/4 | 5,0 % | normal |
| Dorian Besson | SG | 0,0 | 0 | 0/0 | 0,0 % | normal |
| Eden Blanc | SF | 0,0 | 0 | 0/0 | 0,0 % | normal |
| Ilan Cordier | PG | 0,0 | 0 | 0/0 | 0,0 % | normal |
| Issa Hubert | C | 0,0 | 0 | 0/0 | 0,0 % | normal |
| Pierre Benoist | SF | 0,0 | 0 | 0/0 | 0,0 % | normal |
Focus de l'adversaire sur nos joueurs : inconnu (absent de la base).

## 6. Contrôle des conseils (`outputs/basketvibe/conseils.yaml`, critères machine)
- **C-218** : **non conforme** — Intense (4) sur Fabre (plus gros volume de tirs, joué dans 2 des 3 derniers matchs)
  - focus saisi sur Fabre = normal (attendu = intense) : non
  - Fabre : pts/36 du match − pts/36 de saison (−8,8 attendu, hypothèse) = −11,4 (attendu < 0) : oui
- **C-219** : **non conforme** — Prévision Rôle et Off. focus
  - prévisions Rôle et Off. focus dans l'intervalle (%) (4 sur 7 dans l'intervalle) [hors : Fournier 7,0 au lieu de 14,4 ; Bonnet 28,0 au lieu de 18,1 ; Gimenez 8,0 au lieu de 18,0] = 57 (attendu ≥ 60) : non
- **C-220** : **non conforme** — Prévision Tir
  - prévisions Tir dans l'intervalle (%) (4 sur 7 dans l'intervalle) [hors : Richard 3,0 au lieu de 0,0 ; Fournier 1,0 au lieu de 6,1 ; Bonnet 19,0 au lieu de 5,7] = 57 (attendu ≥ 60) : non
- **C-221** : **non conforme** — Prévision Zone
  - prévisions Zone dans l'intervalle (%) (0 sur 1 dans l'intervalle) [hors : réussite adverse à 2 52,1 au lieu de 63,5] = 0 (attendu ≥ 60) : non
- Autres conseils ouverts, qui ne visent pas ce match : 20.

## 7. Pistes (règles `rapport_match.pistes`, 3 au plus)
Aucune piste.

## 8. Joueurs
| Joueur | Poste | Min | Pts | FG | 3 pts | LF | Reb | Pd | Pertes | Fautes | +/- | Éval |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Bonnet | SG | 36 | 31 | 12/28 | 7/19 | 0/0 | 0 | 2 | 8 | 2 | −4 | 11 |
| Lefebvre | PF | 36 | 17 | 6/14 | 1/1 | 4/4 | 11 | 1 | 3 | 2 | −4 | 22 |
| Richard | PG | 36 | 11 | 5/10 | 1/3 | 0/0 | 3 | 11 | 0 | 3 | −7 | 22 |
| Fournier | C | 36 | 7 | 3/7 | 0/1 | 1/2 | 11 | 3 | 2 | 2 | −7 | 16 |
| Gimenez | SF | 36 | 5 | 1/8 | 1/4 | 2/2 | 5 | 2 | 1 | 3 | −18 | 7 |
| Bourdon | SF | 35 | 19 | 7/12 | 3/6 | 2/5 | 3 | 2 | 2 | 6 | −13 | 17 |
| Bernard | C | 24 | 2 | 1/5 | 0/0 | 0/0 | 5 | 1 | 2 | 1 | −17 | 4 |
| Leclerc | SG | 1 | 0 | 0/0 | 0/0 | 0/0 | 0 | 1 | 1 | 0 | 0 | 0 |

Défaite : l'agent `analyste` continue sur ce rapport (sans recalculer ses chiffres).

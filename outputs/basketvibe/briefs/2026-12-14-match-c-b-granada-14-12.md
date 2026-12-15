# Rapport de match BasketVibe — J19 C.B.Granada, 14/12/2026

Horizon : toute action est pour aujourd'hui. Chiffres calculés par `pipelines/rapport_match_basketvibe.py` (règles : YAML `rapport_match`) ; aucun chiffre écrit par un agent.

## 1. Résultat
- **W 127-94** (dom.), marge +33, ligue J19 (`gold.bv_match_report` : `my_result`, `margin`).

## 2. Facteurs du résultat (`gold.bv_match_report` contre `gold.bv_match_factors_by_result`, ligue : 22 V / 19 D)
| Facteur | Nous | Adv. | Diff. | Moy. victoires (nous / adv.) | Moy. défaites (nous / adv.) | Écart au diff. moyen des victoires |
|---|---|---|---|---|---|---|
| eFG % | 64,6 | 43,4 | +21,2 | 54,6 / 46,2 | 43,7 / 53,5 | +12,8 |
| pertes % | 16,2 | 8,1 | −8,1 | 15,8 / 18,8 | 17,8 / 15,5 | −11,1 |
| OREB % | 31,3 | 17,9 | +13,4 | 30,6 / 24,4 | 20,7 / 27,2 | +7,2 |
| FT rate | 39,2 | 25,3 | +13,9 | 32,1 / 24,6 | 30,8 / 28,3 | +6,4 |
| 3 pts % | 35,7 | 23,1 | +12,6 | 32,1 / 26,7 | 26,4 / 32,4 | +7,2 |
Pertes : différentiel = adversaire − nous. Facteur principal (plus grand écart dans le sens du résultat, règle de lecture) : **eFG %** (+12,8 pts).

## 3. Marges par quart (`quarter_margins`)
- Q1 +16 · Q2 +1 · Q3 +2 · Q4 +14 ; quart décisif (plus grande marge dans le sens du résultat) : **Q1 +16**.

## 4. Joueurs (`gold.bv_match_player_lines`, éval/min, 12 min ou plus)
- Meilleurs : Legrand 23 pts, éval 31 en 24 min (1,29/min, +15) ; Lefebvre 33 pts, éval 43 en 36 min (1,19/min, +32).
- Plus faible : Leclerc 0 pts, éval −4 en 12 min (−0,33/min, +2).
- Au-delà de 36 min : aucun.

## 5. Focus adverse (calcul de `gold.bv_match_opp_focus` sur silver ; part de tirs = FGA / FGA de l'équipe)
| Joueur | Poste | Min | Pts | FG | Part de tirs | Notre focus |
|---|---|---|---|---|---|---|
| Cipriano Guerrero | C | 48,0 | 9 | 4/20 | 22,0 % | off |
| Leandro Pérez | PG | 48,0 | 27 | 10/19 | 20,9 % | normal |
| Bruno Navarro | PF | 42,1 | 19 | 7/18 | 19,8 % | light |
| Ulises Aragón | SF | 48,0 | 18 | 7/17 | 18,7 % | intense |
| Marcos Jiménez | SG | 48,0 | 17 | 5/12 | 13,2 % | intense |
| Zoran Petrović | PF | 5,9 | 4 | 2/5 | 5,5 % | give_up |
| Adrián Ferrer | PF | 0,0 | 0 | 0/0 | 0,0 % | normal |
| Armando Bonilla | PG | 0,0 | 0 | 0/0 | 0,0 % | normal |
| Baltasar Salas | SF | 0,0 | 0 | 0/0 | 0,0 % | give_up |
| Iñaki Soria | SG | 0,0 | 0 | 0/0 | 0,0 % | give_up |
| Iñaki Suárez | SF | 0,0 | 0 | 0/0 | 0,0 % | light |
| Jerónimo Ortega | C | 0,0 | 0 | 0/0 | 0,0 % | normal |
| Leopoldo Carretero | SG | 0,0 | 0 | 0/0 | 0,0 % | normal |
Focus de l'adversaire sur nos joueurs : inconnu (absent de la base).

## 6. Contrôle des conseils (`outputs/basketvibe/conseils.yaml`, critères machine)
- Aucun conseil du journal ne vise ce match.
- Autres conseils ouverts, qui ne visent pas ce match : 14.

## 7. Pistes (règles `rapport_match.pistes`, 3 au plus)
Aucune piste.

## 8. Joueurs
| Joueur | Poste | Min | Pts | FG | 3 pts | LF | Reb | Pd | Pertes | Fautes | +/- | Éval |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Lefebvre | PF | 36 | 33 | 15/21 | 1/2 | 2/4 | 20 | 0 | 3 | 3 | +32 | 43 |
| Gimenez | SF | 36 | 28 | 11/16 | 4/8 | 2/2 | 4 | 4 | 1 | 2 | +32 | 33 |
| Legrand | PF | 24 | 23 | 6/6 | 0/0 | 11/12 | 7 | 2 | 1 | 1 | +15 | 31 |
| Bonnet | SG | 24 | 17 | 4/10 | 3/8 | 6/7 | 1 | 2 | 4 | 1 | +17 | 9 |
| Bernard | C | 24 | 10 | 3/7 | 0/1 | 4/6 | 13 | 1 | 1 | 2 | +3 | 17 |
| Richard | PG | 24 | 5 | 2/4 | 1/2 | 0/0 | 1 | 4 | 2 | 2 | +18 | 6 |
| Bourdon | SF | 24 | 0 | 0/3 | 0/1 | 0/0 | 1 | 1 | 1 | 4 | +15 | −2 |
| Baron | PG | 12 | 6 | 3/3 | 0/0 | 0/0 | 0 | 0 | 0 | 2 | +1 | 6 |
| Boyer | PG | 12 | 5 | 2/3 | 1/1 | 0/0 | 1 | 2 | 2 | 1 | +14 | 6 |
| Fournier | C | 12 | 0 | 0/1 | 0/0 | 0/0 | 8 | 1 | 1 | 1 | +16 | 10 |
| Leclerc | SG | 12 | 0 | 0/5 | 0/5 | 0/0 | 0 | 1 | 0 | 0 | +2 | −4 |

Victoire : pas d'`analyste`.

# Rapport de match BasketVibe — J17 BC Gelrode, 09/12/2026

Horizon : toute action est pour aujourd'hui. Chiffres calculés par `pipelines/rapport_match_basketvibe.py` (règles : YAML `rapport_match`) ; aucun chiffre écrit par un agent.

## 1. Résultat
- **W 112-100** (dom.), marge +12, ligue J17 (`gold.bv_match_report` : `my_result`, `margin`).

## 2. Facteurs du résultat (`gold.bv_match_report` contre `gold.bv_match_factors_by_result`, ligue : 20 V / 19 D)
| Facteur | Nous | Adv. | Diff. | Moy. victoires (nous / adv.) | Moy. défaites (nous / adv.) | Écart au diff. moyen des victoires |
|---|---|---|---|---|---|---|
| eFG % | 55,6 | 49,4 | +6,2 | 53,9 / 46,3 | 43,7 / 53,5 | −1,4 |
| pertes % | 18,2 | 15,0 | −3,2 | 15,9 / 19,5 | 17,8 / 15,5 | −6,8 |
| OREB % | 33,3 | 20,8 | +12,5 | 30,2 / 24,3 | 20,7 / 27,2 | +6,6 |
| FT rate | 33,3 | 20,7 | +12,6 | 32,0 / 24,8 | 30,8 / 28,3 | +5,4 |
| 3 pts % | 33,3 | 34,3 | −1,0 | 31,4 / 26,9 | 26,4 / 32,4 | −5,5 |
Pertes : différentiel = adversaire − nous. Facteur principal (plus grand écart dans le sens du résultat, règle de lecture) : **OREB %** (+6,6 pts).

## 3. Marges par quart (`quarter_margins`)
- Q1 −3 · Q2 +11 · Q3 +8 · Q4 −4 ; quart décisif (plus grande marge dans le sens du résultat) : **Q2 +11**.

## 4. Joueurs (`gold.bv_match_player_lines`, éval/min, 12 min ou plus)
- Meilleurs : Lefebvre 43 pts, éval 44 en 36 min (1,22/min, +16) ; Bernard 13 pts, éval 20 en 36 min (0,56/min, +4).
- Plus faible : Bourdon 10 pts, éval 10 en 36 min (0,28/min, +16).
- Au-delà de 36 min : aucun.

## 5. Focus adverse (calcul de `gold.bv_match_opp_focus` sur silver ; part de tirs = FGA / FGA de l'équipe)
| Joueur | Poste | Min | Pts | FG | Part de tirs | Notre focus |
|---|---|---|---|---|---|---|
| Seppe Dupuis | PF | 48,0 | 23 | 8/18 | 20,7 % | normal |
| Lars DeWinter | C | 48,0 | 15 | 6/17 | 19,5 % | normal |
| Ward Desmet | SF | 48,0 | 12 | 4/15 | 17,2 % | intense |
| Koen Bernard | SF | 24,0 | 13 | 5/14 | 16,1 % | normal |
| Stijn Claessens | SF | 40,8 | 19 | 6/14 | 16,1 % | normal |
| Jeroen Franqui | SG | 7,2 | 11 | 5/5 | 5,7 % | normal |
| Jeroen Hendrickx | PG | 12,0 | 7 | 3/4 | 4,6 % | normal |
| Bram Fontaine | PF | 0,0 | 0 | 0/0 | 0,0 % | normal |
| Jelle Renard | C | 0,0 | 0 | 0/0 | 0,0 % | normal |
| Nathan Vandenberg | PG | 0,0 | 0 | 0/0 | 0,0 % | normal |
| Nico Marchal | SG | 0,0 | 0 | 0/0 | 0,0 % | normal |
| Quentin Leclercq | C | 0,0 | 0 | 0/0 | 0,0 % | normal |
| Robby Willems | PF | 0,0 | 0 | 0/0 | 0,0 % | normal |
Focus de l'adversaire sur nos joueurs : inconnu (absent de la base).

## 6. Contrôle des conseils (`outputs/basketvibe/conseils.yaml`, critères machine)
- **C-192** : **conforme** — Intense (4) sur Desmet (plus gros volume de tirs, joué dans 2 des 3 derniers matchs)
  - focus saisi sur Desmet = intense (attendu = intense) : oui
  - Desmet : pts/36 du match − pts/36 de saison (−8,8 attendu, hypothèse) = −7,7 (attendu < 0) : oui
- **C-193** : **conforme** — Jeunes en Q2 : Bernard, Bourdon (fit perdu 1,0 sur le quart)
  - marge Q2 = 11 (attendu ≥ −3) : oui
  - Bernard min saisies et jouées = 36 (attendu = 36) : oui
  - Bourdon min saisies et jouées = 36 (attendu = 36) : oui
- **C-194** : **conforme** — Jeunes en Q3 : Bourdon (fit perdu -1,0 sur le quart)
  - marge Q3 = 8 (attendu ≥ −3) : oui
  - Bourdon min saisies et jouées = 36 (attendu = 36) : oui
- Autres conseils ouverts, qui ne visent pas ce match : 14.

## 7. Pistes (règles `rapport_match.pistes`, 3 au plus)
Aucune piste.

## 8. Joueurs
| Joueur | Poste | Min | Pts | FG | 3 pts | LF | Reb | Pd | Pertes | Fautes | +/- | Éval |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Lefebvre | PF | 36 | 43 | 15/28 | 0/0 | 13/16 | 14 | 2 | 3 | 1 | +16 | 44 |
| Bernard | C | 36 | 13 | 5/7 | 0/0 | 3/4 | 10 | 0 | 4 | 5 | +4 | 20 |
| Fournier | C | 36 | 12 | 5/13 | 0/2 | 2/3 | 15 | 0 | 3 | 1 | +15 | 15 |
| Bourdon | SF | 36 | 10 | 4/7 | 0/1 | 2/2 | 1 | 4 | 2 | 4 | +16 | 10 |
| Richard | PG | 36 | 4 | 2/3 | 0/1 | 0/0 | 1 | 6 | 1 | 0 | +15 | 11 |
| Legrand | PF | 26 | 14 | 7/15 | 0/0 | 0/0 | 7 | 1 | 3 | 2 | +5 | 11 |
| Boyer | PG | 24 | 10 | 3/5 | 2/2 | 2/2 | 0 | 0 | 1 | 0 | −7 | 7 |
| Gimenez | SF | 22 | 6 | 3/3 | 0/0 | 0/0 | 2 | 0 | 1 | 0 | −4 | 8 |

Victoire : pas d'`analyste`.

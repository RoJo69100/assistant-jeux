# Rapport de match BasketVibe — J2 Wrzos Zmigrod, 30/12/2026

Horizon : toute action est pour aujourd'hui. Chiffres calculés par `pipelines/rapport_match_basketvibe.py` (règles : YAML `rapport_match`) ; aucun chiffre écrit par un agent.

## 1. Résultat
- **W 124-106** (ext.), marge +18, ligue J2 (`gold.bv_match_report` : `my_result`, `margin`).

## 2. Facteurs du résultat (`gold.bv_match_report` contre `gold.bv_match_factors_by_result`, ligue : 26 V / 20 D)
| Facteur | Nous | Adv. | Diff. | Moy. victoires (nous / adv.) | Moy. défaites (nous / adv.) | Écart au diff. moyen des victoires |
|---|---|---|---|---|---|---|
| eFG % | 58,3 | 52,3 | +6,0 | 55,0 / 47,3 | 44,0 / 53,8 | −1,7 |
| pertes % | 10,2 | 17,9 | +7,7 | 15,4 / 18,6 | 17,7 / 15,4 | +4,5 |
| OREB % | 31,8 | 29,8 | +2,0 | 30,6 / 24,4 | 20,3 / 27,1 | −4,2 |
| FT rate | 31,1 | 21,6 | +9,5 | 32,1 / 22,9 | 30,9 / 27,5 | +0,3 |
| 3 pts % | 35,7 | 31,6 | +4,1 | 33,2 / 27,6 | 27,1 / 32,2 | −1,5 |
Pertes : différentiel = adversaire − nous. Facteur principal (plus grand écart dans le sens du résultat, règle de lecture) : **pertes %** (+4,5 pts).

## 3. Marges par quart (`quarter_margins`)
- Q1 +9 · Q2 +5 · Q3 +13 · Q4 −9 ; quart décisif (plus grande marge dans le sens du résultat) : **Q3 +13**.

## 4. Joueurs (`gold.bv_match_player_lines`, éval/min, 12 min ou plus)
- Meilleurs : Lefebvre 49 pts, éval 60 en 36 min (1,67/min, +27) ; Gimenez 23 pts, éval 25 en 36 min (0,69/min, +13).
- Plus faible : Boyer 8 pts, éval 6 en 24 min (0,25/min, −4).
- Au-delà de 36 min : aucun.

## 5. Focus adverse (calcul de `gold.bv_match_opp_focus` sur silver ; part de tirs = FGA / FGA de l'équipe)
| Joueur | Poste | Min | Pts | FG | Part de tirs | Notre focus |
|---|---|---|---|---|---|---|
| Anatol Biernacki | PF | 24,0 | 18 | 8/13 | 14,8 % | normal |
| Feliks Król | SF | 24,0 | 11 | 5/13 | 14,8 % | normal |
| Ireneusz Ostapczuk | SG | 24,0 | 15 | 6/13 | 14,8 % | normal |
| Gabriel Malinowski | SF | 24,0 | 12 | 4/10 | 11,4 % | normal |
| Valentín Nieto | C | 24,0 | 10 | 4/10 | 11,4 % | normal |
| Damian Pawłowski | C | 24,0 | 9 | 4/7 | 8,0 % | normal |
| Alojzy Chojnacki | PF | 24,0 | 4 | 1/6 | 6,8 % | normal |
| Ernestas Petravičius | SG | 24,0 | 10 | 3/6 | 6,8 % | intense |
| Radosław Mazur | PG | 24,0 | 12 | 3/5 | 5,7 % | normal |
| Sebastian Wachowicz | PG | 24,0 | 5 | 2/5 | 5,7 % | normal |
| Cristóbal Garcia | SF | 0,0 | 0 | 0/0 | 0,0 % | normal |
| Jarosław Michalak | PG | 0,0 | 0 | 0/0 | 0,0 % | normal |
| Juliusz Przybylski | SF | 0,0 | 0 | 0/0 | 0,0 % | normal |
| Konrad Brzeziński | PG | 0,0 | 0 | 0/0 | 0,0 % | normal |
| Krasimir Asenov | PF | 0,0 | 0 | 0/0 | 0,0 % | normal |
| Szymon Górski | C | 0,0 | 0 | 0/0 | 0,0 % | normal |
| Tymon Krawczyk | PF | 0,0 | 0 | 0/0 | 0,0 % | normal |
Focus de l'adversaire sur nos joueurs : inconnu (absent de la base).

## 6. Contrôle des conseils (`outputs/basketvibe/conseils.yaml`, critères machine)
- **C-238** : **conforme** — Intense (4) sur Petravičius (plus gros volume de tirs, joué dans 2 des 3 derniers matchs)
  - focus saisi sur Petravičius = intense (attendu = intense) : oui
  - Petravičius : pts/36 du match − pts/36 de saison (−8,8 attendu, hypothèse) = −4,5 (attendu < 0) : oui
- **C-245** : **conforme** — Prévision Rôle et Off. focus
  - prévisions Rôle et Off. focus dans l'intervalle (%) (8 sur 9 dans l'intervalle) [hors : Boyer 16,5 au lieu de 7,7] = 89 (attendu ≥ 60) : oui
- **C-246** : **conforme** — Prévision Tir
  - prévisions Tir dans l'intervalle (%) (8 sur 9 dans l'intervalle) [hors : Boyer 1,5 au lieu de 0,0] = 89 (attendu ≥ 60) : oui
- **C-247** : **conforme** — Prévision Zone
  - prévisions Zone dans l'intervalle (%) (2 sur 2 dans l'intervalle) = 100 (attendu ≥ 60) : oui
- Autres conseils ouverts, qui ne visent pas ce match : 5.

## 7. Pistes (règles `rapport_match.pistes`, 3 au plus)
Aucune piste.

## 8. Joueurs
| Joueur | Poste | Min | Pts | FG | 3 pts | LF | Reb | Pd | Pertes | Fautes | +/- | Éval |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Lefebvre | PF | 36 | 49 | 21/25 | 0/0 | 7/10 | 14 | 3 | 1 | 1 | +27 | 60 |
| Gimenez | SF | 36 | 23 | 8/15 | 0/0 | 7/10 | 7 | 3 | 2 | 3 | +13 | 25 |
| Bernard | C | 36 | 4 | 2/5 | 0/0 | 0/0 | 13 | 1 | 0 | 4 | +9 | 16 |
| Richard | PG | 36 | 4 | 1/4 | 0/0 | 2/2 | 3 | 8 | 1 | 3 | +27 | 11 |
| Bonnet | SG | 24 | 21 | 8/13 | 4/9 | 1/2 | 0 | 0 | 3 | 3 | 0 | 12 |
| Bourdon | SF | 24 | 9 | 4/9 | 1/4 | 0/0 | 1 | 3 | 2 | 0 | +18 | 7 |
| Boyer | PG | 24 | 8 | 4/11 | 0/1 | 0/0 | 0 | 4 | 0 | 1 | −4 | 6 |
| Legrand | PF | 12 | 5 | 2/5 | 0/0 | 1/2 | 3 | 0 | 0 | 0 | −9 | 4 |
| Fournier | C | 12 | 1 | 0/3 | 0/0 | 1/2 | 6 | 2 | 1 | 0 | +9 | 5 |

Victoire : pas d'`analyste`.

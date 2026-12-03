# Rapport de match BasketVibe — J14 Póvoa Riptide, 02/12/2026

Horizon : toute action est pour aujourd'hui. Chiffres calculés par `pipelines/rapport_match_basketvibe.py` (règles : YAML `rapport_match`) ; aucun chiffre écrit par un agent.

## 1. Résultat
- **W 100-93** (dom.), marge +7, ligue J14 (`gold.bv_match_report` : `my_result`, `margin`).

## 2. Facteurs du résultat (`gold.bv_match_report` contre `gold.bv_match_factors_by_result`, ligue : 18 V / 18 D)
| Facteur | Nous | Adv. | Diff. | Moy. victoires (nous / adv.) | Moy. défaites (nous / adv.) | Écart au diff. moyen des victoires |
|---|---|---|---|---|---|---|
| eFG % | 44,8 | 49,4 | −4,6 | 53,4 / 46,1 | 44,3 / 54,2 | −11,9 |
| pertes % | 18,6 | 23,1 | +4,5 | 15,7 / 20,0 | 17,7 / 15,1 | +0,2 |
| OREB % | 22,9 | 25,6 | −2,7 | 29,3 / 24,5 | 20,1 / 27,3 | −7,5 |
| FT rate | 50,6 | 19,3 | +31,3 | 32,5 / 25,9 | 31,5 / 28,1 | +24,7 |
| 3 pts % | 29,4 | 11,1 | +18,3 | 31,2 / 26,5 | 27,3 / 32,8 | +13,6 |
Pertes : différentiel = adversaire − nous. Facteur principal (plus grand écart dans le sens du résultat, règle de lecture) : **FT rate** (+24,7 pts).

## 3. Marges par quart (`quarter_margins`)
- Q1 +5 · Q2 −3 · Q3 +9 · Q4 −4 ; quart décisif (plus grande marge dans le sens du résultat) : **Q3 +9**.

## 4. Joueurs (`gold.bv_match_player_lines`, éval/min, 12 min ou plus)
- Meilleurs : Lefebvre 19 pts, éval 26 en 36 min (0,72/min, −2) ; Bourdon 12 pts, éval 14 en 24 min (0,58/min, +6).
- Plus faible : Bernard 8 pts, éval 3 en 24 min (0,12/min, +6).
- Au-delà de 36 min : aucun.

## 5. Focus adverse (calcul de `gold.bv_match_opp_focus` sur silver ; part de tirs = FGA / FGA de l'équipe)
| Joueur | Poste | Min | Pts | FG | Part de tirs | Notre focus |
|---|---|---|---|---|---|---|
| Eduardo Castro | SF | 24,0 | 18 | 8/13 | 15,7 % | normal |
| Fabrizio Bucci | PF | 24,0 | 18 | 8/12 | 14,5 % | normal |
| Diogo Fonseca | SF | 24,0 | 15 | 7/10 | 12,0 % | normal |
| Rui Monteiro | SG | 24,0 | 6 | 3/10 | 12,0 % | intense |
| Rodrigo Moura | PF | 24,0 | 12 | 4/9 | 10,8 % | normal |
| António Henriques | C | 24,0 | 4 | 2/8 | 9,6 % | normal |
| João Mendes | PG | 24,0 | 12 | 5/7 | 8,4 % | normal |
| Henrique Machado | C | 12,0 | 4 | 2/6 | 7,2 % | normal |
| Hélder Almeida | C | 24,0 | 2 | 0/5 | 6,0 % | normal |
| Tomás Ramos | PF | 12,0 | 2 | 1/2 | 2,4 % | normal |
| Bruno Freitas | PG | 24,0 | 0 | 0/1 | 1,2 % | light |
Focus de l'adversaire sur nos joueurs : inconnu (absent de la base).

## 6. Contrôle des conseils (`outputs/basketvibe/conseils.yaml`, critères machine)
- **C-180** : **conforme** — Ligue J14 Póvoa Riptide (02/12 20:00, verrou 19:45) : **Intense (écran 4) sur Monteiro seul** (SG, 21,4 % des tirs et 21 pts à 11 tirs à 3 pts le 07/11, Normal)…
  - focus saisi sur Monteiro = intense (attendu = intense) : oui
  - Monteiro : pts/36 du match − pts/36 de saison (−8,8 attendu, hypothèse) = −19,6 (attendu < 0) : oui
  - focus saisi sur Castro = normal (attendu = normal) : oui
  - points de Castro = 18 (attendu < 20) : oui
  - focus saisi sur Freitas = light (attendu = light) : oui
  - joueurs au-delà de 36 min = 0 (attendu = 0) : oui
  - marge Q2 = −3 (attendu > −5) : oui
- **C-182** : **non conforme** — Ligue J14 Póvoa Riptide 02/12 (replan du 01/12) : Gimenez (fatigue 22,7 au coup d'envoi, > 22) à 0 min, remplacé par Legrand SF (Q1, Q2, Q4, Prol., 36 min, Rôle…
  - Gimenez min saisies et jouées = 0 (attendu = 0) : oui
  - Legrand min saisies et jouées = 36 (attendu = 36) : oui
  - Boyer min saisies et jouées = 12 (attendu = 12) : oui
  - Bourdon min saisies et jouées = 24 (attendu = 24) : oui
  - joueurs au-delà de 36 min = 0 (attendu = 0) : oui
  - marge Q1 = 5 (attendu ≥ −3) : oui
  - marge Q4 = −4 (attendu ≥ −3) : non
- Autres conseils ouverts, qui ne visent pas ce match : 127.

## 7. Pistes (règles `rapport_match.pistes`, 3 au plus)
Aucune piste.

## 8. Joueurs
| Joueur | Poste | Min | Pts | FG | 3 pts | LF | Reb | Pd | Pertes | Fautes | +/- | Éval |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Bonnet | SG | 36 | 24 | 5/14 | 2/9 | 12/12 | 0 | 0 | 9 | 0 | −2 | 8 |
| Lefebvre | PF | 36 | 19 | 5/15 | 0/1 | 9/12 | 13 | 1 | 2 | 0 | −2 | 26 |
| Legrand | PF | 36 | 17 | 8/11 | 0/0 | 1/2 | 4 | 3 | 3 | 4 | −2 | 20 |
| Richard | PG | 36 | 8 | 2/2 | 0/0 | 4/4 | 0 | 8 | 1 | 1 | +10 | 15 |
| Fournier | C | 36 | 6 | 2/9 | 0/0 | 2/4 | 16 | 2 | 2 | 3 | +10 | 15 |
| Bourdon | SF | 24 | 12 | 4/8 | 3/5 | 1/2 | 2 | 3 | 0 | 2 | +6 | 14 |
| Bernard | C | 24 | 8 | 4/14 | 0/2 | 0/0 | 4 | 0 | 2 | 4 | +6 | 3 |
| Boyer | PG | 12 | 6 | 2/4 | 0/0 | 2/3 | 1 | 2 | 0 | 0 | +9 | 7 |

Victoire : pas d'`analyste`.

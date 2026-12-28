# Rapport de match BasketVibe — Amical Woodland Witchers, 26/12/2026

Horizon : toute action est pour aujourd'hui. Chiffres calculés par `pipelines/rapport_match_basketvibe.py` (règles : YAML `rapport_match`) ; aucun chiffre écrit par un agent.

## 1. Résultat
- **W 107-106** (dom.), marge +1, amical (`gold.bv_match_report` : `my_result`, `margin`).

## 2. Facteurs du résultat (`gold.bv_match_report` contre `gold.bv_match_factors_by_result`, amical : 39 V / 35 D)
| Facteur | Nous | Adv. | Diff. | Moy. victoires (nous / adv.) | Moy. défaites (nous / adv.) | Écart au diff. moyen des victoires |
|---|---|---|---|---|---|---|
| eFG % | 51,0 | 47,7 | +3,3 | 56,6 / 48,0 | 49,0 / 55,9 | −5,3 |
| pertes % | 16,2 | 13,8 | −2,4 | 15,1 / 16,4 | 16,4 / 14,2 | −3,7 |
| OREB % | 29,2 | 26,9 | +2,3 | 25,3 / 21,7 | 21,8 / 25,9 | −1,3 |
| FT rate | 6,1 | 34,1 | −28,0 | 28,0 / 21,0 | 23,9 / 25,4 | −35,0 |
| 3 pts % | 26,8 | 27,0 | −0,2 | 34,8 / 25,9 | 29,0 / 33,6 | −9,1 |
Pertes : différentiel = adversaire − nous. Facteur principal (plus grand écart dans le sens du résultat, règle de lecture) : **OREB %** (−1,3 pts).

## 3. Marges par quart (`quarter_margins`)
- Q1 +2 · Q2 +14 · Q3 −8 · Q4 −7 ; quart décisif (plus grande marge dans le sens du résultat) : **Q2 +14**.

## 4. Joueurs (`gold.bv_match_player_lines`, éval/min, 12 min ou plus)
- Meilleurs : Bernard 9 pts, éval 33 en 36 min (0,92/min, +8) ; Bourdon 25 pts, éval 27 en 36 min (0,75/min, +8).
- Plus faible : Gimenez 3 pts, éval 0 en 12 min (0,00/min, −7).
- Au-delà de 36 min : aucun.

## 5. Focus adverse (calcul de `gold.bv_match_opp_focus` sur silver ; part de tirs = FGA / FGA de l'équipe)
| Joueur | Poste | Min | Pts | FG | Part de tirs | Notre focus |
|---|---|---|---|---|---|---|
| Mulyadi Anggara | SG | 48,0 | 42 | 15/26 | 29,5 % | normal |
| Satria Firmansyah | C | 48,0 | 19 | 7/24 | 27,3 % | normal |
| Eka Aditya | SF | 48,0 | 27 | 9/21 | 23,9 % | normal |
| Bambang Harahap | PG | 48,0 | 13 | 4/11 | 12,5 % | normal |
| Zainal Hasibuan | PG | 48,0 | 5 | 2/6 | 6,8 % | normal |
| Adi Ramadhan | SF | 0,0 | 0 | 0/0 | 0,0 % | normal |
| Budi Wijaya | PF | 0,0 | 0 | 0/0 | 0,0 % | normal |
| Fariz Permana | PG | 0,0 | 0 | 0/0 | 0,0 % | normal |
| Jaya Zulkarnain | SG | 0,0 | 0 | 0/0 | 0,0 % | normal |
| Nur Iskandar | PF | 0,0 | 0 | 0/0 | 0,0 % | normal |
| Reza Sihombing | C | 0,0 | 0 | 0/0 | 0,0 % | normal |
| Rizky Lesmana | SG | 0,0 | 0 | 0/0 | 0,0 % | normal |
Focus de l'adversaire sur nos joueurs : inconnu (absent de la base).

## 6. Contrôle des conseils (`outputs/basketvibe/conseils.yaml`, critères machine)
- **C-222** : **conforme** — test E3 niveau A : focus offensif Primary (5 à l'écran) à chaque quart-temps (agressivité écran 3, zone Perimeter, focus 3)
  - defense_tier des joueurs entrés = 2 (attendu = 2) : oui
  - joueurs au-delà de 36 min = 0 (attendu = 0) : oui
  - Lefebvre : quarts en Off. focus 5 sur Q4 = 1 (attendu = 1) : oui
  - Legrand : quarts en Off. focus 5 sur Q1, Q2, Q3 = 3 (attendu = 3) : oui
- Autres conseils ouverts, qui ne visent pas ce match : 20.

## 7. Pistes (règles `rapport_match.pistes`, 3 au plus)
Aucune piste.

## 8. Joueurs
| Joueur | Poste | Min | Pts | FG | 3 pts | LF | Reb | Pd | Pertes | Fautes | +/- | Éval |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Bourdon | SF | 36 | 25 | 10/14 | 3/6 | 2/2 | 3 | 3 | 1 | 0 | +8 | 27 |
| Legrand | PF | 36 | 24 | 10/21 | 2/10 | 2/2 | 11 | 1 | 3 | 4 | +8 | 23 |
| Boyer | PG | 36 | 16 | 7/14 | 2/6 | 0/0 | 0 | 6 | 2 | 4 | +9 | 13 |
| Bernard | C | 36 | 9 | 4/11 | 1/5 | 0/0 | 27 | 3 | 2 | 1 | +8 | 33 |
| Baron | PG | 36 | 7 | 3/17 | 1/6 | 0/0 | 1 | 6 | 1 | 5 | −1 | 0 |
| Leclerc | SG | 23 | 13 | 6/9 | 1/3 | 0/0 | 1 | 0 | 2 | 6 | −4 | 9 |
| Lefebvre | PF | 12 | 6 | 2/5 | 0/2 | 2/2 | 5 | 3 | 3 | 2 | −7 | 9 |
| Fournier | C | 12 | 4 | 2/4 | 0/0 | 0/0 | 3 | 0 | 1 | 1 | −7 | 7 |
| Gimenez | SF | 12 | 3 | 1/4 | 1/3 | 0/0 | 1 | 0 | 1 | 3 | −7 | 0 |
| Bonnet | SG | 1 | 0 | 0/0 | 0/0 | 0/0 | 0 | 0 | 1 | 0 | −2 | −1 |

Amical : un test, jugé par ses conseils.

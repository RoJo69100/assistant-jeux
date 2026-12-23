# Rapport de match BasketVibe — J22 Žirmūnai, 21/12/2026

Horizon : toute action est pour aujourd'hui. Chiffres calculés par `pipelines/rapport_match_basketvibe.py` (règles : YAML `rapport_match`) ; aucun chiffre écrit par un agent.

## 1. Résultat
- **W 123-115** (dom.), marge +8, ligue J22 (`gold.bv_match_report` : `my_result`, `margin`).

## 2. Facteurs du résultat (`gold.bv_match_report` contre `gold.bv_match_factors_by_result`, ligue : 24 V / 20 D)
| Facteur | Nous | Adv. | Diff. | Moy. victoires (nous / adv.) | Moy. défaites (nous / adv.) | Écart au diff. moyen des victoires |
|---|---|---|---|---|---|---|
| eFG % | 58,0 | 61,9 | −3,9 | 54,6 / 47,1 | 44,0 / 53,8 | −11,4 |
| pertes % | 12,1 | 16,7 | +4,6 | 15,5 / 18,6 | 17,7 / 15,4 | +1,5 |
| OREB % | 29,3 | 18,4 | +10,9 | 30,9 / 24,3 | 20,3 / 27,1 | +4,3 |
| FT rate | 29,5 | 9,1 | +20,4 | 31,7 / 23,4 | 30,9 / 27,5 | +12,1 |
| 3 pts % | 40,0 | 39,1 | +0,9 | 32,5 / 27,5 | 27,1 / 32,2 | −4,1 |
Pertes : différentiel = adversaire − nous. Facteur principal (plus grand écart dans le sens du résultat, règle de lecture) : **FT rate** (+12,1 pts).

## 3. Marges par quart (`quarter_margins`)
- Q1 +2 · Q2 −9 · Q3 +2 · Q4 +13 ; quart décisif (plus grande marge dans le sens du résultat) : **Q4 +13**.

## 4. Joueurs (`gold.bv_match_player_lines`, éval/min, 12 min ou plus)
- Meilleurs : Bernard 9 pts, éval 10 en 12 min (0,83/min, +2) ; Lefebvre 29 pts, éval 26 en 36 min (0,72/min, −5).
- Plus faible : Bourdon 12 pts, éval 11 en 36 min (0,31/min, −5).
- Au-delà de 36 min : aucun.

## 5. Focus adverse (calcul de `gold.bv_match_opp_focus` sur silver ; part de tirs = FGA / FGA de l'équipe)
| Joueur | Poste | Min | Pts | FG | Part de tirs | Notre focus |
|---|---|---|---|---|---|---|
| Giedrius Urbonavičius | PF | 36,0 | 39 | 18/23 | 26,1 % | normal |
| Evaldas Morkūnas | PG | 48,0 | 26 | 11/19 | 21,6 % | normal |
| Saulius Aleksandravičius | C | 36,0 | 10 | 4/12 | 13,6 % | normal |
| Žydrūnas Sakalauskas | SF | 24,0 | 13 | 5/12 | 13,6 % | normal |
| Deividas Baltrušaitis | PG | 36,0 | 8 | 4/7 | 8,0 % | normal |
| Kostas Blaževičius | SF | 24,0 | 6 | 3/7 | 8,0 % | normal |
| Oskaras Dainys | C | 12,0 | 8 | 3/4 | 4,5 % | normal |
| Noah Jørgensen | SG | 12,0 | 0 | 0/2 | 2,3 % | normal |
| Ramūnas Jovaiša | PF | 12,0 | 5 | 2/2 | 2,3 % | normal |
| Albinas Vilkas | SF | 0,0 | 0 | 0/0 | 0,0 % | normal |
| Andrius Kiaulakis | SG | 0,0 | 0 | 0/0 | 0,0 % | normal |
| Aurimas Kavaliauskas | SG | 0,0 | 0 | 0/0 | 0,0 % | intense |
| Leonardas Rimkevičius | PG | 0,0 | 0 | 0/0 | 0,0 % | normal |
Focus de l'adversaire sur nos joueurs : inconnu (absent de la base).

## 6. Contrôle des conseils (`outputs/basketvibe/conseils.yaml`, critères machine)
- **C-213** : **non testé** — Intense (4) sur Kavaliauskas (plus gros volume de tirs, joué dans 2 des 3 derniers matchs)
  - focus saisi sur Kavaliauskas = intense (attendu = intense) : oui
  - Kavaliauskas : pts/36 du match − pts/36 de saison : donnée manquante (attendu < 0)
- **C-214** : **non conforme** — Jeunes en Q2 : Bourdon (fit perdu 2,4 sur le quart)
  - marge Q2 = −9 (attendu ≥ −3) : non
  - Bourdon min saisies et jouées = 36 (attendu = 36) : oui
- **C-215** : **conforme** — Jeunes en Q3 : Bernard, Bourdon (fit perdu 2,2 sur le quart)
  - marge Q3 = 2 (attendu ≥ −3) : oui
  - Bernard min saisies et jouées = 12 (attendu = 12) : oui
  - Bourdon min saisies et jouées = 36 (attendu = 36) : oui
- Autres conseils ouverts, qui ne visent pas ce match : 17.

## 7. Pistes (règles `rapport_match.pistes`, 3 au plus)
1. Intense sur Aurimas Kavaliauskas, qui n'a pas joué : l'Intense n'a porté sur personne — n = 1 match (L-043 : Molina 0 min en J12) ; source : learnings L-043 (la Preview ne dit pas qui joue).

## 8. Joueurs
| Joueur | Poste | Min | Pts | FG | 3 pts | LF | Reb | Pd | Pertes | Fautes | +/- | Éval |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Lefebvre | PF | 36 | 29 | 10/25 | 2/5 | 7/8 | 13 | 2 | 3 | 4 | −5 | 26 |
| Gimenez | SF | 36 | 20 | 8/14 | 1/4 | 3/4 | 7 | 4 | 1 | 1 | +6 | 25 |
| Fournier | C | 36 | 13 | 4/10 | 3/5 | 2/2 | 11 | 1 | 2 | 2 | +6 | 23 |
| Bourdon | SF | 36 | 12 | 4/8 | 2/5 | 2/2 | 1 | 2 | 1 | 1 | −5 | 11 |
| Richard | PG | 36 | 8 | 4/6 | 0/0 | 0/0 | 1 | 6 | 1 | 1 | +6 | 12 |
| Bonnet | SG | 24 | 17 | 7/12 | 0/1 | 3/4 | 1 | 3 | 1 | 1 | +15 | 15 |
| Legrand | PF | 24 | 15 | 6/7 | 0/0 | 3/4 | 6 | 0 | 3 | 1 | +15 | 17 |
| Bernard | C | 12 | 9 | 4/6 | 0/0 | 1/2 | 3 | 1 | 0 | 0 | +2 | 10 |

Victoire : pas d'`analyste`.

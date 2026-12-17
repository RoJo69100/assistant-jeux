# Rapport de match BasketVibe — J20 Águias do Guadiana, 16/12/2026

Horizon : toute action est pour aujourd'hui. Chiffres calculés par `pipelines/rapport_match_basketvibe.py` (règles : YAML `rapport_match`) ; aucun chiffre écrit par un agent.

## 1. Résultat
- **L 98-119** (ext.), marge −21, ligue J20 (`gold.bv_match_report` : `my_result`, `margin`).

## 2. Facteurs du résultat (`gold.bv_match_report` contre `gold.bv_match_factors_by_result`, ligue : 22 V / 20 D)
| Facteur | Nous | Adv. | Diff. | Moy. victoires (nous / adv.) | Moy. défaites (nous / adv.) | Écart au diff. moyen des défaites |
|---|---|---|---|---|---|---|
| eFG % | 50,0 | 58,7 | −8,7 | 54,6 / 46,2 | 44,0 / 53,8 | +1,1 |
| pertes % | 15,0 | 13,0 | −2,0 | 15,8 / 18,8 | 17,7 / 15,4 | +0,3 |
| OREB % | 13,3 | 26,3 | −13,0 | 30,6 / 24,4 | 20,3 / 27,1 | −6,2 |
| FT rate | 34,2 | 13,0 | +21,2 | 32,1 / 24,6 | 30,9 / 27,5 | +17,8 |
| 3 pts % | 38,9 | 28,6 | +10,3 | 32,1 / 26,7 | 27,1 / 32,2 | +15,4 |
Pertes : différentiel = adversaire − nous. Facteur principal (plus grand écart dans le sens du résultat, règle de lecture) : **OREB %** (−6,2 pts).

## 3. Marges par quart (`quarter_margins`)
- Q1 −14 · Q2 +10 · Q3 +4 · Q4 −21 ; quart décisif (plus grande marge dans le sens du résultat) : **Q4 −21**.

## 4. Joueurs (`gold.bv_match_player_lines`, éval/min, 12 min ou plus)
- Meilleurs : Fournier 23 pts, éval 38 en 36 min (1,06/min, −7) ; Legrand 38 pts, éval 30 en 36 min (0,83/min, 0).
- Plus faible : Boyer 9 pts, éval −9 en 36 min (−0,25/min, −25).
- Au-delà de 36 min : aucun.

## 5. Focus adverse (calcul de `gold.bv_match_opp_focus` sur silver ; part de tirs = FGA / FGA de l'équipe)
| Joueur | Poste | Min | Pts | FG | Part de tirs | Notre focus |
|---|---|---|---|---|---|---|
| Alexandre Carvalho | SF | 36,0 | 29 | 12/19 | 20,7 % | normal |
| Joaquim Barbosa | SG | 36,0 | 13 | 6/14 | 15,2 % | normal |
| Gonçalo Azevedo | PF | 36,0 | 21 | 9/12 | 13,0 % | intense |
| Rafael Simões | PG | 20,3 | 23 | 10/10 | 10,9 % | normal |
| Mário Ferreira | C | 24,0 | 16 | 7/9 | 9,8 % | normal |
| Alexandre Monteiro | PG | 27,7 | 4 | 1/6 | 6,5 % | normal |
| Hélder Pinto | SG | 12,0 | 7 | 3/6 | 6,5 % | normal |
| Rui Coelho | C | 12,0 | 4 | 2/6 | 6,5 % | normal |
| Tomás Domingues | C | 12,0 | 2 | 1/5 | 5,4 % | normal |
| Hélder Coutinho | SF | 12,0 | 0 | 0/4 | 4,3 % | normal |
| Eduardo Matos | PF | 12,0 | 0 | 0/1 | 1,1 % | normal |
| Gonçalo Neves | PG | 0,0 | 0 | 0/0 | 0,0 % | normal |
| José Nunes | PG | 0,0 | 0 | 0/0 | 0,0 % | normal |
| Miguel Cardoso | PG | 0,0 | 0 | 0/0 | 0,0 % | normal |
| Márcio Guerreiro | PF | 0,0 | 0 | 0/0 | 0,0 % | normal |
| Márcio Nogueira | C | 0,0 | 0 | 0/0 | 0,0 % | normal |
Focus de l'adversaire sur nos joueurs : inconnu (absent de la base).

## 6. Contrôle des conseils (`outputs/basketvibe/conseils.yaml`, critères machine)
- **C-200** : **non conforme** — Intense (4) sur Azevedo (plus gros volume de tirs, joué dans 2 des 3 derniers matchs)
  - focus saisi sur Azevedo = intense (attendu = intense) : oui
  - Azevedo : pts/36 du match − pts/36 de saison (−8,8 attendu, hypothèse) = 2,8 (attendu < 0) : non
- **C-201** : **conforme** — Jeunes en Q3 : Bourdon (fit perdu -3,0 sur le quart)
  - marge Q3 = 4 (attendu ≥ −3) : oui
  - Bourdon min saisies et jouées = 36 (attendu = 36) : oui
- Autres conseils ouverts, qui ne visent pas ce match : 11.

## 7. Pistes (règles `rapport_match.pistes`, 3 au plus)
Aucune piste.

## 8. Joueurs
| Joueur | Poste | Min | Pts | FG | 3 pts | LF | Reb | Pd | Pertes | Fautes | +/- | Éval |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Legrand | PF | 36 | 38 | 16/30 | 0/0 | 6/8 | 10 | 1 | 3 | 2 | 0 | 30 |
| Fournier | C | 36 | 23 | 8/12 | 0/0 | 7/9 | 18 | 1 | 2 | 1 | −7 | 38 |
| Richard | PG | 36 | 10 | 3/7 | 2/4 | 2/2 | 1 | 4 | 1 | 2 | −7 | 11 |
| Boyer | PG | 36 | 9 | 3/16 | 2/7 | 1/4 | 2 | 2 | 6 | 1 | −25 | −9 |
| Baron | PG | 36 | 8 | 3/5 | 1/1 | 1/2 | 0 | 5 | 1 | 1 | −31 | 10 |
| Bourdon | SF | 36 | 7 | 2/5 | 1/2 | 2/2 | 3 | 2 | 0 | 1 | 0 | 11 |
| Leclerc | SG | 24 | 3 | 1/4 | 1/4 | 0/0 | 0 | 0 | 2 | 3 | −35 | −1 |

Défaite : l'agent `analyste` continue sur ce rapport (sans recalculer ses chiffres).

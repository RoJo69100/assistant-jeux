# Hockey Nation — étude des événements du moteur (2026-12-01)

Étude, lecture seule. 166 matchs terminés en base (nos équipes et leurs adversaires), 31079 événements lus. Script : `pipelines/etude_evenements_hockeynation.py`. Version du moteur inconnue.

## 1. Retrait du gardien (verdict lu par la fiche tactique)

| retard | retraits | but pour pendant le retrait | but encaissé | à 180 s de la fin : égalisent avec retrait | sans retrait | verdict |
|---|---|---|---|---|---|---|
| 1 but | 42 | 4 | 8 | 3/37 | 5/19 | aucun (garder la valeur du jeu) (faible) |
| 2 buts | 37 | 2 | 13 | 1/28 | 0/14 | aucun (garder la valeur du jeu) (faible) |

## 2. Coût d'une pénalité mineure (indice)

1359 pénalités de 2 minutes ; 253 buts adverses en supériorité dans les 120 s : **0.19 but encaissé par pénalité**. Indice pour l'agressivité : chaque pénalité évitée vaut ce chiffre ; l'effet du réglage d'agressivité sur le nombre de pénalités n'est pas mesurable (réglage adverse illisible, le nôtre n'a pas varié).

## 3. Ce qui suit une récupération, une perte, une mise au jeu (indice pour la pression sur le palet)

| événement | tir dans les 10 s | part (IC95) | base (tir d'une équipe par tranche de 10 s) |
|---|---|---|---|
| récupération : tir de l'équipe qui récupère | 350/2656 | 13.2% (11.9%–14.5%) | 9.9% |
| perte : tir de l'adversaire | 388/3251 | 11.9% (10.9%–13.1%) | 9.9% |
| mise au jeu : tir de l'équipe indiquée par l'événement | 835/5174 | 16.1% (15.2%–17.2%) | 9.9% |

## 4. Buts du PRO par tranche de 5 minutes de période (indice de fatigue)

| tranche | buts pour | buts contre |
|---|---|---|
| 0–5 min | 64 | 50 |
| 5–10 min | 54 | 45 |
| 10–15 min | 55 | 42 |
| 15–20 min | 71 | 62 |

Ce qui prouverait que c'est faux : un verdict qui change de sens quand les matchs suivants entrent en base (le script se relance).

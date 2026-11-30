# Hockey Nation — étude des événements du moteur (2026-11-30)

Étude, lecture seule. 158 matchs terminés en base (nos équipes et leurs adversaires), 29770 événements lus. Script : `pipelines/etude_evenements_hockeynation.py`. Version du moteur inconnue.

## 1. Retrait du gardien (verdict lu par la fiche tactique)

| retard | retraits | but pour pendant le retrait | but encaissé | à 180 s de la fin : égalisent avec retrait | sans retrait | verdict |
|---|---|---|---|---|---|---|
| 1 but | 38 | 4 | 8 | 3/33 | 5/18 | aucun (garder la valeur du jeu) (faible) |
| 2 buts | 36 | 2 | 13 | 1/27 | 0/12 | aucun (garder la valeur du jeu) (faible) |

## 2. Coût d'une pénalité mineure (indice)

1282 pénalités de 2 minutes ; 242 buts adverses en supériorité dans les 120 s : **0.19 but encaissé par pénalité**. Indice pour l'agressivité : chaque pénalité évitée vaut ce chiffre ; l'effet du réglage d'agressivité sur le nombre de pénalités n'est pas mesurable (réglage adverse illisible, le nôtre n'a pas varié).

## 3. Ce qui suit une récupération, une perte, une mise au jeu (indice pour la pression sur le palet)

| événement | tir dans les 10 s | part (IC95) | base (tir d'une équipe par tranche de 10 s) |
|---|---|---|---|
| récupération : tir de l'équipe qui récupère | 336/2529 | 13.3% (12.0%–14.7%) | 10.0% |
| perte : tir de l'adversaire | 375/3076 | 12.2% (11.1%–13.4%) | 10.0% |
| mise au jeu : tir de l'équipe indiquée par l'événement | 812/4922 | 16.5% (15.5%–17.6%) | 10.0% |

## 4. Buts du PRO par tranche de 5 minutes de période (indice de fatigue)

| tranche | buts pour | buts contre |
|---|---|---|
| 0–5 min | 64 | 50 |
| 5–10 min | 54 | 45 |
| 10–15 min | 55 | 42 |
| 15–20 min | 71 | 62 |

Ce qui prouverait que c'est faux : un verdict qui change de sens quand les matchs suivants entrent en base (le script se relance).

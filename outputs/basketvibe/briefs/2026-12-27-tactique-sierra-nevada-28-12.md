J1 : Sierra Nevada (28/12)
Verrou : lun. 28/12 19:45 (match 20:00, à domicile) — preset de l'adversaire d'abord, puis saisie et sauvegarde du match ; à saisir aujourd'hui 28/12
Adversaire : Sierra Nevada (aperçu du 28/12 16:37 : 12 joueurs) — Intense sur Holub (plus gros volume de tirs), Normal ailleurs
<!-- généré le 2026-12-28 17:11 Paris ; effectif capturé 28/12 16:38 ; aperçu adverse 28/12 16:37 -->
Preset « League Tactic » : Q2 SG : Richard remplace Bonnet (36 min au plus) ; Q2 SF : Lefebvre remplace Gimenez (36 min au plus) ; Tir : Bonnet 5 → 3, Gimenez 3 → 1, Richard 3 → 1, Boyer 3 → 1  ; Rôle : Bernard 2 → 1, Fournier 2 → 1, Gimenez 3 → 5 (+2,5 points par match attendus, sur nos tirs)
Focus adverse : indistinct de la ligue (11 matchs mesurés), preset gardé ; si Bonnet est visé en Intense, ≈ 17 pts/36 au lieu de 27
<!-- base : preset League Tactic, page du 28/12 16:37 -->
## À saisir
### Écran 1 — Composition
| | PG | SG | SF | PF | C |
|---|---|---|---|---|---|
| Q1 | Richard | Bonnet | Gimenez | Lefebvre | Fournier |
| Q2 | Boyer | Richard | Lefebvre | Legrand | Bernard |
| Q3 | Richard | Bonnet | Gimenez | Lefebvre | Fournier |
| Q4 | Boyer | Bonnet | Gimenez | Legrand | Bernard |
| Prol. | Richard | Bonnet | Gimenez | Lefebvre | Fournier |
### Écran 2 — Consignes
| Joueur | Poste | Q1 | Q2 | Q3 | Q4 | Prol. | Min | Off. focus | Rôle | Tir | Agress. |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Baron | PG | — | — | — | — | — | 0 | 1 | 1 | 3 | 3 |
| Boyer | PG | — | PG | — | PG | — | 24 | 2 | 2 | 1 | 3 |
| Richard | PG | PG | SG | PG | — | PG | 36 | 1 | 1 | 1 | 3 |
| Bonnet | SG | SG | — | SG | SG | SG | 36 | 5 | 5 | 3 | 3 |
| Leclerc | SG | — | — | — | — | — | 0 | 4 | 4 | 5 | 3 |
| Bourdon | SF | — | — | — | — | — | 0 | 3 | 3 | 3 | 3 |
| Gimenez | SF | SF | — | SF | SF | SF | 36 | 3 | 5 | 1 | 3 |
| Lefebvre | PF | PF | SF | PF | — | PF | 36 | 4 | 4 | 1 | 3 |
| Legrand | PF | — | PF | — | PF | — | 24 | 3 | 3 | 1 | 3 |
| Bernard | C | — | C | — | C | — | 24 | 2 | 1 | 1 | 3 |
| Fournier | C | C | — | C | — | C | 24 | 2 | 1 | 1 | 3 |
### Écran 3 — Adversaires
| Adversaire | Poste | Focus défensif (1-5) | Zone |
|---|---|---|---|
| Kadlec | PG | 3 | Middle (3) |
| Pirzada | PG | 3 | Perimeter (1) |
| Dvořák | SG | 3 | Perimeter (1) |
| Hola | SG | 3 | Perimeter (1) |
| Tichý | SG | 3 | Perimeter (1) |
| Beneš | SF | 3 | Perimeter (1) |
| Zima | SF | 3 | Perimeter (1) |
| Holub | PF | 4 | Perimeter (1) |
| Kraus | PF | 3 | Perimeter (1) |
| Dostál | C | 3 | Perimeter (1) |
| Sadowski | C | 3 | Perimeter (1) |
| Urban | C | 3 | Middle (3) |
## Après sauvegarde, vérifie
- [ ] Min : Richard, Bonnet, Gimenez, Lefebvre 36 ; Boyer, Legrand, Bernard, Fournier 24 ; Baron, Leclerc, Bourdon 0
- [ ] Off. focus, Rôle, Tir et Agress. joueur par joueur comme le tableau ; 5 joueurs différents par quart
- [ ] Meneur (PG) : Q1 Richard, Q2 Boyer, Q3 Richard, Q4 Boyer, Prol. Richard
- [ ] Intense (4) : Holub (PF) seul ; Normal (3) pour les autres
- [ ] Zones autres que Middle : Pirzada Perimeter (1), Dvořák Perimeter (1), Hola Perimeter (1), Tichý Perimeter (1), Beneš Perimeter (1), Zima Perimeter (1), Holub Perimeter (1), Kraus Perimeter (1), Dostál Perimeter (1), Sadowski Perimeter (1) ; Middle (3) pour les autres
## À exporter ensuite
La page du match Sierra Nevada (28/12) une fois sauvegardé, avant 19:45 ; après le match, la page du match.
---
## Annexe — pourquoi

Fiche générée par `pipelines/fiche_ligue_basketvibe.py` (aucun agent) ; règles : `docs/attentes/jeux/basketvibe.yaml` (`fiche_ligue`, `tactique`).

### Anticipation — focus adverse sur nos marqueurs (déduit)
- Les réglages se saisissent avant le match : le plan B est une répartition de l'Off. focus saisie maintenant, pas une correction en cours de match.
- Indice de neutralisation (déduit) : Sierra Nevada : −6,3 pts/36 [−9,5 ; −2,1] (11 matchs) ; ligue : −2,5 [−3,0 ; −1,9] (1079 équipes-matchs) → indistinct de la ligue (déduit).
- Perte possible si Intense : -9,8 pts/36 [-13,5 ; -6,2] (13 joueurs-matchs, 10 matchs) — étude du Match Engine du 09/12 (docs/etudes/2026-12-09-match-engine.md, C, confirmé ; 02/12 : −8,8 [−13,4 ; −4,6], 11 joueurs-matchs) : mesuré sur NOS focus Intense sur leurs joueurs — ordre de grandeur.
Anticipation (hypothèse) : plan B non appliqué (indistinct de la ligue), les tableaux gardent le plan A — focus adverse déduit, jamais observé (aucune page ne l'enregistre) ; détail par joueur ci-dessous.
- Bonnet (Off. focus 5, 26,9 pts/36 de ligue) : si Intense, ≈ 17,1 pts/36 [13,4 ; 20,7] ; volume repris par Lefebvre (25,3 pts/36, Q1, Q3) ; plan B : Bonnet Off. focus et Rôle 3 (leurre), Lefebvre Off. focus et Rôle 5, Legrand Off. focus et Rôle 5
- Lefebvre (Off. focus 4, 25,3 pts/36 de ligue) : si Intense, ≈ 15,5 pts/36 [11,8 ; 19,1] ; volume repris par Bonnet (26,9 pts/36, Q1, Q3) ; plan B : Lefebvre Off. focus et Rôle 3 (leurre), Bonnet Off. focus et Rôle 5, Legrand Off. focus et Rôle 5

### Off. focus, Rôle et Tir : calcul sur nos tirs (`fiche_ligue.calcul`, utilisateur 28/12)
- Un cran de Rôle = +2,7 tirs / 36 min, un cran d'Off. focus = +1,3 (mesuré le 28/12 sur nos matchs) ; le Tir règle la part de tirs à 3. Un réglage du preset change si le gain est sûr à 90 % et vaut au moins 0,2 point par match, de 2 crans au plus.
- Richard : 1,20 point par tir à 2 (108 tirs), 0,80 à 3 (53 tirs) → Tir 3 → 1 (+0,3 point par match, sûr à 100 %)
- Legrand : 1,19 point par tir à 2 (751 tirs), 0,80 à 3 (147 tirs) → preset gardé
- Fournier : 1,01 point par tir à 2 (343 tirs), 1,04 à 3 (98 tirs) → Rôle 2 → 1 (+0,2 point par match, sûr à 100 %)
- Bonnet : 1,20 point par tir à 2 (222 tirs), 1,08 à 3 (417 tirs) → Tir 5 → 3 (+0,7 point par match, sûr à 93 %)
- Boyer : 1,14 point par tir à 2 (414 tirs), 0,92 à 3 (178 tirs) → Tir 3 → 1 (+0,3 point par match, sûr à 99 %)
- Lefebvre : 1,19 point par tir à 2 (539 tirs), 0,97 à 3 (104 tirs) → preset gardé
- Bernard : 1,01 point par tir à 2 (691 tirs), 0,78 à 3 (117 tirs) → Rôle 2 → 1 (+0,3 point par match, sûr à 100 %)
- Gimenez : 1,21 point par tir à 2 (283 tirs), 1,03 à 3 (181 tirs) → Tir 3 → 1 (+0,4 point par match, sûr à 96 %) ; Rôle 3 → 5 (+0,2 point par match, sûr à 96 %)

### Zones (`fiche_ligue.reglages.zone`)
- Baron : fatigue estimée 2,0
- Boyer : fatigue estimée 1,6
- Richard : fatigue estimée 0,0
- Bonnet : fatigue estimée 0,0
- Leclerc : fatigue estimée 1,4
- Bourdon : fatigue estimée 1,5
- Gimenez : fatigue estimée 0,0
- Lefebvre : fatigue estimée 0,7
- Legrand : fatigue estimée 0,8
- Bernard : fatigue estimée 2,0
- Fournier : fatigue estimée 0,2
- Zone : Perimeter si part de tirs à 3 > 33.3 %, Rim si < 17.1 %, sinon Middle ; moins de 20 tirs = Middle — calculé sur les effets mesurés le 28/12 (docs/etudes/mesures-tactique-2026-12-28.md)
- Kadlec : tirs à 3 57,1 % (7 tirs), pas assez de tirs → Middle
- Pirzada : tirs à 3 34,3 % (35 tirs) → Perimeter
- Dvořák : tirs à 3 47,5 % (122 tirs) → Perimeter
- Hola : tirs à 3 39,0 % (136 tirs) → Perimeter
- Tichý : tirs à 3 36,7 % (90 tirs) → Perimeter
- Beneš : tirs à 3 40,4 % (136 tirs) → Perimeter
- Zima : tirs à 3 42,3 % (52 tirs) → Perimeter
- Holub : tirs à 3 42,1 % (145 tirs) → Perimeter
- Kraus : tirs à 3 42,0 % (50 tirs) → Perimeter
- Dostál : tirs à 3 42,9 % (49 tirs) → Perimeter
- Sadowski : tirs à 3 45,6 % (57 tirs) → Perimeter
- Urban : tirs à 3 inconnu % (0 tirs), pas assez de tirs → Middle

### Composition et réglages : preset « League Tactic » (utilisateur 26/12, `fiche_ligue.preset`)
- Cinq, minutes, Off. focus, Rôle, Tir et Agress. recopiés ; changés seulement pour un blessé, un partant, un joueur fatigué, un joueur à plus de 36 min (utilisateur 28/12, sauf coupe sans fatigue), un adversaire qui freine les meilleurs marqueurs plus que la ligue (leurre et relais, voir Anticipation) ou un réglage que nos tirs contredisent (calcul). Écart preset contre anciennes fiches du code : piste, pas preuve (docs/etudes/2026-12-26-fiches-contre-preset.md).
- Exclus : aucun.

### Prévisions (8 sur 10 doivent tomber dans l'intervalle ; jugées par le rapport d'après-match)
- Rôle et Off. focus (tirs / 36 min) : Richard 4,8 [0,1 ; 9,6] ; Legrand 14,1 [7,6 ; 20,5] ; Fournier 7,2 [0,5 ; 13,9] ; Bonnet 21,2 [13,3 ; 29,0] ; Boyer 7,6 [3,6 ; 11,6] ; Lefebvre 19,3 [10,9 ; 27,7] ; Bernard 8,2 [2,9 ; 13,5] ; Gimenez 17,8 [12,2 ; 23,3]
- Tir (tirs à 3 / 36 min) : Richard 0,0 [0,0 ; 0,0] ; Legrand 1,3 [0,0 ; 3,5] ; Fournier 0,0 [0,0 ; 3,2] ; Bonnet 9,0 [3,8 ; 14,2] ; Boyer 0,0 [0,0 ; 0,9] ; Lefebvre 1,5 [0,0 ; 5,2] ; Bernard 0,0 [0,0 ; 2,0] ; Gimenez 0,4 [0,0 ; 3,4]
- Zone : réussite adverse à 2 points (%) 55,4 [46,3 ; 64,4] ; réussite adverse à 3 points (%) 27,6 [16,9 ; 38,3]

### Fatigue estimée au coup d'envoi (relevé − (0,5 + 10 %) par nuit ; > 22 = un quart de moins)
- Baron 2,05 → 2,0 (relevé 28/12 16:38, forme 6)
- Boyer 1,62 → 1,6 (relevé 28/12 16:38, forme 7)
- Richard 0,0 → 0,0 (relevé 28/12 16:38, forme 6)
- Bonnet 0,0 → 0,0 (relevé 28/12 16:38, forme 7)
- Leclerc 1,45 → 1,4 (relevé 28/12 16:38, forme 5)
- Bourdon 1,46 → 1,5 (relevé 28/12 16:38, forme 7)
- Gimenez 0,0 → 0,0 (relevé 28/12 16:38, forme 7)
- Lefebvre 0,71 → 0,7 (relevé 28/12 16:38, forme 6)
- Legrand 0,85 → 0,8 (relevé 28/12 16:38, forme 5)
- Bernard 1,99 → 2,0 (relevé 28/12 16:38, forme 6)
- Fournier 0,23 → 0,2 (relevé 28/12 16:38, forme 7)

### Écran 3 — focus (plus gros volume de tirs)
- Intense sur Holub (16,4 % des tirs en moyenne) ; aucun Light ; zones : voir « Écran 2 et zones ».
- « Plus gros volume de tirs » (part de tirs moyenne : FGA du joueur / FGA de l'équipe, moyenne sur les matchs qu'il a joués ; candidat à 3 matchs joués au moins, 3 ou 4 = effectif faible ; source : étude du Match Engine du 02/12 (docs/etudes/2026-12-02-match-engine.md, C : effet mesuré par écart du joueur à sa propre moyenne, 3 matchs au moins) ; consigne de l'utilisateur du 03/12) — fenêtre : derniers matchs officiels en base (ligue, coupe ; 10 au plus, saison précédente comprise) de Sierra Nevada du 17/10 au 21/12 ; matchs utilisés : 10.
- Candidats : Holub 16,4 % (10 matchs) ; Hola 15,6 % (10 matchs) ; Beneš 15,5 % (10 matchs) ; Dvořák 13,9 % (10 matchs) ; Tichý 10,1 % (10 matchs) ; Dostál 8,0 % (7 matchs) ; Sadowski 6,5 % (10 matchs) ; Zima 6,0 % (10 matchs) ; Kraus 5,6 % (10 matchs) ; Pirzada 4,4 % (9 matchs).
- Écartés de l'Intense (joués dans moins de 2 des 3 derniers matchs de leur équipe ; source : L-043 (Molina 0 min en J12) ; J13 Huisman 0 min ; consigne de l'utilisateur du 03/12) : Kadlec (0 sur 3) ; Urban (0 sur 3).
Aucun achat, vente ni enchère.

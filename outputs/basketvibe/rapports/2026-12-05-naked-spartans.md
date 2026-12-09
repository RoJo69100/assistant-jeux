# Rapport de match BasketVibe — J15 Naked Spartans, 05/12/2026

Horizon : toute action est pour aujourd'hui. Chiffres calculés par `pipelines/rapport_match_basketvibe.py` (règles : YAML `rapport_match`) ; aucun chiffre écrit par un agent.

## 1. Résultat
- **L 76-85** (ext.), marge −9, ligue J15 (`gold.bv_match_report` : `my_result`, `margin`).

## 2. Facteurs du résultat (`gold.bv_match_report` contre `gold.bv_match_factors_by_result`, ligue : 19 V / 19 D)
| Facteur | Nous | Adv. | Diff. | Moy. victoires (nous / adv.) | Moy. défaites (nous / adv.) | Écart au diff. moyen des défaites |
|---|---|---|---|---|---|---|
| eFG % | 32,4 | 41,8 | −9,4 | 53,8 / 46,1 | 43,7 / 53,5 | +0,4 |
| pertes % | 20,3 | 22,7 | +2,4 | 15,8 / 19,7 | 17,8 / 15,5 | +4,7 |
| OREB % | 31,7 | 24,5 | +7,2 | 30,1 / 24,5 | 20,7 / 27,2 | +13,7 |
| FT rate | 18,1 | 32,9 | −14,8 | 31,9 / 25,0 | 30,8 / 28,3 | −17,3 |
| 3 pts % | 11,1 | 25,0 | −13,9 | 31,3 / 26,5 | 26,4 / 32,4 | −7,9 |
Pertes : différentiel = adversaire − nous. Facteur principal (plus grand écart dans le sens du résultat, règle de lecture) : **FT rate** (−17,3 pts).

## 3. Marges par quart (`quarter_margins`)
- Q1 −4 · Q2 −3 · Q3 +3 · Q4 −5 ; quart décisif (plus grande marge dans le sens du résultat) : **Q4 −5**.

## 4. Joueurs (`gold.bv_match_player_lines`, éval/min, 12 min ou plus)
- Meilleurs : Lefebvre 16 pts, éval 24 en 36 min (0,67/min, −4) ; Richard 16 pts, éval 19 en 36 min (0,53/min, −12).
- Plus faible : Bernard 0 pts, éval −1 en 12 min (−0,08/min, +3).
- Au-delà de 36 min : aucun.

## 5. Focus adverse (calcul de `gold.bv_match_opp_focus` sur silver ; part de tirs = FGA / FGA de l'équipe)
| Joueur | Poste | Min | Pts | FG | Part de tirs | Notre focus |
|---|---|---|---|---|---|---|
| Gianni Greco | C | 36,0 | 17 | 7/22 | 27,8 % | normal |
| Eustachy Cichy | SG | 36,0 | 17 | 6/19 | 24,1 % | normal |
| Jaime Delgado | SF | 36,0 | 10 | 4/11 | 13,9 % | intense |
| Rui Henriques | C | 24,0 | 9 | 3/7 | 8,9 % | normal |
| Zlatko Veselinović | PF | 36,0 | 8 | 2/7 | 8,9 % | normal |
| Ludwik Janik | SG | 12,0 | 7 | 3/4 | 5,1 % | normal |
| Tobiasz Baran | SG | 12,0 | 5 | 2/4 | 5,1 % | normal |
| Longin Kasprzak | SF | 12,0 | 4 | 1/3 | 3,8 % | normal |
| Emil Nedić | PG | 36,0 | 8 | 2/2 | 2,5 % | normal |
| Bazyli Drozd | SG | 0,0 | 0 | 0/0 | 0,0 % | normal |
| Fortunat Konieczny | PF | 0,0 | 0 | 0/0 | 0,0 % | normal |
| Francesco Cecchi | PF | 0,0 | 0 | 0/0 | 0,0 % | normal |
| Frederick Taylor | PG | 0,0 | 0 | 0/0 | 0,0 % | normal |
| Rajmund Mikołajczyk | PF | 0,0 | 0 | 0/0 | 0,0 % | normal |
Focus de l'adversaire sur nos joueurs : inconnu (absent de la base).

## 6. Contrôle des conseils (`outputs/basketvibe/conseils.yaml`, critères machine)
- **C-189** : **conforme** — Intense (4) sur Delgado (plus gros volume de tirs, joué dans 2 des 3 derniers matchs)
  - focus saisi sur Delgado = intense (attendu = intense) : oui
  - Delgado : pts/36 du match − pts/36 de saison (−8,8 attendu, hypothèse) = −11,7 (attendu < 0) : oui
- **C-190** : **conforme** — Jeunes en Q2 : Bourdon (fit perdu 2,8 sur le quart)
  - marge Q2 = −3 (attendu ≥ −3) : oui
  - Bourdon min saisies et jouées = 36 (attendu = 36) : oui
- **C-191** : **conforme** — Jeunes en Q3 : Bernard (fit perdu 2,4 sur le quart)
  - marge Q3 = 3 (attendu ≥ −3) : oui
  - Bernard min saisies et jouées = 12 (attendu = 12) : oui
- Autres conseils ouverts, qui ne visent pas ce match : 17.

## 7. Pistes (règles `rapport_match.pistes`, 3 au plus)
Aucune piste.

## 8. Joueurs
| Joueur | Poste | Min | Pts | FG | 3 pts | LF | Reb | Pd | Pertes | Fautes | +/- | Éval |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Lefebvre | PF | 36 | 16 | 6/18 | 0/0 | 4/4 | 22 | 0 | 4 | 3 | −4 | 24 |
| Richard | PG | 36 | 16 | 7/10 | 0/1 | 2/2 | 0 | 2 | 1 | 2 | −12 | 19 |
| Bourdon | SF | 36 | 15 | 5/23 | 2/9 | 3/3 | 3 | 2 | 1 | 2 | −4 | 2 |
| Gimenez | SF | 36 | 11 | 4/8 | 0/1 | 3/4 | 10 | 1 | 3 | 2 | −5 | 17 |
| Bonnet | SG | 36 | 7 | 2/10 | 1/6 | 2/2 | 1 | 5 | 4 | 2 | −6 | 4 |
| Legrand | PF | 24 | 9 | 4/10 | 0/0 | 1/2 | 7 | 0 | 4 | 4 | −9 | 6 |
| Fournier | C | 24 | 2 | 1/9 | 0/6 | 0/0 | 8 | 1 | 4 | 1 | −8 | 0 |
| Bernard | C | 12 | 0 | 0/6 | 0/4 | 0/0 | 5 | 0 | 0 | 0 | +3 | −1 |

Défaite : l'agent `analyste` continue sur ce rapport (sans recalculer ses chiffres).

---

## Compléments du 09/12 (calculés par `pipelines/etudes/complement_match_basketvibe.py`)

### A. Score et séquences décisives (play-by-play, `silver.bv_match_events`)
- Prolongation : non ; score final 85-76 (domicile-extérieur ; nous : extérieur) ; séries et scores ci-dessous en nous-eux, horloge du jeu telle qu'exportée.
- Plus longues séries sans réponse (nous) : 8-0 en Q2 (04:15:00 → 00:51:00, 22-37 → 30-37) ; 6-0 en Q1 (04:26:00 → 03:31:00, 6-17 → 12-17) ; 5-0 en Q4 (06:08:00 → 04:50:00, 66-74 → 71-74)
- Plus longues séries sans réponse (eux) : 9-0 en Q2 (08:18:00 → 05:42:00, 20-26 → 20-35) ; 8-0 en Q4 (00:55:00 → 00:04:00, 76-77 → 76-85) ; 6-0 en Q2 (11:07:00 → 09:10:00, 16-18 → 16-24)
- Q4 : de 56-60 à 76-85 (nous-eux).

### B. Saisie réelle (réglages utilisés, `silver.bv_match_tactics`) contre la fiche (`outputs/basketvibe/briefs/2026-12-05-tactique-naked-spartans-05-12.md`)
| Quart | Fiche (PG, SG, SF, PF, C) | Saisi | Écart |
|---|---|---|---|
| Q1 | Richard, Bonnet, Bourdon, Lefebvre, Legrand | Richard, Bonnet, Bourdon, Lefebvre, Legrand | — |
| Q2 | Richard, Bourdon, Gimenez, Lefebvre, Fournier | Richard, Bourdon, Gimenez, Lefebvre, Fournier | — |
| Q3 | Richard, Bonnet, Gimenez, Bernard, Lefebvre | Bourdon, Bonnet, Gimenez, Bernard, Lefebvre | oui |
| Q4 | Bourdon, Bonnet, Gimenez, Legrand, Fournier | Richard, Bonnet, Gimenez, Legrand, Fournier | oui |
| Prol. | Richard, Bonnet, Gimenez, Lefebvre, Fournier | Richard, Bonnet, Gimenez, Lefebvre, Fournier | — |
| Joueur | Fiche (Off. focus, Rôle, Tir, Agress.) | Saisi | Écart |
|---|---|---|---|
| Baron | 3, 3, 3, 5 | 3, 3, 3, 5 | — |
| Bernard | 3, 3, 3, 3 | 3, 3, 3, 3 | — |
| Bonnet | 5, 3, 2, 3 | 5, 3, 2, 3 | — |
| Bourdon | 3, 3, 3, 5 | 3, 3, 3, 5 | — |
| Boyer | 3, 3, 3, 5 | 3, 3, 3, 5 | — |
| Fournier | 1, 3, 4, 3 | 1, 3, 4, 3 | — |
| Gimenez | 3, 3, 2, 3 | 3, 3, 2, 3 | — |
| Leclerc | 3, 3, 3, 5 | 3, 3, 3, 3 | oui |
| Lefebvre | 5, 3, 1, 3 | 5, 3, 1, 3 | — |
| Legrand | 3, 3, 1, 5 | 3, 3, 1, 5 | — |
| Richard | 1, 3, 2, 3 | 1, 3, 2, 3 | — |
| Adversaire | Fiche (focus, zone) | Saisi | Écart |
|---|---|---|---|
| Baran | 3, Middle | 3, Middle | — |
| Cecchi | 3, Middle | 3, Middle | — |
| Cichy | 3, Middle | 3, Middle | — |
| Delgado | 4, Rim | 4, Rim | — |
| Drozd | 3, Middle | 3, Middle | — |
| Greco | 3, Rim | 3, Rim | — |
| Henriques | 3, Rim | 3, Rim | — |
| Janik | 3, Middle | 3, Middle | — |
| Kasprzak | 3, Middle | 3, Middle | — |
| Konieczny | 3, Rim | 3, Rim | — |
| Mikołajczyk | 3, Middle | 3, Middle | — |
| Nedić | 3, Rim | 3, Middle | oui |
| Taylor | 3, Middle | 3, Rim | oui |
| Veselinović | 3, Middle | 3, Middle | — |

### C. Joueurs contre leur moyenne de saison (ligue, ce match exclu)
| Joueur | Min | Pts/36 match | Pts/36 saison | Écart | Tirs/36 match | Tirs/36 saison | Éval/min match | Éval/min saison | Matchs saison |
|---|---|---|---|---|---|---|---|---|---|
| Bourdon | 36 | 15,0 | 11,5 | 3,5 | 23,0 | 10,5 | 0,06 | 0,31 | 3 |
| Richard | 36 | 16,0 | 7,1 | 8,9 | 10,0 | 5,6 | 0,53 | 0,31 | 15 |
| Bonnet | 36 | 7,0 | 27,4 | −20,4 | 10,0 | 18,2 | 0,11 | 0,46 | 14 |
| Lefebvre | 36 | 16,0 | 24,6 | −8,6 | 18,0 | 16,8 | 0,67 | 0,95 | 15 |
| Gimenez | 36 | 11,0 | 15,8 | −4,8 | 8,0 | 11,2 | 0,47 | 0,49 | 13 |
| Legrand | 24 | 13,5 | 17,1 | −3,6 | 15,0 | 13,5 | 0,25 | 0,49 | 14 |
| Fournier | 24 | 3,0 | 11,1 | −8,1 | 13,5 | 9,9 | 0,00 | 0,47 | 15 |
| Bernard | 12 | 0,0 | 14,3 | −14,3 | 18,0 | 14,5 | −0,08 | 0,70 | 9 |

### D. Chute au Q4 et minutes
- Éval/min Q4 − Q1, joueurs aux deux quarts : moyenne 0,000 (3 joueurs) ; Bonnet −0,42 ; Legrand 0,17 ; Richard 0,25.
- Acquis du Match Engine (02/12, v4 ligue) : −0,110 éval/min [−0,144 ; −0,077] (699 joueurs-matchs / 228 matchs) ; un seul match ici : comparaison descriptive, pas un test.
- Joueurs à 36 min : 5 (Bonnet, Bourdon, Gimenez, Lefebvre, Richard) ; au-delà de 36 min : aucun ; part des 5 premiers dans les minutes : 75,0 % — acquis : +1 joueur > 36 min = −2,62 pts de marge [−3,63 ; −1,58] ; +10 pts de part des 5 premiers = −1,34 [−2,35 ; −0,30] à force égale (02/12). Aucun joueur au-delà de 36 min : le premier acquis ne s'applique pas.

### E. Effet DÉDUIT de l'adversaire sur nos meilleurs marqueurs (aucune page n'enregistre son focus ni sa zone)
- Bonnet : 7,0 pts/36 contre 27,4 en saison → −20,4 ; sous l'intervalle d'un Intense [−13,5 ; −6,2] (déduit, un seul match).
- Lefebvre : 16,0 pts/36 contre 24,6 en saison → −8,6 ; dans l'intervalle d'un Intense [−13,5 ; −6,2] (déduit, un seul match).
- Legrand : 13,5 pts/36 contre 17,1 en saison → −3,6 ; au-dessus de l'intervalle d'un Intense [−13,5 ; −6,2] (déduit, un seul match).
- Indice de neutralisation de Naked Spartans (déduit, saison, ce match compris) : Naked Spartans : −8,3 pts/36 [−12,5 ; −4,0] (15 matchs) ; ligue : −2,5 [−3,1 ; −1,9] (1017 équipes-matchs) → neutralise plus que la ligue (déduit).
- Même indice SANS ce match (retiré de toutes les lignes) : Naked Spartans : −7,5 pts/36 [−11,6 ; −3,4] (14 matchs) ; ligue : −2,5 [−3,2 ; −1,9] (1015 équipes-matchs) → neutralise plus que la ligue (déduit).
  - ce match : meilleur marqueur d'en face selon la règle = Thibault Bonnet (36 min) 7,0 contre 27,4 → −20,4.

### G. Fatigue au coup d'envoi, explication concurrente de l'Intense adverse (nos matchs de ligue v4, joueurs à 12 min ou plus, saison hors ce match ≥ 60 min)
- Échantillon : 107 joueurs-matchs sur 13 matchs (23 sans fatigue estimable : relevé absent ou match officiel entre le relevé et le coup d'envoi).
- Pente : −1,8 pts/36 par 10 points de fatigue [−4,1 ; 0,6] (association, IC bootstrap par match, graine 20261116, 2000 tirages).
- Fatigue ≤ 15 : écart moyen 0,4 pts/36 [−0,9 ; 1,7] (84 joueurs-matchs)
- Fatigue 15 à 22 : écart moyen −2,3 pts/36 [−6,1 ; 0,9] (23 joueurs-matchs)
- Fatigue > 22 : écart moyen inconnu pts/36 (0 joueurs-matchs)
| Joueur (ce match) | Fatigue estimée au coup d'envoi | Pts/36 match | Pts/36 saison | Écart | Écart attendu par la fatigue seule |
|---|---|---|---|---|---|
| Bonnet | 20,0 | 7,0 | 27,4 | −20,4 | −2,0 |
| Lefebvre | 18,9 | 16,0 | 24,6 | −8,6 | −1,8 |
| Legrand | 13,3 | 13,5 | 17,1 | −3,6 | −0,8 |
| Gimenez | 16,2 | 11,0 | 15,8 | −4,8 | −1,3 |
| Bernard | 16,2 | 0,0 | 14,3 | −14,3 | −1,3 |
| Bourdon | 8,8 | 15,0 | 11,5 | 3,5 | 0,0 |
| Fournier | 18,8 | 3,0 | 11,1 | −8,1 | −1,8 |
| Richard | 18,8 | 16,0 | 7,1 | 8,9 | −1,8 |

### H. Fautes et lancers francs adverses selon notre Agress. (nos matchs de ligue v4 avec réglages utilisés : 15 matchs ; associations, pas des effets)
| Agress. (écran) | Joueurs-matchs | Matchs | Fautes/36 de nos joueurs | IC 95 % |
|---|---|---|---|---|
| 1 | 29 | 3 | 2,60 | [2,2 ; 3,1] |
| 3 | 99 | 12 | 2,36 | [2,0 ; 2,7] |
| 5 | 2 | 1 | 3,60 | inconnu |
| Part de nos minutes à Agress. 4-5 | Matchs | LF tentés adverses (moyenne) | IC 95 % | FT rate adverse (FTA/FGA, %) |
|---|---|---|---|---|
| moins d'un tiers | 15 | 20,6 | [17,5 ; 23,4] | 24,3 |
| un tiers à deux tiers | 0 | inconnu | inconnu | inconnu |
| deux tiers ou plus | 0 | inconnu | inconnu | inconnu |

### F. Conclusion (règle N46 : prouvé = lu dans les sections ci-dessus ; hypothèse = déduit ; inconnu = absent de la base)

Recalculée le 09/12 avec l'indice sans ce match (E), la fatigue au coup d'envoi (G) et l'Agress. (H) ; effet d'un Intense : étude du 09/12, −9,8 [−13,5 ; −6,2].

| Statut | Cause | Preuve ou donnée qui manque |
|---|---|---|
| Prouvé (constat) | Adresse : eFG 32,4 % contre 41,8 % ; 2 sur 18 à 3 pts (11,1 %) ; Bourdon 5 sur 23 | sections 2 et 8 |
| Prouvé (constat) | Lancers francs : FT rate 18,1 contre 32,9 (−17,3 points par rapport à nos défaites, facteur principal) | section 2 |
| Prouvé (constat) | Fin de match : 8-0 pour eux dans la dernière minute (de 76-77 à 76-85) ; marge du Q4 −5 | sections 3 et A |
| Prouvé (constat) | Nos C ont tiré à 3 : Fournier 0 sur 6, Bernard 0 sur 4 ; Tir de Fournier saisi à 4 (règle du 05/12) | sections 8 et B |
| Prouvé (constat) | Saisie conforme à la fiche sauf : Richard et Bourdon inversés au Q3 et au Q4 ; Agress. de Leclerc (0 min) ; zones de Nedić et Taylor inversées | section B |
| Hypothèse (renforcée) | Naked Spartans a mis un Intense sur Bonnet : −20,4 pts/36 dans ce match. L'indice de Naked Spartans reste « neutralise plus que la ligue » SANS ce match : −7,5 [−11,6 ; −3,4] (14 matchs) contre −2,5 ; avec : −8,3 [−12,5 ; −4,0] (15) | section E ; aucune page n'enregistre leur focus |
| Hypothèse écartée comme explication principale | Fatigue de Bonnet : 20,0 au coup d'envoi ; la fatigue seule « attend » −2,0 pts/36, il en perd −20,4. Pente sur nos matchs de ligue v4 : −1,8 pts/36 par 10 points de fatigue [−4,1 ; +0,6] (107 joueurs-matchs, 13 matchs ; l'intervalle contient 0) | section G ; association, pas un effet |
| Hypothèse | Le Tir à 4 d'un C a coûté des possessions (10 tirs à 3 des C, 0 réussi) | un seul match ; règle corrigée (Tir des PF et C plafonné à 3) |
| Inconnu | Effet de notre Agress. sur les lancers francs adverses : nos 15 matchs de ligue v4 ont tous moins d'un tiers de nos minutes à Agress. 4-5 (20,6 LF adverses par match [17,5 ; 23,4]) ; fautes/36 : 2,60 à Agress. 1 (29), 2,36 à 3 (99), 3,60 à 5 (2 joueurs-matchs) | section H : aucun contraste mesurable |
| Inconnu | Zone et agressivité de Naked Spartans sur nos joueurs | non exposées par le jeu |
| Inconnu | Effet de l'inversion Richard / Bourdon (Q3 +3, Q4 −5) | un seul match, pas de comparaison possible |
| Sans effet mesurable | Chute au Q4 (moyenne 0,000 éval/min sur 3 joueurs) ; aucun joueur au-delà de 36 min | section D |

Correction par rapport à la version précédente : la fatigue n'était pas examinée ; elle ne rend compte que de −2,0 des −20,4 pts/36 de Bonnet (hypothèse d'un Intense adverse gardée et renforcée, jamais prouvée).

**La fiche aurait dû autrement :**
1. Anticiper un Intense sur Bonnet : Naked Spartans neutralise plus que la ligue, même sans ce match (indice déduit), donc plan B de répartition (Bonnet Off. focus 4, relais à 4). C'est ce que fait la section « Anticipation » depuis le 09/12.
2. Plafonner le Tir des C (Fournier à 3, à 2 si Deux points ≥ Trois points). C'est fait depuis le 09/12.
3. Rappeler dans la vérification les PG de chaque quart (Richard puis Bourdon aux Q3 et Q4). C'est fait depuis le 09/12 (ligne « Meneur (PG) »).

J17 : BC Gelrode (09/12)
Verrou : mer. 09/12 19:45 (match 20:00, à domicile) — preset de l'adversaire d'abord, puis saisie et sauvegarde du match ; à saisir aujourd'hui 09/12
Adversaire : BC Gelrode (aperçu du 09/12 10:21 : 13 joueurs) — Intense sur Desmet (plus gros volume de tirs), Normal ailleurs
<!-- généré le 2026-12-09 11:13 Paris ; effectif capturé 09/12 09:14 ; aperçu adverse 09/12 10:21 -->
## À saisir
### Écran 1 — Composition
| | PG | SG | SF | PF | C |
|---|---|---|---|---|---|
| Q1 | Boyer | Bourdon | Legrand | Lefebvre | Bernard |
| Q2 | Richard | Bourdon | Fournier | Bernard | Lefebvre |
| Q3 | Richard | Bourdon | Legrand | Lefebvre | Fournier |
| Q4 | Boyer | Richard | Legrand | Bernard | Fournier |
| Prol. | Richard | Bourdon | Legrand | Lefebvre | Fournier |
### Écran 2 — Consignes
| Joueur | Poste | Q1 | Q2 | Q3 | Q4 | Prol. | Min | Off. focus | Rôle | Tir | Agress. |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Baron | PG | — | — | — | — | — | 0 | 3 | 3 | 3 | 5 |
| Boyer | PG | PG | — | — | PG | — | 24 | 1 | 3 | 3 | 5 |
| Richard | PG | — | PG | PG | SG | PG | 36 | 1 | 1 | 2 | 3 |
| Bonnet | SG | — | — | — | — | — | 0 | 3 | 3 | 2 | 3 |
| Leclerc | SG | — | — | — | — | — | 0 | 3 | 3 | 4 | 5 |
| Bourdon | SF | SG | SG | SG | — | SG | 36 | 3 | 3 | 3 | 5 |
| Gimenez | SF | — | — | — | — | — | 0 | 3 | 3 | 2 | 3 |
| Lefebvre | PF | PF | C | PF | — | PF | 36 | 5 | 5 | 1 | 3 |
| Legrand | PF | SF | — | SF | SF | SF | 36 | 5 | 5 | 1 | 3 |
| Bernard | C | C | PF | — | PF | — | 36 | 3 | 3 | 2 | 3 |
| Fournier | C | — | SF | C | C | C | 36 | 3 | 3 | 3 | 3 |
### Écran 3 — Adversaires
| Adversaire | Poste | Focus défensif (1-5) | Zone |
|---|---|---|---|
| Hendrickx | PG | 3 | Middle (3) |
| Vandenberg | PG | 3 | Middle (3) |
| Franqui | SG | 3 | Middle (3) |
| Marchal | SG | 3 | Middle (3) |
| Bernard | SF | 3 | Middle (3) |
| Claessens | SF | 3 | Perimeter (1) |
| Desmet | SF | 4 | Middle (3) |
| Dupuis | PF | 3 | Middle (3) |
| Fontaine | PF | 3 | Middle (3) |
| Willems | PF | 3 | Middle (3) |
| DeWinter | C | 3 | Middle (3) |
| Leclercq | C | 3 | Middle (3) |
| Renard | C | 3 | Middle (3) |
## Après sauvegarde, vérifie
- [ ] Min : Richard, Bourdon, Lefebvre, Legrand, Bernard, Fournier 36 ; Boyer 24 ; Baron, Bonnet, Leclerc, Gimenez 0
- [ ] Off. focus, Rôle, Tir et Agress. joueur par joueur comme le tableau
- [ ] Aucun joueur à plus de 36 min ; 5 joueurs différents par quart
- [ ] Adversaires : Intense (4) sur Desmet seul, Normal (3) pour les autres, zone joueur par joueur comme le tableau
## À exporter ensuite
La page du match BC Gelrode (09/12) une fois sauvegardé, avant 19:45 ; après le match, la page du match.
---
## Annexe — pourquoi

Fiche générée par `pipelines/fiche_ligue_basketvibe.py` (aucun agent) ; règles : `docs/attentes/jeux/basketvibe.yaml` (`fiche_ligue`, `tactique`).

### Anticipation — focus adverse sur nos marqueurs (déduit)
- Les réglages se saisissent avant le match : le plan B est une répartition de l'Off. focus saisie maintenant, pas une correction en cours de match.
- Indice de neutralisation (déduit) : BC Gelrode : −0,4 pts/36 [−3,6 ; +2,7] (15 matchs) ; ligue : −2,5 [−3,1 ; −1,9] (1017 équipes-matchs) → indistinct de la ligue (déduit).
- Perte possible si Intense : -8,8 pts/36 [-13,4 ; -4,6] (11 joueurs-matchs, 8 matchs) — étude du Match Engine du 02/12 (docs/etudes/2026-12-02-match-engine.md, C) : mesuré sur NOS focus Intense sur leurs joueurs — ordre de grandeur.
Anticipation (hypothèse) : plan B non appliqué (indistinct de la ligue), les tableaux gardent le plan A — focus adverse déduit, jamais observé (aucune page ne l'enregistre) ; détail par joueur ci-dessous.
- Lefebvre (Off. focus 5, 24,0 pts/36 de ligue) : si Intense, ≈ 15,2 pts/36 [10,6 ; 19,4] ; volume repris par Bernard (13,5 pts/36, Q1, Q2) ; plan B : Lefebvre Off. focus 4, Bernard Off. focus 4
- Legrand (Off. focus 5, 16,8 pts/36 de ligue) : si Intense, ≈ 8,0 pts/36 [3,4 ; 12,2] ; volume repris par Bernard (13,5 pts/36, Q1, Q4) ; plan B : Legrand Off. focus 4, Bernard Off. focus 4

### Écran 2 et zones (règles de l'utilisateur du 05/12, `fiche_ligue.reglages`)
- Agress. : 5 (agressive) si fatigue estimée ≤ 15, sinon 3 — utilisateur 05/12 ; effets +14 en duel, fatigue ×1,65, blessure ×2 [M§6.3, skill basketvibe-tactique 03]
- Off. focus : par quart, 5 au meilleur pts/36 de ligue des cinq, 1 au plus faible ; moins de 60 min = inconnu (3)
- Tir : écart Trois points − Deux points ≥ 10 → 5, ≥ 5 → 4, ≤ −5 → 2, ≤ −10 → 1, sinon 3 (paliers fixés par Claude le 05/12) ; PF et C plafonnés à 3, à 2 si Deux points ≥ Trois points (tir à 2 au cercle : Deux points, Athlétisme, taille, poids [M§7.1, skill basketvibe-tactique 07] ; utilisateur 09/12)
- Rôle : 1 (passeur) pour le PG de la composition à la Passe la plus haute, 5 (scoreur) pour le Primary, sinon 3 — utilisateur 09/12 (rétro 05/12 point 6) ; Passe ou tir : 5 crans, de passeur à scoreur [M§6.3] ; PG : Dribble + Passe [M§7.1]
- Baron : fatigue estimée 3,2 → Agress. 5 ; pts/36 inconnu → Off. focus 3 ; Trois − Deux 1,0 → Tir 3 ; Passe 61,0 → Rôle 3
- Boyer : fatigue estimée 12,6 → Agress. 5 ; pts/36 10,1 → Off. focus 1 ; Trois − Deux -3,0 → Tir 3 ; Passe 53,0 → Rôle 3
- Richard : fatigue estimée 19,2 → Agress. 3 ; pts/36 7,7 → Off. focus 1 ; Trois − Deux -5,0 → Tir 2 ; Passe 69,0 → Rôle 1
- Bonnet : fatigue estimée 25,9 → Agress. 3 ; pts/36 26,1 → Off. focus 3 ; Trois − Deux -6,0 → Tir 2 ; Passe 40,0 → Rôle 3
- Leclerc : fatigue estimée 2,7 → Agress. 5 ; pts/36 inconnu → Off. focus 3 ; Trois − Deux 6,0 → Tir 4 ; Passe 34,0 → Rôle 3
- Bourdon : fatigue estimée 12,8 → Agress. 5 ; pts/36 12,7 → Off. focus 3 ; Trois − Deux -2,0 → Tir 3 ; Passe 46,0 → Rôle 3
- Gimenez : fatigue estimée 22,6 → Agress. 3 ; pts/36 15,5 → Off. focus 3 ; Trois − Deux -6,0 → Tir 2 ; Passe 51,0 → Rôle 3
- Lefebvre : fatigue estimée 20,7 → Agress. 3 ; pts/36 24,0 → Off. focus 5 ; Trois − Deux -21,0 → Tir 1 (plafond 2, PF) ; Passe 51,0 → Rôle 5
- Legrand : fatigue estimée 18,8 → Agress. 3 ; pts/36 16,8 → Off. focus 5 ; Trois − Deux -25,0 → Tir 1 (plafond 2, PF) ; Passe 38,0 → Rôle 5
- Bernard : fatigue estimée 19,2 → Agress. 3 ; pts/36 13,5 → Off. focus 3 ; Trois − Deux -4,0 → Tir 2 (plafond 2, C) ; Passe 44,0 → Rôle 3
- Fournier : fatigue estimée 18,6 → Agress. 3 ; pts/36 10,7 → Off. focus 3 ; Trois − Deux 5,0 → Tir 3 (plafond 3, C) ; Passe 46,0 → Rôle 3
- Zone : Perimeter si part de tirs à 3 > 52.6 %, Rim si < 28.6 %, sinon Middle ; moins de 20 tirs = Middle — utilisateur 05/12 ; Perimeter : 3P% −3, 2P% +5 ; Rim : 2P% −3, 3P% +5 ; Middle = aucun décalage [M§6.6.2, skill basketvibe-tactique 04]
- Hendrickx : tirs à 3 36,8 % (57 tirs) → Middle
- Vandenberg : tirs à 3 42,9 % (14 tirs) → Middle
- Franqui : tirs à 3 48,3 % (29 tirs) → Middle
- Marchal : tirs à 3 50,0 % (16 tirs) → Middle
- Bernard : tirs à 3 49,1 % (175 tirs) → Middle
- Claessens : tirs à 3 53,4 % (268 tirs) → Perimeter
- Desmet : tirs à 3 48,1 % (212 tirs) → Middle
- Dupuis : tirs à 3 38,6 % (264 tirs) → Middle
- Fontaine : tirs à 3 60,0 % (10 tirs) → Middle
- Willems : tirs à 3 33,3 % (6 tirs) → Middle
- DeWinter : tirs à 3 42,5 % (174 tirs) → Middle
- Leclercq : tirs à 3 45,2 % (84 tirs) → Middle
- Renard : tirs à 3 44,1 % (34 tirs) → Middle

### Composition (somme de `fit_with_form` maximale, `gold.bv_slot_fit`)
- Somme Q1-Q4 : 1120.5 sur 20 emplacements ; prolongation : 287.9. Emplacement permis si `height_eff` ≥ 95 ; 36 min au plus ; départage : jeune de l'académie à fit égal, puis âge, puis nom.
- Exclus : Bonnet (fatigue estimée 25.9 > 22); Gimenez (fatigue estimée 22.6 > 22).

### Jeunes de l'académie (21 ans ou moins, `silver.bv_players.academy_junior`)
- Règle (décision de l'utilisateur du 03/12) : un jeune entre en Q2 ou Q3 seulement, 2 au plus par quart, si la perte de fit du quart ≤ 3,5 par rapport à la meilleure composition ; Q1, Q4 et prolongation : à fit égal seulement.
- Q2 : Bernard, Bourdon — fit 286,9 contre 287,9 au meilleur, perdu 1,0.
- Q3 : Bourdon — fit 287,9 contre 286,9 au meilleur, perdu -1,0.
- Minutes de jeunes (Q1-Q4) : 72 (meilleur fit seul : 72) ; bonus attendu 14 400 (200 par minute de ligue, M§10.1.3 ; plafond 200 min par semaine de ligue, minutes des autres matchs de la semaine non comptées : inconnues) ; expérience plus vite jusqu'à 21 ans (M§5.4), non chiffrée.

### Fatigue estimée au coup d'envoi (relevé − (0,5 + 10 %) par nuit ; > 22 = hors du cinq)
- Baron 3,22 → 3,2 (relevé 09/12 09:14, forme 5)
- Boyer 12,62 → 12,6 (relevé 09/12 09:14, forme 6)
- Richard 19,22 → 19,2 (relevé 09/12 09:14, forme 6)
- Bonnet 25,91 → 25,9 (relevé 09/12 09:14, forme 7)
- Leclerc 2,69 → 2,7 (relevé 09/12 09:14, forme 6)
- Bourdon 12,75 → 12,8 (relevé 09/12 09:14, forme 7)
- Gimenez 22,65 → 22,6 (relevé 09/12 09:14, forme 10)
- Lefebvre 20,68 → 20,7 (relevé 09/12 09:14, forme 6)
- Legrand 18,79 → 18,8 (relevé 09/12 09:14, forme 8)
- Bernard 19,19 → 19,2 (relevé 09/12 09:14, forme 8)
- Fournier 18,59 → 18,6 (relevé 09/12 09:14, forme 9)

### Écran 3 — focus (plus gros volume de tirs)
- Intense sur Desmet (21,8 % des tirs en moyenne) ; aucun Light ; zones : voir « Écran 2 et zones ».
- « Plus gros volume de tirs » (part de tirs moyenne : FGA du joueur / FGA de l'équipe, moyenne sur les matchs qu'il a joués ; candidat à 3 matchs joués au moins, 3 ou 4 = effectif faible ; source : étude du Match Engine du 02/12 (docs/etudes/2026-12-02-match-engine.md, C : effet mesuré par écart du joueur à sa propre moyenne, 3 matchs au moins) ; consigne de l'utilisateur du 03/12) — fenêtre : saison courante, matchs officiels (ligue, coupe) de BC Gelrode du 02/11 au 05/12 ; matchs utilisés : 15.
- Candidats : Desmet 21,8 % (11 matchs) ; Claessens 20,1 % (15 matchs) ; Dupuis 19,6 % (15 matchs) ; DeWinter 17,1 % (11 matchs) ; Bernard 13,0 % (15 matchs) ; Hendrickx 4,3 % (15 matchs).
- Écartés de l'Intense (joués dans moins de 2 des 3 derniers matchs de leur équipe ; source : L-043 (Molina 0 min en J12) ; J13 Huisman 0 min ; consigne de l'utilisateur du 03/12) : Fontaine (0 sur 3) ; Franqui (1 sur 3) ; Leclercq (1 sur 3) ; Marchal (1 sur 3) ; Renard (0 sur 3) ; Vandenberg (0 sur 3) ; Willems (0 sur 3).
Aucun achat, vente ni enchère.

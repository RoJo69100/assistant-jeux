Amical contre Club Esportiu Bàsquet Llíria (04/01)
Verrou : lun. 04/01 07:45 (match 08:00, à domicile) — pas de preset, composition de TEST, sauvegarde du match ; hors de la saisie du jour (verrou 04/01 07:45)
Adversaire : Club Esportiu Bàsquet Llíria (aucun aperçu en base : défense par place dans la liste, aucun export à faire) — test E2 niveau B : focus de tir 3 à l'écran (cran 2, référence, déjà en base), le reste = nos réglages de ligue ; en plus, test E6 en défense : à chaque poste, un adversaire sur deux en Perimeter, l'autre en Rim
<!-- généré le 2027-01-02 11:02 Paris ; effectif capturé 01/01 09:28 ; aperçu adverse absent -->
## À saisir
### Écran 1 — Composition
| | PG | SG | SF | PF | C |
|---|---|---|---|---|---|
| Q1 | Boyer | Leclerc | Bourdon | Legrand | Fournier |
| Q2 | Baron | Boyer | Bourdon | Legrand | Bernard |
| Q3 | Baron | Leclerc | Bourdon | Legrand | Bernard |
| Q4 | Boyer | Baron | Leclerc | Bernard | Fournier |
| Prol. | Baron | Leclerc | Bourdon | Bernard | Fournier |
### Écran 2 — Consignes
| Joueur | Poste | Q1 | Q2 | Q3 | Q4 | Prol. | Min | Off. focus | Rôle | Tir | Agress. |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Baron | PG | — | PG | PG | SG | PG | 36 | 3 | 1 | 2 | 3 |
| Boyer | PG | PG | SG | — | PG | — | 36 | 3 | 3 | 1 | 3 |
| Richard | PG | — | — | — | — | — | 0 | 3 | 3 | 1 | 3 |
| Bonnet | SG | — | — | — | — | — | 0 | 3 | 3 | 2 | 3 |
| Leclerc | SG | SG | — | SG | SF | SG | 36 | 3 | 2 | 2 | 3 |
| Bourdon | SF | SF | SF | SF | — | SF | 36 | 3 | 4 | 3 | 3 |
| Gimenez | SF | — | — | — | — | — | 0 | 3 | 3 | 2 | 3 |
| Lefebvre | PF | — | — | — | — | — | 0 | 3 | 3 | 1 | 3 |
| Legrand | PF | PF | PF | PF | — | — | 36 | 3 | 5 | 1 | 3 |
| Bernard | C | — | C | C | PF | PF | 36 | 3 | 2 | 1 | 3 |
| Fournier | C | C | — | — | C | C | 24 | 3 | 3 | 2 | 3 |
### Écran 3 — Adversaires
| Adversaire | Poste | Focus défensif (1-5) | Zone |
|---|---|---|---|
| 1er PG | PG | 3 | Rim (5) |
| 2e PG | PG | 3 | Perimeter (1) |
| 3e PG | PG | 3 | Rim (5) |
| 1er SG | SG | 3 | Perimeter (1) |
| 2e SG | SG | 3 | Rim (5) |
| 3e SG | SG | 3 | Perimeter (1) |
| 1er SF | SF | 3 | Rim (5) |
| 2e SF | SF | 3 | Perimeter (1) |
| 3e SF | SF | 3 | Rim (5) |
| 1er PF | PF | 3 | Perimeter (1) |
| 2e PF | PF | 3 | Rim (5) |
| 3e PF | PF | 3 | Perimeter (1) |
| 1er C | C | 3 | Rim (5) |
| 2e C | C | 3 | Perimeter (1) |
| 3e C | C | 3 | Rim (5) |
## Après sauvegarde, vérifie
- [ ] Min : Baron, Boyer, Leclerc, Bourdon, Legrand, Bernard 36 ; Fournier 24 ; Richard, Bonnet, Gimenez, Lefebvre 0
- [ ] Agress. = 3 pour les 11 ; Off. focus, Rôle et Tir : un réglage par joueur (tableau ci-dessus)
- [ ] Aucun joueur à plus de 36 min ; 5 joueurs différents par quart
- [ ] Adversaires : focus 3 pour tous ; zones : Perimeter (1) : 2e PG, 1er SG, 3e SG, 2e SF, 1er PF, 3e PF, 2e C ; Rim (5) : 1er PG, 3e PG, 2e SG, 1er SF, 3e SF, 2e PF, 1er C, 3e C
## À exporter ensuite
La page du match amical Club Esportiu Bàsquet Llíria (04/01) après le match (~08:55), pour lire le test.
---
## Annexe — pourquoi

Fiche générée par `pipelines/fiche_amical_basketvibe.py` (aucun agent) ; règles : `docs/attentes/jeux/basketvibe.yaml` (`fiche_amical`, `tactique`).

### Test E6 en défense, en même temps (utilisateur 28/12)
- Question : la zone Rim fait-elle rater plus de tirs à 2 qu'elle n'en donne à 3, par rapport à Perimeter ? Relevé du 28/12 : Rim −3,4 points de % à 2 et +11,0 à 3 (14 matchs), Perimeter +2,1 et −2,8 (36 matchs).
- Les deux tests ne se mélangent pas : celui-ci se lit sur les tirs de l'adversaire, l'autre sur les nôtres.
- Même match, même poste, un adversaire sur deux : ≈ 10 amicaux suffisent pour les tirs à 3.
- Ce que ça change : les zones de l'écran 3 en ligue sont recalculées sur ce relevé.

### Réglages par joueur (règles de ligue, `fiche_ligue.reglages`, utilisateur 28/12)
- Off. focus : par quart, 5 au meilleur pts/36 de ligue, 1 au plus faible, 3 sinon. Rôle : points par tir, les deux meilleurs 5 et 4, les deux plus faibles 2, le meneur meilleur passeur 1. Tir : points par tir à 3 moins points par tir à 2.
- Baron : pts/36 inconnu → Off. focus 3 ; points par tir 1,00, Passe 61 → Rôle 1 ; à 2 1,02 (256 tirs), à 3 0,97 (120 tirs) → Tir 2
- Boyer : pts/36 inconnu → Off. focus 3 ; points par tir 1,08, Passe 57 → Rôle 3 ; à 2 1,15 (469 tirs), à 3 0,89 (179 tirs) → Tir 1
- Richard : pts/36 4,5 → Off. focus 3 ; points par tir 1,06, Passe 71 → Rôle 3 ; à 2 1,25 (106 tirs), à 3 0,64 (47 tirs) → Tir 1
- Bonnet : pts/36 27,6 → Off. focus 3 ; points par tir 1,17, Passe 40 → Rôle 3 ; à 2 1,20 (207 tirs), à 3 1,16 (382 tirs) → Tir 2
- Leclerc : pts/36 inconnu → Off. focus 3 ; points par tir 0,98, Passe 34 → Rôle 2 ; à 2 1,01 (438 tirs), à 3 0,92 (248 tirs) → Tir 2
- Bourdon : pts/36 inconnu → Off. focus 3 ; points par tir 1,11, Passe 46 → Rôle 4 ; à 2 1,04 (181 tirs), à 3 1,20 (152 tirs) → Tir 3
- Gimenez : pts/36 24,0 → Off. focus 3 ; points par tir 1,19, Passe 51 → Rôle 3 ; à 2 1,24 (288 tirs), à 3 1,10 (164 tirs) → Tir 2
- Lefebvre : pts/36 40,5 → Off. focus 3 ; points par tir 1,19, Passe 51 → Rôle 3 ; à 2 1,22 (574 tirs), à 3 1,03 (105 tirs) → Tir 1
- Legrand : pts/36 inconnu → Off. focus 3 ; points par tir 1,13, Passe 38 → Rôle 5 ; à 2 1,19 (790 tirs), à 3 0,80 (150 tirs) → Tir 1
- Bernard : pts/36 3,6 → Off. focus 3 ; points par tir 0,97, Passe 44 → Rôle 2 ; à 2 1,02 (716 tirs), à 3 0,70 (120 tirs) → Tir 1
- Fournier : pts/36 inconnu → Off. focus 3 ; points par tir 1,04, Passe 46 → Rôle 3 ; à 2 1,02 (347 tirs), à 3 1,10 (109 tirs) → Tir 2
- Zones : tirs connus pour 0 adversaires sur 0 ; inconnu = Middle (aucun décalage).

### Composition (règles `fiche_amical`)
- Jeunes (21 ans ou moins) d'abord : Bourdon (17), Baron (18), Leclerc (18), Bernard (19), Boyer (21).
- Autres : Legrand (24), Fournier (29).
- Titulaires de ligue ménagés (pris en dernier) : Richard (26), Bonnet (27), Gimenez (27), Lefebvre (30) — ligue contre Nothing Toulouse le 04/01 20:00, moins de 24 h après l'amical.
- Titulaires de ligue (5 joueurs aux plus de minutes sur les 4 derniers matchs de ligue, `silver.bv_match_player_stats`) : Gimenez, Bonnet, Lefebvre, Richard, Bernard.
- 36 min au plus (3 quarts), 5 joueurs différents par quart ; poste de l'effectif, ou voisin si `height_eff` ≥ 95 (`gold.bv_slot_fit`). Départage : groupe, poste de l'effectif, âge, nom.
- Blessés exclus : aucun ; aucun contrôle de fatigue en amical (règle du 24/11, M§1.2).

### Forme et fatigue (information)
- Baron : forme 6, fatigue 2,5 (relevé 01/01 09:28)
- Boyer : forme 7, fatigue 9,4 (relevé 01/01 09:28)
- Richard : forme 6, fatigue 8,8 (relevé 01/01 09:28)
- Bonnet : forme 7, fatigue 7,2 (relevé 01/01 09:28)
- Leclerc : forme 5, fatigue 1,9 (relevé 01/01 09:28)
- Bourdon : forme 7, fatigue 5,7 (relevé 01/01 09:28)
- Gimenez : forme 7, fatigue 9,1 (relevé 01/01 09:28)
- Lefebvre : forme 6, fatigue 10,3 (relevé 01/01 09:28)
- Legrand : forme 5, fatigue 5,8 (relevé 01/01 09:28)
- Bernard : forme 6, fatigue 12,8 (relevé 01/01 09:28)
- Fournier : forme 7, fatigue 4,2 (relevé 01/01 09:28)

### Adversaires
Aucun aperçu en base avant la génération : à chaque poste, une ligne par place dans la liste du jeu, de haut en bas ; un 4e joueur au même poste prend la zone du 2e.
Aucun achat, vente ni enchère.

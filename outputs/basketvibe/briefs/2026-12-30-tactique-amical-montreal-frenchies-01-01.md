Amical contre Montreal Frenchies (01/01)
Verrou : ven. 01/01 07:45 (match 08:00, à domicile) — pas de preset, composition de TEST, sauvegarde du match ; hors de la saisie du jour (verrou 01/01 07:45)
Adversaire : Montreal Frenchies (aucun aperçu en base : défense par place dans la liste, aucun export à faire) — test E2 niveau B : focus de tir 3 à l'écran (cran 2, référence, déjà en base), le reste = nos réglages de ligue ; en plus, test E6 en défense : à chaque poste, un adversaire sur deux en Perimeter, l'autre en Rim
<!-- généré le 2026-12-31 11:22 Paris ; effectif capturé 30/12 21:42 ; aperçu adverse absent -->
## À saisir
### Écran 1 — Composition
| | PG | SG | SF | PF | C |
|---|---|---|---|---|---|
| Q1 | Boyer | Leclerc | Bourdon | Legrand | Bernard |
| Q2 | Baron | Boyer | Bourdon | Legrand | Bernard |
| Q3 | Baron | Leclerc | Bourdon | Legrand | Bernard |
| Q4 | Boyer | Baron | Leclerc | Lefebvre | Fournier |
| Prol. | Richard | Bonnet | Gimenez | Lefebvre | Fournier |
### Écran 2 — Consignes
| Joueur | Poste | Q1 | Q2 | Q3 | Q4 | Prol. | Min | Off. focus | Rôle | Tir | Agress. |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Baron | PG | — | PG | PG | SG | — | 36 | 3 | 1 | 2 | 3 |
| Boyer | PG | PG | SG | — | PG | — | 36 | 3 | 3 | 1 | 3 |
| Richard | PG | — | — | — | — | PG | 0 | 3 | 3 | 1 | 3 |
| Bonnet | SG | — | — | — | — | SG | 0 | 3 | 3 | 2 | 3 |
| Leclerc | SG | SG | — | SG | SF | — | 36 | 3 | 2 | 1 | 3 |
| Bourdon | SF | SF | SF | SF | — | — | 36 | 3 | 3 | 3 | 3 |
| Gimenez | SF | — | — | — | — | SF | 0 | 3 | 3 | 2 | 3 |
| Lefebvre | PF | — | — | — | PF | PF | 12 | 3 | 5 | 1 | 3 |
| Legrand | PF | PF | PF | PF | — | — | 36 | 3 | 4 | 1 | 3 |
| Bernard | C | C | C | C | — | — | 36 | 3 | 2 | 1 | 3 |
| Fournier | C | — | — | — | C | C | 12 | 3 | 3 | 3 | 3 |
### Écran 3 — Adversaires
| Adversaire | Poste | Focus défensif (1-5) | Zone |
|---|---|---|---|
| 1er PG | PG | 3 | Perimeter (1) |
| 2e PG | PG | 3 | Rim (5) |
| 3e PG | PG | 3 | Perimeter (1) |
| 1er SG | SG | 3 | Rim (5) |
| 2e SG | SG | 3 | Perimeter (1) |
| 3e SG | SG | 3 | Rim (5) |
| 1er SF | SF | 3 | Perimeter (1) |
| 2e SF | SF | 3 | Rim (5) |
| 3e SF | SF | 3 | Perimeter (1) |
| 1er PF | PF | 3 | Rim (5) |
| 2e PF | PF | 3 | Perimeter (1) |
| 3e PF | PF | 3 | Rim (5) |
| 1er C | C | 3 | Perimeter (1) |
| 2e C | C | 3 | Rim (5) |
| 3e C | C | 3 | Perimeter (1) |
## Après sauvegarde, vérifie
- [ ] Min : Baron, Boyer, Leclerc, Bourdon, Legrand, Bernard 36 ; Lefebvre, Fournier 12 ; Richard, Bonnet, Gimenez 0
- [ ] Agress. = 3 pour les 11 ; Off. focus, Rôle et Tir : un réglage par joueur (tableau ci-dessus)
- [ ] Aucun joueur à plus de 36 min ; 5 joueurs différents par quart
- [ ] Adversaires : focus 3 pour tous ; zones : Perimeter (1) : 1er PG, 3e PG, 2e SG, 1er SF, 3e SF, 2e PF, 1er C, 3e C ; Rim (5) : 2e PG, 1er SG, 3e SG, 2e SF, 1er PF, 3e PF, 2e C
## À exporter ensuite
La page du match amical Montreal Frenchies (01/01) après le match (~08:55), pour lire le test.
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
- Baron : pts/36 inconnu → Off. focus 3 ; points par tir 0,99, Passe 61 → Rôle 1 ; à 2 1,00 (245 tirs), à 3 0,97 (118 tirs) → Tir 2
- Boyer : pts/36 inconnu → Off. focus 3 ; points par tir 1,08, Passe 57 → Rôle 3 ; à 2 1,15 (439 tirs), à 3 0,91 (175 tirs) → Tir 1
- Richard : pts/36 inconnu → Off. focus 3 ; points par tir 1,06, Passe 71 → Rôle 3 ; à 2 1,27 (109 tirs), à 3 0,62 (53 tirs) → Tir 1
- Bonnet : pts/36 inconnu → Off. focus 3 ; points par tir 1,18, Passe 40 → Rôle 3 ; à 2 1,21 (214 tirs), à 3 1,16 (409 tirs) → Tir 2
- Leclerc : pts/36 inconnu → Off. focus 3 ; points par tir 0,97, Passe 34 → Rôle 2 ; à 2 1,04 (427 tirs), à 3 0,88 (284 tirs) → Tir 1
- Bourdon : pts/36 inconnu → Off. focus 3 ; points par tir 1,08, Passe 46 → Rôle 3 ; à 2 0,99 (155 tirs), à 3 1,20 (128 tirs) → Tir 3
- Gimenez : pts/36 inconnu → Off. focus 3 ; points par tir 1,19, Passe 51 → Rôle 3 ; à 2 1,24 (293 tirs), à 3 1,11 (178 tirs) → Tir 2
- Lefebvre : pts/36 inconnu → Off. focus 3 ; points par tir 1,19, Passe 51 → Rôle 5 ; à 2 1,22 (564 tirs), à 3 1,04 (110 tirs) → Tir 1
- Legrand : pts/36 inconnu → Off. focus 3 ; points par tir 1,13, Passe 38 → Rôle 4 ; à 2 1,19 (763 tirs), à 3 0,81 (149 tirs) → Tir 1
- Bernard : pts/36 inconnu → Off. focus 3 ; points par tir 0,94, Passe 44 → Rôle 2 ; à 2 0,99 (695 tirs), à 3 0,66 (118 tirs) → Tir 1
- Fournier : pts/36 inconnu → Off. focus 3 ; points par tir 1,03, Passe 46 → Rôle 3 ; à 2 1,00 (346 tirs), à 3 1,12 (104 tirs) → Tir 3
- Zones : tirs connus pour 0 adversaires sur 0 ; inconnu = Middle (aucun décalage).

### Composition (règles `fiche_amical`)
- Jeunes (21 ans ou moins) d'abord : Bourdon (17), Baron (18), Leclerc (18), Bernard (19), Boyer (21).
- Autres : Legrand (24), Richard (26), Bonnet (27), Gimenez (27), Fournier (29), Lefebvre (30).
- Aucun titulaire ménagé : pas de ligue dans les 24 h après l'amical (prochaine : Itatttt le 02/01 20:00).
- Titulaires de ligue (5 joueurs aux plus de minutes sur les 4 derniers matchs de ligue, `silver.bv_match_player_stats`) : Richard, Fournier, Gimenez, Bonnet, Legrand.
- 36 min au plus (3 quarts), 5 joueurs différents par quart ; poste de l'effectif, ou voisin si `height_eff` ≥ 95 (`gold.bv_slot_fit`). Départage : groupe, poste de l'effectif, âge, nom.
- Blessés exclus : aucun ; aucun contrôle de fatigue en amical (règle du 24/11, M§1.2).

### Forme et fatigue (information)
- Baron : forme 6, fatigue 2,2 (relevé 30/12 08:42)
- Boyer : forme 7, fatigue 5,9 (relevé 30/12 08:42)
- Richard : forme 6, fatigue 4,8 (relevé 30/12 08:42)
- Bonnet : forme 7, fatigue 5,1 (relevé 30/12 08:42)
- Leclerc : forme 5, fatigue 1,7 (relevé 30/12 08:42)
- Bourdon : forme 7, fatigue 1,6 (relevé 30/12 08:42)
- Gimenez : forme 7, fatigue 5,0 (relevé 30/12 08:42)
- Lefebvre : forme 6, fatigue 6,3 (relevé 30/12 08:42)
- Legrand : forme 5, fatigue 4,4 (relevé 30/12 08:42)
- Bernard : forme 6, fatigue 6,8 (relevé 30/12 08:42)
- Fournier : forme 7, fatigue 3,5 (relevé 30/12 08:42)

### Adversaires
Aucun aperçu en base avant la génération : à chaque poste, une ligne par place dans la liste du jeu, de haut en bas ; un 4e joueur au même poste prend la zone du 2e.
Aucun achat, vente ni enchère.

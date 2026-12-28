Amical contre Barcelona Jaguars (29/12)
Verrou : mar. 29/12 07:45 (match 08:00, à domicile) — pas de preset, composition de TEST, sauvegarde du match ; à saisir aujourd'hui 28/12
Adversaire : Barcelona Jaguars (aperçu du 28/12 16:41 : 12 joueurs) — test E2 niveau A : focus de tir 5 à l'écran (cran 4, 3 pts) sur deux tireurs (Baron et Bourdon), le reste = nos réglages de ligue ; en plus, test E6 en défense : à chaque poste, un adversaire sur deux en Perimeter, l'autre en Rim
<!-- généré le 2026-12-28 21:19 Paris ; effectif capturé 28/12 18:36 ; aperçu adverse 28/12 16:41 -->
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
| Baron | PG | — | PG | PG | SG | — | 36 | 3 | 1 | 5 | 3 |
| Boyer | PG | PG | SG | — | PG | — | 36 | 1 | 3 | 1 | 3 |
| Richard | PG | — | — | — | — | PG | 0 | 3 | 3 | 1 | 3 |
| Bonnet | SG | — | — | — | — | SG | 0 | 3 | 3 | 2 | 3 |
| Leclerc | SG | SG | — | SG | SF | — | 36 | 3 | 2 | 1 | 3 |
| Bourdon | SF | SF | SF | SF | — | — | 36 | 1 | 3 | 5 | 3 |
| Gimenez | SF | — | — | — | — | SF | 0 | 3 | 3 | 2 | 3 |
| Lefebvre | PF | — | — | — | PF | PF | 12 | 5 | 5 | 1 | 3 |
| Legrand | PF | PF | PF | PF | — | — | 36 | 5 | 4 | 1 | 3 |
| Bernard | C | C | C | C | — | — | 36 | 3 | 2 | 1 | 3 |
| Fournier | C | — | — | — | C | C | 12 | 3 | 3 | 3 | 3 |
### Écran 3 — Adversaires
| Adversaire | Poste | Focus défensif (1-5) | Zone |
|---|---|---|---|
| Miranda | PG | 3 | Rim (5) |
| Sanz | PG | 3 | Perimeter (1) |
| Alfaro | SG | 3 | Rim (5) |
| Delgado | SG | 3 | Perimeter (1) |
| Quintana | SG | 3 | Rim (5) |
| Acevedo | SF | 3 | Perimeter (1) |
| Suárez | SF | 3 | Rim (5) |
| Núñez | PF | 3 | Perimeter (1) |
| Torres | PF | 3 | Rim (5) |
| Alcántara | C | 3 | Perimeter (1) |
| Arce | C | 3 | Rim (5) |
| Avila | C | 3 | Perimeter (1) |
## Après sauvegarde, vérifie
- [ ] Min : Baron, Boyer, Leclerc, Bourdon, Legrand, Bernard 36 ; Lefebvre, Fournier 12 ; Richard, Bonnet, Gimenez 0
- [ ] Agress. = 3 pour les 11 ; Off. focus, Rôle et Tir : un réglage par joueur (tableau ci-dessus)
- [ ] Test : Tir 5 pour Baron et Bourdon
- [ ] Aucun joueur à plus de 36 min ; 5 joueurs différents par quart
- [ ] Adversaires : focus 3 pour tous ; zones : Perimeter (1) : Sanz, Delgado, Acevedo, Núñez, Alcántara, Avila ; Rim (5) : Miranda, Alfaro, Quintana, Suárez, Torres, Arce
## À exporter ensuite
La page du match amical Barcelona Jaguars (29/12) après le match (~08:55), pour lire le test.
---
## Annexe — pourquoi

Fiche générée par `pipelines/fiche_amical_basketvibe.py` (aucun agent) ; règles : `docs/attentes/jeux/basketvibe.yaml` (`fiche_amical`, `tactique`).

### Test (donné par le code) : par-dessus nos réglages de ligue (utilisateur 28/12)
- Tir 5 pour les deux joueurs dont on ne sait pas encore s'ils rapportent plus à 3 ou à 2 points ; tout le reste = nos réglages de ligue.
- Baron : points par tir à 3 moins points par tir à 2 = −0,02, entre −0,30 et +0,27 (246 tirs à 2, 119 à 3), Tir 2 en ligue aujourd'hui.
- Bourdon : points par tir à 3 moins points par tir à 2 = +0,19, entre −0,12 et +0,51 (148 tirs à 2, 112 à 3), Tir 3 en ligue aujourd'hui.
- Ce que ça change : son Tir de ligue est recalculé chaque matin sur 60 jours de matchs, amicaux compris ; s'il rapporte plus à 3 points, il monte à 4 ou 5 en ligue, sinon il descend.

### Test E6 en défense, en même temps (utilisateur 28/12)
- Question : la zone Rim fait-elle rater plus de tirs à 2 qu'elle n'en donne à 3, par rapport à Perimeter ? Relevé du 28/12 : Rim −3,4 points de % à 2 et +11,0 à 3 (14 matchs), Perimeter +2,1 et −2,8 (36 matchs).
- Les deux tests ne se mélangent pas : celui-ci se lit sur les tirs de l'adversaire, l'autre sur les nôtres.
- Même match, même poste, un adversaire sur deux : ≈ 10 amicaux suffisent pour les tirs à 3.
- Ce que ça change : les zones de l'écran 3 en ligue sont recalculées sur ce relevé.

### Réglages par joueur (règles de ligue, `fiche_ligue.reglages`, utilisateur 28/12)
- Off. focus : par quart, 5 au meilleur pts/36 de ligue, 1 au plus faible, 3 sinon. Rôle : points par tir, les deux meilleurs 5 et 4, les deux plus faibles 2, le meneur meilleur passeur 1. Tir : points par tir à 3 moins points par tir à 2.
- Baron : pts/36 inconnu → Off. focus 3 ; points par tir 0,99, Passe 61 → Rôle 1 ; à 2 1,00 (246 tirs), à 3 0,98 (119 tirs) → Tir 2
- Boyer : pts/36 10,2 → Off. focus 1 ; points par tir 1,08, Passe 57 → Rôle 3 ; à 2 1,15 (425 tirs), à 3 0,92 (182 tirs) → Tir 1
- Richard : pts/36 7,6 → Off. focus 3 ; points par tir 1,06, Passe 71 → Rôle 3 ; à 2 1,28 (108 tirs), à 3 0,62 (53 tirs) → Tir 1
- Bonnet : pts/36 26,9 → Off. focus 3 ; points par tir 1,16, Passe 40 → Rôle 3 ; à 2 1,24 (222 tirs), à 3 1,12 (417 tirs) → Tir 2
- Leclerc : pts/36 inconnu → Off. focus 3 ; points par tir 0,95, Passe 34 → Rôle 2 ; à 2 1,02 (422 tirs), à 3 0,86 (324 tirs) → Tir 1
- Bourdon : pts/36 10,1 → Off. focus 1 ; points par tir 1,07, Passe 46 → Rôle 3 ; à 2 0,99 (148 tirs), à 3 1,18 (112 tirs) → Tir 3
- Gimenez : pts/36 17,5 → Off. focus 3 ; points par tir 1,19, Passe 51 → Rôle 3 ; à 2 1,24 (283 tirs), à 3 1,11 (181 tirs) → Tir 2
- Lefebvre : pts/36 25,3 → Off. focus 5 ; points par tir 1,17, Passe 51 → Rôle 5 ; à 2 1,20 (550 tirs), à 3 1,03 (111 tirs) → Tir 1
- Legrand : pts/36 19,7 → Off. focus 5 ; points par tir 1,13, Passe 38 → Rôle 4 ; à 2 1,20 (752 tirs), à 3 0,74 (149 tirs) → Tir 1
- Bernard : pts/36 13,0 → Off. focus 3 ; points par tir 0,95, Passe 44 → Rôle 2 ; à 2 1,00 (687 tirs), à 3 0,68 (120 tirs) → Tir 1
- Fournier : pts/36 11,4 → Off. focus 3 ; points par tir 1,02, Passe 46 → Rôle 3 ; à 2 0,97 (346 tirs), à 3 1,17 (100 tirs) → Tir 3
- Zones : tirs connus pour 0 adversaires sur 12 ; inconnu = Middle (aucun décalage).

### Composition (règles `fiche_amical`)
- Jeunes (21 ans ou moins) d'abord : Bourdon (17), Baron (18), Leclerc (18), Bernard (19), Boyer (21).
- Autres : Legrand (24), Richard (26), Bonnet (27), Gimenez (27), Fournier (29), Lefebvre (30).
- Aucun titulaire ménagé : pas de ligue dans les 24 h après l'amical (prochaine : Wrzos Zmigrod le 30/12 20:00).
- Titulaires de ligue (5 joueurs aux plus de minutes sur les 4 derniers matchs de ligue, `silver.bv_match_player_stats`) : Gimenez, Richard, Fournier, Legrand, Bonnet.
- 36 min au plus (3 quarts), 5 joueurs différents par quart ; poste de l'effectif, ou voisin si `height_eff` ≥ 95 (`gold.bv_slot_fit`). Départage : groupe, poste de l'effectif, âge, nom.
- Blessés exclus : aucun ; aucun contrôle de fatigue en amical (règle du 24/11, M§1.2).

### Forme et fatigue (information)
- Baron : forme 6, fatigue 2,0 (relevé 28/12 18:36)
- Boyer : forme 7, fatigue 1,6 (relevé 28/12 18:36)
- Richard : forme 6, fatigue 0,0 (relevé 28/12 18:36)
- Bonnet : forme 7, fatigue 0,0 (relevé 28/12 18:36)
- Leclerc : forme 5, fatigue 1,4 (relevé 28/12 18:36)
- Bourdon : forme 7, fatigue 1,5 (relevé 28/12 18:36)
- Gimenez : forme 7, fatigue 0,0 (relevé 28/12 18:36)
- Lefebvre : forme 6, fatigue 0,7 (relevé 28/12 18:36)
- Legrand : forme 5, fatigue 0,8 (relevé 28/12 18:36)
- Bernard : forme 6, fatigue 2,0 (relevé 28/12 18:36)
- Fournier : forme 7, fatigue 0,2 (relevé 28/12 18:36)

### Adversaires
Aperçu exporté le 28/12 16:41 (`gold.bv_saisie_adversaires`) : 12 joueurs, dans l'ordre de l'écran ; focus 3 et zone Perimeter (1) ou Rim (5) pour tous.
Aucun achat, vente ni enchère.

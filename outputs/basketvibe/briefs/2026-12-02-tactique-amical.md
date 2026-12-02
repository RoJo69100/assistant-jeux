Amical contre Hannover Gamblers (03/12)
Verrou : jeu. 03/12 07:45 (match 08:00, à domicile) — pas de preset, composition de TEST, sauvegarde du match ; à saisir aujourd'hui 02/12
Adversaire : Hannover Gamblers (14 joueurs en base, aucun match passé ni part de tirs) — test E1 niveau A, agressivité 3 à l'écran (cran 2) sur les 11
## À saisir
### Écran 1 — Composition
| | PG | SG | SF | PF | C |
|---|---|---|---|---|---|
| Q1 | Boyer | Leclerc | Bourdon | Gimenez | Bernard |
| Q2 | Baron | Boyer | Bourdon | Legrand | Bernard |
| Q3 | Richard | Leclerc | Boyer | Gimenez | Bernard |
| Q4 | Baron | Richard | Bourdon | Legrand | Lefebvre |
| Prol. | Baron | Leclerc | Gimenez | Lefebvre | Legrand |
### Écran 2 — Consignes
| Joueur | Poste | Q1 | Q2 | Q3 | Q4 | Prol. | Min | Off. focus | Rôle | Tir | Agress. |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Baron | PG | — | PG | — | PG | PG | 24 | 3 | 3 | 3 | 3 |
| Boyer | PG | PG | SG | SF | — | — | 36 | 3 | 3 | 3 | 3 |
| Richard | PG | — | — | PG | SG | — | 24 | 3 | 3 | 3 | 3 |
| Bonnet | SG | — | — | — | — | — | 0 | 3 | 3 | 3 | 3 |
| Leclerc | SG | SG | — | SG | — | SG | 24 | 3 | 3 | 3 | 3 |
| Bourdon | SF | SF | SF | — | SF | — | 36 | 3 | 3 | 3 | 3 |
| Gimenez | SF | PF | — | PF | — | SF | 24 | 3 | 3 | 3 | 3 |
| Lefebvre | PF | — | — | — | C | PF | 12 | 3 | 3 | 3 | 3 |
| Legrand | PF | — | PF | — | PF | C | 24 | 3 | 3 | 3 | 3 |
| Bernard | C | C | C | C | — | — | 36 | 3 | 3 | 3 | 3 |
| Fournier | C | — | — | — | — | — | 0 | 3 | 3 | 3 | 3 |
### Écran 3 — Adversaires
| Adversaire | Poste | Focus défensif (1-5) | Zone |
|---|---|---|---|
| Chester | PG | 3 | Perimeter (1) |
| Marciniak | PG | 3 | Perimeter (1) |
| Scholz | PG | 3 | Perimeter (1) |
| Engel | SG | 3 | Perimeter (1) |
| Hofmann | SG | 3 | Perimeter (1) |
| Rivera | SG | 3 | Perimeter (1) |
| Buchholz | SF | 3 | Perimeter (1) |
| Maurer | SF | 3 | Perimeter (1) |
| Bologna | PF | 3 | Perimeter (1) |
| Jung | PF | 3 | Perimeter (1) |
| Stojanović | PF | 3 | Perimeter (1) |
| Groß | C | 3 | Perimeter (1) |
| Moretti | C | 3 | Perimeter (1) |
| Vlachos | C | 3 | Perimeter (1) |
## Après sauvegarde, vérifie
- [ ] Min : Bourdon, Bernard, Boyer 36 ; Baron, Leclerc, Gimenez, Richard, Legrand 24 ; Lefebvre 12 ; Bonnet, Fournier 0
- [ ] Agress. = 3 pour les 11 ; Off. focus 3, Rôle 3, Tir 3 pour les 11
- [ ] Q4 : Baron, Richard, Bourdon, Legrand, Lefebvre ; aucun joueur à plus de 36 min
- [ ] Adversaires : focus 3 et zone Perimeter (1) pour les 14
## À exporter ensuite
La page du match amical Hannover Gamblers (03/12) une fois sauvegardé, avant 07:45 le 03/12 ; après le match (~08:55), la page du match pour lire le test.
---
## Annexe — pourquoi

### Test (un seul)
E1 niveau A : agressivité 3 à l'écran (cran 2, équilibrée) sur les 11, demandé par l'utilisateur. Tout le reste au neutre : zone Perimeter, focus 3, Off. focus / Rôle / Tir 3 uniformes, aucun Primary ni Tir 5 : rien d'autre ne brouille la lecture. Attendu dans `gold.bv_amical_reglage` : `agress_cran` = 2, `agress_uniforme` vrai (dernières lignes : 28 et 29/11 à cran 2 uniforme). Valeur isolée : Agress. 3 (et non 1) = le test demandé (L-004). Moteur v5 (amical). Confiance faible : un match, adversaire inconnu.

### Contrôle SQL (requête `values` jointe à `gold.bv_slot_fit`, 02/12)
25 emplacements sur 25 jointés (Q1–Q4 + Prol.), 25 couples quart/joueur distincts (5 joueurs différents par quart) ; maximum 3 quarts-temps (Bourdon, Bernard, Boyer) ; 240 min = 3×36 + 5×24 + 12 ; `height_eff` minimum 98,4 ≥ 95 ; `fit_with_form` moyen Q1–Q4 52,3 (minimum 43,0) ; aucun `injury_return_on` ni joueur en vente (`gold.bv_roster_now`, 11 joueurs).

### Composition (jeunes d'abord, minutes réparties)
- Jeunes de 21 ans ou moins (`gold.bv_roster_now`) : Bourdon 16, Bernard 18, Boyer 20 à 36 min ; Baron 17 et Leclerc 17 à 24 min : 156 min sur 240, soit 65 %. Expérience plus vite jusqu'à 21 ans, au dixième en amical [M§5.4]. Le bonus homegrown (200 par minute, plafond 40 000 par semaine [M§10.1.3]) ne vaut qu'en ligue : 0 en amical. Coût PS au poste : Baron et Leclerc n'ont que 36 à 45 de `fit_with_form` à leurs postes, sans enjeu en amical ; ils sont limités à 24 min pour étaler les minutes avec les 5 autres.
- Minutes réparties : 9 joueurs sur 11 jouent, aucun à 0 sauf Bonnet et Fournier (fatigue 27,3 et 26,1 au relevé du 30/11, le plus chargé du groupe ; ils récupèrent).
- Titulaires de ligue : pas de ligue le soir du 03/12 (`gold.bv_agenda` : J14 le 02/12, J15 le 05/12 20:00). Fatigue ajoutée par l'amical = min × 0,019 × 1,00 (cran 2) × (1,5 − 0,008 × endurance) : Bernard 0,83, Boyer 0,76, Bourdon 0,73, Baron 0,56, Leclerc 0,52, Gimenez 0,49, Richard 0,48, Legrand 0,47, Lefebvre 0,24 (< 1 chacun). Gimenez (29,2), Lefebvre (26,5) et Richard (25,7) sont les plus fatigués au relevé du 30/11 : ≤ 24 min, aucune coupe de minutes au-delà de la règle du 25/11 (fatigue de J15 du 05/12 non estimée ici, relevé du 02/12 attendu).
- Forme : relevé du 30/11, postérieur au dimanche 29/11 [M§5.5] : à jour ; elle changera dimanche 06/12.
- Composition construite aujourd'hui sur le relevé du 30/11 et `gold.bv_slot_fit`, non reprise des fiches précédentes : intérieurs Gimenez PF (Q1, Q3) et Legrand PF (Q2, Q4), Lefebvre C en Q4 seulement.

### Focus défensif
Hannover Gamblers : 14 noms connus (`gold.bv_saisie_adversaires`) mais 0 match passé (`gold.bv_match_report`) : aucune part de tirs ni 2P/3P, donc aucune justification chiffrée pour Intense, Light ou Give up. Focus Normal (3) pour les 14, aucun Give up, zone Perimeter (1) neutre d'E1 constant. Export à faire : la page du match après le match pour lire leurs parts de tirs.

### Blessés et plan B
Aucun blessé (`injury_return_on` vide pour les 11) ; pas de blessure en amical [M§1.2]. Plan B par `fit_with_form` : PG Boyer → Richard ; SG Leclerc → Richard ; SF Bourdon → Boyer ; PF Legrand → Gimenez ; C Bernard → Legrand.

### Évolution
Nouveau conseil C-186 (learnings.md). Pas d'interdit au compteur d'échecs sur E1.

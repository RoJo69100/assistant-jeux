Amical contre Cordoba Knicks (01/12)
Verrou : mar. 01/12 07:45 (match 08:00, à domicile) — pas de preset, composition de TEST, sauvegarde du match ; à saisir aujourd'hui 30/11 (refait à 13:32 sur le Roster du 30/11 11:49)
Adversaire : Cordoba Knicks (aucun joueur ni match passé en base) — test E1 niveau A, agressivité 3 à l'écran (cran 2) sur les 11, tout le reste neutre
## À saisir
### Écran 1 — Composition
| | PG | SG | SF | PF | C |
|---|---|---|---|---|---|
| Q1 | Baron | Leclerc | Bourdon | Legrand | Bernard |
| Q2 | Boyer | Leclerc | Bourdon | Legrand | Fournier |
| Q3 | Baron | Boyer | Bourdon | Bernard | Legrand |
| Q4 | Baron | Leclerc | Boyer | Bernard | Lefebvre |
| Prol. | Boyer | Leclerc | Bourdon | Legrand | Bernard |
### Écran 2 — Consignes
| Joueur | Poste | Q1 | Q2 | Q3 | Q4 | Prol. | Min | Off. focus | Rôle | Tir | Agress. |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Baron | PG | PG | — | PG | PG | — | 36 | 3 | 3 | 3 | 3 |
| Boyer | PG | — | PG | SG | SF | PG | 36 | 3 | 3 | 3 | 3 |
| Richard | PG | — | — | — | — | — | 0 | 3 | 3 | 3 | 3 |
| Bonnet | SG | — | — | — | — | — | 0 | 3 | 3 | 3 | 3 |
| Leclerc | SG | SG | SG | — | SG | SG | 36 | 3 | 3 | 3 | 3 |
| Bourdon | SF | SF | SF | SF | — | SF | 36 | 3 | 3 | 3 | 3 |
| Gimenez | SF | — | — | — | — | — | 0 | 3 | 3 | 3 | 3 |
| Lefebvre | PF | — | — | — | C | — | 12 | 3 | 3 | 3 | 3 |
| Legrand | PF | PF | PF | C | — | PF | 36 | 3 | 3 | 3 | 3 |
| Bernard | C | C | — | PF | PF | C | 36 | 3 | 3 | 3 | 3 |
| Fournier | C | — | C | — | — | — | 12 | 3 | 3 | 3 | 3 |
### Écran 3 — Adversaires
| Adversaire | Poste | Focus défensif (1-5) | Zone |
|---|---|---|---|
| Tous les joueurs de Cordoba Knicks | tous | 3 | Perimeter (1) |
## Après sauvegarde, vérifie
- [ ] Min : Baron, Boyer, Leclerc, Bourdon, Legrand, Bernard 36 ; Lefebvre, Fournier 12 ; Richard, Bonnet, Gimenez 0 (11 joueurs, plus de Durand)
- [ ] Agress. = 3, Off. focus = 3, Rôle = 3, Tir = 3 pour les 11
- [ ] Q2 : Boyer, Leclerc, Bourdon, Legrand, Fournier ; Q4 : Baron, Leclerc, Boyer, Bernard, Lefebvre
- [ ] Richard, Bonnet, Gimenez absents des 4 premières lignes de l'écran 1
- [ ] Chaque adversaire affiché : focus 3, zone Perimeter (1)
## À exporter ensuite
La page du match amical Cordoba Knicks (01/12) une fois sauvegardé, avant 07:45 ; après le match (~08:55), la même page pour lire le test.
---
## Annexe — pourquoi

### Données lues (30/11, 13:32 Paris)
- Roster : `gold.bv_roster_now` day 2026-11-30, week 2026-11-29 ; `gold.exports_state` : Équipe 11:49:56 (2 h), Entraînement 11:50:14, Match de ligue aperçu 11:46. 11 joueurs, Durand absent : retiré. Forme = tirage du dimanche 29/11 [M§5.5] : à jour. Aucun `injury_return_on` (0 ligne). Page du J12 : lue dans la fiche J13 (J12 W +16). Entraînement : ne change pas `fit_with_form` avant dimanche 04:00.
- Cordoba : `gold.bv_saisie_adversaires` n'a aucune ligne pour lui (dernières : LA TreePlanter 29/11, Eindhoven 30/11) ; `gold.bv_next_opponents` et `gold.bv_match_report` en timeout 500 : rang et bilan non lus (inutiles : adversaire d'amical, aucun preset).

### Test (un seul)
E1 niveau A (`docs/attentes/experiences-amicales-basketvibe.yaml`) : agressivité 3 à l'écran (cran 2) sur les 11, demandé par l'utilisateur. Tout le reste neutre : zone Perimeter, focus 3, Off. focus / Rôle / Tir 3, aucun Primary. Attendu `gold.bv_amical_reglage` : `agress_cran` = 2 ; `defense_tier` = 2 pour tout joueur à `min` > 0. Agress. 3 (et non 1) = le test demandé (L-004, L-032). Moteur v5 (amical).

### Composition (choix du jour, jamais reprise du brief précédent)
- Jeunes ≤ 21 ans (`gold.bv_roster_now`) : Bourdon 16, Leclerc 17, Baron 17, Bernard 18, Boyer 20 = 5 x 36 = 180 min sur 240 (75 %), contre 156 à 11:05. Chacun joue 3 quarts sur 4, tournant (Boyer au PG, SG puis SF ; Bernard au C puis PF ; Legrand PF puis C). Expérience plus vite jusqu'à 21 ans, au dixième en amical [M§5.4] ; bonus homegrown 200 par minute (plafond 40 000/sem.) seulement en ligue [M§10.1.3] : 0 ici. Coût PS au poste (`fit_with_form`) : juniors 43 à 53 contre 56,5 (Fournier C) et 65,8 (Lefebvre C) : sans enjeu en amical. Seul Boyer à l'écart du poste (SF 47,3 ; SG 48,6).
- Legrand (23 ans, fatigue 11,4, 0 min en ligue ce soir) complète le cinq : 36 min. Seuls ménagés partiels : Fournier (Q2) et Lefebvre (Q4) à 12 min chacun au C, répartis plutôt que 24 sur un seul ; Richard, Bonnet, Gimenez à 0.

### Fatigue du 01/12 08:00 (estimation, HYPOTHÈSE)
Hypothèse : la ligue J13 de ce soir est jouée comme la fiche `2026-11-30-tactique.md` (Richard, Bonnet, Gimenez, Lefebvre, Fournier 36 ; Bourdon, Bernard 24 ; Boyer 12 ; autres 0), agressivité cran 2 (mult. 1,00), une nuit de récupération (0,5 + 10 %) [M§5.6]. Gain = min x 0,19 x (1,5 − 0,008 x endurance). Estimation 01/12 : Bonnet 24,1 ; Gimenez 23,5 ; Lefebvre 23,4 ; Fournier 23,0 ; Richard 22,6 ; Bernard 19,8 ; Boyer 15,7 ; Legrand 9,8 ; Bourdon 7,7 ; Baron 2,1 ; Leclerc 1,9. Si J13 est saisie autrement : inconnue, à recalculer après l'export de J13 (~20:50). Les 5 titulaires de ligue dépassent 22 : d'où 0 min pour trois d'entre eux et 12 min pour Fournier et Lefebvre seulement. Fatigue ajoutée par l'amical (min x 0,019 x (1,5 − 0,008 x endurance), mult. cran 2 supposé 1,0) : Baron 0,84 ; Bernard 0,83 ; Leclerc 0,77 ; Boyer 0,76 ; Bourdon 0,73 ; Legrand 0,70 ; Lefebvre 0,24 ; Fournier 0,23 ; soit < 1 point : ligue J14 (02/12 20:00) peu touchée.

### Contrôle SQL (`values` jointe à `gold.bv_slot_fit`, 30/11)
20 lignes jointes sur 20 ; 5 joueurs différents par quart ; max 36 min (6 joueurs) ; `height_eff` minimum 98,4 (Bourdon SF) ≥ 95 ; `fit_with_form` de 43,0 (Leclerc SG) à 65,8 (Lefebvre C) ; aucun blessé ; aucun joueur en vente. Prolongation (non comptée) : Boyer, Leclerc, Bourdon, Legrand, Bernard, des joueurs déjà à 36 (inévitable).

### Focus défensif
Cordoba Knicks : joueurs inconnus (`gold.bv_saisie_adversaires` : 0 ligne), aucun match passé : pas de part de tirs ni de 2P/3P. Focus Normal (3) pour tous, ni Intense, Light ni Give up ; zone Perimeter (1), neutre d'E1. À la saisie : chaque nom affiché à 3 et Perimeter. Export à faire : la page du match après le match.

### Blessés et plan B
Aucun blessé (`gold.bv_roster_now`) ; pas de blessure en amical [M§1.2]. Plan B si un junior manque à la saisie : Boyer, Legrand ou Bernard remplacés par Richard (PG), Gimenez (SF) ou Fournier (C) ; leur fatigue estimée 22,6 à 24,1 les rend à utiliser en dernier.

### Évolution
Garde : 36 min max, agressivité 3 uniforme (E1 A, C-154), zone Perimeter, titulaires de ligue ménagés. Change : 180 min aux jeunes (avant 156), Durand retiré, Bonnet et Gimenez à 0, Fournier et Lefebvre à 12. Conseil C-173 mis à jour dans `learnings.md`. Aucun levier interdit redonné. Confiance faible : un amical, adversaire inconnu.

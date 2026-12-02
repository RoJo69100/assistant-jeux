Amical contre Benyo Fighters (02/12)
Verrou : mer. 02/12 07:45 (match 08:00, à domicile) — pas de preset, composition de TEST, sauvegarde du match ; à saisir aujourd'hui 30/11
Adversaire : Benyo Fighters (aucun joueur ni match passé en base) — test E1 niveau B, agressivité 5 à l'écran (cran 4) sur les 11 joueurs
## À saisir
### Écran 1 — Composition
| | PG | SG | SF | PF | C |
|---|---|---|---|---|---|
| Q1 | Baron | Leclerc | Bourdon | Legrand | Bernard |
| Q2 | Baron | Leclerc | Bourdon | Legrand | Bernard |
| Q3 | Baron | Boyer | Bourdon | Legrand | Fournier |
| Q4 | Boyer | Leclerc | Gimenez | Lefebvre | Bernard |
| Prol. | Boyer | Richard | Gimenez | Lefebvre | Fournier |
### Écran 2 — Consignes
| Joueur | Poste | Q1 | Q2 | Q3 | Q4 | Prol. | Min | Off. focus | Rôle | Tir | Agress. |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Baron | PG | PG | PG | PG | — | — | 36 | 3 | 3 | 3 | 5 |
| Boyer | PG | — | — | SG | PG | PG | 24 | 3 | 3 | 3 | 5 |
| Richard | PG | — | — | — | — | SG | 0 | 3 | 3 | 3 | 5 |
| Bonnet | SG | — | — | — | — | — | 0 | 3 | 3 | 3 | 5 |
| Leclerc | SG | SG | SG | — | SG | — | 36 | 3 | 3 | 3 | 5 |
| Bourdon | SF | SF | SF | SF | — | — | 36 | 3 | 3 | 3 | 5 |
| Gimenez | SF | — | — | — | SF | SF | 12 | 3 | 3 | 3 | 5 |
| Lefebvre | PF | — | — | — | PF | PF | 12 | 3 | 3 | 3 | 5 |
| Legrand | PF | PF | PF | PF | — | — | 36 | 3 | 3 | 3 | 5 |
| Bernard | C | C | C | — | C | — | 36 | 3 | 3 | 3 | 5 |
| Fournier | C | — | — | C | — | C | 12 | 3 | 3 | 3 | 5 |
### Écran 3 — Adversaires
| Adversaire | Poste | Focus défensif (1-5) | Zone |
|---|---|---|---|
| Tous les joueurs de Benyo Fighters | tous | 3 | Perimeter (1) |
## Après sauvegarde, vérifie
- [ ] Min : Baron, Leclerc, Bourdon, Legrand, Bernard 36 ; Boyer 24 ; Gimenez, Lefebvre, Fournier 12 ; Richard, Bonnet 0
- [ ] Agress. = 5 pour les 11 ; Off. focus 3, Rôle 3, Tir 3 pour les 11
- [ ] Aucun joueur à plus de 36 min ; 5 joueurs différents par quart
- [ ] Adversaires : focus 3 et zone Perimeter (1) pour tous
## À exporter ensuite
La page du match amical Benyo Fighters (02/12) une fois sauvegardé, avant 07:45 ; après le match (~08:55), la page du match pour lire le test.
---
## Annexe — pourquoi

### Test (un seul)
E1 (`docs/attentes/experiences-amicales-basketvibe.yaml`, ordre A, B, A, B) : l'amical du 01/12 (Cordoba Knicks) est le niveau A (agressivité écran 3, cran 2, C-173) ; le niveau suivant est donc B : agressivité 5 à l'écran (cran 4) sur tous les joueurs. Valeur isolée : Agress. 5 = le test, pas une recopie (L-004 : uniforme 1 en ligue, sans rapport avec l'amical). Le reste est au neutre du fichier : zone Perimeter, focus 3, Off. focus/Rôle/Tir 3, aucun Primary, aucun Tir 5. Attendu dans `gold.bv_amical_reglage` : `agress_cran` = 4, `agress_uniforme`. Moteur v5. Précédents au cran 4 : FuzzyTeam 20/11, L (même vue). Hypothèse : le 01/12 sera joué en A comme saisi ; s'il ne l'est pas, ce niveau B reste valable (E1 alterne sur le dernier niveau saisi).

### Contrôle SQL (requête `values` jointe à `gold.bv_slot_fit`, 30/11)
25 lignes sur 25 jointes (Q1–Q4 + Prol.) ; 5 joueurs différents par quart ; maximum 3 quarts-temps (Baron, Leclerc, Bourdon, Legrand, Bernard) ; `height_eff` minimum 98,4 (Bourdon SF) ≥ 95 ; `fit_with_form` minimum 43,0 (Leclerc SG), maximum 67,2 (Gimenez SF). Aucun blessé (`injury_return_on` vide pour les 11, `gold.bv_roster_now`). Effectif de 11 : Durand n'y est plus.

### Choix de composition
- Juniors ≤ 21 ans (`gold.bv_roster_now`) : Baron 17, Leclerc 17, Bourdon 16, Bernard 18 à 36 min ; Boyer 20 à 24 min : 168 min sur 240 (70 %), seuls 5 juniors existent, donc 3 quarts max chacun. Expérience plus vite jusqu'à 21 ans, au dixième en amical [M§5.4] ; bonus homegrown (200 par minute) seulement en ligue [M§10.1.3] : 0 ici. Coût PS au poste accepté : juniors 43,0 à 52,2 contre 52,2 à 67,2 pour les vétérans.
- Ligue J14 le 02/12 20:00 (`gold.bv_agenda`) : Richard, Bonnet à 0 ; Gimenez, Lefebvre, Fournier à 12 chacun (minutes réparties, pas de titulaire à plus de 12). Fatigue ajoutée par 12 min à l'agressivité 5 (formule 0,019 × ×1,65 × (1,5 − 0,008 × endurance)) : environ 0,4 chacun. Legrand (23 ans, fatigue 11,4) à 36 min : environ 1,3.
- Fatigue : relevé du 30/11 (`gold.bv_roster_now`, semaine 29/11) : Bonnet 19,95 ; Lefebvre 19,43 ; Gimenez 19,34 ; Fournier 19,07 ; Richard 18,56. Elle ne comprend pas la ligue J13 de ce soir (20:00) : fatigue au 02/12 inconnue. Aucune minute coupée (règle du 25/11).
- Forme : relevé du 30/11, postérieur au dimanche 29/11 [M§5.5] : `fit_with_form` à jour.
- Agressivité 5 sur les titulaires de ligue à 12 min : coût marginal, amical sans blessure [M§1.2].

### Focus défensif
Benyo Fighters : aucun joueur en base (`gold.bv_saisie_adversaires` : 0 ligne pour cet adversaire) ni match passé (`gold.bv_match_report` : 0 ligne) : aucune part de tirs ni 2P/3P. Focus Normal (3) pour tous, aucun Intense, Light ni Give up ; zone Perimeter (1), constant d'E1. Pas de test du focus par joueur en amical (arbitrage 15, aucun aperçu). Export à faire : la page du match, pour leurs parts de tirs.

### Blessés et plan B
Aucun blessé ; pas de blessure en amical [M§1.2]. Plan B (`fit_with_form`) : PG Baron → Richard ; SG Leclerc → Boyer ; SF Bourdon → Gimenez ; PF Legrand → Lefebvre ; C Bernard → Fournier.

### Évolution
Garde : 36 min max, jeunes en tête, zone et focus neutres. Change : agressivité 3 → 5 (E1 B, un seul réglage). Conseil C-175 ajouté dans `learnings.md`. Aucun levier interdit redonné. Confiance faible : un match, adversaire inconnu (comparer à L-035 : cran 4 nettement pire en FT rate et eFG adverse sur 2 amicaux).

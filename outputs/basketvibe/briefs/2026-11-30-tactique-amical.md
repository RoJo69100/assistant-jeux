Amical contre Cordoba Knicks (01/12)
Verrou : mar. 01/12 07:45 (match 08:00, à domicile) — pas de preset, composition de TEST, sauvegarde du match ; à saisir aujourd'hui 30/11
Adversaire : Cordoba Knicks (aucun joueur ni match passé en base) — test E1 niveau A, agressivité 3 à l'écran (cran 2) sur les 12
## À saisir
### Écran 1 — Composition
| | PG | SG | SF | PF | C |
|---|---|---|---|---|---|
| Q1 | Boyer | Leclerc | Bourdon | Legrand | Bernard |
| Q2 | Baron | Leclerc | Bourdon | Fournier | Bernard |
| Q3 | Boyer | Bonnet | Bourdon | Legrand | Fournier |
| Q4 | Baron | Leclerc | Gimenez | Legrand | Bernard |
| Prol. | Baron | Bonnet | Gimenez | Lefebvre | Fournier |
### Écran 2 — Consignes
| Joueur | Poste | Q1 | Q2 | Q3 | Q4 | Prol. | Min | Off. focus | Rôle | Tir | Agress. |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Baron | PG | — | PG | — | PG | PG | 24 | 3 | 3 | 3 | 3 |
| Boyer | PG | PG | — | PG | — | — | 24 | 3 | 3 | 3 | 3 |
| Richard | PG | — | — | — | — | — | 0 | 3 | 3 | 3 | 3 |
| Bonnet | SG | — | — | SG | — | SG | 12 | 3 | 3 | 3 | 3 |
| Leclerc | SG | SG | SG | — | SG | — | 36 | 3 | 3 | 3 | 3 |
| Bourdon | SF | SF | SF | SF | — | — | 36 | 3 | 3 | 3 | 3 |
| Durand | SF | — | — | — | — | — | 0 | 3 | 3 | 3 | 3 |
| Gimenez | SF | — | — | — | SF | SF | 12 | 3 | 3 | 3 | 3 |
| Lefebvre | PF | — | — | — | — | PF | 0 | 3 | 3 | 3 | 3 |
| Legrand | PF | PF | — | PF | PF | — | 36 | 3 | 3 | 3 | 3 |
| Bernard | C | C | C | — | C | — | 36 | 3 | 3 | 3 | 3 |
| Fournier | C | — | PF | C | — | C | 24 | 3 | 3 | 3 | 3 |
### Écran 3 — Adversaires
| Adversaire | Poste | Focus défensif (1-5) | Zone |
|---|---|---|---|
| Tous les joueurs de Cordoba Knicks (noms inconnus) | tous | 3 | Perimeter (1) |
## Après sauvegarde, vérifie
- [ ] Min : Leclerc, Bourdon, Legrand, Bernard 36 ; Baron, Boyer, Fournier 24 ; Bonnet, Gimenez 12 ; Richard, Lefebvre, Durand 0
- [ ] Agress. = 3, Off. focus = 3, Rôle = 3, Tir = 3 pour les 12
- [ ] Richard, Lefebvre, Durand absents des 4 premières lignes de l'écran 1
- [ ] Chaque adversaire : focus 3, zone Perimeter (1)
## À exporter ensuite
La page du match amical Cordoba Knicks (01/12) une fois sauvegardé, avant 07:45 ; après le match (~08:55), la même page pour lire le test.
---
## Annexe — pourquoi

### Test (un seul)
E1 niveau A (`docs/attentes/experiences-amicales-basketvibe.yaml`) : agressivité 3 à l'écran (cran 2) sur les 12, demandé par l'utilisateur. Tout le reste neutre : zone Perimeter, focus 3, Off. focus / Rôle / Tir 3 uniformes, aucun Primary. Attendu dans `gold.bv_amical_reglage` : `agress_cran` = 2 ; `defense_tier` = 2 pour tout joueur à `min` > 0. Valeur isolée Agress. 3 (et non 1) = le test demandé (L-004, L-032). Moteur v5 (amical).

### Composition (choix du jour, requête du 30/11)
- Jeunes ≤ 21 ans d'abord (`gold.bv_roster_now`) : Bourdon 16, Leclerc 17, Baron 17, Bernard 18, Boyer 20 = 36 + 36 + 24 + 36 + 24 = 156 min sur 240 (65 %). Différence avec le brief du 29/11 : Boyer et Baron se partagent le PG (24 chacun, avant Baron 36), Bonnet reprend le Q3 au SG (avant Boyer), Legrand passe à 36 et Fournier à 24 (PF Q2 puis C Q3). Expérience plus vite jusqu'à 21 ans, au dixième en amical [M§5.4] ; bonus homegrown 200 par minute (plafond 40 000/sem.) seulement en ligue [M§10.1.3] : 0 ici. Coût en PS au poste (`fit_with_form`, `gold.bv_slot_fit`) : juniors 41 à 51 contre 54 à 69 pour Bonnet, Gimenez, Fournier, sans enjeu en amical.
- Protection ligue : ligue ce soir 30/11 (Eindhoven) et mer. 02/12 20:00 (`gold.bv_agenda`) ; pas de ligue le 01/12. Richard, Lefebvre (titulaires) et Durand à 0 ; Gimenez, Bonnet 12 ; aucun joueur au-delà de 36 min.
- Fatigue ajoutée par l'amical (formule fiche : min × 0,019 × mult. × (1,5 − 0,008 × endurance), mult. d'agressivité supposé 1,0 pour le cran 2 : HYPOTHÈSE) : Bernard 0,83 ; Bourdon 0,73 ; Leclerc 0,77 ; Legrand 0,70 ; Baron 0,56 ; Boyer 0,51 ; Fournier 0,47 ; Gimenez et Bonnet 0,25 ; soit < 1 point. Relevé de fatigue du 27/11 (`gold.bv_roster_now.day`), antérieur aux ligues du 28 et du 30/11 : estimation au 02/12 non fiable. Actuels 27/11 : Legrand 14,9 ; Fournier 18,2 ; Boyer 18,5 ; Gimenez 18,5 ; Bonnet 20,4 (estimé 20-22 : aucune minute coupée, règle du 25/11).
- Forme : relevé 27/11, antérieur au dimanche 29/11 [M§5.5] : `fit_with_form` indicatif ; exporter l'effectif pour le rafraîchir.
- Durand : 0 minute, ligne à 0 pour l'écran complet ; aucune vente exécutée ici (règle 2).

### Contrôle SQL (`values` jointe à `gold.bv_slot_fit`, 30/11)
20 lignes Q1-Q4 jointes sur 20 ; 5 joueurs différents par quart ; max 36 min (Bernard, Legrand, Leclerc, Bourdon) ; `height_eff` minimum 98,4 (Bourdon) ≥ 95 ; `fit_with_form` min 41,3 (Leclerc SG), max 69,3 (Gimenez SF) ; `injury_return_on` vide pour les 9 joueurs utilisés. Prolongation (non comptée) : Baron, Bonnet, Gimenez, Lefebvre, Fournier ; Lefebvre n'y serait qu'en cas de prolongation.

### Focus défensif
Cordoba Knicks : joueurs inconnus (`gold.bv_saisie_adversaires` : 0 ligne) et aucun match passé (`gold.bv_match_report` : 0 ligne) : pas de part de tirs ni de 2P/3P. Focus Normal (3) pour tous, ni Intense, Light ni Give up ; zone Perimeter (1), neutre d'E1. À la saisie : régler chaque nom affiché à 3 et Perimeter. Export à faire : la page du match après le match.

### Blessés et plan B
Aucun blessé (`gold.bv_roster_now.injury_return_on` vide) ; pas de blessure en amical [M§1.2]. Plan B si fatigue estimée > 22 à l'export : Bonnet → Richard (SG, fit 53,9 SG du même ordre) ; Fournier → Bernard ; Legrand → Lefebvre (PF 67,6).

### Évolution
Garde : 36 min max, agressivité 3 uniforme (E1 A, C-154), zone Perimeter. Change : répartition du PG et du PF/C (rotation jeunes 156 min). Conseil C-173 (remplace C-154) ajouté dans `learnings.md`. Aucun levier interdit redonné. Confiance faible : un amical, adversaire inconnu.

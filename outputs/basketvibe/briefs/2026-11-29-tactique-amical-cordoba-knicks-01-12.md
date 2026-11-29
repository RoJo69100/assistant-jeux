Amical contre Cordoba Knicks (01/12)
Verrou : mar. 01/12 07:45 (match 08:00, à domicile) — pas de preset, composition de TEST, sauvegarde du match ; à saisir aujourd'hui 29/11
Adversaire : Cordoba Knicks (aucun joueur ni match passé en base) — test E1 niveau A, agressivité 3 à l'écran (cran 2) sur les 12
## À saisir
### Écran 1 — Composition
| | PG | SG | SF | PF | C |
|---|---|---|---|---|---|
| Q1 | Baron | Leclerc | Bourdon | Legrand | Bernard |
| Q2 | Baron | Leclerc | Bourdon | Legrand | Bernard |
| Q3 | Boyer | Leclerc | Bourdon | Fournier | Bernard |
| Q4 | Baron | Boyer | Gimenez | Legrand | Fournier |
| Prol. | Boyer | Richard | Gimenez | Lefebvre | Fournier |
### Écran 2 — Consignes
| Joueur | Poste | Q1 | Q2 | Q3 | Q4 | Prol. | Min | Off. focus | Rôle | Tir | Agress. |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Baron | PG | PG | PG | — | PG | — | 36 | 3 | 3 | 3 | 3 |
| Boyer | PG | — | — | PG | SG | PG | 24 | 3 | 3 | 3 | 3 |
| Richard | PG | — | — | — | — | SG | 0 | 3 | 3 | 3 | 3 |
| Bonnet | SG | — | — | — | — | — | 0 | 3 | 3 | 3 | 3 |
| Leclerc | SG | SG | SG | SG | — | — | 36 | 3 | 3 | 3 | 3 |
| Bourdon | SF | SF | SF | SF | — | — | 36 | 3 | 3 | 3 | 3 |
| Durand | SF | — | — | — | — | — | 0 | 3 | 3 | 3 | 3 |
| Gimenez | SF | — | — | — | SF | SF | 12 | 3 | 3 | 3 | 3 |
| Lefebvre | PF | — | — | — | — | PF | 0 | 3 | 3 | 3 | 3 |
| Legrand | PF | PF | PF | — | PF | — | 36 | 3 | 3 | 3 | 3 |
| Bernard | C | C | C | C | — | — | 36 | 3 | 3 | 3 | 3 |
| Fournier | C | — | — | PF | C | C | 24 | 3 | 3 | 3 | 3 |
### Écran 3 — Adversaires
| Adversaire | Poste | Focus défensif (1-5) | Zone |
|---|---|---|---|
| Tous les joueurs de Cordoba Knicks | tous | 3 | Perimeter (1) |
## Après sauvegarde, vérifie
- [ ] Min : Baron, Leclerc, Bourdon, Legrand, Bernard 36 ; Boyer, Fournier 24 ; Gimenez 12 ; Richard, Bonnet, Lefebvre, Durand 0
- [ ] Agress. = 3 pour les 12 ; Off. focus 3, Rôle 3, Tir 3 pour les 12
- [ ] Durand absent des 5 lignes de l'écran 1 ; aucun joueur à plus de 36 min
- [ ] Adversaires : focus 3 et zone Perimeter (1) pour tous
## À exporter ensuite
La page du match amical Cordoba Knicks (01/12) une fois sauvegardé, avant 07:45 ; après le match (~08:55), la page du match pour lire le test.
---
## Annexe — pourquoi

### Test (un seul)
E1 niveau A (`docs/attentes/experiences-amicales-basketvibe.yaml`) : agressivité 3 à l'écran (cran 2) sur les 12, demandé par l'utilisateur. Tout le reste au neutre du fichier : zone Perimeter, focus 3, aucun joueur en Tir 5, aucun Primary (Off. focus 3). Rôle 3 et Tir 3 uniformes : rien d'autre ne brouille la lecture. Attendu dans `gold.bv_amical_reglage` : `agress_cran` = 2. Valeur isolée : Agress. 3 (et non 1) = le test demandé (L-032, L-004). Moteur v5 (amical).

### Contrôle SQL (requête `values` jointe à `gold.bv_slot_fit`, 29/11)
25 lignes sur 25 jointes (Q1–Q4 + Prol.) ; 5 joueurs différents par quart ; maximum 3 quarts-temps pour Baron, Leclerc, Bourdon, Legrand, Bernard ; `height_eff` minimum 98,4 ≥ 95 ; `fit_with_form` minimum 41,3 (Leclerc SG) ; aucun blessé (`injury_return_on` vide pour les 12, `gold.bv_roster_now`) ni joueur en vente dans le plan (Durand à 0). Fit faible des juniors accepté : amical d'expérience sans blessure [M§1.2].

### Choix de composition (jeunes d'abord, titulaires de ligue ménagés)
- Juniors académie (Baron 17, Leclerc 17, Bourdon 16, Bernard 18 ans, `gold.bv_roster_now`) : 36 min chacun ; Boyer (20 ans) 24 min. Expérience plus vite jusqu'à 21 ans, au dixième en amical [M§5.4] ; le bonus homegrown (200 par minute, plafond 40 000 par semaine [M§10.1.3]) ne vaut que pour la ligue : 0 en amical. Coût en PS au poste : juniors 41 à 52 contre 56 à 69 pour les titulaires, sans enjeu en amical.
- Ligue J14 le 02/12 20:00 (`gold.bv_agenda`) ; aucun match de ligue le 01/12 : Richard, Bonnet, Lefebvre à 0 ; Gimenez 12 ; Fournier 24.
- Fatigue : dernier relevé 27/11 (`gold.bv_roster_now.day`), antérieur à la ligue du 28/11 et à celle du 30/11 : estimation au 01/12 = relevé − (0,5 + 10 %) par nuit, moins la fatigue des deux ligues (inconnue). Actuels (27/11) : Gimenez 18,5 ; Fournier 18,2 ; Legrand 14,9 ; Bernard 15,7 ; Boyer 18,5. Les minutes d'amical (≈ 1/10) ajoutent moins de 1. Aucune minute coupée (règle du 25/11) ; si un joueur du cinq dépasse 22 à l'export suivant, le remplacer dans le cinq (Gimenez → Richard ; Fournier → Bernard au C).
- Forme : relevé du 27/11, antérieur au dimanche 29/11 (changement [M§5.5]) : `fit_with_form` indicatif ; exporter l'effectif après 04:00 pour le rafraîchir.
- Durand : 0 minute, absent des cinqs, ligne à 0 pour que l'écran soit complet (consigne de l'utilisateur ; vente proposée au plan, fin 29/11 15:31 `gold.bv_agenda`). Je n'exécute rien (règle 2) ; aucune somme.

### Focus défensif
Cordoba Knicks : joueurs inconnus (`gold.bv_saisie_adversaires` : 0 ligne) et aucun match passé (`gold.bv_match_report` : 0 ligne) : aucune part de tirs ni 2P/3P. Focus Normal (3) pour tous, aucun Intense, Light ni Give up ; zone Perimeter (1), neutre d'E1 constant. Pas de test du focus par joueur en amical (arbitrage 15, aucun aperçu). À la saisie, régler chaque nom à 3 et Perimeter. Export à faire : la page du match après le match, pour leurs parts de tirs.

### Blessés et plan B
Aucun blessé ; pas de blessure en amical [M§1.2]. Plan B (`fit_with_form`, `gold.bv_slot_fit`) : PG Baron → Richard ; SG Leclerc → Boyer ; SF Bourdon → Gimenez ; PF Legrand → Fournier ; C Bernard → Fournier. Durand exclu.

### Évolution
Garde : 36 min max, agressivité 3 uniforme (test E1 A), zone Perimeter, rotation des jeunes. Conseil **C-154** ajouté dans `learnings.md`. Aucun levier interdit redonné. Confiance faible : un amical, adversaire inconnu.

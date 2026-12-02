Amical contre Hannover Gamblers (03/12)
Verrou : jeu. 03/12 07:45 (match 08:00, à domicile) — pas de preset, composition de TEST, sauvegarde du match ; à saisir aujourd'hui 01/12
Adversaire : Hannover Gamblers (aucun joueur ni match passé en base) — test E1 niveau A, agressivité 3 à l'écran (cran 2) sur les 11
## À saisir
### Écran 1 — Composition
| | PG | SG | SF | PF | C |
|---|---|---|---|---|---|
| Q1 | Baron | Leclerc | Bourdon | Legrand | Bernard |
| Q2 | Baron | Leclerc | Bourdon | Legrand | Bernard |
| Q3 | Boyer | Leclerc | Bourdon | Gimenez | Bernard |
| Q4 | Baron | Boyer | Richard | Gimenez | Legrand |
| Prol. | Boyer | Leclerc | Gimenez | Legrand | Bernard |
### Écran 2 — Consignes
| Joueur | Poste | Q1 | Q2 | Q3 | Q4 | Prol. | Min | Off. focus | Rôle | Tir | Agress. |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Baron | PG | PG | PG | — | PG | — | 36 | 3 | 3 | 3 | 3 |
| Boyer | PG | — | — | PG | SG | PG | 24 | 3 | 3 | 3 | 3 |
| Richard | PG | — | — | — | SF | — | 12 | 3 | 3 | 3 | 3 |
| Bonnet | SG | — | — | — | — | — | 0 | 3 | 3 | 3 | 3 |
| Leclerc | SG | SG | SG | SG | — | SG | 36 | 3 | 3 | 3 | 3 |
| Bourdon | SF | SF | SF | SF | — | — | 36 | 3 | 3 | 3 | 3 |
| Gimenez | SF | — | — | PF | PF | SF | 24 | 3 | 3 | 3 | 3 |
| Lefebvre | PF | — | — | — | — | — | 0 | 3 | 3 | 3 | 3 |
| Legrand | PF | PF | PF | — | C | PF | 36 | 3 | 3 | 3 | 3 |
| Bernard | C | C | C | C | — | C | 36 | 3 | 3 | 3 | 3 |
| Fournier | C | — | — | — | — | — | 0 | 3 | 3 | 3 | 3 |
### Écran 3 — Adversaires
| Adversaire | Poste | Focus défensif (1-5) | Zone |
|---|---|---|---|
| Tous les joueurs de Hannover Gamblers | tous | 3 | Perimeter (1) |
## Après sauvegarde, vérifie
- [ ] Min : Baron, Leclerc, Bourdon, Legrand, Bernard 36 ; Boyer, Gimenez 24 ; Richard 12 ; Bonnet, Lefebvre, Fournier 0
- [ ] Agress. = 3 pour les 11 ; Off. focus 3, Rôle 3, Tir 3 pour les 11
- [ ] Q4 : Baron, Boyer, Richard, Gimenez, Legrand ; aucun joueur à plus de 36 min
- [ ] Adversaires : focus 3 et zone Perimeter (1) pour tous
## À exporter ensuite
La page du match amical Hannover Gamblers (03/12) une fois sauvegardé, avant 07:45 ; après le match (~08:55), la page du match pour lire le test.
---
## Annexe — pourquoi

### Test (un seul)
E1 niveau A (`docs/attentes/experiences-amicales-basketvibe.yaml`) : agressivité 3 à l'écran (cran 2) sur les 11, demandé par l'utilisateur ; l'amical du 02/12 (Benyo) est E1 B (C-175), celui-ci reprend l'ordre A, B, A, B. Tout le reste au neutre du fichier : zone Perimeter, focus 3, aucun joueur en Tir 5, aucun Primary (Off. focus 3). Rôle 3 et Tir 3 uniformes : rien d'autre ne brouille la lecture. Attendu dans `gold.bv_amical_reglage` : `agress_cran` = 2, `agress_uniforme`. Valeur isolée : Agress. 3 (et non 1) = le test demandé (L-004). Moteur v5 (amical).

### Contrôle SQL (requête `values` jointe à `gold.bv_slot_fit`, 01/12)
25 emplacements sur 25 jointés (Q1–Q4 + Prol.) ; 5 joueurs différents par quart ; maximum 3 quarts-temps (Baron, Leclerc, Bourdon, Legrand, Bernard) ; 240 min = 5×36 + 24 + 24 + 12 ; `height_eff` minimum 98,4 ≥ 95 ; `fit_with_form` moyen Q1 48,8, Q2 48,8, Q3 52,3, Q4 52,9, Prol. 52,6 (minimum 43,0) ; aucun `injury_return_on` (`gold.bv_roster_now` : 11 joueurs, aucun blessé ni en vente). Fit faible des juniors accepté : amical d'expérience sans blessure [M§1.2].

### Choix de composition (jeunes d'abord, titulaires de ligue ménagés)
- Juniors (Baron 17, Leclerc 17, Bourdon 16, Bernard 18, `gold.bv_roster_now`) : 36 min chacun ; Boyer (20) 24 min. Expérience plus vite jusqu'à 21 ans, au dixième en amical [M§5.4] ; le bonus homegrown (200 par minute, plafond 40 000 par semaine [M§10.1.3]) ne vaut que pour la ligue : 0 en amical. Coût PS au poste : juniors 43 à 52 contre 55 à 66 pour les titulaires, sans enjeu en amical.
- Ligue J15 le 05/12 20:00 (`gold.bv_agenda`) ; J14 le 02/12 20:00, avant cet amical. Bonnet, Lefebvre, Fournier à 0 : ils jouent 36 min en J14, fatigue estimée à 08:00 le 03/12 : Bonnet 25,2 ; Lefebvre 24,4 ; Fournier 24,0 (relevé 30/11, − (0,5 + 10 %) par nuit, gain J14 = min × 0,19 × 1 × (1,5 − 0,008 × endurance) avec les minutes de la fiche J14 ; amicaux du 01 et 02/12 non comptés, < 1 chacun). Richard 23,8 > 22 : seulement 12 min au Q4 (SF, 53,0), sans enjeu en amical ; sa minute en J15 n'en est pas touchée (≈ 1/10, < 1). Gimenez 19,9, Bernard 18,0, Legrand 15,0, Boyer 9,9, Bourdon 9,7, Baron 0,8, Leclerc 0,6 : sous 22. Estimation : la fatigue réelle de J14 est inconnue. Aucune minute coupée (règle du 25/11).
- Forme : relevé du 30/11 (`gold.bv_roster_now.day`), postérieur au dimanche 29/11 [M§5.5] : à jour.
- Q4 : Richard SF (53,0), Gimenez PF (65,7, `height_eff` 98,8), Legrand C (52,2) : seul moyen de respecter 3 quarts max avec 7 jeunes/réservistes.

### Focus défensif
Hannover Gamblers : joueurs inconnus (`gold.bv_saisie_adversaires` : 0 ligne) et aucun match passé (`gold.bv_match_report` : 0 ligne) : aucune part de tirs ni 2P/3P. Focus Normal (3) pour tous, aucun Intense, Light ni Give up ; zone Perimeter (1), neutre d'E1 constant. Pas de test du focus par joueur en amical (arbitrage 15, aucun aperçu). À la saisie, régler chaque nom à 3 et Perimeter. Export à faire : la page du match après le match, pour leurs parts de tirs.

### Blessés et plan B
Aucun blessé ; pas de blessure en amical [M§1.2]. Plan B (`fit_with_form`, `gold.bv_slot_fit`) : PG Baron → Boyer ; SG Leclerc → Boyer (48,6) ; SF Bourdon → Gimenez ; PF Legrand → Gimenez (65,7) ; C Bernard → Legrand (52,2). Si le relevé du 03/12 montre un joueur du cinq > 22 : le remplacer par un junior reposé (Baron, Leclerc).

### Évolution
Garde : 36 min max, agressivité 3 uniforme (E1 A), zone Perimeter, rotation des jeunes. Conseil **C-181** ajouté dans `learnings.md`. Aucun levier interdit redonné. Confiance faible : un amical, adversaire inconnu. Aucun achat, vente ni enchère.

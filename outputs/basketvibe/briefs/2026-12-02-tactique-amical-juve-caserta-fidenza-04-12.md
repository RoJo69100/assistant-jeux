Amical contre Juve Caserta Fidenza (04/12)
Verrou : ven. 04/12 07:45 (match 08:00, à domicile) — pas de preset, composition de TEST, sauvegarde du match ; à saisir aujourd'hui 02/12
Adversaire : Juve Caserta Fidenza (aucun joueur ni match passé en base) — test E1 niveau A, agressivité 3 à l'écran (cran 2) sur les 11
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
| Tous les joueurs de Juve Caserta Fidenza | tous | 3 | Perimeter (1) |
## Après sauvegarde, vérifie
- [ ] Min : Baron, Leclerc, Bourdon, Legrand, Bernard 36 ; Boyer, Gimenez 24 ; Richard 12 ; Bonnet, Lefebvre, Fournier 0
- [ ] Agress. = 3 pour les 11 ; Off. focus 3, Rôle 3, Tir 3 pour les 11
- [ ] Q4 : Baron, Boyer, Richard, Gimenez, Legrand ; aucun joueur à plus de 36 min
- [ ] Adversaires : focus 3 et zone Perimeter (1) pour tous
## À exporter ensuite
La page du match amical Juve Caserta Fidenza (04/12) une fois sauvegardé, avant 07:45 le 04/12 ; après le match (~08:55), la page du match pour lire le test.
---
## Annexe — pourquoi

### Test (un seul)
E1 niveau A (`docs/attentes/experiences-amicales-basketvibe.yaml`) : agressivité 3 à l'écran (cran 2) sur les 11, demandé par l'utilisateur. Tout le reste au neutre du fichier : zone Perimeter, focus 3, aucun joueur en Tir 5 (max 1 au cran 4), aucun Primary (Off. focus 3). Rôle 3 et Tir 3 uniformes : rien d'autre ne brouille la lecture. Attendu dans `gold.bv_amical_reglage` : `agress_cran` = 2, uniforme. Valeur isolée : Agress. 3 (et non 1) = le test demandé (L-004). Moteur v5 (amical).

### Contrôle SQL (requête `values` jointe à `gold.bv_slot_fit`, 02/12)
25 emplacements sur 25 jointés (Q1–Q4 + Prol.) ; 5 joueurs différents par quart ; maximum 3 quarts-temps (Baron, Leclerc, Bourdon, Legrand, Bernard) ; 240 min = 5×36 + 24 + 24 + 12 ; `height_eff` minimum 98,4 ≥ 95 ; `fit_with_form` moyen 51,1 (minimum 43,0) ; aucun `injury_return_on` ni joueur en vente (`gold.bv_roster_now`, 11 joueurs). Fit faible des juniors accepté : amical d'expérience sans blessure [M§1.2].

### Choix de composition (jeunes d'abord, titulaires de ligue ménagés)
- Juniors (Baron 17, Leclerc 17, Bourdon 16, Bernard 18, `gold.bv_roster_now`) : 36 min chacun ; Boyer (20) 24 min. Expérience plus vite jusqu'à 21 ans, au dixième en amical [M§5.4]. Le bonus homegrown (200 par minute, plafond 40 000 par semaine [M§10.1.3]) ne vaut que pour la ligue : 0 en amical ; leurs minutes de ligue sont l'affaire de la fiche de ligue. Coût PS au poste : `fit_with_form` moyen 51,1 contre 55 à 66 pour les titulaires, sans enjeu en amical.
- Ligue J15 le 05/12 20:00 (`gold.bv_agenda`), lendemain de cet amical. Fatigue estimée à 08:00 le 04/12 (relevé 30/11 `gold.bv_roster_now.day`, − (0,5 + 10 %) par nuit, gain J14 du 02/12 = min × 0,19 × (1,5 − 0,008 × endurance) avec les minutes de la fiche J14 ; amicaux du 02 et 03/12 non comptés, < 1 chacun) : Bonnet 22,2 ; Lefebvre 21,4 ; Fournier 21,1 ; Richard 20,9 ; Gimenez 17,4 ; Bernard 15,7 ; Legrand 13,0 ; Boyer 10,5 ; Bourdon 8,2 ; Baron 0,2 ; Leclerc 0,0. Bonnet 22,2 est à 0 min, donc sans effet ; Richard 12 min (20,9 < 20–22 : aucune coupe, règle du 25/11). Estimation : la fatigue réelle de J14 est inconnue.
- Forme : relevé du 30/11, postérieur au dimanche 29/11 [M§5.5] : à jour ; elle changera le dimanche 06/12.
- Q4 : Richard SF, Gimenez PF (`height_eff` 98,8), Legrand C : seul moyen de respecter 3 quarts max avec 7 jeunes/réservistes.
- Composition recalculée aujourd'hui sur le relevé du 30/11, identique à celle du 03/12 parce que les mêmes données donnent le même meilleur arrangement sous la contrainte des 3 quarts.

### Focus défensif
Juve Caserta Fidenza : joueurs inconnus (`gold.bv_saisie_adversaires` : 0 ligne) et aucun match passé (`gold.bv_match_report` : 0 ligne) : aucune part de tirs ni 2P/3P. Focus Normal (3) pour tous, aucun Intense, Light ni Give up ; zone Perimeter (1), neutre d'E1 constant. Pas de test du focus par joueur en amical (arbitrage 15, aucun aperçu). À la saisie, régler chaque nom à 3 et Perimeter. Export à faire : la page du match après le match, pour leurs parts de tirs.

### Blessés et plan B
Aucun blessé ; pas de blessure en amical [M§1.2]. Plan B (`fit_with_form`, `gold.bv_slot_fit`) : PG Baron → Boyer ; SG Leclerc → Boyer ; SF Bourdon → Gimenez ; PF Legrand → Gimenez ; C Bernard → Legrand. Si le relevé du 04/12 montre un joueur du cinq > 22 : le remplacer par un junior reposé (Baron, Leclerc).

### Évolution
Garde : 36 min max, agressivité 3 uniforme (E1 A), zone Perimeter, rotation des jeunes. Conseil **C-185** ajouté dans `learnings.md`. Aucun levier interdit redonné. Confiance faible : un amical, adversaire inconnu. Aucun achat, vente ni enchère.

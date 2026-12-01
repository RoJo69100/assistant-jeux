Amical contre Hannover Gamblers (03/12)
Verrou : jeu. 03/12 07:45 (match 08:00, à domicile) — pas de preset, composition de TEST, sauvegarde du match ; à saisir aujourd'hui 01/12
Adversaire : Hannover Gamblers (14 joueurs à l'aperçu du 01/12 19:08, aucun match passé en base) — test E5 niveau C, zone Rim (5) sur les 14, agressivité 3 à l'écran pour les 11
## À saisir
### Écran 1 — Composition
| | PG | SG | SF | PF | C |
|---|---|---|---|---|---|
| Q1 | Baron | Leclerc | Bourdon | Legrand | Bernard |
| Q2 | Baron | Boyer | Bourdon | Legrand | Bernard |
| Q3 | Baron | Boyer | Bourdon | Lefebvre | Bernard |
| Q4 | Richard | Leclerc | Boyer | Fournier | Lefebvre |
| Prol. | Baron | Leclerc | Bourdon | Legrand | Bernard |
### Écran 2 — Consignes
| Joueur | Poste | Q1 | Q2 | Q3 | Q4 | Prol. | Min | Off. focus | Rôle | Tir | Agress. |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Baron | PG | PG | PG | PG | — | PG | 36 | 3 | 3 | 3 | 3 |
| Boyer | PG | — | SG | SG | SF | — | 36 | 3 | 3 | 3 | 3 |
| Richard | PG | — | — | — | PG | — | 12 | 3 | 3 | 3 | 3 |
| Bonnet | SG | — | — | — | — | — | 0 | 3 | 3 | 3 | 3 |
| Leclerc | SG | SG | — | — | SG | SG | 24 | 3 | 3 | 3 | 3 |
| Bourdon | SF | SF | SF | SF | — | SF | 36 | 3 | 3 | 3 | 3 |
| Gimenez | SF | — | — | — | — | — | 0 | 3 | 3 | 3 | 3 |
| Lefebvre | PF | — | — | PF | C | — | 24 | 3 | 3 | 3 | 3 |
| Legrand | PF | PF | PF | — | — | PF | 24 | 3 | 3 | 3 | 3 |
| Bernard | C | C | C | C | — | C | 36 | 3 | 3 | 3 | 3 |
| Fournier | C | — | — | — | PF | — | 12 | 3 | 3 | 3 | 3 |
### Écran 3 — Adversaires
| Adversaire | Poste | Focus défensif (1-5) | Zone |
|---|---|---|---|
| Chester | PG | 3 | Rim (5) |
| Marciniak | PG | 3 | Rim (5) |
| Scholz | PG | 3 | Rim (5) |
| Engel | SG | 3 | Rim (5) |
| Hofmann | SG | 3 | Rim (5) |
| Rivera | SG | 3 | Rim (5) |
| Buchholz | SF | 3 | Rim (5) |
| Maurer | SF | 3 | Rim (5) |
| Bologna | PF | 3 | Rim (5) |
| Jung | PF | 3 | Rim (5) |
| Stojanović | PF | 3 | Rim (5) |
| Groß | C | 3 | Rim (5) |
| Moretti | C | 3 | Rim (5) |
| Vlachos | C | 3 | Rim (5) |
## Après sauvegarde, vérifie
- [ ] Min : Baron, Boyer, Bourdon, Bernard 36 ; Leclerc, Lefebvre, Legrand 24 ; Richard, Fournier 12 ; Bonnet, Gimenez 0
- [ ] Agress. = 3, Off. focus 3, Rôle 3, Tir 3 pour les 11
- [ ] Q4 : Richard, Leclerc, Boyer (SF), Fournier (PF), Lefebvre (C) ; aucun joueur à plus de 36 min
- [ ] Adversaires : 14 lignes, focus 3 et zone Rim (5) pour tous (zone Perimeter par défaut remplacée)
## À exporter ensuite
La page du match amical Hannover Gamblers (03/12) une fois sauvegardé, avant 07:45 ; après le match (~08:55), la page du match pour lire le test.
---
## Annexe — pourquoi
Les 3 tableaux d'écran dépassent 40 lignes avant `---` (14 adversaires + 11 joueurs) : incompressible, comme les fiches précédentes. Briefs lus : tactique amical Benyo (30/11), tactique Póvoa J14 (30/11), `aujourdhui-2026-12-01` (19:10).

### Test (un seul) et plan d'expériences
- `docs/attentes/experiences-amicales-basketvibe.yaml` : E1 (agressivité) : A le 14/11, 18/11 et 01/12 (Cordoba), B le 20/11 ; le 02/12 (Benyo) est le niveau B saisi, jugé après le match. **Je ne double pas E1** : l'agressivité revient au neutre (écran 3, cran 2) le 03/12, un seul réglage change : la zone.
- E5 (zone, ordre A Perimeter, B Middle, C Rim) : B (Middle) joué le 19/11 (BG Bangers, `fait-2026-11-19.md`, `gold.bv_amical_reglage`) ; A est le neutre déjà joué à chaque amical E1 ; reste C : Rim (5) sur les 14. Valeur isolée = le test (Perimeter est la règle de poste en ligue, sans rapport avec l'amical). Moteur v5.
- Hypothèse signalée : le 02/12 est joué et vérifié comme saisi. S'il ne l'est pas, E1 reste à son 4e niveau et ce match compte comme E5:C seulement si `gold.bv_amical_reglage` montre `agress_cran` = 2 et zone Rim.
- Références (L-027, 2P adverse par zone en amical) : Rim 59,4 % (1 match, 27/10), Middle 63,8 % et 66,0 %, Perimeter 45,5 % et 53,4 % : Rim n'a qu'un match ; confiance faible. Critère C-181 ajouté dans `learnings.md`.

### Contrôle SQL (requête `values` jointe à `gold.bv_slot_fit`, 01/12)
25 lignes sur 25 jointes (Q1–Q4 + Prol.) ; 5 joueurs différents par quart ; maximum 3 quarts-temps (Baron, Boyer, Bourdon, Bernard à 3) ; `height_eff` minimum 98,4 (Bourdon SF) ≥ 95 ; `fit_with_form` minimum 43,0 (Leclerc SG), maximum 65,8 (Lefebvre PF). Aucun blessé (`injury_return_on` vide pour les 11, `gold.bv_roster_now`, relevé du 30/11).

### Choix de composition
- Juniors ≤ 21 ans (`gold.bv_roster_now`) : Baron 17, Leclerc 17, Bourdon 16, Bernard 18, Boyer 20 : 168 min sur 240 (70 %), 3 quarts max chacun (Leclerc 2 : le 5e poste junior ne rentre pas sans dépasser). Expérience plus vite jusqu'à 21 ans, au dixième en amical [M§5.4] ; bonus homegrown (200 par minute) seulement en ligue [M§10.1.3] : 0 ici. Coût PS au poste accepté : juniors 43,0 à 53,2 contre 52,2 à 65,8 pour les vétérans.
- Titulaires protégés : ligue J14 le 02/12 20:00 (`gold.bv_agenda`), la veille de cet amical. Bonnet et Gimenez à 0 (relevé du 30/11 : 27,33 et 29,15, déjà les plus chargés). Richard et Fournier 12, Lefebvre 24 (relevé 25,7 / 26,1 / 26,52) : minutes réparties, aucun titulaire de ligue au-delà de 24. Fatigue ajoutée par un amical = environ 1/10 d'un match de ligue [M§1.2] : de l'ordre de 0,2 à 0,5 par joueur à 12–24 min (multiplicateur d'agressivité non relu). La fatigue du 03/12 08:00 dépend de la ligue du 02/12 20:00 : inconnue ; export du matin à lire. Aucune minute coupée pour une estimation de 20 à 22 (règle du 25/11).
- Légrand (23 ans, fatigue 13,77, endurance 60) 24 min au PF : le moins chargé des non-juniors.
- Forme : relevé du 30/11, postérieur au dimanche 29/11 [M§5.5] : `fit_with_form` à jour.
- Consignes toutes à 3 (Off. focus, Rôle, Tir, Agress.) : neutre du fichier d'expériences (aucun Primary, aucun Tir 5) ; aucune valeur isolée.

### Focus défensif (obligatoire)
Hannover Gamblers : 14 joueurs à l'aperçu (`gold.bv_saisie_adversaires`, export 01/12 19:08), 0 match passé (`gold.bv_match_report` : 0 ligne) : aucune part de tirs ni 2P/3P, tactique et focus adverses inconnus. Focus Normal (3) pour les 14, aucun Intense, Light ni Give up. Pas de test du focus par joueur en amical (arbitrage 15). Zone Rim (5) pour tous = le test E5:C. Export à faire : la page du match, pour leurs parts de tirs.

### Blessés et plan B
Aucun blessé ; pas de blessure en amical [M§1.2]. Plan B (`fit_with_form`) : PG Baron → Richard (56,4) ; SG Leclerc → Boyer (48,6) ; SF Bourdon → Boyer (47,3) ; PF Legrand → Lefebvre (65,8) ; C Bernard → Legrand (52,2).

### Évolution
Garde : 36 min max, jeunes en tête, titulaires de ligue protégés, focus 3 neutre. Change : zone Perimeter → Rim (E5 C, un seul réglage). Conseil C-181 ajouté. Aucun levier interdit redonné (agressivité 1 et Light sur joueur à plus de 6 % non touchés). Confiance faible : un match, adversaire inconnu.

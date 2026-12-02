Amical contre Benyo Fighters (02/12)
Verrou : mer. 02/12 07:45 (match 08:00, à domicile) — pas de preset, composition de TEST, sauvegarde du match ; à saisir aujourd'hui 01/12
Adversaire : Benyo Fighters (11 joueurs en base, aucune stat ni match passé lu) — test E1 niveau A : agressivité 3 à l'écran (cran 2) sur les 11 joueurs
## À saisir
### Écran 1 — Composition
| | PG | SG | SF | PF | C |
|---|---|---|---|---|---|
| Q1 | Baron | Leclerc | Bourdon | Gimenez | Bernard |
| Q2 | Baron | Boyer | Leclerc | Legrand | Bernard |
| Q3 | Baron | Bourdon | Boyer | Gimenez | Legrand |
| Q4 | Boyer | Leclerc | Bourdon | Legrand | Bernard |
| Prol. | Richard | Bonnet | Gimenez | Lefebvre | Fournier |
### Écran 2 — Consignes
| Joueur | Poste | Q1 | Q2 | Q3 | Q4 | Prol. | Min | Off. focus | Rôle | Tir | Agress. |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Baron | PG | PG | PG | PG | — | — | 36 | 3 | 3 | 3 | 3 |
| Boyer | PG | — | SG | SF | PG | — | 36 | 3 | 3 | 3 | 3 |
| Richard | PG | — | — | — | — | PG | 0 (+5) | 3 | 3 | 3 | 3 |
| Bonnet | SG | — | — | — | — | SG | 0 (+5) | 3 | 3 | 3 | 3 |
| Leclerc | SG | SG | SF | — | SG | — | 36 | 3 | 3 | 3 | 3 |
| Bourdon | SF | SF | — | SG | SF | — | 36 | 3 | 3 | 3 | 3 |
| Gimenez | SF | PF | — | PF | — | SF | 24 (+5) | 3 | 3 | 3 | 3 |
| Lefebvre | PF | — | — | — | — | PF | 0 (+5) | 3 | 3 | 3 | 3 |
| Legrand | PF | — | PF | C | PF | — | 36 | 3 | 3 | 3 | 3 |
| Bernard | C | C | C | — | C | — | 36 | 3 | 3 | 3 | 3 |
| Fournier | C | — | — | — | — | C | 0 (+5) | 3 | 3 | 3 | 3 |
### Écran 3 — Adversaires
| Adversaire | Poste | Focus défensif (1-5) | Zone |
|---|---|---|---|
| Herzog | PG | 3 | Perimeter (1) |
| Mizrahi | PG | 3 | Perimeter (1) |
| Katz | SG | 3 | Perimeter (1) |
| Shapira | SG | 3 | Perimeter (1) |
| Bar | SF | 3 | Perimeter (1) |
| Fernández | SF | 3 | Perimeter (1) |
| Zohar | SF | 3 | Perimeter (1) |
| Patel | PF | 3 | Perimeter (1) |
| Rahman | PF | 3 | Perimeter (1) |
| Al-Dossary | C | 3 | Perimeter (1) |
| Tan | C | 3 | Perimeter (1) |
## Après sauvegarde, vérifie
- [ ] Agress. = 3 pour les 11 ; Off. focus, Rôle, Tir = 3 pour les 11
- [ ] Min : Baron, Boyer, Leclerc, Bourdon, Legrand, Bernard 36 ; Gimenez 24 ; Richard, Bonnet, Lefebvre, Fournier 0
- [ ] Bonnet, Richard, Lefebvre, Fournier absents des Q1 à Q4 (seulement en Prol.)
- [ ] Adversaires : focus 3 et zone Perimeter (1) pour les 11
## À exporter ensuite
La page du match amical Benyo Fighters (02/12) une fois sauvegardé, avant 07:45 ; après le match (~08:55), la même page pour lire le test.
---
## Annexe — pourquoi
**Brief amont du jour** : aucun brief du 01/12 des agents placés avant moi (Match, Effectif, Entraînement) ; j'ai lu les vues gold seules. Relevé joueurs : `gold.bv_roster_now.day` = 2026-11-30 (après le dimanche 29/11 : forme à jour). Blessés : aucun (`injury_return_on` vide pour les 11).

**Ordre §2 bis**
1. Jeunes ≤ 21 ans (`bv_roster_now.age`) : Baron 17, Leclerc 17, Bourdon 16, Bernard 18, Boyer 20 = 5 joueurs à 36 min (le maximum de 3 quarts). Baron, Leclerc, Bourdon, Bernard sont des juniors d'académie (`silver.bv_players.academy_junior`) ; Boyer ne l'est pas. Aucun junior n'est laissé sans minutes.
2. Un seul réglage testé : agressivité 3 à l'écran (cran 2, équilibrée, multiplicateur ×1,00 [basketvibe-joueurs 06-fatigue, M§6.3]) pour les 11. Off. focus, Rôle, Tir à 3 pour tous, zone Perimeter (1) et focus 3 sur tous les adverses : valeurs neutres, pour que l'agressivité soit la seule variable (pas de rôle ou de tir propre à un joueur : un changement de plus brouille la lecture, cf. L-020). Zone Perimeter = valeur déjà à l'écran (aucun changement) ; meilleure 2P% adverse mesurée des 3 zones, 2 matchs seulement (L-027, `gold.bv_zone_jouee`).
3. Titulaires de la ligue 02/12 19:45 protégés (plan ligue lu dans `gold.bv_saisie_joueurs`, Póvoa Riptide : Richard, Bonnet, Lefebvre, Legrand, Fournier à 36, Gimenez 12) : Richard, Bonnet, Lefebvre, Fournier = 0 min en Q1-Q4 (seulement la prolongation, 5 min si elle a lieu : gain ≈ 0,1) ; Gimenez 24 (2 quarts, 12 min seulement en ligue) ; Legrand 36 (fatigue la plus basse des titulaires).

**Test E1 niveau A** : agressivité 3 (cran 2) sur les 11, un amical, v5. Lecture : `gold.bv_match_report` du 02/12 (`opp_efg_pct`, `opp_ft_rate`, `pf`) contre le cran 4 (L-035 : 40,2 / 59,9 / 23,5 en moyenne sur 2 amicaux) et le cran 0 (15,7 / 51,1 / 14,0) ; amicaux v4, 1 match, adversaire inconnu : confiance faible. Note : C-181 (brief Hannover du 01/12) écrit « E1 B jouée le 02/12 » ; la demande du jour dit niveau A (écran 3). La demande l'emporte ; C-181 à relire par l'agent Match.

**Contrôle SQL** (plan en `values`, `gold.bv_slot_fit`, `gold.bv_roster_now`)
- 5 joueurs différents par quart, un par PG, SG, SF, PF, C : oui (4 quarts + prolongation).
- Quarts-temps par joueur : 3 pour Baron, Boyer, Leclerc, Bourdon, Bernard, Legrand ; 2 pour Gimenez ; 0 pour les autres. Aucun au-delà de 3 (36 min). Total 240 min.
- `height_eff` ≥ 95 partout : Baron PG 100 ; Boyer SG 100, SF 99,2, PG 100 ; Leclerc SG 100, SF 98,4 ; Bourdon SF 98,4, SG 100 ; Gimenez PF 98,8, SF 100 ; Legrand PF 100, C 100 ; Bernard C 100 ; prolongation : Richard PG, Bonnet SG, Lefebvre PF, Fournier C 100.
- `fit_with_form` (forme 5 à 9) : Baron PG 45,1 ; Boyer SG 48,6, SF 47,3, PG 49,5 ; Leclerc SG 43,0, SF 41,9 ; Bourdon SF 52,2, SG 53,2 ; Gimenez PF 65,7 ; Legrand PF 52,2, C 52,2 ; Bernard C 51,3. Écart avec le meilleur au poste accepté : amical, but = expérience des jeunes.
- Fatigue au coup d'envoi de la ligue du 02/12 19:45 (relevé du 30/11 − (0,5 + 10 %) par nuit, + amical du 01/12 lu dans `gold.bv_saisie_joueurs` + gain de cet amical : minutes × 0,019 × 1,00 × (1,5 − 0,008 × endurance)) : Richard 19,9 ; Fournier 20,4 ; Lefebvre 20,7 ; Bonnet 21,2 (aucune minute retirée, 20 à 22 : règle du 25/11) ; Gimenez 23,2 (22,7 sans cet amical : écart 0,5, l'amical ne change pas la décision) ; Legrand 11,5 ; Bernard 16,6 ; Boyer 13,0 ; Bourdon 7,9 ; Baron 3,0 ; Leclerc 2,7. Gain de l'amical par joueur : 0,5 à 0,84 (≈ 1/10 d'un match de ligue). Gimenez > 22 : à ne pas aligner dans le cinq de départ de la ligue (il y joue 12 min dans le plan lu) ; à signaler au brief ligue.
- Aucun joueur blessé ni en vente dans le plan (Lecomte, en vente, absent de l'effectif).

**Juniors d'académie : chiffrage** (règle du 27/11). Amical : pas de bonus homegrown ; expérience au dixième [M§5.4]. Dans le plan de ligue du 02/12 (`gold.bv_saisie_joueurs`) Baron et Leclerc = 0 min, Bourdon et Bernard 24. Une minute de ligue = 200 (plafond 40 000/semaine [M§10.1.3]) : un quart de 12 min = 2 400. Coût en PS au poste pour Baron au PG : 45,1 contre 56,4 pour Richard (−11,3). À arbitrer dans le brief ligue, pas ici.

**Focus défensif** : les 11 joueurs adverses sont connus de nom et de poste (`gold.bv_saisie_adversaires`, export du 30/11 19:32), mais aucune stat, part de tirs ni 2P/3P (`gold.bv_match_opp_focus` : requête en timeout, brief du 30/11 : « aucun match passé en base »). Donc inconnu : focus neutre Normal (3) pour Herzog, Mizrahi, Katz, Shapira, Bar, Fernández, Zohar, Patel, Rahman, Al-Dossary, Tan ; aucun Give up ni Intense. Export à faire : la page du match une fois sauvegardé, puis après le match pour les parts de tirs.

**Plan B** : si un joueur est absent à la saisie : Baron ↔ Boyer (PG), Bernard ↔ Legrand (C), Gimenez ↔ Lefebvre (PF, 0 min aujourd'hui) ; Richard et Bonnet restent à 0.

**Forme de la fiche** : 46 lignes avant « --- » contre 40 permis : le tableau adversaires ligne par adversaire (11) demandé par la demande du jour impose ce dépassement ; le contrôle `controle_forme_fiche` le signalera.

**Replan ligue (C-182, lu en fin de passage)** : Gimenez passe à 0 min en ligue (fatigue 22,7 > 22) ; Legrand y joue 36 (SF), Boyer 12, Richard, Bonnet, Lefebvre, Fournier 36. Fatigue estimée Legrand 11,5 et Boyer 13,0 après cet amical : zone verte, rien à changer ici ; Gimenez à 24 min d'amical n'a plus d'enjeu ligue (gain 0,49).

**Nouveau conseil** : C-183 ajouté à `outputs/basketvibe/learnings.md`.

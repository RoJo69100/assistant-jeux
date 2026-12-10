# Brief Académie BasketVibe — 2026-12-04 (10:43 Paris)

Export lu : rapport du 03/12 08:00 UTC (`gold.bv_academy_prospects`, 3 prospects, fourchettes de 20 seulement : aucun test fait en base). L'utilisateur peut avoir agi depuis. Chat : `gold.bv_academy_chat` lu depuis le 26/11, rien sur ces 3 prospects (dernier message 01/12 #engine, hors sujet). Brief amont : aucun lu (non demandé).

## Décision (aujourd'hui)
- **Tester les 3 (75 000)** : un High se signe (règle utilisateur 26/11), donc chaque test peut changer la décision. Solde 2 000 373 (`gold.bv_finance_health`) : 75 000 = 3,7 %, solde positif [M§4.2].
- **Investissement : garder 100 000/sem.**, déjà saisi, ne pas y toucher. Prochain rapport jeudi 10/12 (`silver.bv_academy_weekly`).
- Signature : un seul prospect par rapport. Jauge ÷ 2 = coût affiché, pas un motif de refus.

## Verdict par prospect
| prospect | potentiel | progression | trou comblé | verdict : tester, signer, ignorer ou attendre |
|---|---|---|---|---|
| Édouard Aubert (PG, 17 ans, 183 cm) | inconnu ; P(High) ≈ 13 % à la jauge 61 (`gold.bv_academy_potential_odds`) | P8 : +12 / +6 par saison à 16 ans (principale/secondaire) ; à 17 ans un peu moins [M§8.3] ; projection 2 saisons ≈ +24 principale, +12 secondaire | PG, poste le plus faible des 3 (ps_avg 50,5 ; Baron 45,6 plus faible titulaire de PG). Meilleur TSP 221–381 (milieu PS 37,6), passe/dribble/3p/rebond 30–50. Taille 183 : efficacité PG 100 % [M§6.2.1] | **TESTER** ; si High → SIGNER (priorité 1) |
| Raphaël Leroy (SF, 17 ans, 198 cm) | inconnu ; P(High) ≈ 13 % | idem ; rebond 30–50, athlétisme 30–50 (clés SF 10/15) ; 2 points 16–36 faible | SF : Gimenez 60,5 et Bourdon 52,5 déjà là (`gold.bv_roster_now`), profondeur 2 ; apport faible. TSP 203–363 (PS 35,3) | **TESTER** ; si High → SIGNER seulement si Aubert n'est pas High |
| Malik Masson (SF, 16 ans, 192 cm) | inconnu ; P(High) ≈ 13 % | +12 / +6 par saison à 16 ans si P8 : plus de marge d'âge | SF déjà couvert (Gimenez, Bourdon). Plus faible TSP 183–343 (PS 32,6), 2 points 13–33, endurance 16–36 | **TESTER** ; si High → SIGNER seulement sans High PG ni Leroy ; Solid/Decent : IGNORER |

## Règle de signature (utilisateur 26/11, `docs/regles-utilisateur.md`)
- High → signer ; plusieurs High : celui qui a le plus de clés du poste en haut de fourchette, au poste le plus faible → Aubert, puis Leroy, puis Masson.
- Solid/Decent : seulement sans High et avec clés hors norme (haut de fourchette ≥ 55). Les fourchettes de 20 culminent à 50 : aucune ne l'atteint avant test ; un test ne donne que des tranches de 10, donc à vérifier au résultat.
- Comparaison à faire sur la projection à 2 saisons (16 entraînements, P8 ou P10), jamais sur le PS du jour. Aubert PG P8 : PS du jour 37,6 (+≈5 au PS en 2 saisons, ordre de grandeur) contre Oscar Richard 57 et Baron 45,6 : le PS du jour ne décide pas, le potentiel oui.

## Faits
- Jauge : 61 (semaine du 30/11), 48 la semaine précédente après la signature de Bourdon (`silver.bv_academy_weekly`) ; jauge exacte au moment du rapport du 03/12 non relevée (page Académie du jour à exporter si besoin).
- À 61 : P(Low/Decent/High) = 12,0 / 74,9 / 13,0 %, potentiel attendu 5,5 (`gold.bv_academy_potential_odds`). P(au moins un High sur 3) ≈ 34 % (calcul : 1 − 0,87³).
- Besoin par poste (`gold.bv_position_summary`) : PG depth 3, ps_avg 50,5 ; SG 2 / 47,9 (aucun prospect SG ce jeudi) ; SF 2 / 56,5 ; PF 2 / 56,8 ; C 2 / 51,1.
- Si on signe après le test : jauge ÷ 2 ≈ 30 ; avec 100 000/sem. : 46,3 / 59,4 / 70,2 / 78,9 / 86,3 / 92,1 en 6 semaines (`gold.bv_academy_gauge_projection`, après signature). Sans signature : 71,5 / 80,0 / 87,3 / 92,8 / 96,3 / 98,5.
- Hypothèse de la projection : celle de `sql/gold/010_bv_academy.sql` (même courbe depuis toute jauge), non relue ici.

## Règles
- Test 25 000 par prospect, une fois par rapport, fourchette de 10 + Low/Decent/High [M§4.2, skill académie réf. 06].
- Signer divise la jauge par ~2 [M§4.2, réf. 03]. Potentiel multiplie la gain hebdo [M§8.3, skill entraînement].
- Taille de recrutement et croissance jusqu'à 22 ans [M§5.2].

## Avis (confiance moyenne)
- Tester les 3 : 34 % de chance d'un High signable. Ce qui prouverait que j'avais tort : trois Decent/Low (75 000 sans signature) ; coût accepté, 3,7 % du solde.
- Pas d'avis des amis contraire trouvé dans le chat sur ces prospects.
- Somme au-dessus de 250 000 : aucune ; aucun achat, aucune vente, aucune enchère. Je propose, l'utilisateur exécute.
- Après les tests : exporter la page Académie pour trancher la signature.

## Investissement
| Jauge | Investissement/sem. | Projection | Décision |
|---|---|---|---|
| 61 (30/11) | 100 000 | sans signature 71,5 → 98,5 en 6 semaines ; après signature 46,3 → 92,1 | GARDER 100 000, à sauvegarder avant jeudi 10/12 09:00 (déjà en vigueur) |

## Correctif du 10/12 — jauge après signature (une seule mesure)
- Le jeu affiche 61 % → 24 % pour la signature de Malik Masson (capture de l'utilisateur du 09/12) : facteur × 24/61 (0,39), pas ÷ 2 [M§4.2]. Une seule mesure, à confirmer à la prochaine signature.
- `gold.bv_academy_gauge_projection` corrigée (sql/gold/095_bv_academy_signature_observee.sql, test pipelines/test_academie_signature.py).
- Les lignes « jauge ÷ 2 ≈ 30 ; 46,3 / 59,4 / 70,2 / 78,9 / 86,3 / 92,1 » ci-dessus sont fausses. Depuis 24 à 100 000/sem. : 40,5 / 54,8 / 66,4 / 75,9 / 83,6 / 90,2 / 94,7 / 97,5 en 8 semaines (même courbe, requête du 10/12) : 90 % atteint la 6e semaine dans les deux calculs, 4 à 6 points plus bas avant.
- Base au 10/12 08:18 UTC : jauge 72 (`silver.bv_academy_weekly`, semaine du 07/12), pas 24 ; Masson absent de `gold.bv_roster_now`. La signature n'apparaît pas en base : inconnu si elle a été confirmée. Après une signature depuis 72 : 28,3 puis 44,3 / 57,9 / 68,9 / 77,9 / 85,4 / 91,4 (vue corrigée).

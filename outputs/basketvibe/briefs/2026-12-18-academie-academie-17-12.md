# Brief académie — 2026-12-18 (rapport du 17/12, export lu : scout_report_at 2026-12-17 08:00 UTC = 09:00 Paris)

## Décision (en tête)
- **Tester Aurélien Rousseau (SG, 16) et Ismaël Roussel (PF, 16) : 2 × 25 000 = 50 000** (solde 2 215 611, `gold.bv_finance_health`). Aucune somme > 250 000 : pas de « police requise ».
- **Ignorer Naël Klein (PG, 17), non testé.** Un seul prospect sera signé, et seulement si un test sort High.
- **Investissement : garder 100 000/sem.** Jauge 81 % (`silver.bv_academy_weekly`, semaine du 14/12). Prochain rapport 24/12 : réglage à laisser tel quel avant jeudi 09:00 [M§4.2].
- Rien n'est acheté ni signé sans ton accord (règle 2).

## Verdict par prospect
| prospect | potentiel | progression | trou comblé | verdict |
|---|---|---|---|---|
| Aurélien Rousseau (SG, 16, 182 cm, TSP 270–430) | inconnu ; P(High) 22,3 % à la jauge 81 (`gold.bv_academy_potential_odds`) | clés SG (2 pts, 3 pts) 35–55 chacune ; à 16 ans, +12/+24 sur la compétence principale en 1/2 saisons si P8, +18/+36 si P10 [M§8.3] | SG = poste le plus faible : 2 joueurs (Bonnet 26 ans PS 52,6 ; Leclerc 17 ans PS 44,1), `gold.bv_position_summary` | **tester** |
| Ismaël Roussel (PF, 16, 198 cm, TSP 271–431) | inconnu ; P(High) 22,3 % | clés PF : rebond 40–60, défense 36–56, 2 pts 33–53 ; même courbe de gain | PF : 2 joueurs seulement ; Lefebvre a 29 ans (0 gain dès 30 ans, [M§8.2]), Legrand PS 50,4 | **tester** |
| Naël Klein (PG, 17, 185 cm, TSP 311–471) | inconnu ; P(High) 22,3 % | clés PG (passing 33–53, ball handling 33–53) hors norme basse ; ses points forts (2 pts 45–65, rebond 45–65, athlétisme 42–62) ne sont pas ceux d'un meneur | PG déjà à 3 (Richard 57,4, Boyer 49,5, Baron 46,3) ; moins de marge à 17 ans | **ignorer** |

## Faits (vues citées)
- `gold.bv_academy_prospects` (17/12) : voir tableau ; fourchettes de 20 points. Rousseau 2 pts 35–55, 3 pts 35–55, passing 40–60, ball handling 40–60, PS 44,4. Roussel rebond 40–60, défense 36–56, PS 44,6. Klein PS 48,3, 2 pts 45–65.
- `gold.bv_roster_now` : Bonnet SG 2 pts 78, 3 pts 72 ; Lefebvre PF 2 pts 75, rebond 73,9 (29 ans) ; Legrand PF 2 pts 65, rebond 61,5 ; Richard PG passing 70,2, ball handling 77,7.
- `gold.bv_academy_potential_odds` à 81 : Low 5,0 / Decent 72,7 / High 22,3 % ; à 90 : High 27,3 % ; à 100 : 43,9 %.
- Avis des amis : `gold.bv_academy_chat` ne contient rien depuis le 01/12 (dernier message #academy 30/11, tactique et prix de vente). Pas d'avis, donc pas d'avis contraire. Aucun message Discord collé dans la demande.

## Règles
- Test : 25 000 par prospect, une fois par rapport ; résultat = fourchette de 10 points + Low / Decent / High [M§4.2] (skill académie, `06-tests`).
- Signature (utilisateur 26/11) : un High se signe ; plusieurs High → celui qui a le plus de clés en haut de fourchette, au poste le plus faible. Solid/Decent seulement sans High et clés ≥ 55. Jamais d'ignorer un High pour le PS du jour ni pour la jauge.
- Test seulement si le résultat peut changer la décision : c'est le cas ici (un High se signerait), d'où deux tests. Klein n'est pas testé : ses clés de meneur plafonnent à 53, donc même un Decent ne passerait pas le critère ≥ 55, et son poste est le mieux garni.
- Un seul prospect signé par rapport.

## Projection à 2 saisons (16 entraînements, compétence principale)
Ordre de grandeur, milieu de fourchette + gains [M§8.3] (16 ans : principale 12 par saison à P8, 18 à P10 ; ralentissement au-dessus de 70 non appliqué, donc plafond optimiste) :
- Rousseau, 2 pts (milieu 45) : ≈ 69 à P8, ≈ 81 à P10. À comparer à Bonnet 78 aujourd'hui (26 ans).
- Roussel, rebond (milieu 50) : ≈ 74 à P8, ≈ 86 à P10. À comparer à Lefebvre 73,9 (29 ans, déclin dès 31) et Legrand 61,5.
- Confiance : moyenne à basse (fourchettes de 20 points, potentiel inconnu, ralentissement >70 ignoré). Un test Decent (P4–7) donnerait seulement 8–12 par saison : pas de signature sauf clés ≥ 55.

## Coût d'une signature (à afficher, pas un motif de refus)
Jauge 81 → ≈ 32 (× 24/61, une seule mesure ; le manuel dit ÷ 2 soit ≈ 40), `gold.bv_academy_gauge_projection`. Remontée à 100 000/sem. : ≈ 71 en 3 semaines, ≈ 87 en 5, ≈ 98 en 8 (scénario « après une signature »). Sans signature : 88 à 1 semaine, 93 à 2, 100 à 6.

## Investissement
Garder 100 000/sem. : coût 8 semaines = 800 000 ; la jauge atteint ≈ 90 % en 2 semaines (93,4 à la semaine 2). Effet : High 22 % → 27 % à 90 %, 44 % à 100 %. Réglage déjà à 100 000 : rien à modifier aujourd'hui ; ne le baisse pas avant le rapport du 24/12.

## Ce que prouverait que j'ai tort
Deux tests sans High : 50 000 perdus ; dans ce cas ignorer les deux et laisser monter la jauge. Si un test sort High, signer le meilleur (cf. règle) et afficher la jauge divisée.

## À faire aujourd'hui
1. Envoyer Rousseau et Roussel aux tests (25 000 chacun). 2. Coller ici les deux résultats (fourchettes de 10 points + catégorie) : le verdict de signature sera donné sur cette base. 3. Laisser l'investissement à 100 000.

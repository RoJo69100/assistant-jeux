# Brief académie — 2026-12-11 (rapport du 10/12, export lu : scout_report_at 2026-12-10 08:00 UTC = 09:00 Paris)

## Décision (en tête)
| Prospect | Verdict |
|---|---|
| Kevin Laurent (PG, 17 ans, testé Decent) | **Ignorer** : pas de High ; clés PG hors norme absentes (voir ci-dessous) |
| Grégoire Lacroix (PG, 17), Benoît Hubert (SF, 16) | Non testés : ignorer, rien ne justifie 25 000 (un seul prospect par rapport, règle utilisateur : on signe pour le potentiel) |
| Investissement | **Garder 100 000/sem.** (jauge 72 le 07/12, 61 le 30/11). Prochain rapport 17/12 : sauvegarder avant jeudi 09:00 [M§4.2]. Aucune action d'achat/vente. |

## Faits
- `gold.bv_academy_prospects` / `silver.bv_academy_candidates` (10/12) : Laurent PG 181 cm, TSP 255–415, PS estimé 41,4. Fourchettes de 20 points (pas celles du test) : 2 pts 42–62, défense 38–58, passing 30–50, ball handling 24–44, rebond 35–55.
- Le résultat du test (fourchettes de 10 points, catégorie Decent) n'est pas en base : catégorie prise de ta capture du 10/12. Si tu veux les fourchettes exactes, exporte la page testée.
- `silver.bv_academy_weekly` : jauge 72 %, 100 000 investis. `gold.bv_academy_potential_odds` à 72 : Low 7,8 / Decent 74,4 / High 17,9 % ; à 90 : High 27,3 % ; à 100 : 43,9 %.
- `gold.bv_roster_now` PG : Richard 25 ans PS 57,2 (passing 69, ball handling 78) ; Boyer 20 ans PS 49,2 ; Baron 17 ans PS 45,9 (passing 61). Profondeur PG 3, SG 2 (`gold.bv_position_summary`).

## Règle (utilisateur 26/11, `docs/regles-utilisateur.md`, carte académie)
Un Decent se signe seulement s'il n'y a aucun High et si ses compétences clés ont un haut de fourchette ≥ 55. Pour un PG, les clés sont passing et ball handling : Laurent plafonne à 50 et 44 (fourchettes de 20 points, le test ne peut que les resserrer). Critère non atteint. Ses points forts sont 2 pts et défense, pas le jeu de meneur.

## Coût d'une signature (non retenue)
Jauge divisée : 72 → environ 28 (× 24/61, une seule mesure), donc High à ≈ 8 % au lieu de 18 %. Ce coût est affiché ; ce n'est pas le motif du refus, le motif est le critère de la règle.

## Avis des amis
`gold.bv_academy_chat` depuis le 03/12 : rien sur ce rapport ; les messages du #academy (30/11) parlent de tactique et de prix de vente. Pas d'avis contraire.

## Avis et confiance
Ignorer et laisser monter la jauge vers 90 % (≈ 2 semaines à 100 000) : confiance moyenne, projection fondée sur l'hypothèse de `sql/gold/010_bv_academy.sql`. Preuve que j'aurais tort : un High à clés ≥ 55 apparaît au rapport du 17/12 avec une jauge qui a monté.

Conseil enregistré : C-197.

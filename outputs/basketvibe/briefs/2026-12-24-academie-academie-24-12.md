# Académie BasketVibe — rapport du 24/12 (09:00)

## Aujourd'hui 24/12
1. **Tester Léo Besson (25 000).** Un seul test.
2. Lire son potentiel, puis le jour même :
   - **High** : le signer ;
   - **Solid** (3 étoiles) avec une compétence clé à 55 ou plus en haut de fourchette : le signer (il n'y a pas d'autre High testé) ;
   - Low, ou Decent à 2 étoiles : ignorer.
3. Ne pas tester Allard ni Morin.
4. **Investissement : garder 100 000** (déjà réglé, rien à saisir ; prochaine limite le 31/12 avant 09:00).

Aucun achat, vente ni enchère. Aucune somme au-dessus de 250 000 à engager.

## Verdict par prospect
| prospect | potentiel | progression | trou comblé | verdict |
|---|---|---|---|---|
| Léo Besson (PG, 17 ans, 182 cm) | non testé ; High 26,2 % | PS 48,7 ; High : passe le filtre du code (chiffres à 2 et 4 saisons non affichés) | 3e PG jeune, au-dessus de Baron (46,7), sous Boyer (49,7) et Richard (57,6) | **tester** |
| Gaspard Allard (PF, 17 ans, 194 cm) | non testé ; High 26,2 % | PS 43,4 ; écarté par le code (chiffres non affichés) | aucun aujourd'hui : Legrand 50,7, Lefebvre 63,4 | **attendre** (ne pas tester) |
| Joachim Morin (PG, 16 ans, 181 cm) | non testé ; High 26,2 % | PS 37,6 ; écarté par le code (chiffres non affichés) | aucun : sous les trois PG | **attendre** (ne pas tester) |

## Faits
- Prospects (`gold.bv_academy_prospects`), 3 jeunes avec leurs fourchettes :

| compétence | Besson | Allard | Morin |
|---|---|---|---|
| 2 points | 44–64 | 34–54 | 15–35 |
| 3 points | 30–50 | 34–54 | 30–50 |
| Défense | 43–63 | 34–54 | 40–60 |
| Passe | 45–65 | 28–48 | 35–55 |
| Dribble | 32–52 | 34–54 | 23–43 |
| Rebond | 38–58 | 34–54 | 37–57 |
| Endurance | 42–62 | 34–54 | 25–45 |
| Athlétisme | 35–55 | 34–54 | 18–38 |
| Total (TSP) | 309–469 | 266–426 | 223–383 |

- Nos PG (`gold.bv_roster_now`), en 2 pts / 3 pts / défense / passe / dribble :

| joueur | âge | PS | compétences |
|---|---|---|---|
| Richard | 26 | 57,6 | 52 / 47 / 47 / 71 / 78 |
| Boyer | 21 | 49,7 | 51 / 48 / 46 / 56 / 61 |
| Baron | 18 | 46,7 | 43 / 47 / 48 / 61 / 46 |
| Besson (milieu de fourchette) | 17 | 48,7 | 54 / 40 / 53 / 55 / 42 |

- Compétences clés de Besson à 55 ou plus en haut de fourchette : 2 points (64), passe (65), défense (63). Son 2 points et sa défense (milieux) dépassent ceux de nos trois PG ; son 3 points et son dribble sont en dessous.
- Potentiel à 88 de jauge (`gold.bv_academy_potential_odds`) : Low 3,2 %, Decent 70,5 %, High 26,2 %.
- Finances (`gold.bv_finance_health`, 24/12) : solde 2 289 663. Résultat hebdomadaire estimé +190 070, académie comprise.
- Ventes de 16–17 ans (`gold.bv_market_price_ref`), à titre de valeur et non de plafond : PG médiane 481 250 (p25 27 500, p75 721 250, 10 ventes) ; PF médiane 409 999 (17 ventes).
- Salaire d'un prospect signé : inconnu.
- Chat (`gold.bv_academy_chat`) : aucun message daté du 24/12, donc pas d'avis d'ami sur ce rapport.

## Règles
- Test : 25 000, une fois par rapport ; il donne des fourchettes de 10 points et Low, Decent ou High [M§4.2, `06-tests.md`].
- Un seul prospect signé par rapport ; les deux autres disparaissent [M§4.2, `01-cycle-hebdomadaire.md`].
- Vos règles : un High se signe ; un prospect non testé n'est jamais « ignoré » ; âge maximum 17 ans ; test seulement s'il peut changer la décision.
- Taille : les trois sont dans la plage de leur poste (`outputs/basketvibe/aujourdhui-2026-12-24.md`).

## Ce que coûte une signature
- Jauge : 88 → environ 35 (ratio 24/61, une seule mesure) ; le manuel dit la moitié, soit 44.
- À 100 000 par semaine, elle repasse 90 % au 6e rapport. Sans signature, elle est à 93,3 dès le suivant (`gold.bv_academy_gauge_projection`).
- C'est un coût à connaître, pas un motif de refuser un High.
- La signature est irréversible et fait disparaître Allard et Morin.

## Investissement
- **Garder 100 000 par semaine**, soit 800 000 sur 8 semaines.
- Sans signature : 93,3 puis 96,6, 98,7, 99,9 et 100 au 5e rapport.
- Après signature, à 50 000 : 83,4 seulement au 8e rapport ; à 0, la jauge tombe à 0 au 7e.
- Hypothèse de `sql/gold/010_bv_academy.sql` : depuis une jauge quelconque, la semaine suivante suit la courbe du manuel partie de 0 %.

## Avis et limites
- **Tester Besson** : confiance moyenne. Le test ne tombera High qu'environ une fois sur quatre.
- Le plan affiche « tester » ou « ne pas tester », sans les PS à 2 et 4 saisons de ces trois prospects. Je ne les ai pas recalculés.
- Le motif exact qui écarte Allard et Morin n'est pas affiché non plus.
- J'aurai tort sur la signature si, après elle, Besson reste sous le 5e de notre cinq projeté (Lefebvre, 58,9 à 4 saisons) et sous 70 au sommet.
- La saison change bientôt : un junior peut prendre un an. La date vue en discussion (28/12) n'est pas une source officielle.
- Conseil suivi : C-223 (critère à écrire, le résultat d'un test n'est lisible dans aucune vue).

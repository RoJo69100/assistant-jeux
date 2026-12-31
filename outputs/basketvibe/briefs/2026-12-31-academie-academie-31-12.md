# Académie BasketVibe — rapport du 31/12 (09:00)

## Aujourd'hui 31/12
1. **Tester Édouard Leroy (25 000).** Un seul test.
2. Lire son potentiel, puis le jour même :
   - **High** : le signer ;
   - **Decent** : le signer seulement si ses compétences clés de meneur restent hors norme (haut de fourchette à 55 ou plus) ;
   - **Low** : ne pas signer.
3. Ne pas tester Quentin Masson ni Oscar Renaud.
4. **Investissement : garder 100 000** (déjà réglé, rien à saisir ; prochaine limite : jeudi 07/01 avant 09:00).

Aucun achat, vente ni enchère.

## Verdict par prospect
| prospect | potentiel | progression | trou comblé | verdict |
|---|---|---|---|---|
| Édouard Leroy (PG, 17 ans, 183 cm) | non testé ; High 29,4 % | PS estimé 51,6 ; High : passe le filtre du code (PS à 2 et 4 saisons non affichés) | meneur n°2 estimé : au-dessus de Boyer (49,9) et Baron (47,0), sous Richard (57,8) | **tester** |
| Quentin Masson (PF, 16 ans, 195 cm) | non testé ; High 29,4 % | PS estimé 44,9 ; écarté par le code (PS à 2 et 4 saisons non affichés) | aucun aujourd'hui : Legrand 51,0, Lefebvre 63,4 | **attendre** (ne pas tester) |
| Oscar Renaud (SF, 17 ans, 194 cm) | non testé ; High 29,4 % | PS estimé 45,0 ; écarté par le code (PS à 2 et 4 saisons non affichés) | aucun aujourd'hui : Bourdon 53,7, Gimenez 61,1 | **attendre** (ne pas tester) |

## Faits
Prospects (`gold.bv_academy_prospects`), fourchettes du rapport :

| compétence | Leroy | Masson | Renaud |
|---|---|---|---|
| 2 points | 42–62 | 31–51 | 27–47 |
| 3 points | 41–61 | 36–56 | 28–48 |
| Défense | 45–65 | 40–60 | 36–56 |
| Passe | 37–57 | 33–53 | 35–55 |
| Dribble | 39–59 | 32–52 | 35–55 |
| Rebond | 45–65 | 40–60 | 44–64 |
| Endurance | 45–65 | 30–50 | 45–65 |
| Athlétisme | 42–62 | 34–54 | 36–56 |
| Total (TSP) | 336–496 | 276–436 | 286–446 |

- Meneur : les cinq compétences au poids le plus fort (`gold.bv_ps_weight` : 2 points, 3 points, passe, dribble, défense) dépassent toutes 55 en haut de fourchette chez Leroy.
- Nos meneurs (`gold.bv_roster_now`, 27/12), en 2 pts / 3 pts / défense / passe / dribble :

| joueur | âge | PS | compétences |
|---|---|---|---|
| Richard | 26 | 57,8 | 52 / 47 / 48 / 72 / 78 |
| Boyer | 21 | 49,9 | 51 / 48 / 46 / 57 / 61 |
| Baron | 18 | 47,0 | 43 / 49 / 49 / 61 / 46 |
| Leroy (milieu de fourchette) | 17 | 51,6 | 52 / 51 / 55 / 47 / 49 |

- Potentiel à 93 de jauge (`gold.bv_academy_potential_odds`) : Low 2,2 %, Decent 68,4 %, High 29,4 %.
- Jauge (`silver.bv_academy_weekly`) : 93, investissement 100 000 sur 100 000 au plus, prochain rapport le 07/01.
- Finances (`gold.bv_finance_health`, 27/12) : solde 2 096 731, résultat hebdomadaire estimé +160 697, académie comprise.
- Ventes de meneurs de 16–17 ans (`gold.bv_market_price_ref`), à titre de valeur et non de plafond : médiane 695 000 (p25 342 500, p75 880 000, 9 ventes). Police requise avant tout engagement à ce niveau.
- Salaire d'un prospect signé : inconnu.
- Chat (`gold.bv_academy_chat`) : aucun message depuis le 24/12, donc pas d'avis d'ami sur ce rapport.
- Données : rapport généré le 31/12 à 09:00, lu à 11:23 ; heure de la capture non lue. Résultat d'un test : non lisible dans les vues autorisées. Si Leroy est déjà testé, passer à l'étape 2.

## Règles
- Test : 25 000, une fois par rapport ; fourchettes de 10 points et potentiel Low, Decent ou High [M§4.2, `06-tests.md`].
- Vos règles : un High se signe ; un Solid/Decent seulement sans High et avec des compétences clés hors norme ; un prospect non testé n'est jamais « ignoré » ; 17 ans au plus ; test seulement s'il peut changer la décision.
- Un seul prospect signé par rapport [M§4.2, `01-cycle-hebdomadaire.md`].

## Ce que coûte une signature
- Jauge : 93 → environ 37 (ratio 24/61, une seule mesure) ; le manuel dit la moitié, soit 46,5.
- À 100 000 par semaine, la projection après signature repasse 90 à la 6e semaine (93,9) (`gold.bv_academy_gauge_projection`). C'est un coût, pas un motif de refuser un High.
- La signature est irréversible et fait disparaître Masson et Renaud.
- Leroy serait le 4e meneur. La vente d'un meneur est à examiner à part ; rien n'est proposé ici.
- Ses minutes de ligue compteraient dans le bonus homegrown [M§10.1.3].

## Investissement
- **Garder 100 000 par semaine**, soit 800 000 sur 8 semaines (cumul au-dessus de 250 000 : police requise ; aujourd'hui rien de nouveau n'est engagé).
- Sans signature : 96,4 puis 98,6, 99,8 et 100 à la 4e semaine. La jauge est déjà au-dessus de 90.
- Après signature à 50 000 : 83,8 à la 8e semaine ; à 0 : jauge à 0 à la 8e semaine.
- Hypothèse de `sql/gold/010_bv_academy.sql` : depuis une jauge quelconque, la semaine suivante suit la courbe du manuel partie de 0 %.

## Avis et limites
- **Tester Leroy** : confiance moyenne. Le test donne High moins d'une fois sur trois.
- Les PS à 2 et 4 saisons et le motif exact qui écarte Masson et Renaud ne sont pas affichés par le plan ; je ne les ai pas recalculés.
- J'aurai tort sur la signature si, à la fin de la saison 3, Leroy est encore sous Boyer en PS.

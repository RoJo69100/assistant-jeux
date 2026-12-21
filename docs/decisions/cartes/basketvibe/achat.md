# Carte basketvibe — achat (enchère, joueur libre)

Sources lues : commit fa4743a (2026-10-31)

Écrite le 2026-10-31 (skills transferts, économie, entraînement ; vues gold du marché). Règles : A-4 (jamais d'enchère lancée sans accord), CLAUDE.md « capacité moins dépenses décidées », règle 20 (cibles nommées, marché de plus de 24 h = « exporte le marché »).

## Lignes de la liste couvertes
| Ligne | Texte court | Variable(s) |
|---|---|---|
| chose-a-faire.txt:20 | acheter un joueur ? | var. 8 |
| :36 | base « ce type vaut ce prix » | var. 5 |
| :37 | étudier le marché, acheter/revendre | var. 1-6 |
| :168 | beaucoup d'argent | var. 8 |

## Rendu (figé)
1. Si le dernier export du marché a plus de 6 h : première ligne « 🟥 URGENT · Export · exporte le marché » (`gold.bv_exports_state`).
2. `| Priorité | Cible | Poste | Âge | PS | Emplacement / fit | Gain vs notre n°2 | Prix actuel | Enchère max proposée | Salaire/sem. | Fin (Paris) | Finançable |`.
3. Une ligne par cible : pourquoi, et ce qui prouvera l'erreur. Rien n'est lancé sans l'accord de l'utilisateur.
4. (30/11, règle de l'utilisateur) Sous chaque cible au motif amélioration : `| Sort du cinq | Âge | Salaire/sem. | Prix attendu (n, p25–médiane) | Net après taxe 5 % | Effectif restant | Vente |` — la vente qui suit l'achat (variable 13), faite quand l'acheté est dans le Roster.

## Variables
| # | Variable | Où la lire | Check | Source du check | Dernière valeur |
|---|---|---|---|---|---|
| 1 | Candidats qui améliorent l'effectif | `select name, position, age, ps, best_slot, best_fit, my_best_fit, my_second_fit, gain_vs_my_second, enters_top8, est_weekly_salary, current_price, ends_paris from gold.bv_market_candidates order by gain_vs_my_second desc limit 10` | Gain réel = meilleur que notre n°2 à l'emplacement ; entre dans le top 8 (sinon TS inchangé) | [M§2.2] TS = 8 meilleurs | |
| 2 | Bonnes affaires (revente) — remplacé le 09/12 : décision et plafond = `etat_jour.decisions_achat` (règle « Un seul calcul du prix d'achat, lu partout », docs/regles-utilisateur.md) ; requête gardée pour l'historique | `select name, age, ps, price_now, ref_median, discount_pct, bid_ceiling_resale, resale_margin_median, ends_paris, ref_reliable from gold.bv_market_bargains where ref_reliable order by discount_pct desc limit 10` | Marge nette après taxe 5 % ; revente après 7 jours | skill transferts § Vendre [M§11.1] | |
| 3 | Âge et progression | `age` + `gold.bv_age_factor` | ≥ 30 ans : 0 progression ; ≥ 31 : déclin chaque dimanche | [M§8.5] | |
| 4 | Potentiel | test 25 000 (Low / Decent / High), une fois par club et par joueur | Potentiel 7 ≈ 8 en progression (×1,50 contre ×1,60) mais moins cher | [M§8.3] ; avis dcarra 2026-10-14 | |
| 5 | Prix de référence | `select age_band, position, n, p25, median, p75 from gold.bv_market_price_ref` ; `gold.bv_price_ref_ps` ; `gold.bv_transfer_history` | Plafond par motif (`etat_jour.motif_achat`) : amélioration du cinq = médiane de la référence (02/12) ; revente : enchère max = revente nette / 1,25, revente nette = p25 × 0,95 − 2 semaines de salaire (03/12, seuils fixés par Claude) ; jeune de 16 à 18 ans testé High = p75 des ventes comparables, repli sur la médiane (04/12) ; **sauf SG / SF PS 56-62 : bas des ventes des 7 derniers jours (L-028)** ; 3 étoiles de 16 ans : 3,5-4 M (avis) | connaissance 2026-10-29 ; skill transferts § Prix constatés | |
| 6 | Salaire | `est_weekly_salary` ; `gold.bv_salary_scale` | Salaire = moyenne des 8 compétences ; recalculé en fin de saison | [M§10.2] | |
| 7 | Règles d'enchère | skill transferts § Acheter | Enchère max automatique ; anti-snipe 3 min ; phase finale à l'aveugle ; somme des maximums ≤ solde | [M§11.3, §10.3] | |
| 8 | Argent disponible | `select balance, transfer_available, transfer_committed from gold.bv_finance_health` + `gold.bv_finance_s2_projection.investable_now_end_s1` − dépenses déjà décidées (`outputs/basketvibe/fait-*.md`) | Prix max > capacité restante = cible abandonnée | CLAUDE.md § Horizon | |
| 9 | Effectif après l'achat | `select count(*) from gold.bv_roster_now` | Minimum 8 disponibles ; marge actuelle à vérifier | [M§11.1] | |
| 11 | Prix faussés | — | Ne pas caler l'enchère max sur les ventes du 27/09 au 04/10 ni sur des ventes entre comptes suspects | Transferts truqués suspectés (60 k → 850 k), 5 comptes bannis le 08/10 ; connaissance § lecture des joueurs (avis, non vérifié) | |
| 12 | Agent libre | — | Potentiel entre 3 et 9 (jamais 1-2 ni 10) ; aucun joueur de 20-21 ans sur le marché | vachacz 2026-09-07, 2026-10-05 | |
| 13 | Vente qui suit l'achat | cinq réel après l'achat : `select player_id, name, slot, fit_with_form, rank_in_slot from gold.bv_slot_fit` ; sortant : `select name, age, ps, est_weekly_salary from gold.bv_sell_candidates` ; prix : case du poste dans `gold.bv_transfer_history` (n ≥ 3 ventes à au moins une enchère) | Remplaçant adulte (19 ans et plus) sorti du cinq = vendu (règle du 18/11) ; jeune 16-18 ans à fort potentiel gardé ; effectif ≥ 8 ; vente après l'arrivée de l'acheté ; police si prix attendu > 250 000 | `docs/regles-utilisateur.md` (18/11, 30/11) | 30/11 : Ulziisaikhan au C, Lefebvre au PF → Fournier (28 ans) sort |
| 14 | Page du joueur visé en base (ajouté 21/12 par la police) | `select id, source_url, captured_at from bronze.raw_pages where game='basketvibe' and source_url ~ '/players/<player_id>/(season-profile\|transfer-auction)' order by captured_at desc limit 3` ; `player_id` dans `silver.bv_transfer_auctions` | Aucune ligne = verdict « incomplet », « exporte la page du joueur » (potentiel `potential_bucket`, `auction.my_max_bid`) | CLAUDE.md / police 30/11 (Ulziisaikhan) | 21/12 : Hristov (31f53476-…) 0 ligne |
| 15 | Ventes comparables d'un poste | `select name, age, ps, fee, sold_on, is_resale, resale_net_margin from gold.bv_transfer_history where position=… and ps between … and age between …` (colonne `fee`, pas `bids`) | Prendre le bas, pas la médiane ; regarder `resale_net_margin` des reventes | L-028, L-029 | 21/12 PG PS 53-59, 22-28 ans : 380 000 à 1 200 123, 3 reventes Kieffer −92 500 et −203 500 |
| 10 | Avis des amis | connaissance § Transferts / finances / académie, § Finances / transferts / personnel | — | connaissance | |

## Checks appris
| L-nnn | Check | Ajouté le | Résultat depuis | Statut (base) |
| --- | --- | --- | --- | --- |
| L-028 | SG / SF PS 56-62 : enchère max = bas de la fourchette des ventes des 7 derniers jours (750 000 et plus, `gold.bv_transfer_history`) si finançable, sinon ne pas enchérir ; la médiane `gold.bv_market_price_ref` sous-estime le prix final | 2026-11-02 | actif (2 échecs : C-108, C-109) | hypothèse |

| L-029 | (remplacé le 09/12 : décision et plafond = `etat_jour.decisions_achat` (règle « Un seul calcul du prix d'achat, lu partout », docs/regles-utilisateur.md) ; revente du 03/12) Achat-revente : le plafond `bid_ceiling_resale` venait de la bande `gold.bv_price_ref_ps` (p25 large) ; le recouper avec les ventes réelles du même poste, PS ±2 et âge ±3 sur 14 jours (`gold.bv_transfer_history`, colonne `fee`) ; prendre le plus bas, et ≤ `capacite_invest` (E8). Police 2026-11-07 : PG PS 50-52, plafonds 485 k/303 k contre médiane réelle ~250 k | 2026-11-07 | à mesurer (enchères Grauds, Aquino) | hypothèse |

## Historique des changements de checks
| Date | Check | Avant → après | Pourquoi |
|---|---|---|---|
| 2026-10-31 | Prix des 16 ans | 3,5-4 M (avis) → un bon 16 ans = 3 à 4 M fin octobre, 7,5 M cité sans nom le 31/10 | dixi2499, montabelas, nathanr_32176 (avis) ; à comparer à `gold.bv_market_price_known` |
| 2026-10-31 | 2 étoiles | — → bon marché depuis que le test à 25 000 est ouvert à tous | #italia 2026-10 (avis) |
| 2026-10-31 | Taxe | 5 % → 5 % confirmé par un virement réel (1 010,0 k → 959,5 k) | heldermoreno 2026-10-03 |
| 2026-10-31 | Jeune « High » vendu | cible 3 étoiles à 3,5-4 M (avis) → potentiel moyen tant que 4-5 semaines d'entraînement ne l'ont pas prouvé | Dev 2026-08-13 cité par carlomtlopes 2026-10-07 (seconde main) |
| 2026-11-02 | Enchère max SG / SF PS 56-62 | médiane de `bv_market_price_ref` → bas de la fourchette des ventes des 7 derniers jours (750 000+) | L-028 : Fuchs fini à 1 010 000 pour un max de 300 000, Abbasi à 760 000+ pour 520 000 |

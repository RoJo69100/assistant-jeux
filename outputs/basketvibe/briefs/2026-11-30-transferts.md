# Transferts — lundi 30/11/2026 (Paris 12:04) — BasketVibe

Exports : Marché 0 h, Finances 0 h, Équipe 0 h (`gold.exports_state`) ; « Mes enchères » 68 h : à refaire (aucune vente ni enchère à nous ouverte en base, `core.market_listing` `is_mine` : 0 ligne). Aucune action n'est faite sans accord écrit.

## Fiche de saisie (aujourd'hui seulement)
| Priorité | Action | Montant | Fin |
|---|---|---|---|
| 🟧 IMPORTANT | Vente : aucune. Boyer et Baron restent. | — | — |
| 🟩 SUIVI | Ne pas enchérir sur Dorj Ulziisaikhan (C-179, décision du 30/11 21:22 : +2,6 sur un seul poste pour 880 000, police partielle) | — | 01/12 18:02 |
| 🟩 SUIVI | Soro, Ilyasov, Aas, Knutsen, Yameogo : ne pas enchérir (raisons plus bas) | — | — |

## 1. Vente : verdict = ne rien vendre
Faits (`gold.bv_sell_candidates`, `gold.bv_slot_fit`, `gold.bv_potential_estimate`, `gold.roster_bilan`) :
| | Boyer | Baron |
|---|---|---|
| Âge, note | 20 ans, 48,7 | 17 ans, 45,2 |
| Min/match ligue (4 derniers) | 27,0 | 0,0 |
| Salaire/sem. | 19 361 | 17 135 |
| Fit PG (`bv_slot_fit`) | 49,0 (rang 6) | 45,6 (rang 8, 181 cm) |
| Potentiel estimé | 5, confiance moyenne (âge interpolé) | 8, confiance élevée (gain 1,6/sem. au 29/11) |
| Test Low/Decent/High en base | aucun | aucun (estimation par entraînement, pas un test) |
| Tendance | progression (51,2 → 52,8) | progression (48,9 → 51,5) |

- Prix attendu, case ≤21 ans / palier 45 (table du jour) : n = 76, p25 542 500, médiane 1 010 000, p75 2 230 451 ; net vendeur 95 % = 959 500 à la médiane. Comparables PG ≤21 ans PS 44-49 vendus (`gold.bv_transfer_history`, n = 8) : de 225 000 à 6 050 182 ; PG 20 ans 47-48 : 225 000, 271 000, 1 000 000 (Boyer) ; PG 17 ans 46,6-46,7 : 2 807 820 et 3 000 000, mais 955 500 à 44,1 (Baron, 45,2, entre les deux : fourchette très large).
- Règles : vente = enchère d'environ 2 jours, non annulable, le vendeur touche 95 %, 9 joueurs disponibles avant de vendre (nous 12) [M§11.1, skill transferts, 01-vendre]. Règle de l'utilisateur du 18/11 (`docs/regles-utilisateur.md`) : titulaires de tout âge, chaque remplaçant est un jeune de 16-18 ans à fort potentiel.
- Baron : 17 ans, potentiel estimé 8 : c'est le remplaçant jeune voulu par la règle. Le garder. Salaire libéré 17 135/sem. : trop petit face à un joueur qui peut valoir 1 à 3 M plus tard.
- Boyer : 20 ans, hors règle jeune, potentiel 5 : le vendre serait défendable, mais il joue 27 min/match de ligue et le seul remplaçant PG est Baron (fit −3,4, 0 min). Gain de la vente : 959 500 net (médiane) qui n'arrive qu'à la fin de l'enchère (~2 jours), donc rien à financer aujourd'hui. Salaire libéré 19 361/sem.
- Montage « vendre pour financer Soro » : impossible. Soro finit aujourd'hui 21:08, l'argent d'une vente mise en vente aujourd'hui arrive vers le 02/12. Calcul : capacité 1 015 413 (`gold.finance_health` : solde 1 832 273 − réserve 816 860) ; Soro est à 1 113 525 avec 7 enchères, la prochaine enchère valide est ≥ 1 169 000 (palier 5 % au-delà d'un million [M§11.3]) ; manque ≈ 154 000 avant même la surenchère.
- Confiance : moyenne. Ce qui prouverait que j'ai tort : Baron toujours à 0 min en ligue et gain d'entraînement < 1 par semaine dans 3 semaines (alors le vendre ≥ 1 000 000) ; Boyer qui passe sous 15 min/match.

## 2. Achats (au plus 3) — capacité 1 015 413, dépenses décidées aujourd'hui : 0 (`fait-2026-11-30.md` absent)
| # | Nom | Poste, âge | Note | Gain pour le cinq | Prix actuel | Plafond conseillé | Fin (Paris) |
|---|---|---|---|---|---|---|---|
| 1 | Dorj Ulziisaikhan | C, 25 | 55,5 | +2,6 | 500 000 (0 enchère) | 880 000 | 01/12 18:02 |

Motif : amélioration. Le cinq de Q1/Q4 du brief Tactique est Fournier (PF, fit 52,8) et Lefebvre (C, fit 63,3). Ulziisaikhan en C (fit 55,4, `gold.bv_market_candidates`), Lefebvre en PF (fit PF 63,3, `gold.bv_slot_fit`) : 55,4 − 52,8 = +2,6 point d'ajustement (seuil 1,0, `offres.gain_ajustement_min`). Salaire estimé 25 400/sem. Coût total au plafond : 880 000 + 25 400 = 905 400.
- Base du plafond : ventes C 24-29 ans PS 53-57 des 14 derniers jours (`gold.bv_transfer_history`, n = 14) : de 540 000 à 3 125 588, médiane ≈ 1 035 000, p25 ≈ 880 000 ; règle L-028 : plafond = bas de la fourchette récente, la médiane sous-estime le prix final. Revente de repli à 0,95 × p25 = 836 000 : perte ≈ 70 000 + salaire si l'achat déçoit (revente permise après 7 jours ; libération sans indemnité aussi).
- Finançable : 880 000 ≤ 1 015 413 (reste 135 413). La somme des maximums en tête bloque l'argent [M§10.3] : un second plafond ne tient pas (voir 3).
- Confiance : faible à moyenne (2 ventes sur 14 sous 750 000, risque de perdre l'enchère). Ce qui prouverait que j'ai tort : prix final > 880 000 (perdu, pas de regret) ; ou, acheté, éval/min inférieur à Fournier après 3 matchs de ligue.
- Police : requise (880 000 > 250 000).

## 3. Cibles écartées, avec le chiffre
| Nom | Poste, âge, note | Prix actuel, fin | Raison |
|---|---|---|---|
| Aboubacar Soro | PF, 26, 61,6 | 1 113 525, 30/11 21:08 | Meilleur gain (+7,8 dans le plan ; +8,6 contre Fournier à la main), mais 1 113 525 > capacité 1 015 413 : abandonné. Comparables PF 61 : 2 000 000, 3 102 660, 4 410 000 : il finirait bien au-dessus. Aucune vente ne finance avant 21:08. |
| Victor Aas | SF, 28, 61,7 | 490 000, 30/11 21:41 | Gain pour le cinq +0,7 (< 1,0) : pas une amélioration. Seul motif possible : revente (étiquette « revente »). Plafond revente = (p25 1 113 525 × 0,95 − 30 500) / 1,25 ≈ 820 000 (SF/SG 26-30 ans PS 59-63, n = 9, 1 000 000 à 3 038 767, médiane 1 643 378) ; marge nette ≈ +207 000 au p25, +710 000 à la médiane. Pas compatible avec Ulziisaikhan : 880 000 + 820 000 = 1 700 000 > 1 015 413. Option de remplacement si tu refuses le n°1 : max 820 000, police requise, revente possible après 7 jours seulement. |
| Kuanish Ilyasov | SF, 26, 61,0 | 875 495 (6 enchères), 30/11 21:10 | Gain +0,3 : pas d'amélioration ; déjà à 875 495, au-dessus du plafond de revente prudent. |
| Jakob Knutsen | PG, 27, 57,8 | 730 000, 30/11 21:41 | Gain +0,3 sur Richard (PG 57,0). Revente : plafond (1 010 000 × 0,95 − 27 500) / 1,25 ≈ 745 600 contre 730 000 : marge nette ≈ +200 000 au mieux, effacée à la première surenchère. |
| Zakaria Yameogo | PG, 25, 57,0 | 976 187, 30/11 17:41 | Gain −0,7. Comparables PG 25 ans PS 57,2 : 975 000 et 1 010 000 : aucune marge de revente. |
| Dramane Sana, Bronowski | PF 62,2 (+2,3) ; C 55,6 (+1,9) | 1 060 500 ; 999 999 | Prochaine enchère valide > capacité 1 015 413 : abandonnés. |
Jeune 16-18 ans : aucun candidat (aucun test High en base, aucun achat de jeune proposé).

## 4. Résumé des montants > 250 000 (police)
- Ulziisaikhan, max 880 000 (recommandé).
- Aas, max 820 000 (alternative exclusive au n°1).
- Pas de police pour les ventes : aucune vente proposée.

## Sources
Vues : `gold.bv_sell_candidates`, `gold.bv_slot_fit`, `gold.bv_potential_estimate`, `gold.bv_market_candidates`, `gold.bv_market_bargains`, `gold.bv_transfer_history`, `gold.finance_health`, `gold.roster_bilan`, `gold.exports_state`, `core.market_listing`. Règles : skills basketvibe-transferts (01-vendre, 02-acheter), basketvibe-economie (04-blocage), `docs/regles-utilisateur.md` (18/11, 25/11), `docs/attentes/jeux/basketvibe.yaml` `offres`. Limite : `etat_jour.motif_achat` non relancé ici (seulement `sql.py` autorisé) ; gains recalculés à la main depuis `bv_slot_fit`. Conseil enregistré : C-176.

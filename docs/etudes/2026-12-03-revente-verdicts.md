# Revente sur la vraie base — verdicts du 03/12/2026 (Baran, Al-Zoubi, Pozo)

Lecture seule, connecteur Supabase, 03/12 12:45–13:00 (Paris). `select 1` : < 1 s.

## 1.1 Requêtes de `REQUETES` (pipelines/etat_jour.py) sur la vraie base
| requête | résultat | lignes |
|---|---|---|
| prix_cases_revente | OK (aucune colonne inconnue, < 60 s) | 103 cases |
| revente_stock | OK | 0 |
| reventes_recentes | OK (`is_resale` existe dans gold.bv_transfer_history) | 0 |

Aucune correction de requête nécessaire. Arrêt automatique : **inactif** (0 revente connue < 5, `arret_revente` → None).

## 1.2 Données et verdicts
Dernier export du Marché (gold.bv_exports_state) : **02/12 23:27:52** (12 h à 11:45, 13 h à 12:55) : au-delà du seuil de 6 h.
Cet export ne contient que 20 annonces, toutes terminées avant 03/12 08:50 : `annonces_actives` (gold.bv_market_candidates,
fenêtre de 2 h autour du dernier export) ne renvoie **aucune** des trois annonces. Leur dernier relevé est l'export du
**02/12 20:52** (silver.bv_transfer_auctions / core.market_listing) ; salaire = même interpolation que gold.bv_market_candidates
(gold.bv_salary_scale sur la moyenne des 8 compétences). Capacité : 1 675 393 (gold.finance_health, au 02/12).

`candidat_revente` (code, sans modification) appliqué à ces lignes :

| | Baran | Al-Zoubi | Pozo |
|---|---|---|---|
| case | SG, palier 55, 26-29 | PG, palier 55, 22-25 | SF, palier 55, 26-29 |
| ventes 30 j (≥ 10) | 13 | 10 | 13 |
| p25 | 860 000 | 983 750 | 710 000 |
| médiane | 1 010 000 | 1 010 000 | 888 888 |
| prix (relevé 02/12 20:52) | 155 000 (2 enchères) | 410 000 (7 enchères) | 400 000 (0 enchère) |
| salaire estimé | 26 000 | 25 900 | 29 100 |
| revente nette (p25 × 0,95 − 2 sem.) | 765 000 | 882 762 | 616 300 |
| enchère max (nette / 1,25) | 612 000 | 706 210 | 493 040 |
| marge à l'enchère max (≥ 100 000) | 153 000 | 176 552 | 123 260 |
| candidat_revente | passe | passe | passe |
| fin | 03/12 15:38 | 03/12 14:44 | 04/12 16:52 |
| **choisir_revente** | non retenu : 1 nouvelle par jour, marge plus faible | **retenu**, max borné au budget de revente 418 848 (25 % × capacité, stock 0) | non retenu : 1 par jour |

Ligne exacte du plan (`texte_transfert`, âge d'export fixé à 16 h) :

> revente : Rashid Al-Zoubi (PG, 25 ans, note 55,9), enchère max 418 848, à 410 000 (export du Marché de 16 h) ; médiane du poste 1 010 000, fourchette 791 000 à 2 467 500 ; REVENTE (n'entre pas dans le cinq), marge 463 914 à l'enchère max (≥ 100 000) : revente nette 882 762 = p25 983 750 (10 ventes PG 22-25 ans sur 30 j, ≥ 10) × 0,95 − salaire 25 900 × 2 sem. ; max = min(revente nette / 1,25, budget de revente 418 848) ; si gagnée : remettre en vente le 10/12 ; fin 03/12 14:44 — proposition seulement (règle 2) — police d'abord : dossier.py puis agent police

Limites :
- Le **plan réel** ne sort pas cette ligne aujourd'hui : export du Marché de 13 h > 6 h → `offres_du_jour` rend « inconnu : export de 13 h, à refaire », et les trois annonces ne sont pas dans le dernier export.
- Al-Zoubi avait 7 enchères à 410 000 il y a 16 h : le prix actuel est inconnu ; une enchère au-dessus de 418 848 rend la ligne caduque.
- Al-Zoubi = PG 22-25 : case de 10 ventes, exactement au minimum.
- Enchère max > 250 000 : dossier `outputs/basketvibe/dossier/2026-12-03-achat.md` fait, agent police lancé (verdict ci-dessous).

## 1.3 Correctif
`revente_stock` lit désormais `offres.revente.depuis` du yaml (`etat_jour.sql_revente_stock`) ; test dans `test_etat_jour.py`.

## Police (12:58, `outputs/basketvibe/police-2026-12-03.md`, 10 appels sur 12)
Verdict : **MODIFIER**. Plafond 418 848 gardé, mais seulement après l'export de la page du joueur (profil `season-profile` et
enchère `transfer-auction` : 0 ligne en base) et la lecture du prix courant. Si le prix dépasse 418 848, on abandonne.
Le contrôle L-029 (PG, PS ±2, âge ±3, 14 j) donne un p25 de 936 500 (n = 10) : revente nette 837 875, marge 419 000 à 418 848.
Risque : 4 ventes PG de PS ≥ 52 sur 30 j sont sous 600 000. Baran et Pozo : non, une seule revente par jour.

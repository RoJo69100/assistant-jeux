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

## Fenêtre de note (03/12, 14:10 Paris, vraie base, lecture seule)

### 1.1 Le prix monte-t-il avec la note, à poste et tranche d'âge égaux ?
Données : gold.bv_transfer_history, ventes conclues avec au moins une enchère, 30 derniers jours. On garde les 13 cases (poste, palier de 5 points, tranche d'âge) qui comptent au moins 10 ventes. Le palier est coupé en deux demi-paliers : bas = note < palier + 2,5 ; haut = le reste.

| case | n | r (note, prix) | pente / point | méd. demi-palier bas (n) | méd. demi-palier haut (n) |
|---|---|---|---|---|---|
| C 50 26-29 | 14 | 0,56 | 211 760 | 395 000 (7) | 870 000 (7) |
| C 55 26-29 | 13 | 0,32 | 124 208 | 1 060 500 (11) | 1 627 703 (2) |
| PF 45 26-29 | 12 | 0,50 | 16 995 | 5 750 (4) | 17 125 (8) |
| PF 55 22-25 | 10 | 0,58 | 236 461 | 1 005 000 (4) | 1 642 500 (6) |
| PG 40 16-17 | 10 | 0,35 | 130 184 | 274 999 (7) | 620 250 (3) |
| PG 50 26-29 | 13 | 0,64 | 118 831 | 51 000 (6) | 305 000 (7) |
| PG 55 22-25 | 10 | 0,47 | 195 187 | 1 010 000 (7) | 2 373 367 (3) |
| PG 55 26-29 | 16 | 0,57 | 295 752 | 499 420 (10) | 1 492 234 (6) |
| SF 50 26-29 | 11 | 0,84 | 169 104 | 75 000 (6) | 610 000 (5) |
| SF 55 26-29 | 13 | 0,45 | 103 871 | 799 444 (8) | 1 050 002 (5) |
| SF 60 26-29 | 10 | −0,26 | −264 712 | 1 714 189 (10) | — (0) |
| SG 50 26-29 | 12 | 0,53 | 85 620 | 142 000 (6) | 487 500 (6) |
| SG 55 26-29 | 13 | 0,53 | 185 044 | 892 500 (6) | 1 200 000 (7) |

**L'hypothèse tient.** La corrélation est positive dans 12 cases sur 13 (r de 0,32 à 0,84, médiane 0,53). Dans les 12 cases qui ont deux demi-paliers, la médiane du haut dépasse toujours celle du bas, de 1,3 à 8 fois. Dans les paliers de 55, la pente médiane est d'environ 190 000 par point. La seule exception, SF 60 26-29, a toutes ses ventes dans le demi-palier bas. Conséquence : un joueur en bas de palier est surévalué par le p25 de son palier.

### 1.2 Fenêtre de note ± 1 / 1,5 / 2 (même poste, même tranche d'âge, ≥ 10 ventes sur 30 j)
| joueur (note) | ± 1 | ± 1,5 | ± 2 |
|---|---|---|---|
| Al-Zoubi PG 22-25 (55,9) | n 4, p25 820 250 | n 8, p25 938 750 | n 9, p25 975 000 |
| Baran SG 26-29 (56,9) | n 5, p25 820 000 | n 7, p25 892 500 | n 8, p25 772 750 |
| Pozo SF 26-29 (59,6) | n 7, p25 1 056 774 | **n 12, p25 995 017** | n 14, p25 1 012 518 |

| joueur | ancien (palier) | nouveau (fenêtre) |
|---|---|---|
| Al-Zoubi | n 10, p25 983 750, max 706 210 (borné 418 848) → **passe** | ± 2 : n 9 < 10 → **aucune proposition** |
| Baran | n 13, p25 860 000, max 612 000, marge 153 000 → passe (non retenu : 1 par jour) | ± 2 : n 8 < 10 → **aucune proposition** |
| Pozo | n 13, p25 710 000, max 493 040, marge 123 260 → passe (non retenu) | ± 1,5 : n 12, p25 995 017, revente nette 887 066 (× 0,95 − 2 × 29 100), max 709 653, marge 177 413 → **passe** ; seul candidat, retenu, max borné au budget de revente 418 848 ; prix 400 000 (relevé du 02/12 20:52), fin 04/12 16:52 |

Avec la fenêtre, Al-Zoubi ne fait plus l'objet d'aucune proposition : il ne reste que 9 comparables, sous le minimum de 10. Pozo devient le seul candidat. Son prix au-dessus de 250 000 impose le dossier et la police avant toute enchère (inviolable 6). La police n'a pas été lancée dans cette session.

### 1.3 Changement
`offres.revente.ps_fenetre: [1, 1.5, 2]` (basketvibe.yaml). `prix_cases_revente` renvoie maintenant les ventes une par une (note, prix), sans regroupement par palier. `candidat_revente` choisit la plus petite fenêtre qui garde `min_ventes` ventes et calcule le p25 avec `percentile` (interpolation identique à percentile_cont). En dessous de 10 ventes, il n'y a aucune proposition. La ligne du plan cite la fenêtre (« note 59,6 ± 1,5 »). Tests : `cas_fenetre_note` de test_etat_jour.py, avec le cas d'un joueur en bas de palier.

## Police (12:58, `outputs/basketvibe/police-2026-12-03.md`, 10 appels sur 12)
Verdict : **MODIFIER**. Plafond 418 848 gardé, mais seulement après l'export de la page du joueur (profil `season-profile` et
enchère `transfer-auction` : 0 ligne en base) et la lecture du prix courant. Si le prix dépasse 418 848, on abandonne.
Le contrôle L-029 (PG, PS ±2, âge ±3, 14 j) donne un p25 de 936 500 (n = 10) : revente nette 837 875, marge 419 000 à 418 848.
Risque : 4 ventes PG de PS ≥ 52 sur 30 j sont sous 600 000. Baran et Pozo : non, une seule revente par jour.

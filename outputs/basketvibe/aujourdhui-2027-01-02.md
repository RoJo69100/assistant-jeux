<!-- généré le 2027-01-02 00:08 -->
## Étape 0 : exporte le Marché

Aucun achat, aucune vente ni enchère tant que ces exports manquent ; le reste du plan suit.

| Priorité | Catégorie | Action |
|---|---|---|
| 🟥 URGENT | Export | exporte le Marché (toutes les pages) — export de 14 h (capture du 01/01 09:29) — pourquoi : achat, vente, enchère : prix du Marché de moins de 6 h |

## Aujourd'hui — état par événement

| Priorité | Catégorie | Action |
|---|---|---|
| 🟥 URGENT | Composition | corrige l'écran du match de ligue contre Itatttt (02/01) puis sauvegarde : mets tir de Baron à 3 ; mets rôle de Richard à 5 ; mets tir de Leclerc à 5 ; mets tir de Bourdon à 3 ([outputs/basketvibe/briefs/2027-01-01-tactique-itatttt-02-01.md](https://github.com/RoJo69100/assistant-jeux/blob/main/outputs/basketvibe/briefs/2027-01-01-tactique-itatttt-02-01.md)) — ❌ écran : Baron tir 1 (fiche 3) ; ❌ écran : Richard rôle 1 (fiche 5) ; ❌ écran : Leclerc tir 3 (fiche 5) ; ❌ écran : Bourdon tir 1 (fiche 3) — échéance 02/01 19:45 — données de 0,6 h |
| 🟧 IMPORTANT | Composition | saisis et sauvegarde l'écran du match amical contre Smart Signs (03/01) selon la fiche ([outputs/basketvibe/briefs/2027-01-01-tactique-amical-smart-signs-03-01.md](https://github.com/RoJo69100/assistant-jeux/blob/main/outputs/basketvibe/briefs/2027-01-01-tactique-amical-smart-signs-03-01.md)) — échéance 03/01 07:45 |
| 🟧 IMPORTANT | Académie/Draft | testé (capture du 31/12), rapport du 31/12 : Édouard Leroy (PG, solid) : ignorer — aucun prospect à signer (règle de l'utilisateur du 26/11) |
| 🟧 IMPORTANT | Entraînement | saisis et sauvegarde l'entraînement de la semaine : aucun changement : vérifie l'écran ([outputs/basketvibe/briefs/2026-12-27-entrainement.md](https://github.com/RoJo69100/assistant-jeux/blob/main/outputs/basketvibe/briefs/2026-12-27-entrainement.md)) |
| 🟩 SUIVI | Analyse | juge les décisions à mesurer après le match de ligue contre Wrzos Zmigrod (30/12) — données de 50,4 h |

## Bloc 2 — Composition de l'amical

Amical contre Los Bichitos de la Paternal (sam. 02/01), heure limite du verrou 07:45

composition de l'amical en préparation

## Bloc 4 — Transferts

aucune ligne d'achat ni de vente : le Marché est trop ancien (Étape 0 en tête)

## Bloc 5 — Les meilleurs et les failles du jeu

carte de faisabilité du 10/11 : 3a force du club et victoires : faisable maintenant ; 3b pourquoi les premiers le sont (compétences, tactique) : export reçu le 10/11, étude à lancer

## Bloc 6 — Match Engine

matchs ajoutés : 0 (ligue 0, amical 0 ; autres clubs 0) · 703 en base · étude à jour au 01/01, 0 de nos matchs pas encore étudiés ; 0 d'autres clubs
Confirmé (étude du 28/12) : Deux points → pts/36, arrières : +2,63 par +10 pts ; Deux points → pts/36, ailiers : +2,91 ; Deux points → pts/36, intérieurs : +2,13
Nouveau (étude du 28/12) : **Moteur v6 dans tous les types de match** ; **`docs/attentes/moteur-versions.yaml` est périmé** ; Deux points, ailiers, ridge éval/min : +0,042
Pour comprendre le Match Engine, j'ai besoin de : exporte la page tactique de nos amicaux des 06, 07, 08, 09, 24 et 27/12, parce qu'ils n'ont aucune ligne dans `silver.bv_match_tactics` : 16 amicaux v6 sur 22 seulement entrent dans E1.
Pour comprendre le Match Engine, j'ai besoin de : exporte les pages d'effectif des clubs de notre ligue de saison 3, parce que `silver.bv_club_roster` n'a aucun relevé après le 15/12 et que 1 119 joueurs-matchs v5 ligue sur 2 079 n'ont pas de compétences : A perd plus de la moitié de ses lignes.

## Bloc 7 — Analyse détaillée

aucune défaite de ligue ou de coupe non analysée
- Conseil C-231 à juger, échéance le 03/01 — Entraînement du 03/01 : garder les 11 réglages ; gain mesuré au traitement du 03/01 = attendu ± 0,15 (rapport_entrainement_basketvibe.py)
- Conseil C-250 à juger, échéance le 02/01 — test E2 niveau A : focus de tir 5 à l'écran (cran 4, 3 pts) sur deux tireurs (Baron et Bourdon) (agressivité écran 3, zone Perimeter, focus 3)
- Conseil C-251 à juger, échéance le 02/01 — Intense (4) sur Jasiński (plus gros volume de tirs, joué dans 2 des 3 derniers matchs)
- Conseil C-252 à juger, échéance le 02/01 — Prévision Rôle et Off. focus
- Conseil C-253 à juger, échéance le 02/01 — Prévision Tir
- Conseil C-254 à juger, échéance le 02/01 — Prévision Zone
- Conseil C-255 à juger, échéance le 03/01 — test E2 niveau A : focus de tir 5 à l'écran (cran 4, 3 pts) sur deux tireurs (Baron et Leclerc) (agressivité écran 3, zone Perimeter, focus 3)
- Boucle d'apprentissage : 2 décisions à mesurer, 0 fait à relier

## Bloc 8 — Économie

carte de faisabilité du 10/11 : 2 prix : PS et âge : faisable maintenant ; 2 prix : poste : dans 334 jours ; 4a rendement d'un achat-revente (marché) : faisable maintenant ; 4b usage de notre argent et rendement : bloquée par : une seule équipe observée (aucun export connu ne la lève)
- finances : seuil non atteint (résultat hebdo estimé +160 711, la réduction de charges commence sous 0)

## Bloc 9 — Académie, personnel, entraînement

carte de faisabilité du 10/11 : 5a entraînement principal contre secondaire : faisable maintenant ; 5b personnel : bloquée par : une seule configuration observée (aucun export ne la lève) ; 5c académie : bloquée par : un seul niveau d'investissement observé (aucun export ne la lève)
- vérifier et sauvegarder les choix d'entraînement (fiche de l'agent Entraînement)
- Académie, rapport du 31/12 : Édouard Leroy (PG, 17 ans, TSP 336-496) : ignorer — taille 183 cm (plage du poste 172-191) ; test : solid ; à titre d'information, sans décider : PS estimé 51,6, poste PG : plus faible 49,9, meilleur 57,8 (seuils à valider)
- Académie, rapport du 31/12 : Quentin Masson (PF, 16 ans, TSP 276-436) : ne pas tester — taille 195 cm (plage du poste 192-202) ; test : non lu (aucune vue ne porte le résultat d'un test) ; à titre d'information, sans décider : PS estimé 44,9, poste PF : plus faible 51,0, meilleur 63,4 (seuils à valider)
- Académie, rapport du 31/12 : Oscar Renaud (SF, 17 ans, TSP 286-446) : ne pas tester — taille 194 cm (plage du poste 187-206) ; test : non lu (aucune vue ne porte le résultat d'un test) ; à titre d'information, sans décider : PS estimé 45,0, poste SF : plus faible 53,7, meilleur 61,1 (seuils à valider)

À exporter pour le plan de demain : la liste des exports de 00:01 te les donne ; le Marché (toutes les pages) se refait juste avant ton « fait » (périmé après 6 h, vérifié à ton « fait »).


<!-- généré le 2026-12-31 00:01 -->
## Étape 0 : exporte le Marché

Aucun achat, aucune vente ni enchère tant que ces exports manquent ; le reste du plan suit.

| Priorité | Catégorie | Action |
|---|---|---|
| 🟥 URGENT | Export | exporte le Marché (toutes les pages) — export de 9 h (capture du 30/12 14:47) — pourquoi : achat, vente, enchère : prix du Marché de moins de 6 h |

## Aujourd'hui — état par événement

| Priorité | Catégorie | Action |
|---|---|---|
| 🟧 IMPORTANT | Composition | fiche du match amical contre Boston Mustangs (31/12) périmée (effectif du 30/12 08:42 dans la fiche, capture du 30/12 21:42 en base ; ligue contre Wrzos Zmigrod joué le 30/12 20:00, après la fiche du 30/12 10:59) : régénère-la à la même place 2026-12-31 boston-mustangs-31-12 --sortie [outputs/basketvibe/briefs/2026-12-30-tactique-amical-boston-mustangs-31-12.md](https://github.com/RoJo69100/assistant-jeux/blob/main/outputs/basketvibe/briefs/2026-12-30-tactique-amical-boston-mustangs-31-12.md) — échéance 31/12 07:45 — données de 9,3 h |
| 🟧 IMPORTANT | Composition | fiche du match amical contre Montreal Frenchies (01/01) périmée (effectif du 30/12 08:42 dans la fiche, capture du 30/12 21:42 en base ; ligue contre Wrzos Zmigrod joué le 30/12 20:00, après la fiche du 30/12 10:59) : régénère-la à la même place 2027-01-01 montreal-frenchies-01-01 --sortie [outputs/basketvibe/briefs/2026-12-30-tactique-amical-montreal-frenchies-01-01.md](https://github.com/RoJo69100/assistant-jeux/blob/main/outputs/basketvibe/briefs/2026-12-30-tactique-amical-montreal-frenchies-01-01.md) — échéance 01/01 07:45 |
| 🟧 IMPORTANT | Analyse | juge les décisions à mesurer après le match de ligue contre Wrzos Zmigrod (30/12) — données de 2,3 h |
| 🟧 IMPORTANT | Académie/Draft | testé (capture du 25/12), rapport du 24/12 : Léo Besson (PG, low) : ignorer — aucun prospect à signer (règle de l'utilisateur du 26/11) |
| 🟧 IMPORTANT | Entraînement | saisis et sauvegarde l'entraînement de la semaine : aucun changement : vérifie l'écran ([outputs/basketvibe/briefs/2026-12-27-entrainement.md](https://github.com/RoJo69100/assistant-jeux/blob/main/outputs/basketvibe/briefs/2026-12-27-entrainement.md)) |
| 🟧 IMPORTANT | Export | exporte les 1 derniers matchs de ligue de Itatttt pas encore en base, notre adversaire du 02/01 (ouvre chaque page de match ; liste : [outputs/basketvibe/exports-a-faire/adversaire-2026-12-31.md](https://github.com/RoJo69100/assistant-jeux/blob/main/outputs/basketvibe/exports-a-faire/adversaire-2026-12-31.md)) — sert à la fiche tactique |
| 🟩 SUIVI | Export | exporte les 4 matchs de la ligue joués hier et pas encore en base (ouvre chaque page, rien d'autre ; liste : [outputs/basketvibe/exports-a-faire/ligue-2026-12-31.md](https://github.com/RoJo69100/assistant-jeux/blob/main/outputs/basketvibe/exports-a-faire/ligue-2026-12-31.md)) — sert à l'étude du Match Engine : B1 (étude du 18/11) : 5×48 : 29 sur 150 ; rotation : 95 sur 150 |

## Bloc 2 — Composition de l'amical

Amical contre Boston Mustangs (jeu. 31/12), heure limite du verrou 07:45

composition de l'amical en préparation

## Bloc 4 — Transferts

aucune ligne d'achat ni de vente : le Marché est trop ancien (Étape 0 en tête)

## Bloc 5 — Les meilleurs et les failles du jeu

carte de faisabilité du 10/11 : 3a force du club et victoires : faisable maintenant ; 3b pourquoi les premiers le sont (compétences, tactique) : export reçu le 10/11, étude à lancer

## Bloc 6 — Match Engine

matchs ajoutés : 10 (ligue 0, amical 0 ; autres clubs 10) · 700 en base · étude à jour au 29/12, 2 de nos matchs pas encore étudiés ; 10 d'autres clubs
Confirmé (étude du 28/12) : Deux points → pts/36, arrières : +2,63 par +10 pts ; Deux points → pts/36, ailiers : +2,91 ; Deux points → pts/36, intérieurs : +2,13
Nouveau (étude du 28/12) : **Moteur v6 dans tous les types de match** ; **`docs/attentes/moteur-versions.yaml` est périmé** ; Deux points, ailiers, ridge éval/min : +0,042
Pour comprendre le Match Engine, j'ai besoin de : exporte la page tactique de nos amicaux des 06, 07, 08, 09, 24 et 27/12, parce qu'ils n'ont aucune ligne dans `silver.bv_match_tactics` : 16 amicaux v6 sur 22 seulement entrent dans E1.
Pour comprendre le Match Engine, j'ai besoin de : exporte les pages d'effectif des clubs de notre ligue de saison 3, parce que `silver.bv_club_roster` n'a aucun relevé après le 15/12 et que 1 119 joueurs-matchs v5 ligue sur 2 079 n'ont pas de compétences : A perd plus de la moitié de ses lignes.

## Bloc 7 — Analyse détaillée

aucune défaite de ligue ou de coupe non analysée
- Conseil C-243 à juger, échéance le 31/12 — test E2 niveau B : focus de tir 3 à l'écran (cran 2, référence, déjà en base) (agressivité écran 3, zone Perimeter, focus 3)
- Conseil C-244 à juger, échéance le 01/01 — test E2 niveau B : focus de tir 3 à l'écran (cran 2, référence, déjà en base) (agressivité écran 3, zone Perimeter, focus 3)
- Boucle d'apprentissage : 2 décisions à mesurer, 0 fait à relier

## Bloc 8 — Économie

carte de faisabilité du 10/11 : 2 prix : PS et âge : faisable maintenant ; 2 prix : poste : dans 334 jours ; 4a rendement d'un achat-revente (marché) : faisable maintenant ; 4b usage de notre argent et rendement : bloquée par : une seule équipe observée (aucun export connu ne la lève)
- finances : seuil non atteint (résultat hebdo estimé +160 676, la réduction de charges commence sous 0)

## Bloc 9 — Académie, personnel, entraînement

carte de faisabilité du 10/11 : 5a entraînement principal contre secondaire : faisable maintenant ; 5b personnel : bloquée par : une seule configuration observée (aucun export ne la lève) ; 5c académie : bloquée par : un seul niveau d'investissement observé (aucun export ne la lève)
- Académie, rapport du jeudi 31/12 : décision requise — exporte la page Académie (nouveau rapport du scout du jeudi), puis tester, signer ou ignorer chaque prospect

À exporter pour le plan de demain : la liste des exports de 00:01 te les donne ; le Marché (toutes les pages) se refait juste avant ton « fait » (périmé après 6 h, vérifié à ton « fait »).


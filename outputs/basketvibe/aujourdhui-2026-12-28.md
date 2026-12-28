<!-- généré le 2026-12-28 10:40 -->
## Étape 0 : exporte le Marché

Aucun achat, aucune vente ni enchère tant que ces exports manquent ; le reste du plan suit.

| Priorité | Catégorie | Action |
|---|---|---|
| 🟥 URGENT | Export | exporte le Marché (toutes les pages) — export de 23 h (capture du 27/12 11:28) — pourquoi : achat, vente, enchère : prix du Marché de moins de 6 h |

## Aujourd'hui — état par événement

| Priorité | Catégorie | Action |
|---|---|---|
| 🟥 URGENT | Composition | fiche du match de ligue contre Sierra Nevada (28/12) périmée (amical contre Auckland City joué le 28/12 08:00, après la fiche du 27/12 12:05) : régénère-la à la même place 2026-12-28 sierra-nevada-28-12 --sortie [outputs/basketvibe/briefs/2026-12-27-tactique-sierra-nevada-28-12.md](https://github.com/RoJo69100/assistant-jeux/blob/main/outputs/basketvibe/briefs/2026-12-27-tactique-sierra-nevada-28-12.md) — échéance 28/12 19:45 — données de 22,6 h |
| 🟧 IMPORTANT | Composition | fiche du match amical contre Barcelona Jaguars (29/12) périmée (amical contre Auckland City joué le 28/12 08:00, après la fiche du 27/12 11:32) : régénère-la à la même place 2026-12-29 barcelona-jaguars-29-12 --sortie [outputs/basketvibe/briefs/2026-12-27-tactique-amical-barcelona-jaguars-29-12.md](https://github.com/RoJo69100/assistant-jeux/blob/main/outputs/basketvibe/briefs/2026-12-27-tactique-amical-barcelona-jaguars-29-12.md) — échéance 29/12 07:45 — données de 22,6 h |
| 🟧 IMPORTANT | Composition | génère la fiche du match amical contre Bologna Ravens (30/12) 2026-12-30 bologna-ravens-30-12 — échéance 30/12 07:45 |
| 🟧 IMPORTANT | Académie/Draft | testé (capture du 25/12), rapport du 24/12 : Léo Besson (PG, low) : ignorer — aucun prospect à signer (règle de l'utilisateur du 26/11) |
| 🟧 IMPORTANT | Entraînement | saisis et sauvegarde l'entraînement de la semaine : aucun changement : vérifie l'écran ([outputs/basketvibe/briefs/2026-12-27-entrainement.md](https://github.com/RoJo69100/assistant-jeux/blob/main/outputs/basketvibe/briefs/2026-12-27-entrainement.md)) |
| 🟩 SUIVI | Analyse | juge les décisions à mesurer après le match de coupe contre Landis Club (25/12) — données de 62,3 h |
| 🟩 SUIVI | Export | exporte la page du match amical contre Auckland City (28/12) — données de 22,7 h |

## Bloc 2 — Composition de l'amical

Amical contre Barcelona Jaguars (mar. 29/12), heure limite du verrou 07:45

composition de l'amical en préparation

## Bloc 4 — Transferts

aucune ligne d'achat ni de vente : le Marché est trop ancien (Étape 0 en tête)

## Bloc 5 — Les meilleurs et les failles du jeu

carte de faisabilité du 10/11 : 3a force du club et victoires : faisable maintenant ; 3b pourquoi les premiers le sont (compétences, tactique) : export reçu le 10/11, étude à lancer

## Bloc 6 — Match Engine

matchs ajoutés : 1 (ligue 0, amical 1 ; autres clubs 0) · 666 en base · étude à jour au 26/12, 1 de nos matchs pas encore étudiés ; 0 d'autres clubs
Confirmé (étude du 21/12) : Deux points → pts/36, arrières : +2,55 par +10 pts ; Deux points → pts/36, ailiers : +2,64 ; Deux points → pts/36, intérieurs : +2,08
Nouveau (étude du 21/12) : Le périmètre v5 ligue s'arrête au 02/12 pour 5 ligues sur 6 ; Endurance, intérieurs, éval/min (univarié) : +0,170 ; Endurance, arrières, éval/min (univarié) : +0,073
Pour comprendre le Match Engine, j'ai besoin de : exporte les pages de match (box par quart et play-by-play) des journées de ligue jouées depuis le 05/12 dans les ligues 45ca, 9217, a725, b880 et f989, parce que `silver.bv_matches` n'a aucun match de ces ligues après le 02/12. Sans eux, A et B en v5 ligue restent à 119 matchs, et le C tous clubs est impossible.
Pour comprendre le Match Engine, j'ai besoin de : exporte la page de notre match de ligue du 19/12 (box par quart et page tactique), parce que ce match n'a ni quart dans `silver.bv_match_player_stats` (nq = 0) ni ligne dans `silver.bv_match_tactics`. Il est donc hors de B1 et hors de C.

## Bloc 7 — Analyse détaillée

défaite du 25/12 : analyse faite
- Conseil C-225 à juger, échéance le 28/12 — test E3 niveau A : focus offensif Primary (5 à l'écran) à chaque quart-temps (agressivité écran 3, zone Perimeter, focus 3)
- Conseil C-226 à juger, échéance le 28/12 — Intense (4) sur Hola (plus gros volume de tirs, joué dans 2 des 3 derniers matchs)
- Conseil C-227 à juger, échéance le 28/12 — Prévision Rôle et Off. focus
- Conseil C-228 à juger, échéance le 28/12 — Prévision Tir
- Conseil C-229 à juger, échéance le 28/12 — Prévision Zone
- Conseil C-230 à juger, échéance le 29/12 — test E3 niveau A : focus offensif Primary (5 à l'écran) à chaque quart-temps (agressivité écran 3, zone Perimeter, focus 3)
- Mesure de la semaine : rang 2 (▲ 3 places gagnées), force moyenne 56,1 (+0,7), trésorerie capacite_invest 1 681 249 (−122 423) / solde 2 096 731 (−118 880) — captures : classement 2026-12-27, joueurs 2026-12-27, finances 2026-12-27
- Boucle d'apprentissage : 2 décisions à mesurer, 0 fait à relier

## Bloc 8 — Économie

carte de faisabilité du 10/11 : 2 prix : PS et âge : faisable maintenant ; 2 prix : poste : dans 334 jours ; 4a rendement d'un achat-revente (marché) : faisable maintenant ; 4b usage de notre argent et rendement : bloquée par : une seule équipe observée (aucun export connu ne la lève)
- finances : seuil non atteint (résultat hebdo estimé +159 355, la réduction de charges commence sous 0)

## Bloc 9 — Académie, personnel, entraînement

carte de faisabilité du 10/11 : 5a entraînement principal contre secondaire : faisable maintenant ; 5b personnel : bloquée par : une seule configuration observée (aucun export ne la lève) ; 5c académie : bloquée par : un seul niveau d'investissement observé (aucun export ne la lève)
- Académie, rapport du 24/12 : Gaspard Allard (PF, 17 ans, TSP 266-426) : ne pas tester — taille 194 cm (plage du poste 192-206) ; test : non lu (aucune vue ne porte le résultat d'un test) ; à titre d'information, sans décider : PS estimé 43,4, poste PF : plus faible 51,0, meilleur 63,4 (seuils à valider)
- Académie, rapport du 24/12 : Léo Besson (PG, 17 ans, TSP 309-469) : ignorer — taille 182 cm (plage du poste 172-191) ; test : low ; à titre d'information, sans décider : PS estimé 48,7, poste PG : plus faible 47,0, meilleur 57,8 (seuils à valider)
- Académie, rapport du 24/12 : Joachim Morin (PG, 16 ans, TSP 223-383) : ne pas tester — taille 181 cm (plage du poste 172-187) ; test : non lu (aucune vue ne porte le résultat d'un test) ; à titre d'information, sans décider : PS estimé 37,6, poste PG : plus faible 47,0, meilleur 57,8 (seuils à valider)

À exporter pour le plan de demain (10:40) : demain entre 04:40 et 10:10 : le Marché (toutes les pages) ; avant demain 10:10 : la page Équipe (Roster : forme, fatigue, effectif) ; l'aperçu du match contre Wrzos Zmigrod (30/12)


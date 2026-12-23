<!-- généré le 2026-12-23 10:40 -->
## Étape 0 : exporte le Marché

Aucun achat, aucune vente ni enchère tant que ces exports manquent ; le reste du plan suit.

| Priorité | Catégorie | Action |
|---|---|---|
| 🟥 URGENT | Export | exporte le Marché (toutes les pages) — export de 19 h (capture du 22/12 15:38) — pourquoi : achat, vente, enchère : prix du Marché de moins de 6 h |

## Aujourd'hui — état par événement

| Priorité | Catégorie | Action |
|---|---|---|
| 🟧 IMPORTANT | Composition | fiche du match amical contre ALMAFUERTE (24/12) périmée (effectif du 21/12 23:27 dans la fiche, capture du 22/12 16:14 en base ; amical contre KKS Rycerze Koszalin joué le 23/12 08:00, après la fiche du 22/12 13:06) : régénère-la à la même place 2026-12-24 almafuerte-24-12 --sortie [outputs/basketvibe/briefs/2026-12-22-tactique-amical-almafuerte-24-12.md](https://github.com/RoJo69100/assistant-jeux/blob/main/outputs/basketvibe/briefs/2026-12-22-tactique-amical-almafuerte-24-12.md) — échéance 24/12 07:45 |
| 🟧 IMPORTANT | Composition | génère la fiche du match amical contre Nitra Outlaws (25/12) 2026-12-25 nitra-outlaws-25-12 — échéance 25/12 07:45 |
| 🟧 IMPORTANT | Analyse | juge les décisions à mesurer après le match de ligue contre Žirmūnai (21/12) — données de 23,8 h |
| 🟧 IMPORTANT | Académie/Draft | testé (capture du 22/12), rapport du 17/12 : Aurélien Rousseau (SG, decent) : ignorer ; Ismaël Roussel (PF, decent) : ignorer — aucun prospect à signer (règle de l'utilisateur du 26/11) |
| 🟧 IMPORTANT | Entraînement | saisis et sauvegarde l'entraînement de la semaine : aucun changement : vérifie l'écran ([outputs/basketvibe/briefs/2026-12-21-entrainement.md](https://github.com/RoJo69100/assistant-jeux/blob/main/outputs/basketvibe/briefs/2026-12-21-entrainement.md)) |
| 🟧 IMPORTANT | Export | exporte le Classement de la Tier 2 - League 4 — export de 166 h |
| 🟧 IMPORTANT | Export | exporte le Classement de l'European Premier League — export de 166 h |
| 🟧 IMPORTANT | Export | exporte l'onglet Équipes de ma ligue — export de 313 h |
| 🟧 IMPORTANT | Export | exporte l'onglet Joueurs de ma ligue — export de 313 h |
| 🟧 IMPORTANT | Export | exporte l'onglet Blessés de ma ligue — export de 313 h |
| 🟩 SUIVI | Export | exporte la page du match amical contre KKS Rycerze Koszalin (23/12) |

## Bloc 2 — Composition de l'amical

Amical contre ALMAFUERTE (jeu. 24/12), heure limite du verrou 07:45

composition de l'amical en préparation

## Bloc 4 — Transferts

aucune ligne d'achat ni de vente : le Marché est trop ancien (Étape 0 en tête)

## Bloc 5 — Les meilleurs et les failles du jeu

carte de faisabilité du 10/11 : 3a force du club et victoires : faisable maintenant ; 3b pourquoi les premiers le sont (compétences, tactique) : export reçu le 10/11, étude à lancer

## Bloc 6 — Match Engine

matchs ajoutés : 14 (ligue 0, amical 0 ; autres clubs 14) · 660 en base · étude à jour au 22/12, 0 de nos matchs pas encore étudiés ; 0 d'autres clubs
Confirmé (étude du 21/12) : Deux points → pts/36, arrières : +2,55 par +10 pts ; Deux points → pts/36, ailiers : +2,64 ; Deux points → pts/36, intérieurs : +2,08
Nouveau (étude du 21/12) : Le périmètre v5 ligue s'arrête au 02/12 pour 5 ligues sur 6 ; Endurance, intérieurs, éval/min (univarié) : +0,170 ; Endurance, arrières, éval/min (univarié) : +0,073
Pour comprendre le Match Engine, j'ai besoin de : exporte les pages de match (box par quart et play-by-play) des journées de ligue jouées depuis le 05/12 dans les ligues 45ca, 9217, a725, b880 et f989, parce que `silver.bv_matches` n'a aucun match de ces ligues après le 02/12. Sans eux, A et B en v5 ligue restent à 119 matchs, et le C tous clubs est impossible.
Pour comprendre le Match Engine, j'ai besoin de : exporte la page de notre match de ligue du 19/12 (box par quart et page tactique), parce que ce match n'a ni quart dans `silver.bv_match_player_stats` (nq = 0) ni ligne dans `silver.bv_match_tactics`. Il est donc hors de B1 et hors de C.

## Bloc 7 — Analyse détaillée

aucune défaite de ligue ou de coupe non analysée
- Conseil C-211 à juger, échéance le 23/12 — test E3 niveau A : focus offensif Primary (5 à l'écran) à chaque quart-temps (agressivité écran 3, zone Perimeter, focus 3)
- Conseil C-216 à juger, échéance le 24/12 — test E3 niveau A : focus offensif Primary (5 à l'écran) à chaque quart-temps (agressivité écran 3, zone Perimeter, focus 3)
- Boucle d'apprentissage : 2 décisions à mesurer, 0 fait à relier

## Bloc 8 — Économie

carte de faisabilité du 10/11 : 2 prix : PS et âge : faisable maintenant ; 2 prix : poste : dans 334 jours ; 4a rendement d'un achat-revente (marché) : faisable maintenant ; 4b usage de notre argent et rendement : bloquée par : une seule équipe observée (aucun export connu ne la lève)
- finances : seuil non atteint (résultat hebdo estimé +190 154, la réduction de charges commence sous 0)

## Bloc 9 — Académie, personnel, entraînement

carte de faisabilité du 10/11 : 5a entraînement principal contre secondaire : faisable maintenant ; 5b personnel : bloquée par : une seule configuration observée (aucun export ne la lève) ; 5c académie : bloquée par : un seul niveau d'investissement observé (aucun export ne la lève)
- Académie, rapport du 17/12 : Aurélien Rousseau (SG, 17 ans, TSP 270-430) : ignorer — taille 184 cm (plage du poste 175-194) ; test : decent ; à titre d'information, sans décider : PS estimé 44,4, poste SG : plus faible 44,5, meilleur 52,8 (seuils à valider)
- Académie, rapport du 17/12 : Naël Klein (PG, 18 ans, TSP 311-471) : ne pas tester — taille 188 cm (plage du poste 172-191) ; test : non lu (aucune vue ne porte le résultat d'un test) ; à titre d'information, sans décider : PS estimé 48,3, poste PG : plus faible 46,7, meilleur 57,6 (seuils à valider)
- Académie, rapport du 17/12 : Ismaël Roussel (PF, 17 ans, TSP 271-431) : ignorer — taille 200 cm (plage du poste 192-206) ; test : decent ; à titre d'information, sans décider : PS estimé 44,6, poste PF : plus faible 50,7, meilleur 63,4 (seuils à valider)

À exporter pour le plan de demain (10:40) : demain entre 04:40 et 10:10 : le Marché (toutes les pages) ; avant demain 10:10 : la page Finances ; la page Équipe (Roster : forme, fatigue, effectif) ; l'aperçu du match contre Landis Club (25/12)


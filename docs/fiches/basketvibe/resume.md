# BasketVibe — résumé pour les agents (remplace attentes.md + basketvibe.yaml + commun.md)

Lu par chaque agent **à la place** de `docs/attentes/attentes.md`, `docs/attentes/jeux/basketvibe.yaml` et `docs/fiches/basketvibe/commun.md`. N'ouvre ces trois fichiers que si ta tâche touche une ligne marquée « → source ». Mis à jour dans le même commit que toute modification de ces trois fichiers (2026-10-27).

## Jeu
- `basketvibe`, préfixe `bv_` (bronze `game = 'basketvibe'`). Un club : **Chomelix Cow** (senior). Ligue de 12. Heures affichées en Paris (`captured_at` est en UTC).
- Résultat d'un match = `my_result` / `is_mine`, jamais le score brut.
- Sources : `[M§x]` manuel > `[News date]` / `[Dev date]` > `[Com date, auteur]` (avis) > `[Obs]`. Connaissance : `kb_search('basketvibe','<thème>',0)` (compteur), Discord `data/discord/basketvibe/`.

## Rythme et compétitions
| Quoi | Quand (Paris) | Saisie |
|---|---|---|
| Ligue | lun / mer / sam 20:00, verrou 19:45 ; saison 2 dès lun 02/11, moteur **v4** | oui, preset de l'adversaire (voir ses joueurs), puis zone et focus défensif (utilisateur 17/11) ; notre cinq et nos réglages = preset « League Tactic » (utilisateur 26/12) |
| Coupe | saison 2 : jeu / dim 20:00 du 12/11 au 13/12, verrou au coup d'envoi ; fatigue 25 % de la ligue, sans blessure ni avantage du terrain | oui, preset de l'adversaire, comme la ligue ; choisir « League Tactic » (26/12) |
| Amical | chaque jour 08:00, verrou 07:45, moteur **v5** depuis le 28/10 | composition de TEST complète (jamais le cinq de la coupe/ligue), choix du jour, **pas de preset**, adversaire sans importance (aucun aperçu à demander) ; un seul test à la fois (zone Rim/Middle/Perimeter ou un réglage de nos joueurs). Zone jouée : `gold.bv_zone_jouee` |
| Entraînement, salaires, personnel | dimanche 04:00 | réglages avant 04:00 |
| Rapport d'académie | jeudi 09:00 | — |
- Amical perdu = test, pas défaite à analyser : pas d'`analyste` ; le test est jugé par requête à sa date d'évaluation, `analyste` seulement s'il est réfuté (arbitrage 15, 2026-11-05).
- Ligue ≠ amical : fatigue et expérience ≈ 1/10 en amical, pas de blessure [M§1.2]. Ne mélange pas v3 (ligue ≤ 26/10), v4 (ligue) et v5 (amicaux depuis le 28/10).

## Échelles de l'écran
- Consignes : écran 1–5 = données 0–4 (+1). Rôle 1 Passeur → 5 Scoreur ; Off. focus 1 Low → 5 Primary ; Tir 1 = 2 pts → 5 = 3 pts ; Agress. déf. 1 Soft → 5 Agressive.
- Focus défensif : 1 Give up, 2 Light, 3 Normal, 4 Intense, 5 Lock (export `off`). Zone : Rim / Middle / Perimeter (`area_step` 5 / 3 / 1, le 1 déduit) — **existe dans tous les matchs v4 : amical, coupe, ligue (confirmé le 2026-10-30)** ; toujours affichée avec le focus, une ligne par adversaire, ordre de l'export (par poste, alphabétique), jamais regroupée par valeur.
- Ordre de l'écran : par poste PG, SG, SF, PF, C, puis alphabétique (le JSON brut est alphabétique global : faux).
- Transferts : taxe 5 %, revente après 1 semaine, effectif minimum 8 (notre marge : 9).

## Vues prêtes (lis-les avant de calculer toi-même)
`gold.bv_agenda`, `gold.bv_daily_alerts`, `gold.bv_match_report`, `gold.bv_saisie_joueurs` + `gold.bv_saisie_adversaires` (tableaux de saisie R-10, `order by ordre`), `gold.bv_roster_now`, `gold.bv_slot_fit`, `gold.bv_fatigue_plan`, `gold.bv_next_opponents`, `gold.bv_league_top_players` (meilleurs adversaires croisés), `gold.bv_academy_chat` (chat sur l'académie : à lire après chaque export d'académie). Requêtes : colonnes choisies et `LIMIT`.
**Décision importante** : lis d'abord la carte `docs/decisions/cartes/basketvibe/<type>.md` (où lire chaque variable, check, rendu figé) ; couverture des demandes de l'utilisateur : `docs/couverture/basketvibe.md`.

## Détails
Attentes condensées (rendu, tactique R-10, amical, décider, coût), ordre des agents et pièges connus : `docs/fiches/basketvibe/resume-details.md`.

## Acquis du Match Engine
<!-- acquis-match-engine:debut -->

Résultats confirmés de l'étude du 21/12/2026 (docs/etudes/2026-12-21-match-engine.md), régénérés à chaque étude ; associations du moteur v5 en ligue, pas des consignes.
- Deux points → pts/36, arrières : +2,55 par +10 pts — 88 joueurs, 68 matchs, IC 95 % [+1,18 ; +3,93], moteur v5 ligue, 21/12/2026 (09/12 : +2,04).
- Deux points → pts/36, ailiers : +2,64 — 53 joueurs, 63 matchs, IC [+0,03 ; +4,53] (borne près de 0), moteur v5 ligue, 21/12/2026 (09/12 : +2,31).
- Deux points → pts/36, intérieurs : +2,08 — 114 joueurs, 64 matchs, IC [+1,08 ; +4,85], moteur v5 ligue, 21/12/2026 (09/12 : +1,87).
- Deux points, intérieurs, ridge éval/min : +0,038 — 111 joueurs, 64 matchs, IC [+0,012 ; +0,098], moteur v5 ligue, 21/12/2026 (09/12 : +0,042).
- Rebond, intérieurs, ridge éval/min : +0,044 — 111 joueurs, 64 matchs, IC [+0,015 ; +0,076], moteur v5 ligue, 21/12/2026 (09/12 : +0,031).
- Taille, arrières, ridge éval/min : +0,037 par +1 ET (5,2 cm) — 88 joueurs, 68 matchs, IC [+0,010 ; +0,062], moteur v5 ligue, 21/12/2026 (09/12 : +0,028).
- Passe → passes/36, arrières : +1,73 — 88 joueurs, 68 matchs, IC [+1,20 ; +2,34], moteur v5 ligue, 21/12/2026 (09/12 : +1,66).
- Dribble → passes/36, arrières : +1,69 — 88 joueurs, 68 matchs, IC [+1,10 ; +2,34], moteur v5 ligue, 21/12/2026 (09/12 : +1,47).
- Rebond → rebonds/36 : arrières +0,49 [+0,06 ; +0,95] (88 j., 68 m.), ailiers +0,87 [+0,14 ; +1,69] (53 j., 63 m.), intérieurs +1,91 [+1,22 ; +2,61] (114 j., 64 m.), moteur v5 ligue, 21/12/2026 (09/12 : +0,62 ; +1,04 ; +1,77).
- B1, éval/min Q4 − Q1, tous : −0,108 — 206 joueurs-matchs, 66 matchs, IC [−0,155 ; −0,059], moteur v5 ligue, 21/12/2026 (09/12 : −0,106).
- B1, pts/min Q4 − Q1, tous : −0,036 — 206 joueurs-matchs, 66 matchs, IC [−0,072 ; −0,000] (borne à 0), moteur v5 ligue, 21/12/2026 (09/12 : −0,049).
- B1, éval/min Q4 − Q1, équipes qui tournent : −0,124 — 146 joueurs-matchs, 59 matchs, IC [−0,183 ; −0,058], moteur v5 ligue, 21/12/2026 (09/12 : −0,124).
- B2, +10 pts de part des 5 premiers → marge, sans force : −5,39 — 238 équipes-matchs, 119 matchs, IC [−7,65 ; −3,38], moteur v5 ligue, 21/12/2026 (09/12 : −5,00).
- B2, idem avec force du club et de l'adversaire : −2,33 — 238 équipes-matchs, 119 matchs, IC [−4,34 ; −0,52], moteur v5 ligue, 21/12/2026 (09/12 : −1,41).
- B2, +1 joueur > 36 min, avec forces : −2,74 — 238 équipes-matchs, 119 matchs, IC [−4,31 ; −1,23], moteur v5 ligue, 21/12/2026 (09/12 : −2,56).
- B2, niveau équipe, part des 5 premiers : −5,64 — 72 équipes, 119 matchs, IC [−8,38 ; −2,97] (bootstrap sur les équipes), moteur v5 ligue, 21/12/2026 (09/12 : −5,50).
- B2, niveau équipe, +1 joueur > 36 min, sans force : −5,95 — 72 équipes, 119 matchs, IC [−9,62 ; −3,44], moteur v5 ligue, 21/12/2026 (09/12 : −5,77 ; confusion avec la force probable).

<!-- acquis-match-engine:fin -->

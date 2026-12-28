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
| Amical | chaque jour 08:00, verrou 07:45, moteur **v7** depuis le 28/12 (v6 en ligue et coupe) | composition de TEST complète (jamais le cinq de la coupe/ligue), choix du jour, **pas de preset**, adversaire sans importance (aucun aperçu à demander) ; un seul test à la fois (zone Rim/Middle/Perimeter ou un réglage de nos joueurs). Zone jouée : `gold.bv_zone_jouee` |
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

Résultats confirmés de l'étude du 28/12/2026 (docs/etudes/2026-12-28-match-engine.md), régénérés à chaque étude ; associations du moteur v5 en ligue, pas des consignes.
- Deux points → pts/36, arrières : +2,63 par +10 pts — 91 joueurs, 75 matchs, IC 95 % [+1,32 ; +3,98], moteur v5 ligue, 28/12/2026 (21/12 : +2,55).
- Deux points → pts/36, ailiers : +2,91 — 55 joueurs, 69 matchs, IC 95 % [+0,56 ; +4,91], moteur v5 ligue, 28/12/2026 (21/12 : +2,64, borne à +0,03).
- Deux points → pts/36, intérieurs : +2,13 — 115 joueurs, 71 matchs, IC 95 % [+1,12 ; +4,37], moteur v5 ligue, 28/12/2026 (21/12 : +2,08).
- Deux points, intérieurs, ridge éval/min : +0,039 — 112 joueurs, 71 matchs, IC 95 % [+0,013 ; +0,089], moteur v5 ligue, 28/12/2026 (21/12 : +0,038).
- Rebond, intérieurs, ridge éval/min : +0,044 — 112 joueurs, 71 matchs, IC 95 % [+0,014 ; +0,074], moteur v5 ligue, 28/12/2026 (21/12 : +0,044).
- Taille, arrières, ridge éval/min : +0,038 par +1 ET (5,1 cm) — 91 joueurs, 75 matchs, IC 95 % [+0,009 ; +0,061], moteur v5 ligue, 28/12/2026 (21/12 : +0,037).
- Passe → passes/36, arrières : +1,70 — 91 joueurs, 75 matchs, IC 95 % [+1,20 ; +2,27], moteur v5 ligue, 28/12/2026 (21/12 : +1,73).
- Dribble → passes/36, arrières : +1,62 — 91 joueurs, 75 matchs, IC 95 % [+1,01 ; +2,26], moteur v5 ligue, 28/12/2026 (21/12 : +1,69).
- Passe → passes/36, intérieurs : +0,31 — 115 joueurs, 71 matchs, IC 95 % [+0,02 ; +0,55] (borne près de 0), moteur v5 ligue, 28/12/2026 (21/12 : +0,30).
- Rebond → rebonds/36, arrières : +0,56 — 91 joueurs, 75 matchs, IC 95 % [+0,14 ; +1,00], moteur v5 ligue, 28/12/2026 (21/12 : +0,49).
- Rebond → rebonds/36, ailiers : +0,80 — 55 joueurs, 69 matchs, IC 95 % [+0,10 ; +1,58], moteur v5 ligue, 28/12/2026 (21/12 : +0,87).
- Rebond → rebonds/36, intérieurs : +1,87 — 115 joueurs, 71 matchs, IC 95 % [+1,20 ; +2,52], moteur v5 ligue, 28/12/2026 (21/12 : +1,91).
- Taille → rebonds/36, ailiers : +0,91 par +1 ET (3,3 cm) — 55 joueurs, 69 matchs, IC 95 % [+0,07 ; +1,65], moteur v5 ligue, 28/12/2026 (21/12 : +0,92).
- Endurance, intérieurs, éval/min (univarié seulement) : +0,172 — 115 joueurs, 71 matchs, IC 95 % [+0,061 ; +0,276], moteur v5 ligue, 28/12/2026 (21/12 : +0,170). En ridge : +0,093 [−0,000 ; +0,172], indéterminé.
- Endurance, arrières, éval/min (univarié seulement) : +0,075 — 91 joueurs, 75 matchs, IC 95 % [+0,009 ; +0,147], moteur v5 ligue, 28/12/2026 (21/12 : +0,073). En ridge : indéterminé.
- B1, éval/min Q4 − Q1, tous : −0,108 — 269 joueurs-matchs, 80 matchs, IC 95 % [−0,152 ; −0,066], moteur v5 ligue, 28/12/2026 (21/12 : −0,108).
- B1, pts/min Q4 − Q1, tous : −0,037 — 269 joueurs-matchs, 80 matchs, IC 95 % [−0,069 ; −0,007], moteur v5 ligue, 28/12/2026 (21/12 : −0,036, borne à 0).
- B1, éval/min Q4 − Q1, équipes qui tournent : −0,128 — 194 joueurs-matchs, 73 matchs, IC 95 % [−0,183 ; −0,075], moteur v5 ligue, 28/12/2026 (21/12 : −0,124).
- B2, +10 pts de part des 5 premiers → marge, sans force : −5,28 — 252 équipes-matchs, 126 matchs, IC 95 % [−7,49 ; −3,35], moteur v5 ligue, 28/12/2026 (21/12 : −5,39).
- B2, idem avec force du club et de l'adversaire : −2,42 — 252 équipes-matchs, 126 matchs, IC 95 % [−4,21 ; −0,66], moteur v5 ligue, 28/12/2026 (21/12 : −2,33).
- B2, +1 joueur > 36 min, sans force : −4,44 — 252 équipes-matchs, 126 matchs, IC 95 % [−6,42 ; −2,71], moteur v5 ligue, 28/12/2026 (21/12 : −4,53).
- B2, +1 joueur > 36 min, avec forces : −2,79 — 252 équipes-matchs, 126 matchs, IC 95 % [−4,38 ; −1,40], moteur v5 ligue, 28/12/2026 (21/12 : −2,74).
- B2, niveau équipe, +10 pts de part des 5 premiers : −5,05 — 73 équipes, 135 matchs, IC 95 % [−8,04 ; −1,89], moteur v5 ligue, 28/12/2026 (21/12 : −5,64).
- B2, niveau équipe, +1 joueur > 36 min, sans force : −5,65 — 73 équipes, 135 matchs, IC 95 % [−9,22 ; −2,94], moteur v5 ligue, 28/12/2026 (21/12 : −5,95 ; confusion avec la force probable).

<!-- acquis-match-engine:fin -->

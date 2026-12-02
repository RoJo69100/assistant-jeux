# BasketVibe — résumé pour les agents (remplace attentes.md + basketvibe.yaml + commun.md)

Lu par chaque agent **à la place** de `docs/attentes/attentes.md`, `docs/attentes/jeux/basketvibe.yaml` et `docs/fiches/basketvibe/commun.md`. N'ouvre ces trois fichiers que si ta tâche touche une ligne marquée « → source ». Mis à jour dans le même commit que toute modification de ces trois fichiers (2026-10-27).

## Jeu
- `basketvibe`, préfixe `bv_` (bronze `game = 'basketvibe'`). Un club : **Chomelix Cow** (senior). Ligue de 12. Heures affichées en Paris (`captured_at` est en UTC).
- Résultat d'un match = `my_result` / `is_mine`, jamais le score brut.
- Sources : `[M§x]` manuel > `[News date]` / `[Dev date]` > `[Com date, auteur]` (avis) > `[Obs]`. Connaissance : `kb_search('basketvibe','<thème>',0)` (compteur), Discord `data/discord/basketvibe/`.

## Rythme et compétitions
| Quoi | Quand (Paris) | Saisie |
|---|---|---|
| Ligue | lun / mer / sam 20:00, verrou 19:45 ; saison 2 dès lun 02/11, moteur **v4** | oui, preset de l'adversaire (voir ses joueurs), puis zone et focus défensif (utilisateur 17/11) |
| Coupe | saison 2 : jeu / dim 20:00 du 12/11 au 13/12, verrou au coup d'envoi ; fatigue 25 % de la ligue, sans blessure ni avantage du terrain | oui, preset de l'adversaire, comme la ligue |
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

Résultats confirmés de l'étude du 02/12/2026 (docs/etudes/2026-12-02-match-engine.md), régénérés à chaque étude ; associations du moteur v4 en ligue, pas des consignes.
- Deux points → éval/min (par +10 pts) aux trois postes : arrières +0,031 [+0,011 ; +0,048] (129 joueurs / 236 matchs), ailiers +0,038 [+0,013 ; +0,062] (73 / 231), intérieurs +0,043 [+0,024 ; +0,062] (155 / 240) — IC 95 %, moteur v4 ligue, 02/12/2026
- Athlétisme des ailiers +0,033 éval/min [+0,009 ; +0,064] (73 / 231) ; rebond des intérieurs +0,029 [+0,003 ; +0,052] (155 / 240) — IC 95 %, v4 ligue, 02/12/2026
- Baisse de production au Q4 : −0,110 éval/min [−0,144 ; −0,077] (699 joueurs-matchs / 228 matchs) — IC 95 %, v4 ligue, 02/12/2026
- +1 joueur au-delà de 36 min : −2,62 pts de marge [−3,63 ; −1,58] à force égale (930 équipes-matchs / 465 matchs) — IC 95 %, v4 ligue, 02/12/2026
- +10 pts de part des minutes des 5 premiers : −1,34 pt de marge [−2,35 ; −0,30] à force égale (930 / 465) — IC 95 %, v4 ligue, 02/12/2026

<!-- acquis-match-engine:fin -->

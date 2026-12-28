# BasketVibe — Match Engine : relance du 28/12/2026 sur v5 ligue, comparée à l'étude du 21/12

Déclencheur : focus Intense, 8 matchs (≥ 8). Étude seulement, aucune décision.
Question : qu'est-ce qui a changé depuis `docs/etudes/2026-12-21-match-engine.md` ?

**En bref**
1. **Le v5 n'est plus le moteur en vigueur.** Le jeu annonce le 22/12 : « v6 engine has been enabled in all game types ». Tout ce qui suit décrit le v5 ligue ; rien n'est établi en v6 ligue (0 match en base).
2. v5 ligue passe de 119 à **135 matchs** (11 à nous). A, B1 et B2 gardent leur sens et leur ordre de grandeur.
3. **Le déclencheur Intense est atteint en brut, pas en utilisable** : 8 matchs portent un Intense, 5 seulement sont mesurables. C reste indéterminé.
4. E1 reste indéterminé dans chaque version : 16 matchs A en v6 amical, aucun B ni cran 0.

**« Confirmé » n'est pas une réplication.** Les 119 matchs du 21/12 sont tous dans les 135 d'aujourd'hui : les deux études se recouvrent.
« Confirmé » veut dire : même signe et intervalle hors de 0 dans les deux. Les valeurs du 21/12 sont lues dans le rapport, pas recalculées.
Méthodes inchangées : graine **20261116**, **2 000** tirages, bootstrap par grappes de matchs (A : deux voies, joueurs × matchs ; B2 niveau équipe : sur les équipes).

## Acquis confirmés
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

## Nouveau
- **Moteur v6 dans tous les types de match** — annonce du 22/12 09:29 UTC (`silver.bv_news` 4de5d623), reprise le 26/12 (« Engine v6 activated in all types of games », 625372c5) ; 0 match de ligue v6 en base, donc aucun effet mesuré, 28/12/2026. Le jour exact n'est pas écrit.
- **`docs/attentes/moteur-versions.yaml` est périmé** — il ignore ce v6 : la coupe du 25/12 est classée « v5 coupe » à tort, et le match de ligue du 28/12 serait compté en v5 ligue, 28/12/2026. À corriger avant la prochaine relance (hors de mon périmètre d'écriture).
- Deux points, ailiers, ridge éval/min : +0,042 — 55 joueurs, 69 matchs, IC 95 % [+0,006 ; +0,066], moteur v5 ligue, 28/12/2026. Indéterminé le 21/12 (+0,035 [−0,000 ; +0,057]) ; tient sans les matchs du 21/12 ([+0,004 ; +0,068]).
- B1, pts/min Q4 − Q1, équipes qui tournent : −0,042 — 194 joueurs-matchs, 73 matchs, IC 95 % [−0,082 ; −0,002], moteur v5 ligue, 28/12/2026. **Fragile** : indéterminé le 21/12, et de nouveau sans les matchs du 21/12 ([−0,087 ; +0,001]).
- Taille → rebonds/36, intérieurs : +2,13 par +1 ET (5,9 cm) — 115 joueurs, 71 matchs, IC 95 % [+1,27 ; +3,17], moteur v5 ligue, 28/12/2026 (non rapporté le 21/12).
- Taille → rebonds/36, arrières : +0,54 par +1 ET (5,1 cm) — 91 joueurs, 75 matchs, IC 95 % [+0,08 ; +1,02], moteur v5 ligue, 28/12/2026 (non rapporté le 21/12).
- C, Intense : indéterminé — 6 joueurs-matchs, 5 matchs utilisables sur 8, pas d'IC, moteur v5 ligue, 28/12/2026. Les 3 autres matchs visaient un joueur qui n'a pas joué.
- E1, v6 amical : indéterminé — 16 matchs A, 0 B, 0 cran 0, pas d'IC, 28/12/2026 (21/12 : 8 A).

## (c) Exports qui débloquent le plus
- Pour comprendre le Match Engine, j'ai besoin de : exporte les pages de match de ligue de la saison 3, journée du 28/12 comprise (box par quart, play-by-play, et page tactique pour nos matchs), parce que `silver.bv_matches` n'a aucun match de ligue joué en v6 : tous les acquis ci-dessus sont à revérifier sur le nouveau moteur.
- Pour comprendre le Match Engine, j'ai besoin de : exporte la page du jeu qui date l'activation du v6 en ligue (ticket de développement ou message du développeur), parce que `silver.bv_news` ne donne que l'annonce du 22/12 : la version des 7 matchs de ligue du 21/12 n'est pas prouvée.
- Pour comprendre le Match Engine, j'ai besoin de : exporte la page tactique de nos amicaux des 06, 07, 08, 09, 24 et 27/12, parce qu'ils n'ont aucune ligne dans `silver.bv_match_tactics` : 16 amicaux v6 sur 22 seulement entrent dans E1.
- Pour comprendre le Match Engine, j'ai besoin de : exporte les pages d'effectif des clubs de notre ligue de saison 3, parce que `silver.bv_club_roster` n'a aucun relevé après le 15/12 et que 1 119 joueurs-matchs v5 ligue sur 2 079 n'ont pas de compétences : A perd plus de la moitié de ses lignes.
- Pour comprendre le Match Engine, j'ai besoin de : exporte les pages de match de ligue du 05/12 au 21/12 des ligues 45ca, 9217, a725, b880 et f989, parce que `silver.bv_matches` n'y a aucun match après le 02/12 : c'est le seul moyen d'agrandir le v5 ligue, désormais clos.

## Détail

### 0. Périmètre
| | 21/12 | 28/12 |
|---|---|---|
| matchs v5 ligue complets | 119 (9 à nous) | 135 (11 à nous) |
| période | 28/11 → 16/12 | 28/11 → 21/12 |
| ligues | 6 | 7 |

- Par ligue : 5fdd 36 (la nôtre), 45ca, 9217, a725, b880, f989 18 chacune (arrêtées au 02/12), 15d4 9. Trois prolongations.
- Les 16 matchs ajoutés : notre match du 19/12, les 6 matchs de 5fdd du 21/12, et 9 matchs de 15d4.
- **15d4 est un échantillon biaisé** : ses 9 matchs sont tous ceux d'un seul club, Landis Club (marge moyenne +47,4).
- Autres groupes, jamais mêlés : v3 ligue 22, v4 ligue 394, v4 coupe 31, v3 amical 1, v4 amical 16, v5 amical 35, v6 amical 22, « v5 coupe » 1 (mal classé, voir Nouveau).
- Plus aucun match à nous n'est incomplet : la ligue du 19/12 et les amicaux des 17 et 18/12, manquants le 21/12, sont arrivés.

### Version du moteur : ce qui est prouvé
- « v6 engine has been enabled in all game types and national cups will use to play the games » (22/12 09:29 UTC). Les notes du 20/12 n'en parlent pas ; celles du 26/12 (changements du 20 au 26/12) l'annoncent.
- Le 05/12, le développeur préparait le v6 « for the Season 3 » ; la journée du 21/12 était la dernière de la saison 2. **Hypothèse** : les 7 matchs du 21/12 sont en v5. La page demandée ci-dessus trancherait.
- Contrôle : A et B refaits jusqu'au 19/12 (128 matchs, 10 à nous). Tous les « Acquis confirmés » gardent leur signe et un intervalle hors de 0. Seul B1 pts/min des équipes qui tournent bascule.
- Changements annoncés en v6 : hasard réduit, fautes revues, part fixe des lancers francs abaissée. Aucun n'est mesuré ici en ligue.

### A — compétences → production (ridge éval/min par +10 pts ; taille et âge par +1 ET)
| mesure | n joueurs / n matchs | 21/12 | 28/12 | verdict |
|---|---|---|---|---|
| arrières, deux points | 91 / 75 | +0,024 [−0,003 ; +0,046] | +0,025 [−0,003 ; +0,046] | indéterminé : n trop petit |
| arrières, taille | 91 / 75 | +0,037 [+0,010 ; +0,062] | +0,038 [+0,009 ; +0,061] | association présente |
| arrières, passe | 91 / 75 | +0,018 [−0,004 ; +0,036] | +0,019 [−0,001 ; +0,036] | indéterminé : n trop petit |
| arrières, forme | 91 / 75 | −0,001 [−0,031 ; +0,028] | +0,002 [−0,027 ; +0,031] | indéterminé : n trop petit |
| ailiers, deux points | 55 / 69 | +0,035 [−0,000 ; +0,057] | +0,042 [+0,006 ; +0,066] | association présente (nouveau) |
| ailiers, athlétisme | 55 / 69 | +0,023 [−0,006 ; +0,047] | +0,027 [−0,007 ; +0,053] | indéterminé : n trop petit |
| intérieurs, deux points | 112 / 71 | +0,038 [+0,012 ; +0,098] | +0,039 [+0,013 ; +0,089] | association présente |
| intérieurs, rebond | 112 / 71 | +0,044 [+0,015 ; +0,076] | +0,044 [+0,014 ; +0,074] | association présente |
| intérieurs, athlétisme | 112 / 71 | +0,019 [−0,017 ; +0,085] | +0,017 [−0,021 ; +0,081] | indéterminé : n trop petit |
| intérieurs, taille | 112 / 71 | +0,021 [−0,020 ; +0,055] | +0,024 [−0,016 ; +0,058] | indéterminé : n trop petit |
| intérieurs, endurance | 112 / 71 | +0,087 [−0,006 ; +0,166] | +0,093 [−0,000 ; +0,172] | indéterminé : n trop petit |
| intérieurs, âge | 112 / 71 | +0,001 [−0,033 ; +0,038] | −0,001 [−0,036 ; +0,035] | indéterminé : n trop petit |

- Trois points → pts/36, toujours indéterminé : arrières +1,24 [−0,47 ; +3,16] (≈ 396 joueurs requis), ailiers +2,15 [−0,23 ; +4,67] (≈ 146), intérieurs +0,13 [−2,03 ; +1,41].
- 23 « association présente » sur 57 tests univariés (≈ 2,9 faux positifs attendus) ; 24 sur 57 le 21/12. Pas de correction pour tests multiples : les bornes proches de 0 sont à lire avec prudence.
- Couverture : 960 joueurs-matchs sur 2 079 ont un relevé (948 antérieurs au match, 12 postérieurs) ; 261 joueurs avec compétences. Aucun relevé pour f989 et 15d4, presque aucun pour 9217 et b880.

### B1 — baisse au Q4 (joueurs aux 4 quarts, grappes de matchs)
| mesure | n joueurs-matchs / matchs | 21/12 | 28/12 | verdict |
|---|---|---|---|---|
| éval/min Q4 − Q1, tous | 269 / 80 | −0,108 [−0,155 ; −0,059] | −0,108 [−0,152 ; −0,066] | association présente |
| pts/min Q4 − Q1, tous | 269 / 80 | −0,036 [−0,072 ; −0,000] | −0,037 [−0,069 ; −0,007] | association présente |
| éval/min, équipes qui tournent | 194 / 73 | −0,124 [−0,183 ; −0,058] | −0,128 [−0,183 ; −0,075] | association présente |
| pts/min, équipes qui tournent | 194 / 73 | −0,041 [−0,090 ; +0,008] | −0,042 [−0,082 ; −0,002] | association présente, fragile |
| éval/min, équipes « 5 × 48 » | 75 / 15 | −0,072 [−0,149 ; +0,012] | −0,060 [−0,126 ; +0,013] | indéterminé : n trop petit (≈ 42 matchs requis) |
| pts/min, équipes « 5 × 48 » | 75 / 15 | non rapporté | −0,024 [−0,061 ; +0,019] | indéterminé : n trop petit (≈ 81 matchs requis) |
| écart 5 × 48 − tournent (éval/min) | 15 / 73 matchs | +0,052 [−0,055 ; +0,160] | +0,068 [−0,022 ; +0,156] | indéterminé : n trop petit (≈ 54 matchs par sous-ensemble) |

### B2 — concentration des minutes et marge
Tableau principal : les 252 équipes-matchs (126 matchs) dont les deux forces sont connues. Les 9 matchs sans force correspondent en nombre à
ceux de 15d4.

| mesure | 21/12 | 28/12 | verdict |
|---|---|---|---|
| +10 pts de part des 5 premiers, sans force | −5,39 [−7,65 ; −3,38] | −5,28 [−7,49 ; −3,35] | association présente |
| idem, avec forces | −2,33 [−4,34 ; −0,52] | −2,42 [−4,21 ; −0,66] | association présente |
| +1 joueur > 36 min, sans force | −4,53 [−6,54 ; −2,67] | −4,44 [−6,42 ; −2,71] | association présente |
| idem, avec forces | −2,74 [−4,31 ; −1,23] | −2,79 [−4,38 ; −1,40] | association présente |
| niveau équipe, part des 5 premiers | −5,64 [−8,38 ; −2,97] | −5,05 [−8,04 ; −1,89] | association présente |
| niveau équipe, +1 joueur > 36 min | −5,95 [−9,62 ; −3,44] | −5,65 [−9,22 ; −2,94] | association présente (confusion avec la force) |

Sur les 270 équipes-matchs (15d4 compris), sans force : −4,91 [−6,94 ; −2,79] et −4,83 [−6,58 ; −3,19]. Corrélation part des 5 premiers – force
du club : −0,46. Environ la moitié de l'écart de marge disparaît quand on tient compte des forces.

### C — focus défensif que nous posons (`silver.bv_match_tactics`, nos matchs v5 ligue)
Lignes brutes : Normal 117 (11 matchs), Light 15 (4), Intense 9 (8), Give up 3 (1), Lock (`off`) 1 (1).
Avec minutes > 0 et au moins 3 autres matchs de référence : 76 joueurs-matchs, 11 matchs. Le script écrit « v4 ligue » dans deux libellés ; le
filtre est bien v5 ligue.

| niveau − Normal | mesure | n joueurs-matchs / matchs | 21/12 | 28/12 | verdict |
|---|---|---|---|---|---|
| Intense | pts/36 | 6 / 5 | −9,24 | −8,19, pas d'IC | indéterminé : n trop petit |
| Intense | part des tirs | 6 / 5 | −4,75 | −4,25, pas d'IC | indéterminé : n trop petit |
| Light | pts/36 | 5 / 3 | −0,76 | −0,90, pas d'IC | indéterminé : n trop petit |
| Light | part des tirs | 5 / 3 | +2,81 | +2,46, pas d'IC | indéterminé : n trop petit |
| Lock | pts/36 | 1 / 1 | −15,15 | −15,36, pas d'IC | indéterminé : n trop petit |
| Lock | part des tirs | 1 / 1 | −3,46 | −1,15, pas d'IC | indéterminé : n trop petit |

- **Pourquoi 8 matchs n'en font que 5** : les Intense du 28/11 (Molina), du 30/11 (Huisman) et du 21/12 (Kavaliauskas) visaient un joueur resté à 0 minute. Aucun export ne les récupère.
- Les 6 lignes Intense utilisables sont les mêmes en nombre que le 21/12 : l'écart passe de −9,24 à −8,19 parce que la référence a bougé, pas parce qu'il y a de nouveaux cas.
- Si le v5 ligue est clos, **Intense et Lock n'y atteindront jamais 8 matchs** : la question repart de zéro en v6.
- `pipelines/me_veille.py` compte les matchs bruts. Compter seulement les focus posés sur un joueur qui a joué éviterait un déclenchement à vide.
- L'effet d'Intense de `docs/etudes/mesures-tactique-2026-12-28.md` regroupe plusieurs versions du moteur : il ne prouve rien pour le v5 ligue seul.

### E1 — agressivité défensive (amicaux, `amicaux_tous.py`)
| version | A (cran 2) | B (cran 4) | cran 0 | 21/12 |
|---|---|---|---|---|
| v4 amical | 2 | 0 | 1 | identique |
| v5 amical | 6 | 1 | 5 | identique |
| v5 ou v6 (non prouvé, hors effectif) | 6 | 0 | 0 | identique |
| v6 amical | 16 | 0 | 0 | 8 A |

| mesure | version | n niveau / A | estimé | IC 95 % | verdict |
|---|---|---|---|---|---|
| réussite adverse, B − A | v5 amical | 1 / 6 | +0,6 | pas d'IC | indéterminé : n trop petit |
| LF adverses / 100 tirs, B − A | v5 amical | 1 / 6 | +32,6 | pas d'IC | indéterminé : n trop petit |
| réussite adverse, cran 0 − A | v5 amical | 5 / 6 | −2,3 | [−12,7 ; +5,6] | indéterminé : n = 11, ≈ 352 requis |
| LF adverses / 100 tirs, cran 0 − A | v5 amical | 5 / 6 | −3,6 | [−15,1 ; +9,4] | indéterminé : n = 11, ≈ 264 requis |
| réussite adverse, cran 0 − A | v4 amical | 1 / 2 | +5,9 | pas d'IC | indéterminé : n trop petit |
| LF adverses / 100 tirs, cran 0 − A | v4 amical | 1 / 2 | −12,0 | pas d'IC | indéterminé : n trop petit |
| B − A et cran 0 − A | v6 amical | 0 / 16 | — | — | indéterminé : aucun match B ni cran 0 |

Les 8 amicaux A ajoutés n'apprennent rien sur E1 : sans match au cran 4 ou au cran 0, il n'y a pas de comparaison possible. Les effectifs v4 et
v5 amical n'augmenteront plus.

## Limites
- Associations, pas causes. Confusions probables : force du club (B2), colinéarité entre compétences et avec les minutes (A, endurance), choix du joueur visé et retour à la moyenne (C), adversaires et autres réglages (E1).
- v5 ligue : 90 matchs sur 135 viennent de 5 ligues limitées au 28/11 → 02/12.
- Compétences presque toutes en tranches de 19 points (938 relevés sur 954) : les pentes de A sont probablement atténuées.
- Transférer ces acquis au v6 ligue est une **hypothèse**, que les matchs de saison 3 confirmeront ou infirmeront.

## Sources (exécutées le 28/12/2026)
- `python -I pipelines/etudes/match_engine_2026_12_21.py direct perimetre | a | b | c` avec `2000 20261116`. Ce lanceur pose `ME_GROUPE='v5 ligue'` puis exécute `match_engine_2026_12_02.py` tel quel (le préfixe de variable n'est pas permis dans mes commandes).
- `python -I pipelines/etudes/match_engine_2026_12_28_controles.py` : exclusions de C, matchs par ligue et par jour, couverture des relevés.
- `python -I pipelines/etudes/match_engine_2026_12_28_sensibilite.py a | b 2000 20261116` : mêmes calculs jusqu'au 19/12.
- `python -I pipelines/etudes/amicaux_tous.py lire | comptes | effets` (66 amicaux, graine 20261116, 2 000 tirages).
- `sql.py` : `silver.bv_news` (annonces du v6), `silver.bv_matches` et `silver.bv_match_tactics` (nos matchs, matchs par ligue), `silver.bv_club_roster` (relevés depuis le 01/12), `silver.bv_match_player_stats` (clubs de 15d4).

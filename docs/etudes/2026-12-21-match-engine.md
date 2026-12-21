# BasketVibe — Match Engine : relance du 21/12/2026 sur v5 ligue, comparée à l'étude du 09/12

Déclencheur : moteur de ligue changé (v4 ligue → v5 ligue, début 27/11, `docs/attentes/moteur-versions.yaml`). Étude seulement, aucune décision.
Méthodes inchangées (`pipelines/etudes/match_engine_2026_12_02.py`, graine **20261116**, **2 000** tirages, bootstrap par grappes de matchs ;
A : bootstrap à deux voies joueurs × matchs). Lancées via `pipelines/etudes/match_engine_2026_12_21.py direct …`, qui pose
`ME_GROUPE='v5 ligue'` avant d'importer le script du 02/12 et l'exécute tel quel (même effet que le préfixe de variable demandé).

**Ne pas lire les colonnes « 09/12 » comme le même effectif.** L'étude du 09/12 portait sur « v4 ligue » avec l'ancien découpage :
508 matchs du 02/11 au 07/12. Avec le découpage actuel (15/12), les matchs du 28/11 au 07/12 sont en v5 ligue : le v4 ligue compte
aujourd'hui 394 matchs terminés (02/11 → 25/11). Le 09/12 mélangeait donc ≈ 115 matchs v5 et 393 matchs v4. « Retrouvé » ci-dessous veut
dire : même signe, intervalle hors de 0 dans les deux études. Ce n'est pas un effectif cumulé. Les valeurs du 09/12 sont lues dans
`docs/etudes/2026-12-09-match-engine.md`, pas recalculées.

## Acquis confirmés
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

## Nouveau
- Le périmètre v5 ligue s'arrête au 02/12 pour 5 ligues sur 6 — 119 matchs (9 à nous), 90 hors de notre ligue, tous du 28/11 au 02/12 ; notre ligue (5fdd) va jusqu'au 16/12 (29 matchs), moteur v5 ligue, 21/12/2026. Source : `sql.py` par ligue.
- Endurance, intérieurs, éval/min (univarié) : +0,170 — 114 joueurs, 64 matchs, IC [+0,056 ; +0,274], moteur v5 ligue, 21/12/2026 ; en ridge : +0,087 [−0,006 ; +0,166], indéterminé. Absent du rapport du 09/12. Hypothèse : c'est la colinéarité avec les minutes jouées et non l'endurance elle-même (à trancher par plus de matchs v5 et des relevés exacts).
- Endurance, arrières, éval/min (univarié) : +0,073 — 88 joueurs, 68 matchs, IC [+0,004 ; +0,151], moteur v5 ligue, 21/12/2026 ; en ridge : indéterminé. Absent du rapport du 09/12 ; borne près de 0.
- Passe → passes/36, intérieurs : +0,30 — 114 joueurs, 64 matchs, IC [+0,007 ; +0,540], moteur v5 ligue, 21/12/2026 ; borne près de 0.
- Taille → rebonds/36, ailiers : +0,92 par +1 ET (3,4 cm) — 53 joueurs, 63 matchs, IC [+0,10 ; +1,73], moteur v5 ligue, 21/12/2026.
- Plusieurs résultats du 09/12 ne sortent plus de zéro en v5 ligue. Ils sont indéterminés (n plus petit : 119 matchs contre 508), pas infirmés. C'est le cas en ridge pour les deux points (arrières, ailiers), l'athlétisme (ailiers, intérieurs), la passe (arrières) et la taille (intérieurs), et pour trois points → pts/36 (arrières, ailiers). Le détail suit.
- 24 « association présente » sur 57 tests univariés (≈ 2,9 faux positifs attendus), contre 37 sur 57 le 09/12 (autre effectif).

## (c) Exports qui débloquent le plus
- Pour comprendre le Match Engine, j'ai besoin de : exporte les pages de match (box par quart et play-by-play) des journées de ligue jouées depuis le 05/12 dans les ligues 45ca, 9217, a725, b880 et f989, parce que `silver.bv_matches` n'a aucun match de ces ligues après le 02/12. Sans eux, A et B en v5 ligue restent à 119 matchs, et le C tous clubs est impossible.
- Pour comprendre le Match Engine, j'ai besoin de : exporte la page de notre match de ligue du 19/12 (box par quart et page tactique), parce que ce match n'a ni quart dans `silver.bv_match_player_stats` (nq = 0) ni ligne dans `silver.bv_match_tactics`. Il est donc hors de B1 et hors de C.
- Pour comprendre le Match Engine, j'ai besoin de : exporte les pages d'effectif des clubs de notre ligue et des cinq autres ligues, parce que 1 041 joueurs-matchs v5 ligue sur 1 909 n'ont aucun relevé de compétences dans `silver.bv_club_roster`. De plus, 938 relevés sur 954 sont en tranches de 19 points (visibilité « bracket ») : A perd plus de la moitié de ses joueurs.
- Pour comprendre le Match Engine, j'ai besoin de : exporte les pages de match (box par quart) de nos amicaux du 17/12 et du 18/12, parce qu'ils n'ont aucun quart dans `silver.bv_match_player_stats` (nq = 0). Ils manquent aux contrôles v6 amical.
- Pour comprendre le Match Engine, j'ai besoin de : exporte la page des annonces du jeu qui date l'activation du moteur v6 en amical, parce que `silver.bv_news` ne donne que la borne 29/11 → 05/12 (`version_incertaine`). 6 amicaux E1 (niveau A) y sont exclus de tout effectif.

## Détail

### 0. Périmètre (`match_engine_2026_12_21.py direct perimetre`)
- Matchs terminés par groupe : v3 ligue 22, v4 ligue 394 (02/11 → 25/11), **v5 ligue 120** (28/11 → 19/12, 10 à nous), v4 coupe 31, v3 amical 1, v4 amical 16, v5 amical 35, v6 amical 12.
- Périmètre v5 ligue (box 0 + Q1 à Q4 + événements) : **119 matchs, 9 à nous**, du 28/11 au 16/12, 6 ligues, 3 prolongations. Incomplets à nous : ligue du 19/12 (v5 ligue) ; amicaux du 17/12 et 18/12 (v6 amical).
- Par ligue : 5fdd 29 (la nôtre) ; 45ca, 9217, a725, b880, f989 : 18 chacune, toutes jusqu'au 02/12. Recoupé par `sql.py`.

### A — compétences → production (v5 ligue ; ridge éval/min par +10 pts, taille et âge par +1 ET)
| mesure | n joueurs / n matchs (21/12) | 09/12 (v4 + v5 mêlés) | 21/12 v5 ligue | statut |
|---|---|---|---|---|
| arrières, deux points | 88 / 68 | +0,031 [+0,009 ; +0,049] | +0,024 [−0,003 ; +0,046] | indéterminé : n trop petit |
| arrières, taille (+1 ET = 5,2 cm) | 88 / 68 | +0,028 [+0,004 ; +0,058] | +0,037 [+0,010 ; +0,062] | retrouvé |
| arrières, passe | 88 / 68 | +0,019 [+0,003 ; +0,044] | +0,018 [−0,004 ; +0,036] | indéterminé : n trop petit |
| arrières, forme | 88 / 68 | indéterminé | −0,001 [−0,031 ; +0,028] | indéterminé (inchangé) |
| ailiers, deux points | 53 / 63 | +0,042 [+0,016 ; +0,069] | +0,035 [−0,000 ; +0,057] | indéterminé : n trop petit |
| ailiers, athlétisme | 53 / 63 | +0,033 [+0,008 ; +0,063] | +0,023 [−0,006 ; +0,047] | indéterminé : n trop petit |
| intérieurs, deux points | 111 / 64 | +0,042 [+0,023 ; +0,061] | +0,038 [+0,012 ; +0,098] | retrouvé |
| intérieurs, rebond | 111 / 64 | +0,031 [+0,006 ; +0,055] | +0,044 [+0,015 ; +0,076] | retrouvé |
| intérieurs, athlétisme | 111 / 64 | +0,028 [+0,005 ; +0,051] | +0,019 [−0,017 ; +0,085] | indéterminé : n trop petit |
| intérieurs, taille (+1 ET = 5,9 cm) | 111 / 64 | +0,033 [+0,001 ; +0,062] | +0,021 [−0,020 ; +0,055] | indéterminé : n trop petit |
| intérieurs, âge (+1 ET = 4,0 ans) | 111 / 64 | indéterminé | +0,001 [−0,033 ; +0,038] | indéterminé (inchangé) |

Pentes univariées (v5 ligue). Trois points → pts/36 : arrières +1,22 [−0,49 ; +3,15], ailiers +1,81 [−0,59 ; +4,26], tous deux
indéterminés (n joueurs requis ≈ 399 et 195), alors qu'ils sortaient de zéro le 09/12. Les autres pentes univariées sont dans
« Acquis confirmés » et « Nouveau ». Couverture : 868 joueurs-matchs sur 1 909 ont un relevé d'effectif (856 antérieurs, 12 postérieurs) ;
255 joueurs ont des compétences.

### B1 — baisse au Q4 (joueurs aux 4 quarts, grappes de matchs)
| mesure | n (21/12) | 09/12 | 21/12 v5 ligue | statut |
|---|---|---|---|---|
| éval/min Q4 − Q1, tous | 206 / 66 | −0,106 [−0,136 ; −0,075] | −0,108 [−0,155 ; −0,059] | retrouvé |
| pts/min Q4 − Q1, tous | 206 / 66 | −0,049 [−0,071 ; −0,026] | −0,036 [−0,072 ; −0,000] | retrouvé (borne à 0) |
| éval/min, équipes qui tournent | 146 / 59 | −0,124 [−0,162 ; −0,084] | −0,124 [−0,183 ; −0,058] | retrouvé |
| pts/min, équipes qui tournent | 146 / 59 | — | −0,041 [−0,090 ; +0,008] | indéterminé (≈ 169 matchs requis) |
| éval/min, équipes « 5 × 48 » | 60 / 12 | −0,072 [−0,129 ; −0,012] | −0,072 [−0,149 ; +0,012] | indéterminé : n trop petit (≈ 31 matchs requis) |
| écart 5 × 48 − tournent (éval/min) | 12 / 59 matchs | +0,051 [−0,024 ; +0,123] | +0,052 [−0,055 ; +0,160] | indéterminé (≈ 106 matchs par sous-ensemble) |

### B2 — concentration des minutes et marge (238 équipes-matchs, 119 matchs, 72 équipes ; forces : 238/238)
Les chiffres équipe-match viennent du tableau « B2 bis ». Le premier passage du même script, avec un autre tirage bootstrap, donne
−5,39 [−7,59 ; −3,21] et −4,53 [−6,75 ; −2,72].
| mesure | 09/12 | 21/12 v5 ligue | statut |
|---|---|---|---|
| +10 pts de part des 5 premiers, sans force | −5,00 [−6,02 ; −3,95] | −5,39 [−7,65 ; −3,38] | retrouvé |
| idem, avec forces | −1,41 [−2,45 ; −0,39] | −2,33 [−4,34 ; −0,52] | retrouvé |
| +1 joueur > 36 min, sans force | — | −4,53 [−6,54 ; −2,67] | association présente |
| +1 joueur > 36 min, avec forces | −2,56 [−3,42 ; −1,66] | −2,74 [−4,31 ; −1,23] | retrouvé |
| niveau équipe, part des 5 premiers | −5,50 [−7,70 ; −2,91] | −5,64 [−8,38 ; −2,97] | retrouvé |
| niveau équipe, +1 joueur > 36 min, sans force | −5,77 [−8,51 ; −3,47] | −5,95 [−9,62 ; −3,44] | retrouvé (confusion avec la force) |
Corrélation part des 5 premiers – force du club : −0,47. La plupart des équipes n'ont que 3 matchs (5 ligues arrêtées au 02/12).

### C — focus défensif que nous posons (silver.bv_match_tactics, nos matchs v5 ligue)
Lignes de focus v5 ligue, avant filtre : Normal 88 (9 matchs), Light 15 (4), Intense 8 (7), Give up 3 (1), Lock (`off`) 1 (1).
Dans le périmètre, avec minutes > 0 et au moins 3 autres matchs v5 ligue de référence : 60 joueurs-matchs, 9 matchs. Le script
imprime « v4 ligue » dans deux libellés, mais le filtre est bien `GROUPE_ETUDE = v5 ligue`.
| niveau − Normal | mesure | n (21/12) | 09/12 | 21/12 v5 ligue | statut |
|---|---|---|---|---|---|
| Intense | pts/36 | 6 / 5 | −9,79 [−13,53 ; −6,20] (13 / 10) | −9,24, pas d'IC | indéterminé : n trop petit (< 8 matchs) |
| Intense | part des tirs | 6 / 5 | −3,35 [−5,37 ; −1,03] | −4,75, pas d'IC | indéterminé : n trop petit (< 8 matchs) |
| Light | part des tirs | 5 / 3 | +4,02 [+1,79 ; +6,88] | +2,81, pas d'IC | indéterminé : n trop petit (< 8 matchs) |
| Light | pts/36 | 5 / 3 | +2,75 [−1,28 ; +6,42] | −0,76, pas d'IC | indéterminé : n trop petit |
| Lock | pts/36, part | 1 / 1 | indéterminé | −15,15 ; −3,46, pas d'IC | indéterminé : n trop petit |
Le −9,79 de la fiche de ligue (`fiche_ligue.anticipation.effet_intense`) est une valeur v4 ligue mêlée de v5. **En v5 ligue, aucun
effet d'Intense n'est établi** (il faut au moins 8 de nos matchs avec Intense ; 5 utilisables aujourd'hui). Le signe observé est le même,
mais ce n'est pas une preuve.

### E1 — agressivité défensive (amicaux, `pipelines/etudes/amicaux_tous.py`, `experiences_deduites.compter`)
Effectifs par version (avant, comptés par `aujourdhui.verifier` toutes versions : 4) :
| version | A (cran 2) | B (cran 4) | cran 0 |
|---|---|---|---|
| v4 amical | 2 | 0 | 1 |
| v5 amical | 6 | 1 | 5 |
| v5 ou v6 (non prouvé, hors effectif) | 6 | 0 | 0 |
| v6 amical | 8 | 0 | 0 |

| mesure | version | n niveau / A | estimé | IC 95 % | verdict |
|---|---|---|---|---|---|
| réussite adverse, B − A | v5 amical | 1 / 6 | +0,6 | pas d'IC | indéterminé : n trop petit (< 8 matchs par niveau) |
| LF adverses / 100 tirs, B − A | v5 amical | 1 / 6 | +32,6 | pas d'IC | indéterminé : n trop petit |
| réussite adverse, cran 0 − A | v5 amical | 5 / 6 | −2,3 | [−12,7 ; +5,6] | indéterminé : n = 11, ≈ 352 requis |
| LF adverses / 100 tirs, cran 0 − A | v5 amical | 5 / 6 | −3,6 | [−15,1 ; +9,4] | indéterminé : n = 11, ≈ 264 requis |
| B − A, cran 0 − A | v6 amical | 0 / 8 | — | — | indéterminé : aucun match B ni cran 0 |
| cran 0 − A | v4 amical | 1 / 2 | +5,9 ; −12,0 | pas d'IC | indéterminé : n trop petit |
Comparaison au 09/12 : on comptait alors 2 A et 1 B (v5 amical, d'après les balises du registre). Le comptage d'aujourd'hui passe
par la déduction des réglages (`experiences_deduites.compter`) : ce n'est ni la même règle ni la même liste. E1 reste indéterminé
dans chaque version, et le v6 amical n'a aucun match B.

## Limites
- Associations, pas causes. Confusions probables : force du club (B2 ; corrélation −0,47 avec la part des 5 premiers), colinéarité
  entre compétences et avec les minutes (A, endurance), adversaire différent selon le focus posé (C), adversaires plus faibles et
  réglages qui changent en amical (E1).
- v5 ligue = 5 ligues sur 6 limitées aux journées 12 à 14 (28/11 → 02/12) : effet de début de phase possible. **Hypothèse** à tester sur
  les journées suivantes, une fois exportées.
- Le début du v5 ligue (27/11) n'est pas prouvé (borne = date de publication). Comme aucun match de ligue n'a eu lieu le 26 ni le 27/11, le classement n'en dépend pas.
- Compétences en tranches de 19 points (milieu de tranche) : les pentes de A sont atténuées.

## Sources (exécutées le 21/12/2026, une à la fois)
- `python -I pipelines/etudes/match_engine_2026_12_21.py direct perimetre` ; `… direct c 2000 20261116` (7 requêtes) ;
  `… direct b 2000 20261116` (7) ; `… direct a 2000 20261116` (7).
- `python -I pipelines/etudes/amicaux_tous.py lire <cache>` (9 requêtes, 58 amicaux) ; `… comptes <cache> 2026-12-21` ; `… effets <cache> 2000 20261116`.
- `sql.py` : matchs de ligue depuis le 28/11 par ligue (silver.bv_matches) ; nos matchs de ligue depuis le 28/11 avec présence de tactique et nombre de focus (silver.bv_match_tactics).

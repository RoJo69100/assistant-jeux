# BasketVibe — Match Engine : ce qui a changé depuis le 18/11 (étude du 02/12/2026, 13 h 20 Paris)

Étude, pas de décision ; aucune action proposée. Lecture seule. Référence : `docs/etudes/2026-11-18-relance-match-engine.md` (ses chiffres sont cités comme « 18/11 », jamais recalculés de mémoire).
Méthodes inchangées (scripts `premier_essai_a_joueurs.py`, `premier_essai_b_minutes.py`), relancées sur un périmètre recalculé par `pipelines/etudes/match_engine_2026_12_02.py` (requêtes découpées par paquets de 40 matchs à cause du délai de Supabase). Graine 20261116, 2 000 tirages pour chaque bootstrap.

## 0. Base du 02/12
- `silver.bv_matches` : 574 lignes (« environ 576 ») ; 568 terminées avec box ; v4 ligue 466 terminés (13 à nous, 453 autres), 465 complets (box 0 + Q1–Q4 + play-by-play), 6 ligues de 77–78 matchs, 02/11–30/11, 5 prolongations. 215 matchs joués après le 16/11 (absents du 18/11).
- Autres groupes (pas étudiés ici, la demande porte sur la ligue v4) : v3 ligue 22, v4 coupe 31, v4 amical 16, v5 amical 32, v3 amical 1.
- Un seul groupe dans les tableaux ci-dessous : **v4 ligue**. Aucun chiffre ne mélange deux versions du moteur.

## Acquis confirmés
- Deux points → éval/min (par +10 pts) aux trois postes : arrières +0,031 [+0,011 ; +0,048] (129 joueurs / 236 matchs), ailiers +0,038 [+0,013 ; +0,062] (73 / 231), intérieurs +0,043 [+0,024 ; +0,062] (155 / 240) — IC 95 %, moteur v4 ligue, 02/12/2026
- Athlétisme des ailiers +0,033 éval/min [+0,009 ; +0,064] (73 / 231) ; rebond des intérieurs +0,029 [+0,003 ; +0,052] (155 / 240) — IC 95 %, v4 ligue, 02/12/2026
- Baisse de production au Q4 : −0,110 éval/min [−0,144 ; −0,077] (699 joueurs-matchs / 228 matchs) — IC 95 %, v4 ligue, 02/12/2026
- +1 joueur au-delà de 36 min : −2,62 pts de marge [−3,63 ; −1,58] à force égale (930 équipes-matchs / 465 matchs) — IC 95 %, v4 ligue, 02/12/2026
- +10 pts de part des minutes des 5 premiers : −1,34 pt de marge [−2,35 ; −0,30] à force égale (930 / 465) — IC 95 %, v4 ligue, 02/12/2026

## Nouveau
- Focus Intense sur un joueur adverse : −8,80 pts/36 [−13,36 ; −4,55] (11 joueurs-matchs / 8 matchs, nos matchs) — IC 95 %, v4 ligue, 02/12/2026
- Focus Light : +4,87 pts de part des tirs [+2,37 ; +8,25] (18 / 8) — IC 95 %, v4 ligue, 02/12/2026
- Équipes qui jouent leurs 5 titulaires 48 min : baisse au Q4 −0,073 éval/min [−0,137 ; −0,006] (230 / 46) — IC 95 %, v4 ligue, 02/12/2026

## (a) Confirmé, nouveau, infirmé (v4 ligue)

### A — compétences → production (bootstrap à deux voies joueurs × matchs ; 465 matchs)
Joueurs avec compétences : arrières 129, ailiers 73, intérieurs 155 (18/11 : 112 / 65 / 144).

| mesure (ridge, éval/min, par +10 pts ; taille par +1 écart-type) | n joueurs / n matchs | 02/12 : estimé [IC 95 %] | 18/11 | statut |
|---|---|---|---|---|
| arrières, deux points | 129 / 236 | +0,031 [+0,011 ; +0,048] | +0,024 [+0,003 ; +0,044] | confirmé |
| arrières, taille (+1 ET = 5,1 cm) | 129 / 236 | +0,022 [+0,001 ; +0,044] | — | nouveau (limite) |
| ailiers, deux points | 73 / 231 | +0,038 [+0,013 ; +0,062] | +0,045 [+0,015 ; +0,068] | confirmé |
| ailiers, athlétisme | 73 / 231 | +0,033 [+0,009 ; +0,064] | +0,033 [+0,005 ; +0,056] | confirmé |
| intérieurs, deux points | 155 / 240 | +0,043 [+0,024 ; +0,062] | +0,033 [+0,014 ; +0,052] | confirmé |
| intérieurs, rebond | 155 / 240 | +0,029 [+0,003 ; +0,052] | +0,029 [+0,005 ; +0,051] | confirmé |
| intérieurs, athlétisme | 155 / 240 | +0,028 [+0,005 ; +0,054] | — | nouveau |
| intérieurs, âge (+1 ET = 4,0 ans) | 155 / 240 | +0,027 [−0,000 ; +0,054] | +0,031 [+0,001 ; +0,064] | non confirmé : indéterminé |
| arrières, forme | 129 / 236 | +0,013 [−0,007 ; +0,036] | ne sortait déjà plus | indéterminé (inchangé) |

Pentes univariées (associations du 16/11) : deux points → pts/36 aux trois postes (+2,04 [+1,12 ; +3,07] ; +2,21 [+1,15 ; +3,36] ; +2,02 [+1,31 ; +2,62]) ; passe → passes/36 des arrières +1,68 [+1,35 ; +2,05], dribble +1,44 [+1,02 ; +1,86] ; rebond → rebonds/36 (+0,63 ; +1,09 ; +1,77, IC hors de 0) : **confirmées**. Trois points → pts/36 des arrières +1,79 [+0,85 ; +2,95] et des ailiers +1,91 [+0,51 ; +3,32] (non chiffrés le 18/11 : nouveau). 36 « association présente » sur 57 tests (≈ 2,9 faux positifs attendus).

### B1 — baisse de production au Q4 (joueurs aux 4 quarts ; bootstrap par grappes de matchs)
| mesure | n joueurs-matchs / n matchs | 02/12 | 18/11 | statut |
|---|---|---|---|---|
| éval/min Q4 − Q1, tous | 699 / 228 | −0,110 [−0,144 ; −0,077] | −0,110 [−0,156 ; −0,059] | confirmé |
| pts/min Q4 − Q1, tous | 699 / 228 | −0,055 [−0,079 ; −0,031] | −0,065 [−0,100 ; −0,030] | confirmé |
| éval/min, équipes qui tournent | 469 / 188 | −0,128 [−0,171 ; −0,086] | −0,134 [−0,191 ; −0,071] | confirmé |
| éval/min, équipes « 5 × 48 » (≥ 5 joueurs ≥ 44 min) | 230 / 46 | −0,073 [−0,137 ; −0,006] | −0,072 [−0,151 ; +0,012] | nouveau : association présente (borne près de 0) |
| écart de baisse 5 × 48 − tournent (éval/min) | 46 / 188 matchs | +0,056 [−0,025 ; +0,136] | +0,062 [−0,036 ; +0,160] | indéterminé : n trop petit (≈ 196 matchs par sous-ensemble) |

### B2 — concentration des minutes et marge de points (930 équipes-matchs, 465 matchs ; grappes de matchs)
La marge est un écart de points du box, pas un résultat.
| mesure | 02/12 | 18/11 | statut |
|---|---|---|---|
| +10 pts de part des 5 premiers, sans force | −4,97 [−6,13 ; −3,93] | −5,33 [−6,85 ; −3,83] | confirmé |
| idem, avec force du club et de l'adversaire | −1,34 [−2,35 ; −0,30] | −1,57 [−3,00 ; −0,19] | confirmé |
| +1 joueur > 36 min, avec forces | −2,62 [−3,63 ; −1,58] | −2,84 [−4,31 ; −1,45] | confirmé |
| niveau équipe (72 équipes, bootstrap sur les équipes), part des 5 premiers | −5,41 [−7,60 ; −2,98] | — | nouveau (sans force) |
Corrélation part des 5 premiers – force du club : −0,54 : la force explique environ trois quarts de la pente brute.

### C — focus défensif que nous posons (silver.bv_match_tactics, nos 12 matchs de ligue v4 avec page de réglages sur 13)
Mesure : écart du joueur adverse à sa propre moyenne (ses autres matchs v4 ligue, ≥ 3) ; effet = niveau − Normal, bootstrap par grappes de nos matchs. Libellé « off » = Lock (convention du script `premier_essai_c_focus.py`).
| niveau − Normal | mesure | n joueurs-matchs / n matchs | estimé | IC 95 % | 18/11 | statut |
|---|---|---|---|---|---|---|
| Intense | pts/36 | 11 / 8 | −8,80 | [−13,36 ; −4,55] | 8 lignes (5 matchs), pas d'intervalle | nouveau : association présente |
| Intense | part des tirs de son équipe (pts de %) | 11 / 8 | −2,53 | [−4,98 ; +0,50] | idem | indéterminé : n trop petit (≈ 20 matchs) |
| Light | part des tirs | 18 / 8 | +4,87 | [+2,37 ; +8,25] | non calculé | nouveau : association présente |
| Light | pts/36 | 18 / 8 | +2,32 | [−2,17 ; +6,54] | non calculé | indéterminé (≈ 58 matchs) |
| Lock | les deux | 3 / 3 | — | — | 3 / 3 | indéterminé : n trop petit (< 8 matchs), inchangé |
Réglages adverses : 0 ligne (les 79 lignes de la table sont de notre équipe) : inchangé.

### E1 — agressivité défensive (amicaux vérifiés : ligne `[expérience=E1:…]` du registre ET réglage conforme dans gold.bv_amical_reglage)
| niveau | amicaux vérifiés | groupe | estimé / IC | statut |
|---|---|---|---|---|
| A (cran 2) | 2 (14/11, 18/11) | v5 amical | — | indéterminé : n trop petit (< 8 matchs) |
| B (cran 4) | 1 (20/11) | v5 amical | — | indéterminé : n trop petit |
18/11 : A 1, B 0. Requis selon la carte citée le 18/11 : 24 (12 par niveau). Le registre a 5 lignes en double pour le 18/11 (comptées une fois). Le focus défensif constant (3) n'est pas vérifiable : gold.bv_amical_reglage n'a pas de colonne de focus.

## (b) Trois leviers qui pourraient peser sur la fiche du J14 (Póvoa Riptide) — pistes d'étude, pas des consignes
1. **Joueurs au-delà de 36 min** (B2, v4 ligue) : +1 joueur > 36 min est associé à −2,62 pts de marge [−3,63 ; −1,58] à force égale (930 équipes-matchs, 465 matchs). Chomelix Cow : 0,38 joueur > 36 min par match, Póvoa Riptide 0,00 (13 matchs chacun, descriptif).
2. **Focus Intense / Light** (C, v4 ligue, nos matchs) : Intense est associé à −8,80 pts/36 du joueur visé [−13,36 ; −4,55] (11 joueurs-matchs, 8 matchs) ; Light à +4,87 pts de part des tirs [+2,37 ; +8,25] (18, 8). Le 07/11 contre Póvoa Riptide, nous avions mis 3 joueurs en Intense (silver.bv_match_tactics).
3. **Deux points dans le choix des joueurs** (A, v4 ligue) : seule compétence associée à l'éval/min aux trois postes en multivarié (+0,031, +0,038, +0,043 par +10 pts, IC ci-dessus ; 129 / 73 / 155 joueurs).

## (c) Exports qui débloquent le plus
- Pour comprendre le Match Engine, j'ai besoin de : exporte la page Effectif (roster) de chaque club de notre ligue et des autres ligues suivies, parce que l'étude A n'a les compétences que de 357 joueurs sur 782 (silver.bv_club_roster : 926 lignes, 6 jours) et que 1 172 des 3 801 relevés sont postérieurs au match.
- Pour comprendre le Match Engine, j'ai besoin de : exporte la page de réglages (tactique) et les onglets Details, Stats par quart et Play-by-play du J14 contre Póvoa Riptide une fois joué ce soir, parce que Lock n'a que 3 matchs (C demande ≥ 8) et Intense 8.
- Pour comprendre le Match Engine, j'ai besoin de : exporte la page de réglages (tactique) du match de ligue du 16/11 contre Astur Hoops, parce qu'il est le seul de nos 13 matchs de ligue v4 sans ligne dans silver.bv_match_tactics.
- Pour comprendre le Match Engine, j'ai besoin de : exporte la page des réglages vue côté adversaire (si le jeu l'affiche), parce que 0 des 79 lignes de silver.bv_match_tactics n'est adverse : le focus que l'adversaire pose sur nos joueurs est inconnu.
- Pour comprendre le Match Engine, j'ai besoin de : exporte les box et le play-by-play des matchs de coupe du 29/10 (Paris Saint-Germain) et du 31/10 (Ploppers), parce qu'ils sont encore au statut scheduled_lineups sans box ni événement.

## Limites
- Associations, pas causes. A : colinéarité modérée entre compétences (défense ~ rebond r = +0,35, deux points ~ athlétisme +0,30), tranches de 19 points, relevés postérieurs. B1 : les joueurs aux 4 quarts sont une sélection ; le score du Q4 (écart déjà fait) peut changer l'usage des titulaires. B2 : force du club = club_strength du classement, confusion résiduelle probable (profondeur du banc). C : 8 matchs, nos réglages choisis sur les meilleurs adversaires ; le Normal inclut les remplaçants ; `quarter_slots` non exploité ; Light/Intense peuvent refléter le joueur choisi plutôt que le réglage.
- Hypothèse : l'effet Intense sur pts/36 vient du réglage et non du choix des joueurs visés ; la confirmerait un écart du même signe sur ≥ 20 matchs et sur la part des tirs ; l'infirmerait un écart nul sur les joueurs visés Intense comparés à eux-mêmes en Normal dans nos autres matchs.

## Sources (exécutées le 02/12)
- `python -I pipelines/etudes/match_engine_2026_12_02.py perimetre` ; `… a 2000 20261116` (16 requêtes) ; `… b 2000 20261116` (16) ; `… c 2000 20261116` (16) ; `… e1 2026-11-14,2026-11-18 2026-11-20` (1).
- `sql.py` : comptes par saison/compétition (silver.bv_fixtures, silver.bv_matches), périodes du box, colonnes (information_schema), focus par niveau et par match (silver.bv_match_tactics), joueurs Lock (recoupement du box), gold.bv_amical_reglage, matchs de Póvoa Riptide, nos matchs de ligue et de coupe, silver.bv_club_roster.
- Registre : Grep `expérience=` dans `outputs/basketvibe/fait-*.md` ; `docs/attentes/experiences-amicales-basketvibe.yaml`.

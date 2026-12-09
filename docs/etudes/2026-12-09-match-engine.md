# BasketVibe — Match Engine : relance du 09/12/2026 (11 h 30 Paris) contre l'étude du 02/12

Mêmes méthodes que l'étude du 02/12 (`pipelines/etudes/match_engine_2026_12_02.py`, graine 20261116, 2 000 tirages), lancées par
`pipelines/etudes/match_engine_2026_12_09.py`. Seule différence : le nombre d'événements par match se lit dans `silver.bv_fixture_api`
(longueur du play-by-play, par paquets de 40 matchs) au lieu de `silver.bv_match_events`, trop lent. Le critère « événements > 0 » est
le même, et le cache de matchs et de box est partagé entre les modes. Les requêtes passent l'une après l'autre (46 pour le périmètre).

## 0. Base du 09/12
- Matchs de ligue v4 complets joués depuis le 02/12 (box 0, Q1 à Q4, play-by-play) : **43** (36 le 02/12, 6 le 05/12, 1 le 07/12), donc au-dessus du seuil de 20 : relance faite.
- Périmètre v4 ligue : **508 matchs** (465 le 02/12), 16 à nous (13), du 02/11 au 07/12, 6 ligues, 6 prolongations. Aucun de nos matchs incomplet.
- Associations, pas causes ; mêmes limites que le 02/12 (colinéarité, relevés postérieurs, sélection des joueurs aux 4 quarts, force = club_strength).

## Comparaison ligne par ligne (02/12 → 09/12)

### A — compétences → production (ridge, éval/min, par +10 pts ; taille par +1 écart-type)
| mesure | n joueurs / n matchs (09/12) | 02/12 | 09/12 | statut |
|---|---|---|---|---|
| arrières, deux points | 130 / 262 | +0,031 [+0,011 ; +0,048] | +0,031 [+0,009 ; +0,049] | confirmé |
| arrières, taille (+1 ET = 5,1 cm) | 130 / 262 | +0,022 [+0,001 ; +0,044] (nouveau, limite) | +0,028 [+0,004 ; +0,058] | confirmé |
| ailiers, deux points | 73 / 256 | +0,038 [+0,013 ; +0,062] | +0,042 [+0,016 ; +0,069] | confirmé |
| ailiers, athlétisme | 73 / 256 | +0,033 [+0,009 ; +0,064] | +0,033 [+0,008 ; +0,063] | confirmé |
| intérieurs, deux points | 156 / 265 | +0,043 [+0,024 ; +0,062] | +0,042 [+0,023 ; +0,061] | confirmé |
| intérieurs, rebond | 156 / 265 | +0,029 [+0,003 ; +0,052] | +0,031 [+0,006 ; +0,055] | confirmé |
| intérieurs, athlétisme | 156 / 265 | +0,028 [+0,005 ; +0,054] (nouveau) | +0,028 [+0,005 ; +0,051] | confirmé |
| intérieurs, âge (+1 ET = 4,0 ans) | 156 / 265 | +0,027 [−0,000 ; +0,054] (indéterminé) | +0,024 [−0,002 ; +0,052] | indéterminé (inchangé) |
| arrières, forme | 130 / 262 | +0,013 [−0,007 ; +0,036] (indéterminé) | +0,007 [−0,031 ; +0,032] | indéterminé (inchangé) |
| arrières, passe | 130 / 262 | — | +0,019 [+0,003 ; +0,044] | nouveau : association présente |
| intérieurs, taille (+1 ET = 5,9 cm) | 156 / 265 | — | +0,033 [+0,001 ; +0,062] | nouveau : association présente (borne près de 0) |

Pentes univariées : deux points → pts/36 arrières +2,04 [+1,16 ; +3,00] (02/12 +2,04), ailiers +2,31 [+1,24 ; +3,40] (+2,21), intérieurs +1,87 [+1,17 ; +2,54] (+2,02). Passe → passes/36 des arrières +1,66 [+1,33 ; +2,05] (+1,68) ; dribble +1,47 [+0,99 ; +1,86] (+1,44). Rebond → rebonds/36 : +0,62, +1,04, +1,77 (+0,63, +1,09, +1,77). Trois points → pts/36 arrières +1,71 [+0,85 ; +2,87] (+1,79), ailiers +1,90 [+0,40 ; +3,31] (+1,91) : **tous confirmés**. 37 « association présente » sur 57 tests (36 le 02/12 ; ≈ 2,9 faux positifs attendus).

### B1 — baisse de production au Q4 (joueurs aux 4 quarts ; grappes de matchs)
| mesure | n (09/12) | 02/12 | 09/12 | statut |
|---|---|---|---|---|
| éval/min Q4 − Q1, tous | 786 / 251 | −0,110 [−0,144 ; −0,077] | −0,106 [−0,136 ; −0,075] | confirmé |
| pts/min Q4 − Q1, tous | 786 / 251 | −0,055 [−0,079 ; −0,031] | −0,049 [−0,071 ; −0,026] | confirmé |
| éval/min, équipes qui tournent | 526 / 209 | −0,128 [−0,171 ; −0,086] | −0,124 [−0,162 ; −0,084] | confirmé |
| éval/min, équipes « 5 × 48 » | 260 / 52 | −0,073 [−0,137 ; −0,006] (nouveau) | −0,072 [−0,129 ; −0,012] | confirmé |
| écart de baisse 5 × 48 − tournent | 52 / 209 matchs | +0,056 [−0,025 ; +0,136] | +0,051 [−0,024 ; +0,123] | indéterminé : n trop petit (≈ 221 matchs par sous-ensemble) |

### B2 — concentration des minutes et marge (1 016 équipes-matchs, 508 matchs)
| mesure | 02/12 | 09/12 | statut |
|---|---|---|---|
| +10 pts de part des 5 premiers, sans force | −4,97 [−6,13 ; −3,93] | −5,00 [−6,02 ; −3,95] | confirmé |
| idem, avec force du club et de l'adversaire | −1,34 [−2,35 ; −0,30] | −1,41 [−2,45 ; −0,39] | confirmé |
| +1 joueur > 36 min, avec forces | −2,62 [−3,63 ; −1,58] | −2,56 [−3,42 ; −1,66] | confirmé |
| niveau équipe (72 équipes), part des 5 premiers | −5,41 [−7,60 ; −2,98] (nouveau) | −5,50 [−7,70 ; −2,91] | confirmé |
| niveau équipe (72 équipes), +1 joueur > 36 min, sans force | — | −5,77 [−8,51 ; −3,47] | nouveau (sans force : confusion avec la force probable) |

### C — focus défensif que nous posons (silver.bv_match_tactics, nos matchs de ligue v4)
| niveau − Normal | mesure | n (09/12) | 02/12 | 09/12 | statut |
|---|---|---|---|---|---|
| Intense | pts/36 | 13 / 10 | −8,80 [−13,36 ; −4,55] (11 / 8) | −9,79 [−13,53 ; −6,20] | confirmé |
| Intense | part des tirs (pts de %) | 13 / 10 | −2,53 [−4,98 ; +0,50] (indéterminé) | −3,35 [−5,37 ; −1,03] | nouveau : association présente |
| Light | part des tirs | 20 / 9 | +4,87 [+2,37 ; +8,25] | +4,02 [+1,79 ; +6,88] | confirmé |
| Light | pts/36 | 20 / 9 | +2,32 [−2,17 ; +6,54] | +2,75 [−1,28 ; +6,42] | indéterminé (≈ 36 matchs requis) |
| Lock | les deux | 3 / 3 | indéterminé | −16,29 pts/36, −12,36 part ; pas d'intervalle | indéterminé : n trop petit (< 8 matchs), inchangé |

### E1 — agressivité défensive (amicaux vérifiés)
Relancé le 09/12 (2e passage). Registre relu : lignes `[expérience=E1:…]` des `outputs/basketvibe/fait-*.md` sur main et sur
`claude/passage-quotidien` : 14/11 et 18/11 (A), 20/11 (B), aucune nouvelle ligne depuis le 02/12.
`python -I pipelines/etudes/match_engine_2026_12_09.py e1 <cache> 2026-11-14,2026-11-18 2026-11-20` (1 requête, `gold.bv_amical_reglage`).

| niveau | amicaux vérifiés 02/12 | amicaux vérifiés 09/12 | groupe | estimé / IC | comparaison |
|---|---|---|---|---|---|
| A (cran 2) | 2 (14/11, 18/11) | 2 (14/11, 18/11), réglage conforme | v5 amical | — | confirmé (indéterminé : n trop petit, < 8 matchs) |
| B (cran 4) | 1 (20/11) | 1 (20/11), réglage conforme | v5 amical | — | confirmé (indéterminé : n trop petit) |

Aucun amical E1 joué depuis le 20/11 : l'expérience n'avance plus (requis selon la carte citée le 18/11 : 24, 12 par niveau).

## Infirmé
Aucune ligne : toutes les associations du 02/12 gardent leur signe et leur intervalle hors de 0, et les lignes indéterminées le restent.

## Ce qui change pour les fiches
- L'effet d'un Intense dans la section « Anticipation » (`fiche_ligue.anticipation.effet_intense`) vaut depuis le 09/12 la valeur
  de cette étude : −9,79 [−13,53 ; −6,20] (13 joueurs-matchs, 10 matchs), décision de l'utilisateur du 09/12 ; la fiche de
  BC Gelrode du 09/12 garde −8,8 (non régénérée).

## Sources (exécutées le 09/12, une requête à la fois)
- `python -I pipelines/etudes/match_engine_2026_12_09.py perimetre <cache>` (46 requêtes) ; `… c <cache> 2000 20261116` (1) ; `… b <cache> 2000 20261116` (1) ; `… a <cache> 2000 20261116` (1).
- `sql.py` : matchs de ligue terminés depuis le 02/12 par jour, et leur complétude (box 0, Q1 à Q4, play-by-play).

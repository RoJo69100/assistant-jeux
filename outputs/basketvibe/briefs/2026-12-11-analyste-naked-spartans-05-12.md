# Analyste — ligue J15, Naked Spartans (ext.), défaite du 05/12/2026

Rapport de match du code : présent (`outputs/basketvibe/rapports/2026-12-05-naked-spartans.md`, compléments du 09/12). Chiffres repris de ce rapport et de requêtes du 11/12 (`gold.bv_match_report`, `gold.bv_match_player_lines`, `gold.bv_agenda`). Horizon : aujourd'hui 11/12. Aucun achat, vente ni enchère proposé.

## Résumé (12 lignes)
1. `my_result` = L, 76-85 (nous à l'extérieur), marge −9, pas de prolongation.
2. À 55 s de la fin on était à 76-77 : le Q4 était à +3 avant un 8-0 adverse (76-77 → 76-85). Sans cette série, le match se jouait à un point.
3. Le match entier est un match d'adresse : eFG 32,4 % contre 41,8 %, 2/18 à 3 points (11,1 %). C'est la pire eFG de nos 17 matchs de ligue de la saison 2 (minimum de la saison = 32,4).
4. Cause nommée : les tirs à 3 points des pivots (Fournier 0/6, Bernard 0/4) et le volume de Bourdon (5/23 dont 2/9 à 3 points, contre 7 à 8 tirs ses matchs précédents).
5. Lancers : FT rate 18,1 contre 32,9 (17 LF tentés contre 26) à fautes égales (16-16). Pourquoi : inconnu.
6. Ce qui ne sépare pas : pertes, rebonds offensifs (OREB 31,7 contre 24,5 en notre faveur), nombre de tirs à 3 (28,7 % des tirs, sous la moyenne de nos défaites S2 : 35,7 %).
7. Hypothèse Intense adverse sur Bonnet (7,0 pts/36 contre 27,4 en saison) : plausible, jamais prouvée (focus adverse inconnu).
8. Saisie : conforme à la fiche sauf Richard/Bourdon inversés aux Q3-Q4 et zones Nedić/Taylor inversées (Taylor 0 min, Nedić 36 min en Middle au lieu de Rim).
9. Meilleur : Lefebvre (éval 24, 22 rebonds). Plus faible : Bourdon (éval 2 sur 36 min, 23 tirs). Anomalie : Richard +/− −12 avec 16 pts à 7/10.
10. Prochain match de ligue : samedi 12/12 à 19:45 (J18, `gold.bv_agenda`). Les réglages ci-dessous se saisissent avant ce verrou.
11. Nous avons déjà perdu 95-108 contre eux à domicile (J4, 09/11) : deux défaites sur deux contre Naked Spartans cette saison.
12. Trois points ci-dessous : un de confiance moyenne, deux tests.

## 1. Par période (`quarter_margins`, nous − eux)
| Période | Marge | Ce qui l'explique |
|---|---|---|
| Q1 | −4 | série de 6-0 pour nous (6-17 → 12-17) en Q1 mais retard de 11 points au départ ; Q1 composé Richard, Bonnet, Bourdon, Lefebvre, Legrand. Cause fine : inconnue (pas de tirs par quart exportés dans le rapport). |
| Q2 | −3 | série adverse de 9-0 (20-26 → 20-35, de 08:18 à 05:42) ; on y revient à 30-37 (8-0 pour nous). Jeunes : Bourdon sur le quart (conseil C-190 conforme). |
| Q3 | +3 | seul quart gagné ; Bernard en C (C-191 conforme), Bourdon au poste de PG (écart à la fiche). |
| Q4 | −5 | +3 jusqu'à 76-77 à 00:55, puis 8-0 adverse jusqu'à 00:04. Ce qui s'est passé dans la dernière minute (fautes volontaires, tirs forcés) : inconnu, le rapport ne le détaille pas. |

Par facteur sur le match : tir (eFG −9,4) et lancers (FT rate −14,8) pèsent ; pertes (+2,4 en notre faveur par le différentiel adverse − nous) et rebond offensif (+7,2) jouent pour nous.

## 2. Séries décisives
- Eux : 9-0 en Q2 (20-26 → 20-35) ; 8-0 en Q4 dans la dernière minute (76-77 → 76-85) ; 6-0 en Q2.
- Nous : 8-0 en Q2 (22-37 → 30-37) ; 6-0 en Q1 ; 5-0 en Q4 (66-74 → 71-74).
- Ce qui précède la série de Q2 (exclusion, changement, perte) : non exporté dans le rapport, je n'en déduis rien. Pour le savoir : lire `silver.bv_match_events` entre 08:18 et 05:42 du Q2.

## 3. Joueurs (les nôtres)
| Joueur | Min | Tirs | Éval | +/− | Lecture |
|---|---|---|---|---|---|
| Lefebvre | 36 | 6/18, 22 reb | 24 | −4 | meilleur ; 16,0 pts/36 contre 24,6 en saison |
| Richard | 36 | 7/10 | 19 | −12 | efficace, +/− le plus bas : anomalie |
| Bourdon | 36 | 5/23, 2/9 à 3 pts | 2 | −4 | 23 tirs/36 contre 10,5 en saison ; éval/min 0,06 contre 0,31 |
| Gimenez | 36 | 4/8 | 17 | −5 | stable (0,47 contre 0,49) |
| Bonnet | 36 | 2/10, 1/6 à 3 pts | 4 | −6 | 7,0 pts/36 contre 27,4 ; 4 pertes |
| Legrand | 24 | 4/10 | 6 | −9 | 4 fautes, 4 pertes |
| Fournier | 24 | 1/9, 0/6 à 3 pts | 0 | −8 | 6 tirs à 3 points contre 0 à 2 dans ses 6 matchs précédents |
| Bernard | 12 | 0/6, 0/4 à 3 pts | −1 | +3 | 0 point |
Pertes : 4 pour Lefebvre, Bonnet, Legrand, Fournier ; aucun joueur au-delà de 36 min.

## 4. Adversaire
- Greco (C) 17 pts à 7/22 en 36 min ; Cichy (SG) 17 pts à 6/19 en 36 min : ils ont pris 52 % des tirs adverses à eux deux mais sans efficacité (13/41). Notre focus sur eux : Normal.
- Delgado (SF) 10 pts à 4/11, focus Intense (Rim) : conseil C-189 conforme (−11,7 pts/36 contre sa saison). Le réglage a fonctionné sur lui.
- Le gain de l'adversaire vient donc du tir collectif (eFG 41,8 %) et des lancers (26 LF), pas d'un joueur seul.
- Focus et zone adverses sur nos joueurs : inconnus.

## 5. Comparaison (ligue, saison 2 depuis le 02/11 : 7 D / 10 V ; saison entière : 19 D / 20 V)
| Statistique | Ce match | Défaites S2 | Victoires S2 | Sépare V et D ? |
|---|---|---|---|---|
| Écart eFG (nous − eux) | −9,4 | −5,9 | +7,6 | oui, mais c'est le résultat lui-même ; ce match est pire que la moyenne des défaites |
| Écart FT rate | −14,8 | +4,0 | +12,3 | oui (8 points d'écart) ; ce match est hors de la plage des défaites |
| 3 pts % | 11,1 | 25,7 | 32,2 | oui |
| Part des tirs à 3 points | 28,7 | 35,7 | 29,2 | non : ce match est proche des victoires |
| Pertes % (nous) | 20,3 | — | — | écart au différentiel des défaites : +4,7 en notre faveur ; ne sépare pas |
| OREB % (nous) | 31,7 | — | — | écart : +13,7 en notre faveur ; ne sépare pas ce match |
| Fautes (nous − eux) | 0 | −0,5 sur la saison entière | −2,8 sur la saison entière | faible |
Cause retenue : adresse extérieure et lancers. Cause écartée : volume de tirs à 3 points, pertes, rebond, fatigue (Bonnet 20,0 de fatigue = −2,0 attendus sur −20,4).

## 6. Ce qui a changé depuis le match précédent (J14, Póvoa Riptide, V 100-93, 02/12)
- Composition : Fournier de 36 à 24 min, Bourdon de 24 à 36 min, Bernard de 24 à 12 min, Legrand 24 min. Le PG et le SF sont passés de Richard/Gimenez-Bonnet à Bourdon plus de temps.
- Réglage : Tir de Fournier saisi à 4 (règle corrigée depuis : plafond 3 pour PF et C).
- Effet : Fournier 9 tirs dont 6 à 3 points, Bourdon 23 tirs : le volume de tirs mal placés est monté, l'efficacité a chuté.

## Points d'amélioration
1. **Tir de Fournier à 3 (écran) et de Bernard à 3 ; au maximum Tir 3 pour tout PF et C.** Chiffre : 10 tirs à 3 points des C pour 0 réussi, contre 0 à 2 par match pour Fournier avant. Confiance : moyenne. Faux si : à Tir 3, les C reprennent plus de 2 tirs à 3 points par match en ligue sur les 3 prochains matchs (`gold.bv_match_player_lines`, fg3a, J18 samedi 12/12 en premier).
2. **Bourdon : ne pas le faire jouer 36 min comme second arrière à fort volume.** Réglage : Off. focus 3, Rôle 3, Tir 3 (valeurs de la fiche) et ne pas lui donner 36 min sans Bonnet ni Richard au même quart. Chiffre : 23 tirs à 36 min (10,5 en saison), éval/min 0,06 contre 0,31. Confiance : faible, c'est un **test** (3 matchs seulement dans sa saison). Faux si : Bourdon dépasse 15 tirs/36 sans baisse d'éval/min sous 0,2 à J18.
3. **Vérifier avant le verrou de samedi 12/12 19:45 la liste des PG par quart (Richard Q3 et Q4) et les zones Rim/Middle des adversaires.** Chiffre : Richard et Bourdon inversés en Q3-Q4, zones de Nedić et Taylor inversées dans la saisie, Nedić 36 min en Middle. Confiance : moyenne que c'est une erreur de saisie ; effet sur le résultat : inconnu. Faux si : après correction, la marge du Q3 et du Q4 reste négative sur 3 matchs de ligue.
4. **Test Bonnet : si l'adversaire est un neutralisateur (indice `gold` de neutralisation, Naked Spartans −7,5 pts/36 sans ce match contre −2,5 ligue), donner à Bonnet Off. focus 4 (écran) et le relayer.** Chiffre : 7,0 contre 27,4 pts/36. Confiance : faible (hypothèse, focus adverse inconnu). Faux si : un match contre un neutralisateur fort sans réglage donne ≥ 20 pts/36 à Bonnet (J18 ou la prochaine rencontre avec Naked Spartans).

## Données manquantes
- Focus et zone des adversaires sur nos joueurs : il me manque la page « Preview » du match avec la tactique adverse ; elle n'est pas exposée par le jeu. À défaut, utiliser `gold.bv_next_opponents` pour le rang de neutralisation.
- Raison des 17 LF contre 26 à fautes égales (16-16) : lire `silver.bv_match_events` du match pour le type de faute et l'état (bonus). Je ne l'ai pas fait.
- Nature de la dernière minute (8-0, 76-77 → 76-85) : même source.
- Tirs par quart et par joueur : non exportés.

## Propositions (l'agent Match les reporte)
- **C-nnn** (numéro à attribuer) : plafond Tir 3 pour tout PF et C en ligue, contrôle machine : `fg3a` des C ≤ 2 par match sur J18 à J20.
- **C-nnn** (numéro à attribuer) : saisie de ligue, ne pas dépasser 24 min à Bourdon sans test explicite ; contrôle : `fga` de Bourdon ≤ 15 par match.
- **L-nnn** (numéro à attribuer) : une défaite sur 7 en S2 avec eFG < 35 % (une seule fois en 17 matchs) ne se retrouve pas dans les autres défaites ; ne pas modifier la fiche sur ce seul match.

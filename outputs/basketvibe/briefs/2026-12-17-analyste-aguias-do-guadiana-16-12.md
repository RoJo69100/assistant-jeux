# Analyste — ligue J20, Águias do Guadiana (ext.), défaite du 16/12/2026

Source : rapport du code `2026-12-16-match-aguias-do-guadiana-16-12.md` (cité par § ; chiffres non recalculés), fiche `2026-12-15-tactique-aguias-do-guadiana-16-12.md`, deux requêtes du 17/12 sur `gold.bv_match_report` (moyennes des défaites/victoires de ligue). Horizon : aujourd'hui 17/12. Aucun achat, vente ni enchère proposé ; aucune somme > 250 000.

**Consigne « ne fais jouer aucun de ces joueurs (vente proposée au plan) » : aucun nom n'est donné et le plan du 17/12 (Bloc 4) ne contient aucune ligne de vente (Marché trop ancien). Je ne la rattache à aucun joueur ; aucun point ci-dessous n'ajoute de minutes à un joueur autre que ceux déjà saisis par la fiche. Dis-moi les noms pour que je les retire des propositions.**

## Résumé
1. L 98-119 à l'extérieur, marge −21 (§1) ; pas de prolongation.
2. Le match se perd en Q1 (−14) et Q4 (−21) ; Q2 +10 et Q3 +4 gagnés (§3).
3. Facteur principal du code : OREB % 13,3 contre 26,3, soit 6,2 pts sous notre moyenne des défaites (§2).
4. Tir adverse : eFG 58,7 contre 53,8 en moyenne dans nos défaites (§2) : l'adversaire a plus réussi que dans une défaite type.
5. Ne sépare pas : pertes (écart +0,3), lancers (FT rate +21,2 pour nous), 3 pts (38,9 % contre 28,6 %) : tous en notre faveur ou neutres.
6. Les quarts perdus ont tous deux Leclerc, Baron et Boyer sur le terrain ; les quarts gagnés n'ont pas Leclerc.
7. C-200 non conforme (§6) : Intense sur Azevedo, 21 pts, +2,8 pts/36 contre sa saison au lieu d'une baisse.
8. Anomalie : Boyer 3/16, 6 pertes, éval −9, +/− −25 (§4, §8).
9. Meilleur : Fournier (éval 38, 18 reb) ; Legrand 38 pts à 16/30.
10. Quatre points : un de confiance moyenne, trois tests.

## 1. Par période (§3 ; moyennes de ligue, requête du 17/12 : défaites Q1 −5,1 / Q4 −6,0 ; victoires Q1 +5,0 / Q4 +6,5)
| Période | Marge | Lecture |
|---|---|---|
| Q1 | −14 | 2,8 fois le Q1 moyen d'une défaite (−5,1). Cinq : Baron, Leclerc, Bourdon, Boyer (PF), Legrand (fiche). Cause fine (tir, rebond par quart) : inconnue, non exportée. |
| Q2 | +10 | Boyer (PG), Richard, Bourdon, Fournier (PF), Legrand. |
| Q3 | +4 | Baron, Richard, Bourdon, Fournier, Legrand : C-201 conforme (§6). |
| Q4 | −21 | Baron, Richard, Leclerc (SF), Boyer (PF), Fournier (C) : ni Legrand ni Bourdon. 3,5 fois le Q4 moyen d'une défaite (−6,0). |

Vérification arithmétique : les +/− du §8 retombent sur les marges par quart (Leclerc Q1+Q4 = −14−21 = −35 ; Baron Q1+Q3+Q4 = −31 ; Boyer Q1+Q2+Q4 = −25 ; Richard et Fournier Q2-Q4 = −7 ; Legrand et Bourdon Q1-Q3 = 0). La composition jouée est donc bien celle de la fiche.

## 2. Séries décisives
Inconnues : le rapport ne contient ni minute de début/fin, ni événements. Pour les obtenir : lire `silver.bv_match_events` du match (Q1 et Q4) ; mes requêtes de joueurs sur la vue ont dépassé le délai, je ne l'ai pas fait. Ce qui précède les séries (exclusion, changement, perte) : inconnu.

## 3. Joueurs (§4, §8)
- Fournier : 23 pts 8/12, 18 reb, éval 38 : meilleur. Legrand : 38 pts mais 16/30 (30 tirs en 36 min, Off. focus 5) et 3 pertes ; éval 30.
- Boyer : 3/16, 2/7 à 3 pts, 6 pertes, éval −9, +/− −25 : plus faible. Off. focus 5 / Rôle 5 saisis (fiche) pour 10,7 pts/36 en saison.
- Leclerc : 24 min, 1/4, 2 pertes, 3 fautes, +/− −35 : pire +/− ; joué seulement dans les deux quarts perdus.
- Baron : −31 mais 3/5, 5 pd ; son +/− suit la composition des quarts, pas son jeu.
- Richard 10 pts, Bourdon 7 pts : neutres.

## 4. Adversaire (§5)
- Carvalho (SF) 29 pts 12/19, focus Normal, Rim. Azevedo (PF) 21 pts 9/12, **Intense** (C-200 non conforme). Simões (PG) 23 pts 10/10 en 20 min, Normal, Rim. Ferreira (C) 16 pts 7/9, Rim.
- Les quatre joueurs en zone Rim ont fait 38/50 aux tirs ; les 7 autres joueurs qui ont tiré 13/42 (calcul sur le tableau §5). Je n'en déduis pas d'effet de la zone : mon rapprochement avec leur pourcentage de saison par joueur n'a pas abouti (délai de la requête). Test à faire : comparer leur FG % en Rim contre leurs autres matchs.
- Intense sur Azevedo : il a fait 21 pts à 36 min (pts/36 +2,8 contre sa saison). Le réglage n'a pas neutralisé ce joueur ; ce n'est qu'un match contre une mesure de −9,8 pts/36 [−13,5 ; −6,2] sur 13 joueurs-matchs (fiche) : il ne la réfute pas, il s'ajoute aux cas où elle ne joue pas.
- Focus de l'adversaire sur nos joueurs : inconnu.

## 5. Comparaison avec la saison de ligue (22 V / 20 D, §2)
| Statistique | Ce match | Défaites | Victoires | Sépare ? |
|---|---|---|---|---|
| OREB % nous | 13,3 | 20,3 | 30,6 | oui, et ce match est bien pire que les défaites (−6,2) |
| OREB % adv. | 26,3 | 27,1 | 24,4 | peu ; c'est notre OREB qui s'effondre, pas celui de l'adversaire |
| eFG adv. | 58,7 | 53,8 | 46,2 | oui ; ce match est +4,9 au-dessus des défaites |
| eFG nous | 50,0 | 44,0 | 54,6 | oui, mais ce match est meilleur que la moyenne des défaites (+6,0) |
| Pertes % nous | 15,0 | 17,7 | 15,8 | ne sépare pas |
| FT rate nous | 34,2 | 30,9 | 32,1 | ne sépare pas |
| 3 pts % nous | 38,9 | 27,1 | 32,1 | ne sépare pas dans ce match (nous sommes meilleurs) |
Cause retenue : défense du tir adverse (58,7) et rebond offensif (13,3), surtout en Q1 et Q4. Écartées : pertes, lancers, adresse à 3 points.

## 6. Ce qui a changé depuis le match précédent
Le brief du match précédent de ligue (J19, 14/12, Granada) n'a pas été relu dans cette analyse : changement de composition et de réglages entre J19 et J20 = inconnu. La seule comparaison faite : la composition de la fiche du 16/12 (Q1 et Q4 avec Leclerc, Boyer au poste de PF).

## Points d'amélioration
1. **Ne pas aligner Leclerc ni Boyer au poste PF/SF dans le même quart ; Q1 : mettre Richard (SG) à la place de Leclerc et Boyer en PG ; Q4 : même chose.** Chiffre : Q1 −14 et Q4 −21 avec Leclerc et Boyer ensemble ; Q2 +10 avec Boyer PG et sans Leclerc. Confiance : faible (3 quarts, 1 match) : **test**, Leclerc 17 ans, rang 10 au poste. Faux si : au prochain match de ligue, les quarts sans Leclerc ont une marge moyenne inférieure à celle des quarts avec lui (`quarter_margins` + fiche).
2. **Boyer : Off. focus 5 → 3 (écran), Rôle 5 → 3 si Baron joue.** Chiffre : 16 tirs à 3/16 contre 10,7 pts/36 de saison, 6 pertes ; Legrand prend déjà 30 tirs. Confiance : faible, **test**. Faux si : Boyer à Off. focus 3 prend moins de 10 tirs/36 et son éval/min reste sous 0 au prochain match de ligue (`gold.bv_match_player_lines`).
3. **Q4 : remettre Legrand (C) à la place de Boyer (PF), Fournier PF.** Chiffre : Q4 −21 sans Legrand ni vrai intérieur au poste PF, avec OREB 13,3 % (20,3 % en moyenne dans les défaites). Confiance : moyenne que l'OREB est le point faible ; faible que cette composition le règle. Légrand dépasserait 36 min : le plafond est 36 min (+1 joueur au-delà = −2,62 pts de marge, acquis du 02/12) — il faut donc retirer 12 min ailleurs dans le quart ou garder Legrand à 36 min et lui retirer le Q1 ou Q2 (fiche : composition par `gold.bv_slot_fit`). Faux si : OREB % ≥ 20 sur le prochain match de ligue sans changement d'intérieur.
4. **Azevedo : garder Intense seulement si la perte mesurée se confirme ; test Normal (3) contre Águias au prochain match.** Chiffre : C-200 non conforme, 21 pts, +2,8 pts/36. Confiance : faible (hypothèse, un seul match). Faux si : un deuxième match avec Intense contre un joueur de plus de 14 % de tirs donne aussi une hausse de pts/36 (`gold.bv_match_opp_focus`, C-200).

## Données manquantes
- Séries par minute, tirs/rebonds par quart : il me manque `silver.bv_match_events` de ce match ; on le réunit en lisant le Q1 et le Q4 (minute de début et fin des séries, joueur au rebond).
- Brief du match précédent (J19) et composition J19 : pour répondre à « ce qui a changé ».
- Focus de l'adversaire sur nos joueurs : absent de la base.
- Liste des joueurs à ne pas faire jouer : noms non donnés.

## Propositions (l'agent Match les reporte)
- **C-nnn** : ne pas associer Leclerc et Boyer au même quart de ligue sans test explicite ; contrôle machine : marge du quart où ils jouent ensemble ≥ −3 sur les 3 prochains matchs de ligue.
- **C-nnn** : Boyer Off. focus 3 (test) ; contrôle : `fga` de Boyer ≤ 12 au prochain match de ligue.
- **L-nnn** : défaite de J20 : OREB 13,3 % = pire qu'une défaite moyenne (20,3 %) ; surveiller l'OREB comme facteur, sans modifier la fiche sur un match.

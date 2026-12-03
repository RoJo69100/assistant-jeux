# Rapport de match BasketVibe — J13 Eindhoven Wizards, 30/11/2026

Horizon : toute action est pour aujourd'hui. Chiffres calculés par `pipelines/rapport_match_basketvibe.py` (règles : YAML `rapport_match`) ; aucun chiffre écrit par un agent.

## 1. Résultat
- **W 117-107** (ext.), marge +10, ligue J13 (`gold.bv_match_report` : `my_result`, `margin`).

## 2. Facteurs du résultat (`gold.bv_match_report` contre `gold.bv_match_factors_by_result`, ligue : 18 V / 18 D)
| Facteur | Nous | Adv. | Diff. | Moy. victoires (nous / adv.) | Moy. défaites (nous / adv.) | Écart au diff. moyen des victoires |
|---|---|---|---|---|---|---|
| eFG % | 54,3 | 51,7 | +2,6 | 53,4 / 46,1 | 44,3 / 54,2 | −4,7 |
| pertes % | 16,8 | 17,5 | +0,7 | 15,7 / 20,0 | 17,7 / 15,1 | −3,6 |
| OREB % | 32,6 | 29,8 | +2,8 | 29,3 / 24,5 | 20,1 / 27,3 | −2,0 |
| FT rate | 45,1 | 28,4 | +16,7 | 32,5 / 25,9 | 31,5 / 28,1 | +10,1 |
| 3 pts % | 28,0 | 29,0 | −1,0 | 31,2 / 26,5 | 27,3 / 32,8 | −5,7 |
Pertes : différentiel = adversaire − nous. Facteur principal (plus grand écart dans le sens du résultat, règle de lecture) : **FT rate** (+10,1 pts).

## 3. Marges par quart (`quarter_margins`)
- Q1 −5 · Q2 −1 · Q3 −4 · Q4 +20 ; quart décisif (plus grande marge dans le sens du résultat) : **Q4 +20**.

## 4. Joueurs (`gold.bv_match_player_lines`, éval/min, 12 min ou plus)
- Meilleurs : Lefebvre 35 pts, éval 46 en 36 min (1,28/min, +11) ; Bernard 12 pts, éval 10 en 12 min (0,83/min, −1).
- Plus faible : Bourdon 4 pts, éval 3 en 24 min (0,12/min, −5).
- Au-delà de 36 min : Gimenez 48 min — acquis du Match Engine : +1 joueur au-delà de 36 min : −2,62 pts de marge [IC 95 % −3,63 ; −1,58] à force égale, v4 ligue (930 équipes-matchs / 465 matchs ; docs/etudes/2026-12-02-match-engine.md).

## 5. Focus adverse (calcul de `gold.bv_match_opp_focus` sur silver ; part de tirs = FGA / FGA de l'équipe)
| Joueur | Poste | Min | Pts | FG | Part de tirs | Notre focus |
|---|---|---|---|---|---|---|
| Joris Bosman | PF | 36,0 | 26 | 10/23 | 26,1 % | normal |
| Mark de Boer | SF | 36,0 | 21 | 9/17 | 19,3 % | light |
| Jelle Scholten | SG | 36,0 | 16 | 7/14 | 15,9 % | normal |
| Niels Mol | C | 29,4 | 15 | 6/13 | 14,8 % | normal |
| Cornelis Venema | PG | 36,0 | 12 | 4/6 | 6,8 % | normal |
| Teun Steen | PF | 12,0 | 2 | 1/5 | 5,7 % | light |
| Dennis Kramer | C | 18,6 | 6 | 3/3 | 3,4 % | light |
| Gerben de Groot | SG | 12,0 | 4 | 1/3 | 3,4 % | normal |
| Floris Vermeer | SF | 12,0 | 0 | 0/2 | 2,3 % | normal |
| Sascha Hofmann | PG | 12,0 | 5 | 0/2 | 2,3 % | normal |
| Bas Bouman | PF | 0,0 | 0 | 0/0 | 0,0 % | normal |
| Gregor Bezjak | PG | 0,0 | 0 | 0/0 | 0,0 % | light |
| Herman Huisman | SG | 0,0 | 0 | 0/0 | 0,0 % | intense |
| Huib van der Berg | C | 0,0 | 0 | 0/0 | 0,0 % | light |
| Mark Prins | SF | 0,0 | 0 | 0/0 | 0,0 % | normal |
Focus de l'adversaire sur nos joueurs : inconnu (absent de la base).

## 6. Contrôle des conseils (`outputs/basketvibe/learnings.md`)
- **C-174** : déjà jugé, repris tel quel. Statut : ouvert (confiance faible : 1 rencontre en base) Effet : partiellement remplacé par C-177 pour les lignes Light (2026-11-30) ; Intense sur Huisman inchangé
- **C-177** : déjà jugé, repris tel quel. Statut : **partiellement appliqué, clause « faux si » déclenchée** (2026-11-30, J13) : de Groot et Scholten en Normal, Boyer 0 min, Bourdon 24 min, Q2 −1 (> −5) ; mais Light gardé sur de Boer (36 min), Steen (12) et Kramer (18,6), et Scholten 16 pts (> 15) Effet : Scholten 16 pts à 14 tirs (15,9 % des tirs contre 3,4 % en J2), de Groot 4 pts ; J13 gagné de 10 (Q4 +20). Levier Normal sur Scholten : sans effet protecteur visible (1 match) ; levier Boyer : Q2 −1 contre −8 en J12, mais Boyer hors Q2 et Q2 sans junior prouvé non vérifié. Voir brief `2026-11-30-match-eindhoven.md`
- **C-178** : déjà jugé, repris tel quel. Statut : **appliqué** (2026-11-30, J13) : Bonnet `offensive_focus_tier` 3 (écran 4), `shot_tier` 4 (écran 5) ; verdict critère : Bonnet FG% 47,4 (9/19) ≥ 45 % donc pas marqué ; part des tirs 23,2 % (19 sur 82), en hausse et non en baisse (17,5 % en saison) : ni « levier juste » ni « levier inutile » au sens strict ; Fournier 3/9 = 33,3 % < 35 % (critère « cible » atteint, n = 9), Richard 3/8 = 37,5 % (non) Effet : Bonnet 29 pts, 6/15 à 3 pts, +14 ; focus adverse reçu inconnu, rien déduit. Statut : **inconclusif, sans effet visible** (1 match ; le marquage de Bonnet n'a pas eu lieu d'après le FG%, le levier n'a donc pas été testé). Fournier 7 pts : signal faible. Voir brief `2026-11-30-match-eindhoven.md`
- Autres conseils ouverts, qui ne visent pas ce match : 125.

## 7. Pistes (règles `rapport_match.pistes`, 3 au plus)
1. Gimenez a joué 48 min (> 36) : plafond 36 au prochain match officiel — n = 930 équipes-matchs / 465 matchs (−2,62 pts de marge par joueur au-delà de 36 min) ; source : docs/etudes/2026-12-02-match-engine.md ; manuel M§5.7.
2. Light sur Mark de Boer (19,3 % des tirs, rang 2 du match) : Normal au moins contre ce joueur — n = 2 matchs (L-033, L-043) ; source : manuel M§6.6.5 (Light seulement sur les peu utilisés) ; learnings L-033, L-043.
3. Intense sur Herman Huisman, qui n'a pas joué : l'Intense n'a porté sur personne — n = 1 match (L-043 : Molina 0 min en J12) ; source : learnings L-043 (la Preview ne dit pas qui joue).

## 8. Joueurs
| Joueur | Poste | Min | Pts | FG | 3 pts | LF | Reb | Pd | Pertes | Fautes | +/- | Éval |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Gimenez | SF | 48 | 23 | 6/12 | 1/3 | 10/13 | 11 | 3 | 2 | 2 | +10 | 28 |
| Lefebvre | PF | 36 | 35 | 12/17 | 0/0 | 11/14 | 14 | 0 | 1 | 3 | +11 | 46 |
| Bonnet | SG | 36 | 29 | 9/19 | 6/15 | 5/6 | 1 | 1 | 5 | 3 | +14 | 19 |
| Fournier | C | 36 | 7 | 3/9 | 0/0 | 1/2 | 13 | 4 | 3 | 4 | +11 | 15 |
| Richard | PG | 36 | 6 | 3/8 | 0/3 | 0/0 | 0 | 8 | 0 | 2 | +11 | 10 |
| Bourdon | SF | 24 | 4 | 2/6 | 0/3 | 0/0 | 0 | 2 | 2 | 1 | −5 | 3 |
| Bernard | C | 12 | 12 | 6/10 | 0/1 | 0/0 | 5 | 0 | 3 | 4 | −1 | 10 |
| Legrand | PF | 12 | 1 | 0/1 | 0/0 | 1/2 | 3 | 0 | 1 | 1 | −1 | 2 |

Victoire : pas d'`analyste`.

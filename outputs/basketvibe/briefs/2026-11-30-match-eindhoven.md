# Brief match BasketVibe — J13 Eindhoven Wizards, 30/11/2026

Horizon : toute action est pour aujourd'hui. Aucune saisie nouvelle demandée par ce brief (match joué). Brief amont : tactique du 30/11, lu à travers C-177/C-178 du journal.

## Compteur d'échecs (3 bis)
| Levier | Conseils passés | Échecs | Verdict |
|---|---|---|---|
| Focus Normal à la place de Light sur les tirs secondaires adverses | C-177 | 0 (1 clause « faux » déclenchée, match gagné) | à surveiller |
| Off. focus de Bonnet 5 → 4 | C-178 | 0 (non testé) | à surveiller |

Aucun nouveau conseil ; pas de série de défaites (J12 et J13 gagnés).

## 1. Explication du match
- **Résultat** : W 117-107 à l'extérieur, ligue J13 (`gold.bv_etat_match` `my_result` = W ; `gold.bv_match_report` margin +10).
- **Pourquoi** (`gold.bv_match_report` contre `gold.bv_match_factors_by_result`) : les lancers. FT rate 45,1 contre 28,4 adverse (moyenne de nos victoires 31,4 ; adverse 26,3) ; Lefebvre 11/14, Gimenez 10/13. Second facteur : OREB 32,6 contre 29,8 adverse (victoires 29,7 / 24,4), écart modeste. L'eFG est proche (54,3 contre 51,7 ; victoires 53,9 / 45,9) : la défense du tir n'a pas fait la victoire, contrairement à J12.
- **Moment décisif** : `quarter_margins` [-5, -1, -4, +20] : menés de 10 après Q3, Q4 à +20. L'adversaire joue 4 joueurs à 36 min et Mol 29,4 ; fatigue adverse au Q4 plausible [M§5.7], non prouvée.
- **Qui** (`gold.bv_match_player_lines`) : meilleurs Lefebvre 35 pts (éval 46, +11) et Bonnet 29 pts (9/19, 6/15 à 3 pts, +14). Gimenez 23 pts, 11 reb en 48 min (seul `over_36`). Plus faible : Bourdon 4 pts, 2/6, éval 3, −5 en 24 min.
- **Adversaire** (`gold.bv_match_opp_focus`) : Bosman 26 pts à 43,5 % (26,1 % des tirs), notre focus normal : Even. De Boer 21 pts (19,3 % des tirs) en Light. Focus adverse sur nos joueurs : inconnu.
- **Contrôlable / chance** : contrôlable : Gimenez 48 min, Light sur de Boer. Niveau ou chance : FT rate 45,1 très au-dessus de nos deux moyennes (≈ 31), 3P adverse 29,0 %. Confiance moyenne, 1 match.

## 2. Contrôle des conseils
**C-177 : partiellement appliqué, clause « faux si » déclenchée.**
- `gold.bv_match_opp_focus` (fixture 75b540ba-cc46-4cc3-a255-f006404b493b) : de Groot et Scholten en normal (conforme). Light sur de Boer (36 min), Steen (12) et Kramer (18,6) : le critère « aucun light sur un joueur à min > 0 » échoue. Scholten 16 pts (> 15) : clause « faux » vraie ; de Groot 4 pts.
- `gold.bv_match_player_lines` : Q2 = −1 (> −5), Boyer 0 min, Bourdon 24 min : conforme.
- Verdict : volet focus réfuté sur Scholten (16 pts, 15,9 % des tirs contre 3,4 % en J2) ; volet Boyer conforme (Q2 −1 contre −8 en J12). Match gagné : effet isolé du conseil non mesurable (1 match). Statut : **partiel, sans effet visible**.

**C-178 : appliqué, inconclusif.**
- Bonnet `offensive_focus_tier` 3 (écran 4), `shot_tier` 4 (écran 5) ; Lefebvre et Gimenez tier 3 (écran 4) : conforme.
- Bonnet 9/19 = 47,4 % : « marqué » (< 40 %) non atteint, « pas marqué » (≥ 45 %) atteint ; part des tirs 19 sur 82 = 23,2 %, en hausse contre 17,5 % en saison (« levier inutile » exige une baisse : non satisfait). 29 pts.
- Fournier 3/9 = 33,3 % (< 35 %, critère « cible » atteint, n = 9), 7 pts, 13 reb ; Richard 3/8 = 37,5 % (non atteint), 6 pts.
- Focus adverse sur nous : inconnu, rien déduit. Statut : **inconclusif** : Bonnet n'a pas été freiné, le levier n'a pas eu à servir ; signal de cible sur Fournier faible (9 tirs).

## Grille (sections 0 à 5)
- **0 Intégrité** : feuille = la nôtre (`gold.bv_match_report`, J13 du 2026-11-30). `round_number` 13 existe aussi en S1 : filtré par date. Plan sauvegardé (`gold.bv_etat_match` `sauvegarde` = True). Plusieurs requêtes timeout ; reprises par `fixture_id`.
- **1 Match** : W +10, ext., v4. Indice de force : absent des vues lues. J2 contre ce même adversaire : D −7 à domicile. 2P 59,6 contre 56,1 ; 3P 28,0 contre 29,0 ; part de 3P 30,5 %. Facteur décisif : lancers et Q4. Absents : Boyer 0 min (choix) ; Huisman, Intense dans notre plan, n'a pas joué.
- **2 W/L** : `gold.bv_match_factors_by_result` (ligue, 17 V / 18 L) : eFG 53,9 contre 44,3 ; eFG adverse 45,9 contre 54,2 ; OREB 29,7 contre 20,1. J13 : eFG adverse 51,7 (entre les deux), OREB dans le sens des victoires, FT rate atypique. Corrélation S2 non recalculée (timeouts) : voir L-042.
- **3 Joueurs** : tableau ci-dessous. Fatigue (`gold.bv_player_outlook`) non relevée dans ce tour. Marge avec/sans absents : non calculée.
- **4 Adversaire** : voir section 1. Autres ligues et prochain adversaire : non lus ici (`gold.bv_next_opponents` à interroger).
- **5 Améliorations** : ci-dessous.

| Joueur | Min | Pts | FG | +/- | Éval | Remarque |
|---|---|---|---|---|---|---|
| Lefebvre | 36 | 35 | 12/17 | +11 | 46 | 11/14 LF |
| Bonnet | 36 | 29 | 9/19 | +14 | 19 | 6/15 à 3 pts |
| Gimenez | 48 | 23 | 6/12 | +10 | 28 | `over_36`, 10/13 LF |
| Fournier | 36 | 7 | 3/9 | +11 | 15 | 13 reb |
| Richard | 36 | 6 | 3/8 | +11 | 10 | 8 passes |
| Bernard | 12 | 12 | 6/10 | −1 | 10 | 4 fautes |
| Bourdon | 24 | 4 | 2/6 | −5 | 3 | plus faible |
| Legrand | 12 | 1 | 0/1 | −1 | 2 | |

## 5. Pistes (confiance faible, 1 match, pour le prochain match de ligue seulement)
1. Gimenez à 48 min : repasser à 36 max ; faux si le Q4 repasse sous −5 sans lui.
2. Light sur un adverse à plus de 15 % des tirs (de Boer 19,3 %) : passer à Normal ; faux si de Boer reste sous 15 pts.
3. Fournier : suivre son FG% (33,3 %, 9 tirs) sans changer la composition à n = 9.

Victoire : pas d'`analyste`.

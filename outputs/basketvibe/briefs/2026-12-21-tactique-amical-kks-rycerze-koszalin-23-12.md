Amical contre KKS Rycerze Koszalin (23/12)
Verrou : mer. 23/12 07:45 (match 08:00, à l'extérieur) — pas de preset, composition de TEST, sauvegarde du match ; à saisir aujourd'hui 22/12
Adversaire : KKS Rycerze Koszalin (aucun aperçu en base) — test E3 niveau A : focus offensif Primary (5 à l'écran) à chaque quart-temps ; tout le reste au neutre
<!-- généré le 2026-12-22 13:11 Paris ; effectif capturé 21/12 23:27 ; aperçu adverse absent -->
## À saisir
### Écran 1 — Composition
| | PG | SG | SF | PF | C |
|---|---|---|---|---|---|
| Q1 | Baron | Boyer | Bourdon | Legrand | Bernard |
| Q2 | Baron | Boyer | Leclerc | Legrand | Bernard |
| Q3 | Baron | Leclerc | Bourdon | Legrand | Bernard |
| Q4 | Boyer | Leclerc | Bourdon | Lefebvre | Fournier |
| Prol. | Richard | Bonnet | Gimenez | Lefebvre | Fournier |
### Écran 2 — Consignes
| Joueur | Poste | Q1 | Q2 | Q3 | Q4 | Prol. | Min | Off. focus | Rôle | Tir | Agress. |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Baron | PG | PG | PG | PG | — | — | 36 | 3 | 3 | 3 | 3 |
| Boyer | PG | SG | SG | — | PG | — | 36 | 3 | 3 | 3 | 3 |
| Richard | PG | — | — | — | — | PG | 0 | 3 | 3 | 3 | 3 |
| Bonnet | SG | — | — | — | — | SG | 0 | 3 | 3 | 3 | 3 |
| Leclerc | SG | — | SF | SG | SG | — | 36 | 3 | 3 | 3 | 3 |
| Bourdon | SF | SF | — | SF | SF | — | 36 | 3 | 3 | 3 | 3 |
| Gimenez | SF | — | — | — | — | SF | 0 | 3 | 3 | 3 | 3 |
| Lefebvre | PF | — | — | — | PF | PF | 12 | 5 | 3 | 3 | 3 |
| Legrand | PF | PF | PF | PF | — | — | 36 | 5 | 3 | 3 | 3 |
| Bernard | C | C | C | C | — | — | 36 | 3 | 3 | 3 | 3 |
| Fournier | C | — | — | — | C | C | 12 | 3 | 3 | 3 | 3 |
### Écran 3 — Adversaires
| Adversaire | Poste | Focus défensif (1-5) | Zone |
|---|---|---|---|
| Tous les joueurs de KKS Rycerze Koszalin | tous | 3 | Perimeter (1) |
## Après sauvegarde, vérifie
- [ ] Min : Baron, Boyer, Leclerc, Bourdon, Legrand, Bernard 36 ; Lefebvre, Fournier 12 ; Richard, Bonnet, Gimenez 0
- [ ] Agress. = 3 pour les 11 ; Rôle 3, Tir 3 pour les 11
- [ ] Primary (Off. focus 5) : Lefebvre (Q4), Legrand (Q1-Q3) ; les autres à 3
- [ ] Aucun joueur à plus de 36 min ; 5 joueurs différents par quart
- [ ] Adversaires : focus 3 et zone Perimeter (1) pour tous
## À exporter ensuite
La page du match amical KKS Rycerze Koszalin (23/12) après le match (~08:55), pour lire le test.
---
## Annexe — pourquoi

Fiche générée par `pipelines/fiche_amical_basketvibe.py` (aucun agent) ; règles : `docs/attentes/jeux/basketvibe.yaml` (`fiche_amical`, `tactique`).

⚠ page de l'amical Bratislava Ravens (22/12) pas en base : le compteur E3 ne le compte pas encore

### Test (donné par le code)
test E3 niveau A : focus offensif Primary (5 à l'écran) à chaque quart-temps — `aujourdhui.test_en_cours` (file `docs/attentes/experiences-amicales-basketvibe.yaml` + registre `fait-*.md`, réglages joués `gold.bv_amical_reglage`). Seul ce réglage s'écarte du neutre.
Neutre de la config : Off. focus 3, Rôle 3, Tir 3, Agress. 3, focus 3, zone Perimeter ; ici : Agress. 3, focus 3, zone Perimeter (1), Off. focus 5 pour Lefebvre, Legrand.

### Primary du test E3 niveau A (choix décidé avec l'utilisateur le 16/12)
- Candidats : les joueurs sur le terrain en Q1-Q4 de cette composition (0 min : jamais Primary) ; classement : pts/36 de la saison de ligue (au moins 60 min, même source que la règle de ligue du 05/12), égalité ou inconnu : le plus de minutes de ligue, puis le nom. Même classement d'un jour à l'autre tant que l'effectif et les données ne bougent pas.
- Classement : Lefebvre (pts/36 25,3, 716 min de ligue) ; Legrand (pts/36 19,7, 462 min de ligue) ; Bernard (pts/36 13,0, 336 min de ligue) ; Fournier (pts/36 11,4, 672 min de ligue) ; Boyer (pts/36 10,2, 384 min de ligue) ; Bourdon (pts/36 10,1, 240 min de ligue) ; Baron (pts/36 inconnu, 48 min de ligue) ; Leclerc (pts/36 inconnu, 48 min de ligue).
- Premier Primary : Lefebvre, tête du classement, sur le terrain en Q4.
- Second Primary : Legrand, le joueur qui couvre le plus de quarts sans Primary (Q1, Q2, Q3) ; sur le terrain en Q1-Q3.
- Rôle reste à 3 : le focus offensif bouge seul (trou H5, `docs/etudes/2026-12-16-ligue-v5-hypotheses.md`, corrélation 0,88 entre focus offensif et rôle en ligue).

### Composition (règles `fiche_amical`)
- Jeunes (21 ans ou moins) d'abord : Bourdon (16), Baron (17), Leclerc (17), Bernard (18), Boyer (20).
- Autres : Legrand (23), Richard (25), Bonnet (26), Gimenez (26), Fournier (28), Lefebvre (29).
- Aucun titulaire ménagé : pas de ligue dans les 24 h après l'amical (prochaine : None le 28/12 20:00).
- Titulaires de ligue (5 joueurs aux plus de minutes sur les 4 derniers matchs de ligue, `silver.bv_match_player_stats`) : Gimenez, Richard, Fournier, Legrand, Bonnet.
- 36 min au plus (3 quarts), 5 joueurs différents par quart ; poste de l'effectif, ou voisin si `height_eff` ≥ 95 (`gold.bv_slot_fit`). Départage : groupe, poste de l'effectif, âge, nom.
- Blessés exclus : aucun ; aucun contrôle de fatigue en amical (règle du 24/11, M§1.2).

### Forme et fatigue (information)
- Baron : forme 5, fatigue 12,9 (relevé 21/12 23:27)
- Boyer : forme 8, fatigue 19,5 (relevé 21/12 23:27)
- Richard : forme 7, fatigue 23,2 (relevé 21/12 23:27)
- Bonnet : forme 8, fatigue 25,4 (relevé 21/12 23:27)
- Leclerc : forme 5, fatigue 8,9 (relevé 21/12 23:27)
- Bourdon : forme 6, fatigue 26,8 (relevé 21/12 23:27)
- Gimenez : forme 10, fatigue 28,0 (relevé 21/12 23:27)
- Lefebvre : forme 4, fatigue 25,9 (relevé 21/12 23:27)
- Legrand : forme 9, fatigue 24,6 (relevé 21/12 23:27)
- Bernard : forme 8, fatigue 22,5 (relevé 21/12 23:27)
- Fournier : forme 10, fatigue 23,6 (relevé 21/12 23:27)

### Adversaires
Aucun aperçu en base avant la génération : ligne « Tous les joueurs de KKS Rycerze Koszalin » ; focus 3, zone Perimeter (1).
Aucun achat, vente ni enchère.

Amical contre New York Nobles (16/12)
Verrou : mer. 16/12 07:45 (match 08:00, à domicile) — pas de preset, composition de TEST, sauvegarde du match ; à saisir aujourd'hui 15/12
Adversaire : New York Nobles (aucun aperçu en base) — test E1 niveau A : agressivité 3 à l'écran (cran 2, équilibrée) sur tous les joueurs ; tout le reste au neutre
<!-- généré le 2026-12-15 11:47 Paris ; effectif capturé 14/12 08:58 ; aperçu adverse absent -->
## À saisir
### Écran 1 — Composition
| | PG | SG | SF | PF | C |
|---|---|---|---|---|---|
| Q1 | Baron | Boyer | Bourdon | Legrand | Fournier |
| Q2 | Baron | Boyer | Leclerc | Legrand | Bernard |
| Q3 | Baron | Leclerc | Bourdon | Legrand | Bernard |
| Q4 | Boyer | Leclerc | Bourdon | Bernard | Fournier |
| Prol. | Baron | Leclerc | Bourdon | Bernard | Fournier |
### Écran 2 — Consignes
| Joueur | Poste | Q1 | Q2 | Q3 | Q4 | Prol. | Min | Off. focus | Rôle | Tir | Agress. |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Baron | PG | PG | PG | PG | — | PG | 36 | 3 | 3 | 3 | 3 |
| Boyer | PG | SG | SG | — | PG | — | 36 | 3 | 3 | 3 | 3 |
| Richard | PG | — | — | — | — | — | 0 | 3 | 3 | 3 | 3 |
| Bonnet | SG | — | — | — | — | — | 0 | 3 | 3 | 3 | 3 |
| Leclerc | SG | — | SF | SG | SG | SG | 36 | 3 | 3 | 3 | 3 |
| Bourdon | SF | SF | — | SF | SF | SF | 36 | 3 | 3 | 3 | 3 |
| Gimenez | SF | — | — | — | — | — | 0 | 3 | 3 | 3 | 3 |
| Lefebvre | PF | — | — | — | — | — | 0 | 3 | 3 | 3 | 3 |
| Legrand | PF | PF | PF | PF | — | — | 36 | 3 | 3 | 3 | 3 |
| Bernard | C | — | C | C | PF | PF | 36 | 3 | 3 | 3 | 3 |
| Fournier | C | C | — | — | C | C | 24 | 3 | 3 | 3 | 3 |
### Écran 3 — Adversaires
| Adversaire | Poste | Focus défensif (1-5) | Zone |
|---|---|---|---|
| Tous les joueurs de New York Nobles | tous | 3 | Perimeter (1) |
## Après sauvegarde, vérifie
- [ ] Min : Baron, Boyer, Leclerc, Bourdon, Legrand, Bernard 36 ; Fournier 24 ; Richard, Bonnet, Gimenez, Lefebvre 0
- [ ] Agress. = 3 pour les 11 ; Off. focus 3, Rôle 3, Tir 3 pour les 11
- [ ] Aucun joueur à plus de 36 min ; 5 joueurs différents par quart
- [ ] Adversaires : focus 3 et zone Perimeter (1) pour tous
## À exporter ensuite
La page du match amical New York Nobles (16/12) après le match (~08:55), pour lire le test.
---
## Annexe — pourquoi

Fiche générée par `pipelines/fiche_amical_basketvibe.py` (aucun agent) ; règles : `docs/attentes/jeux/basketvibe.yaml` (`fiche_amical`, `tactique`).

### Test (donné par le code)
test E1 niveau A : agressivité 3 à l'écran (cran 2, équilibrée) sur tous les joueurs — `aujourdhui.test_en_cours` (file `docs/attentes/experiences-amicales-basketvibe.yaml` + registre `fait-*.md`, réglages joués `gold.bv_amical_reglage`). Seul ce réglage s'écarte du neutre.
Neutre de la config : Off. focus 3, Rôle 3, Tir 3, Agress. 3, focus 3, zone Perimeter ; ici : Agress. 3, focus 3, zone Perimeter (1).

### Composition (règles `fiche_amical`)
- Jeunes (21 ans ou moins) d'abord : Bourdon (16), Baron (17), Leclerc (17), Bernard (18), Boyer (20).
- Autres : Legrand (23), Fournier (28).
- Titulaires de ligue ménagés (pris en dernier) : Richard (25), Bonnet (26), Gimenez (26), Lefebvre (29) — ligue contre Águias do Guadiana le 16/12 20:00, moins de 24 h après l'amical.
- Titulaires de ligue (5 joueurs aux plus de minutes sur les 4 derniers matchs de ligue, `silver.bv_match_player_stats`) : Gimenez, Lefebvre, Bonnet, Bernard, Richard.
- 36 min au plus (3 quarts), 5 joueurs différents par quart ; poste de l'effectif, ou voisin si `height_eff` ≥ 95 (`gold.bv_slot_fit`). Départage : groupe, poste de l'effectif, âge, nom.
- Blessés exclus : aucun ; aucun contrôle de fatigue en amical (règle du 24/11, M§1.2).

### Forme et fatigue (information)
- Baron : forme 4, fatigue 3,3 (relevé 14/12 08:58)
- Boyer : forme 7, fatigue 17,4 (relevé 14/12 08:58)
- Richard : forme 7, fatigue 17,4 (relevé 14/12 08:58)
- Bonnet : forme 7, fatigue 22,8 (relevé 14/12 08:58)
- Leclerc : forme 5, fatigue 2,7 (relevé 14/12 08:58)
- Bourdon : forme 6, fatigue 14,0 (relevé 14/12 08:58)
- Gimenez : forme 10, fatigue 22,6 (relevé 14/12 08:58)
- Lefebvre : forme 5, fatigue 25,8 (relevé 14/12 08:58)
- Legrand : forme 9, fatigue 12,7 (relevé 14/12 08:58)
- Bernard : forme 7, fatigue 22,2 (relevé 14/12 08:58)
- Fournier : forme 9, fatigue 18,2 (relevé 14/12 08:58)

### Adversaires
Aucun aperçu en base avant la génération : ligne « Tous les joueurs de New York Nobles » ; focus 3, zone Perimeter (1).
Aucun achat, vente ni enchère.

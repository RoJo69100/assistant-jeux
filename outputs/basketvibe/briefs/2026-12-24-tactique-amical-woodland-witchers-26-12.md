Amical contre Woodland Witchers (26/12)
Verrou : sam. 26/12 07:45 (match 08:00, à domicile) — pas de preset, composition de TEST, sauvegarde du match ; à saisir aujourd'hui 25/12
Adversaire : Woodland Witchers (aperçu du 24/12 18:28 : 12 joueurs) — test E3 niveau A : focus offensif Primary (5 à l'écran) à chaque quart-temps ; tout le reste au neutre
<!-- généré le 2026-12-25 22:01 Paris ; effectif capturé 25/12 21:56 ; aperçu adverse 24/12 18:28 -->
## À saisir
### Écran 1 — Composition
| | PG | SG | SF | PF | C |
|---|---|---|---|---|---|
| Q1 | Boyer | Leclerc | Bourdon | Legrand | Bernard |
| Q2 | Baron | Boyer | Bourdon | Legrand | Bernard |
| Q3 | Baron | Leclerc | Bourdon | Legrand | Bernard |
| Q4 | Boyer | Baron | Leclerc | Lefebvre | Fournier |
| Prol. | Richard | Bonnet | Gimenez | Lefebvre | Fournier |
### Écran 2 — Consignes
| Joueur | Poste | Q1 | Q2 | Q3 | Q4 | Prol. | Min | Off. focus | Rôle | Tir | Agress. |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Baron | PG | — | PG | PG | SG | — | 36 | 3 | 3 | 3 | 3 |
| Boyer | PG | PG | SG | — | PG | — | 36 | 3 | 3 | 3 | 3 |
| Richard | PG | — | — | — | — | PG | 0 | 3 | 3 | 3 | 3 |
| Bonnet | SG | — | — | — | — | SG | 0 | 3 | 3 | 3 | 3 |
| Leclerc | SG | SG | — | SG | SF | — | 36 | 3 | 3 | 3 | 3 |
| Bourdon | SF | SF | SF | SF | — | — | 36 | 3 | 3 | 3 | 3 |
| Gimenez | SF | — | — | — | — | SF | 0 | 3 | 3 | 3 | 3 |
| Lefebvre | PF | — | — | — | PF | PF | 12 | 5 | 3 | 3 | 3 |
| Legrand | PF | PF | PF | PF | — | — | 36 | 5 | 3 | 3 | 3 |
| Bernard | C | C | C | C | — | — | 36 | 3 | 3 | 3 | 3 |
| Fournier | C | — | — | — | C | C | 12 | 3 | 3 | 3 | 3 |
### Écran 3 — Adversaires
| Adversaire | Poste | Focus défensif (1-5) | Zone |
|---|---|---|---|
| Harahap | PG | 3 | Perimeter (1) |
| Hasibuan | PG | 3 | Perimeter (1) |
| Permana | PG | 3 | Perimeter (1) |
| Anggara | SG | 3 | Perimeter (1) |
| Lesmana | SG | 3 | Perimeter (1) |
| Zulkarnain | SG | 3 | Perimeter (1) |
| Aditya | SF | 3 | Perimeter (1) |
| Ramadhan | SF | 3 | Perimeter (1) |
| Iskandar | PF | 3 | Perimeter (1) |
| Wijaya | PF | 3 | Perimeter (1) |
| Firmansyah | C | 3 | Perimeter (1) |
| Sihombing | C | 3 | Perimeter (1) |
## Après sauvegarde, vérifie
- [ ] Min : Baron, Boyer, Leclerc, Bourdon, Legrand, Bernard 36 ; Lefebvre, Fournier 12 ; Richard, Bonnet, Gimenez 0
- [ ] Agress. = 3 pour les 11 ; Rôle 3, Tir 3 pour les 11
- [ ] Primary (Off. focus 5) : Lefebvre (Q4), Legrand (Q1-Q3) ; les autres à 3
- [ ] Aucun joueur à plus de 36 min ; 5 joueurs différents par quart
- [ ] Adversaires : focus 3 et zone Perimeter (1) pour tous
## À exporter ensuite
La page du match amical Woodland Witchers (26/12) après le match (~08:55), pour lire le test.
---
## Annexe — pourquoi

Fiche générée par `pipelines/fiche_amical_basketvibe.py` (aucun agent) ; règles : `docs/attentes/jeux/basketvibe.yaml` (`fiche_amical`, `tactique`).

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
- Jeunes (21 ans ou moins) d'abord : Bourdon (17), Baron (18), Leclerc (18), Bernard (19), Boyer (21).
- Autres : Legrand (24), Richard (26), Bonnet (27), Gimenez (27), Fournier (29), Lefebvre (30).
- Aucun titulaire ménagé : pas de ligue dans les 24 h après l'amical (prochaine : Sierra Nevada le 28/12 20:00).
- Titulaires de ligue (5 joueurs aux plus de minutes sur les 4 derniers matchs de ligue, `silver.bv_match_player_stats`) : Gimenez, Richard, Fournier, Legrand, Bonnet.
- 36 min au plus (3 quarts), 5 joueurs différents par quart ; poste de l'effectif, ou voisin si `height_eff` ≥ 95 (`gold.bv_slot_fit`). Départage : groupe, poste de l'effectif, âge, nom.
- Blessés exclus : aucun ; aucun contrôle de fatigue en amical (règle du 24/11, M§1.2).

### Forme et fatigue (information)
- Baron : forme 6, fatigue 1,5 (relevé 25/12 21:56)
- Boyer : forme 6, fatigue 1,3 (relevé 25/12 21:56)
- Richard : forme 6, fatigue 0,0 (relevé 25/12 21:56)
- Bonnet : forme 6, fatigue 0,0 (relevé 25/12 21:56)
- Leclerc : forme 6, fatigue 1,3 (relevé 25/12 21:56)
- Bourdon : forme 6, fatigue 1,2 (relevé 25/12 21:56)
- Gimenez : forme 6, fatigue 0,0 (relevé 25/12 21:56)
- Lefebvre : forme 6, fatigue 0,2 (relevé 25/12 21:56)
- Legrand : forme 6, fatigue 1,1 (relevé 25/12 21:56)
- Bernard : forme 6, fatigue 1,5 (relevé 25/12 21:56)
- Fournier : forme 6, fatigue 0,2 (relevé 25/12 21:56)

### Adversaires
Aperçu exporté le 24/12 18:28 (`gold.bv_saisie_adversaires`) : 12 joueurs, dans l'ordre de l'écran ; focus 3 et zone Perimeter (1) pour tous.
Aucun achat, vente ni enchère.
